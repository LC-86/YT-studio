// 重配音全流程（align → compile → outro）走完后，结束语字幕要在，时间对着结束语录音。用第一期数据和频道结束语。
import {spawnSync} from "node:child_process";
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {afterAll, beforeAll, describe, expect, it} from "vitest";
import {stretch} from "../scripts/lib/anchors/stretch";
import {type TimedWord, type WordsJson, parseScript} from "../scripts/lib/anchors/words";
import {ROOT} from "./support";

const episode = path.resolve(ROOT, "../episodes/01-page-three");
const outroDir = path.resolve(ROOT, "../outro");
const read = (file: string) => JSON.parse(readFileSync(file, "utf8"));
const flat = (words: WordsJson): TimedWord[] => words.sentences.flatMap((s) => s.lines.flat());
const run = (script: string, ...args: string[]) =>
  spawnSync(process.execPath, ["--import", "tsx", `scripts/${script}.ts`, ...args], {cwd: ROOT, encoding: "utf8"});

describe("重配音后接回结束语字幕", () => {
  let dir = "";
  const file = (...name: string[]) => path.join(dir, ...name);
  const outro = (data: string, out: string, ...more: string[]) =>
    run("outro", "--data", data, "--outro", path.join(outroDir, "outro.json"), "--out", out, ...more);
  let compiled: ReturnType<typeof run>;

  beforeAll(() => {
    dir = mkdtempSync(path.join(tmpdir(), "anchors-outro-"));
    // 新配音：P06–P07 慢 10%；转写只听得到正文整轨（结束语是另一条录音）
    const script = readFileSync(path.join(episode, "source", "script.txt"), "utf8");
    const retimed = stretch(read(path.join(episode, "data", "words.json")), script, "P06-P07", 1.1)!.words;
    const body = parseScript(script).reduce((n, p) => n + p.words.length, 0);
    writeFileSync(file("transcript.json"), JSON.stringify({words: flat(retimed).slice(0, body)}));

    const aligned = run("anchors", "align", "--script", path.join(episode, "source", "script.txt"), "--transcript", file("transcript.json"),
      "--prev", path.join(episode, "data", "words.json"), "--out", file("words.json"), "--report", file("report"));
    expect(aligned.status, aligned.stderr).toBe(0);
    compiled = run("anchors", "compile", "--episode", episode, "--words", file("words.json"), "--out", file("compiled"));
    expect(compiled.status, compiled.stderr).toBe(0);
  });
  afterAll(() => rmSync(dir, {recursive: true, force: true}));

  it("compile 提醒产物还缺结束语字幕", () => {
    expect(compiled.stderr).toMatch(/没有结束语字幕.*npm run outro/s);
  });

  it("outro 接在编译产物后面：补上 3 句，时间对着结束语录音，路线和布局不动", () => {
    const done = outro(file("compiled"), file("final"));
    expect(done.status, done.stderr).toBe(0);
    const before: WordsJson = read(file("compiled", "words.json"));
    const after: WordsJson = read(file("final", "words.json"));
    const route = read(file("final", "route.json"));
    expect(route).toEqual(read(file("compiled", "route.json")));
    expect(read(file("final", "layout.json"))).toEqual(read(file("compiled", "layout.json")));
    expect(after.sentences.slice(0, -3)).toEqual(before.sentences);

    const speechAt = route.audio.at(-1).at;
    const recorded: WordsJson = read(path.join(outroDir, "words.json"));
    const added = after.sentences.slice(-3);
    expect(flat({version: 1, sentences: added}).map((w) => w.text)).toEqual(flat(recorded).map((w) => w.text));
    flat({version: 1, sentences: added}).forEach((w, i) => expect(w.start).toBeCloseTo(speechAt + flat(recorded)[i].start, 2));
    expect(added[0].start).toBeGreaterThan(flat(before).at(-1)!.end);
    expect(run("validate", "--data", file("final")).status).toBe(0);
  });

  it("字幕已经在时再跑一次：照样成功，不重复接", () => {
    const done = outro(file("final"), file("again"));
    expect(done.status, done.stderr).toBe(0);
    expect(read(file("again", "words.json"))).toEqual(read(file("final", "words.json")));
  });

  it("给的 --at 和路线里的结束语对不上时报错、不写产物", () => {
    const done = outro(file("compiled"), file("wrong"), "--at", "700");
    expect(done.status).toBe(1);
    expect(done.stderr).toContain("已经有前景小炸");
  });
});
