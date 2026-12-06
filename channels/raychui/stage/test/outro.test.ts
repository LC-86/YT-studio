// 片尾结束语接到某一期末尾（npm run outro）：本期原有的音轨和字幕一个不动，结束语整体移到 at。
import {spawnSync} from "node:child_process";
import {mkdtempSync, readFileSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";
import {attachOutro, type Outro, type OutroWords} from "../scripts/lib/outro";
import {formatProblems, validateEpisode} from "../src/contract/validate";
import {ROOT, readFixture} from "./support";

const v11 = () => ({layout: readFixture("v11", "layout.json"), route: readFixture("v11", "route.json"), words: readFixture("v11", "words.json")});

/** 一段 6.5 秒的结束语：录音从 1.2 秒开始、说 3.8 秒，口播说完再留 1.5 秒 */
const outro: Outro = {
  version: 1,
  text: "Please subscribe. See you next time.",
  voice: {src: "episodes/x/outro/outro.wav", at: 1.2, seconds: 3.9},
  words: "words.json",
  duration: 6.5,
  speechEnd: 5.0,
  front: {
    frame: {width: 1920, height: 1080},
    resolution: 2,
    actions: [
      {action: "jump_in", facing: "left", start: 0, end: 1.1},
      {action: "subscribe", facing: "left", start: 1.1, end: 2.6},
      {action: "wave_big", facing: "left", start: 2.6, end: 6.5},
    ],
    keys: [
      {t: 0.24, from: "canvas"},
      {t: 0.78, x: 1390, y: 930, height: 1010, hop: 260, ease: "linear"},
    ],
  },
};
const words: OutroWords = {
  version: 1,
  sentences: [
    {start: 0, end: 1.6, lines: [[{text: "Please", start: 0.04, end: 0.4}, {text: "subscribe.", start: 0.4, end: 1.2}]]},
    {start: 1.6, end: 3.9, lines: [[{text: "See", start: 2.6, end: 2.9}, {text: "you", start: 2.9, end: 3.0}, {text: "next", start: 3.0, end: 3.3}, {text: "time.", start: 3.3, end: 3.8}]]},
  ],
};

describe("接结束语", () => {
  it("片长 = at + 口播说完 + 1.5 秒；录音从 at + voice.at 播；前景小炸整体移 at", () => {
    const {data} = attachOutro(v11(), outro, words, {at: 39});
    expect(data.route.duration).toBe(45.5);
    expect(data.route.audio).toEqual([{src: "audio/mix.wav"}, {src: "episodes/x/outro/outro.wav", at: 40.2}]);
    expect(data.route.front.actions.map((a: {start: number; end: number}) => [a.start, a.end])).toEqual([[39, 40.1], [40.1, 41.6], [41.6, 45.5]]);
    expect(data.route.front.keys.map((k: {t: number}) => k.t)).toEqual([39.24, 39.78]);
    expect(data.route.front.resolution).toBe(2);
    const r = validateEpisode(data as never);
    if (!r.ok) throw new Error(formatProblems(r.problems));
  });

  it("结束语自带的音效整体移 at，并进本期音效；本期原有的不动", () => {
    const before = v11();
    const n = before.route.sfx.length;
    const {data} = attachOutro(before, {...outro, sfx: [{src: "reference/v11/assets/sfx/whoosh.wav", at: 0.3, volume: 0.3}, {src: "reference/v11/assets/sfx/pop.wav", at: 9, volume: 0.2}]}, words, {at: 39});
    expect(data.route.sfx.length).toBe(n + 1);
    expect(data.route.sfx.filter((x: {at: number}) => x.at > 38)).toEqual([{src: "reference/v11/assets/sfx/whoosh.wav", at: 39.3, volume: 0.3}]);
    expect(data.route.sfx.slice(0, n)).toEqual(before.route.sfx);
    const r = validateEpisode(data as never);
    if (!r.ok) throw new Error(formatProblems(r.problems));
  });

  it("本期原有的字幕一个字不动，结束语的句子接在后面、移 at + voice.at", () => {
    const before = v11();
    const {data} = attachOutro(before, outro, words, {at: 39});
    const n = before.words.sentences.length;
    expect(data.words.sentences.slice(0, n)).toEqual(before.words.sentences);
    expect(data.words.sentences.length).toBe(n + 2);
    expect(data.words.sentences[n]).toEqual({start: 40.2, end: 41.8, lines: [[{text: "Please", start: 40.24, end: 40.6}, {text: "subscribe.", start: 40.6, end: 41.4}]]});
    expect(before.route.duration).toBe(38); // 输入不改
  });

  it("口播说完后留的时间可以改，要在 1–2 秒", () => {
    expect(attachOutro(v11(), outro, words, {at: 39, tail: 1}).data.route.duration).toBe(45);
    expect(() => attachOutro(v11(), outro, words, {at: 39, tail: 3})).toThrow(/1–2 秒/);
  });

  it("at 早于本期最后一个词、片长比结束语还长、已有前景小炸时报错", () => {
    expect(() => attachOutro(v11(), outro, words, {at: 30})).toThrow(/早于本期最后一个词说完/);
    const long = v11();
    long.route.duration = 80;
    expect(() => attachOutro(long, outro, words, {at: 39})).toThrow(/比结束语结束/);
    const twice = attachOutro(v11(), outro, words, {at: 39}).data;
    expect(() => attachOutro(twice, outro, words, {at: 46})).toThrow(/已经有前景小炸/);
  });

  it("结束语开始后镜头还在动、小炸还在走时提醒", () => {
    const d = v11();
    d.route.camera.keys.push({t: 40, x: 1600, y: 900, scale: 0.4});
    d.route.duration = 40;
    const {notes} = attachOutro(d, outro, words, {at: 39});
    expect(notes.join("\n")).toMatch(/镜头在 at（39）之后还有 1 个关键帧/);
  });

  it("命令行：写出新目录，原数据不动，已有文件不覆盖", () => {
    const tmp = mkdtempSync(path.join(tmpdir(), "stage-outro-"));
    writeFileSync(path.join(tmp, "outro.json"), JSON.stringify(outro));
    writeFileSync(path.join(tmp, "words.json"), JSON.stringify(words));
    const out = path.join(tmp, "out");
    const run = () =>
      spawnSync("npx", ["tsx", "scripts/outro.ts", "--data", "fixtures/v11", "--outro", path.join(tmp, "outro.json"), "--at", "39", "--out", out], {cwd: ROOT, encoding: "utf8"});
    const a = run();
    expect(a.status, a.stderr).toBe(0);
    expect(readFileSync(path.join(out, "layout.json"), "utf8")).toBe(readFileSync(path.join(ROOT, "fixtures/v11/layout.json"), "utf8"));
    expect(JSON.parse(readFileSync(path.join(out, "route.json"), "utf8")).duration).toBe(45.5);
    const b = run();
    expect(b.status).toBe(1);
    expect(b.stderr).toMatch(/已存在，不覆盖/);
  }, 60_000);
});
