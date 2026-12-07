import {spawnSync} from "node:child_process";
import {mkdtempSync, readFileSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";
import type {TimedWord, WordsJson} from "../scripts/lib/anchors/words";

const SENTENCE =
  "Anyone can get a decent-looking site in a few minutes now, so sites are starting to look alike, and nobody wants their site to look AI-made.";
const timed = (text: string, t0 = 0): TimedWord[] => text.split(" ").map((w, i) => ({text: w, start: t0 + i * 0.3, end: t0 + i * 0.3 + 0.25}));
const block = (lines: TimedWord[][]) => ({start: lines[0][0].start, end: lines.at(-1)!.at(-1)!.end, lines});
const text = (w: WordsJson) => w.sentences.map((s) => s.lines.map((l) => l.map((x) => x.text).join(" ")));
const anchors = (dir: string, ...args: string[]) =>
  spawnSync(process.execPath, ["--import", "tsx", "scripts/anchors.ts", ...args], {encoding: "utf8", cwd: path.resolve(import.meta.dirname, "..")});

describe("anchors recaption", () => {
  it("3 行 + 1 行的句子改成两块各 2 行、断在逗号后，词和时间不变；放得下一块的句子不动", () => {
    const dir = mkdtempSync(path.join(tmpdir(), "anchors-recaption-test-"));
    const ws = timed(SENTENCE);
    const next = timed("But it keeps changing.", 50);
    const words: WordsJson = {
      version: 1,
      sentences: [block([ws.slice(0, 8), ws.slice(8, 16), ws.slice(16, 24)]), block([ws.slice(24)]), block([next])],
    };
    writeFileSync(path.join(dir, "in.json"), JSON.stringify(words));
    const r = anchors(dir, "recaption", "--words", path.join(dir, "in.json"), "--out", path.join(dir, "out.json"));
    expect(r.status, r.stderr).toBe(0);
    const out: WordsJson = JSON.parse(readFileSync(path.join(dir, "out.json"), "utf8"));
    expect(text(out)).toEqual([
      ["Anyone can get a decent-looking", "site in a few minutes now,"],
      ["so sites are starting to look alike, and", "nobody wants their site to look AI-made."],
      ["But it keeps changing."],
    ]);
    expect(out.sentences.flatMap((s) => s.lines.flat())).toEqual([...ws, ...next]);
    expect(out.sentences[1].start).toBe(ws[11].start);
  });

  it("首次对齐的长句也按行数相近分块，不再出现 3 行 + 1 行", () => {
    const dir = mkdtempSync(path.join(tmpdir(), "anchors-align-long-"));
    writeFileSync(path.join(dir, "script.txt"), SENTENCE);
    writeFileSync(path.join(dir, "transcript.json"), JSON.stringify({words: timed(SENTENCE)}));
    const r = anchors(dir, "align", "--script", path.join(dir, "script.txt"), "--transcript", path.join(dir, "transcript.json"),
      "--out", path.join(dir, "words.json"), "--report", dir);
    expect(r.status, r.stderr).toBe(0);
    const out: WordsJson = JSON.parse(readFileSync(path.join(dir, "words.json"), "utf8"));
    expect(out.sentences.map((s) => s.lines.length)).toEqual([2, 2]);
  });
});
