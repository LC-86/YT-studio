import {spawnSync} from "node:child_process";
import {mkdtempSync, readFileSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";
import type {TimedWord, WordsJson} from "../scripts/lib/anchors/words";

const timed = (texts: string[]): TimedWord[] => texts.map((text, i) => ({text, start: i + 0.25, end: i + 0.75}));
const fixture = (script: string, words: TimedWord[], prev?: WordsJson) => {
  const dir = mkdtempSync(path.join(tmpdir(), "anchors-align-test-"));
  const file = (name: string) => path.join(dir, name);
  writeFileSync(file("script.txt"), script);
  writeFileSync(file("transcript.json"), JSON.stringify({words}));
  if (prev) writeFileSync(file("prev.json"), JSON.stringify(prev));
  const run = (...options: string[]) => spawnSync(process.execPath, ["--import", "tsx", "scripts/anchors.ts", "align",
    "--script", file("script.txt"), "--transcript", file("transcript.json"),
    "--out", file("words.json"), "--report", dir,
    ...(prev ? ["--prev", file("prev.json")] : []), ...options], {encoding: "utf8"});
  const read = (name: string) => JSON.parse(readFileSync(file(name), "utf8"));
  const output = (): WordsJson => read("words.json");
  const report = () => read("align-report.json");
  const flat = () => output().sentences.flatMap((s) => s.lines.flat());
  return {run, output, report, flat, dir};
};

describe("anchors align", () => {
  it("保留完全一致的词时间并以标点断句", () => {
    const input = timed(["Hi!", "I", "pay."]);
    const f = fixture("Hi! I pay.", input);
    expect(f.run().status).toBe(0);
    expect(f.flat()).toEqual(input);
    expect(f.output().sentences.map(({start, end}) => [start, end])).toEqual([[0.25, 0.75], [1.25, 2.75]]);
    expect(f.report().changes).toEqual([]);
  });

  it("给转写漏掉的词插值，标记插值范围", () => {
    const f = fixture("One small step.", timed(["One", "step."]));
    writeFileSync(path.join(f.dir, "layout.src.json"), JSON.stringify({at: "P01:small-0.1"}));
    writeFileSync(path.join(f.dir, "route.src.json"), "{}");
    expect(f.run("--accept", "--anchors", f.dir).status).toBe(0);
    expect(f.flat()[1]).toEqual({text: "small", start: 0.75, end: 1.25});
    expect(f.report().metrics).toMatchObject({missing: 1, longestInterpolationWords: 1, longestInterpolationSeconds: 0.5});
    expect(f.report().anchors).toEqual([
      {path: "layout.src.json.at", expression: "P01:small-0.1", paragraph: "P01", word: 2},
    ]);
  });

  it("跳过转写中多出的词", () => {
    const f = fixture("One step.", timed(["One", "um", "step."]));
    expect(f.run("--accept").status).toBe(0);
    expect(f.flat().map(({start}) => start)).toEqual([0.25, 2.25]);
    expect(f.report().metrics.extra).toBe(1);
  });

  it("补词两侧时间已重叠时，保留词序和后一个词头", () => {
    const f = fixture("One small. Step.", [
      {text: "One", start: 0.25, end: 1.5},
      {text: "Step.", start: 1.25, end: 1.75},
    ]);
    expect(f.run("--accept").status).toBe(0);
    expect(f.flat().map(({start, end}) => [start, end])).toEqual([[0.25, 1.25], [1.25, 1.25], [1.25, 1.75]]);
  });

  it("把口播听成两个词的时间范围合回一个词", () => {
    const f = fixture("Cannot stop.", timed(["Can", "not", "stop."]));
    expect(f.run().status).toBe(0);
    expect(f.flat()[0]).toEqual({text: "Cannot", start: 0.25, end: 1.75});
    expect(f.report().changes[0].kind).toBe("split");
  });

  it("把数字听成一个词时按配音稿字符数切分时间", () => {
    const f = fixture("120 000 people.", timed(["120,000", "people."]));
    expect(f.run().status).toBe(0);
    expect(f.flat().map(({start, end}) => [start, end])).toEqual([[0.25, 0.5], [0.5, 0.75], [1.25, 1.75]]);
    expect(f.report().changes[0].kind).toBe("merge");
  });

  it("稿子插入一个词后仍对到后面的词和旧句子", () => {
    const input = timed(["Quick", "work.", "Keep", "it."]);
    const prev = {version: 1, sentences: [
      {start: 0.25, end: 1.75, lines: [input.slice(0, 2)]},
      {start: 2.25, end: 3.75, lines: [[input[2]], [input[3]]]},
    ]};
    const f = fixture("Quick new work. Keep it.", input, prev);
    expect(f.run("--accept").status).toBe(0);
    expect(f.flat().map(({start}) => start)).toEqual([0.25, 0.75, 1.25, 2.25, 3.25]);
    expect(f.output().sentences.at(-1)?.lines.map((line) => line.length)).toEqual([1, 1]);
    expect(f.report().reflowed).toContain("Quick new work.");
  });

  it("超阈值退出 1、写报告且不写 words.json", () => {
    const f = fixture("Completely different words.", timed(["Something", "unrelated."]));
    expect(f.run().status).toBe(1);
    expect(f.report().failures.length).toBeGreaterThan(0);
    expect(() => f.output()).toThrow(/ENOENT/);
  });

  it("沿用未变化的分行和显示文字，忽略旧结束语", () => {
    const input = timed(["Keep", "it."]);
    const old = timed(["KEEP", "it!", "Bye."]);
    const prev = {version: 1, sentences: [
      {start: 0.25, end: 1.75, lines: [[old[0]], [old[1]]]},
      {start: 2.25, end: 2.75, lines: [[old[2]]]},
    ]};
    const f = fixture("Keep it.", input, prev);
    expect(f.run().status).toBe(0);
    expect(f.output().sentences).toEqual(prev.sentences.slice(0, 1));
    expect(f.report().reflowed).toEqual([]);
  });
});

describe("anchors stretch", () => {
  it("配音稿之外的结尾词（结束语）整体平移，时长和间隔不变", () => {
    const dir = mkdtempSync(path.join(tmpdir(), "anchors-stretch-test-"));
    const file = (name: string) => path.join(dir, name);
    const sentence = (words: TimedWord[]) => ({start: words[0].start, end: words.at(-1)!.end, lines: [words]});
    const body = timed(["Pay", "me.", "Then", "stop."]);
    const tail = [{text: "Bye", start: 10, end: 10.5}, {text: "now.", start: 11, end: 11.25}];
    writeFileSync(file("script.txt"), "Pay me.\n\nThen stop.\n");
    writeFileSync(file("words.json"), JSON.stringify({version: 1, sentences: [sentence(body.slice(0, 2)), sentence(body.slice(2)), sentence(tail)]}));
    const r = spawnSync(process.execPath, ["--import", "tsx", "scripts/anchors.ts", "stretch", "--words", file("words.json"),
      "--script", file("script.txt"), "--paras", "P01", "--factor", "2", "--out", file("out.json")], {encoding: "utf8"});
    expect(r.status, r.stderr).toBe(0);
    const out: WordsJson = JSON.parse(readFileSync(file("out.json"), "utf8"));
    // P01 是 0.25–1.75 秒，拉长一倍多出 1.5 秒
    expect(out.sentences.at(-1)!.lines.flat()).toEqual([{text: "Bye", start: 11.5, end: 12}, {text: "now.", start: 12.5, end: 12.75}]);
  });
});
