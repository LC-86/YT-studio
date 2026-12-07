import {execFileSync} from "node:child_process";
import {mkdtempSync, renameSync, rmSync} from "node:fs";
import path from "node:path";
import {round6} from "./expr";
import {pairWords, type WordsJson} from "./words";

export function stretch(words: WordsJson, script: string, paras: string, factor: number) {
  const range = /^(P\d{2,3})(?:-(P\d{2,3}))?$/.exec(paras);
  if (!range) return;
  const table = pairWords(script, words);
  const first = table.segments.get(range[1])?.[0];
  const last = table.segments.get(range[2] ?? range[1]);
  if (!first || !last?.length || first.start > last[0].start) return;
  const start = first.start;
  const end = last.at(-1)!.end;
  const duration = (end - start) * factor;
  const map = (time: number) => round6(
    time <= start ? time : time <= end ? start + (time - start) * factor : time + (end - start) * (factor - 1),
  );
  const retime = <T extends {start: number; end: number}>(item: T): T =>
    ({...item, start: map(item.start), end: map(item.end)});
  const sentences = words.sentences.map((s) => ({...retime(s), lines: s.lines.map((line) => line.map(retime))}));
  return {words: {...words, sentences}, start, end, duration};
}

export function stretchAudio(audio: string, output: string, start: number, end: number, duration: number, factor: number) {
  const dir = mkdtempSync(path.join(path.dirname(output), ".stretch-"));
  const temp = path.join(dir, "audio.wav");
  try {
    // 分解极端倍率，避免超出 atempo 范围，也避免高倍率时跳采样。
    const tempo: number[] = [];
    let remainder = 1 / factor;
    while (remainder < 0.5) { tempo.push(0.5); remainder *= 2; }
    while (remainder > 2) { tempo.push(2); remainder /= 2; }
    tempo.push(remainder);
    const atempo = tempo.map((value) => `atempo=${value.toFixed(10)}`).join(",");
    const filter = [
      `[0:a]atrim=end=${start},asetpts=PTS-STARTPTS[before]`,
      `[0:a]atrim=start=${start}:end=${end},asetpts=PTS-STARTPTS,${atempo},apad,atrim=duration=${duration}[middle]`,
      `[0:a]atrim=start=${end},asetpts=PTS-STARTPTS[after]`,
      "[before][middle][after]concat=n=3:v=0:a=1[out]",
    ].join(";");
    execFileSync("ffmpeg", ["-nostdin", "-v", "error", "-i", audio, "-filter_complex", filter, "-map", "[out]", "-c:a", "pcm_s24le", temp],
      {stdio: ["ignore", "ignore", "inherit"]});
    renameSync(temp, output);
  } finally {
    rmSync(dir, {recursive: true, force: true});
  }
}
