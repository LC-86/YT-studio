// 验收：从全片数据截出到某一时刻为止的一份（交“开头部分”时用）。
// 画布布局不变；片长改为截止时刻；之后的路线关键帧、动作、道具、音效、字幕句子去掉；
// 截止时刻落在一段移动中间时补关键帧，截出的画面与全片同一时刻完全一样；旁白在最后一句之后收住。
import {spawnSync} from "node:child_process";
import {mkdtempSync, readFileSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";
import {cutEpisode} from "../scripts/lib/cut";
import {sampleCamera} from "../src/Stage";
import {sampleKeys} from "../src/anim";
import {formatProblems, validateEpisode} from "../src/contract/validate";
import {ROOT, readFixture} from "./support";

const v11 = () => ({
  layout: readFixture("v11", "layout.json"),
  route: readFixture("v11", "route.json"),
  words: readFixture("v11", "words.json"),
});

const parsed = (d: ReturnType<typeof v11>) => {
  const r = validateEpisode(d);
  if (!r.ok) throw new Error(formatProblems(r.problems));
  return r.data;
};

describe("截出开头部分", () => {
  // v11：第 6 句 “YouTube flipped that with one phone.” 在 12.96 秒前结束，下一句 13.0 秒后开始
  const END = 13.0;

  it("片长、字幕句子、动作、道具、音效都截到截止时刻", () => {
    const full = parsed(v11());
    const cut = parsed(cutEpisode(v11(), END) as ReturnType<typeof v11>);
    expect(cut.route.duration).toBe(END);
    expect(cut.layout).toEqual(full.layout);
    expect(cut.words.sentences.length).toBeGreaterThan(0);
    expect(cut.words.sentences.every((s) => s.end <= END)).toBe(true);
    expect(cut.words.sentences).toEqual(full.words.sentences.filter((s) => s.end <= END));
    const last = cut.route.zig.actions[cut.route.zig.actions.length - 1];
    expect(last.end).toBe(END);
    expect(cut.route.zig.actions.every((a) => a.start < END && a.end <= END)).toBe(true);
    expect(cut.route.zig.holds.every((h) => h.end <= END)).toBe(true);
    expect(cut.route.sfx.every((s) => s.at < END)).toBe(true);
    expect(cut.route.sfx.length).toBe(full.route.sfx.filter((s) => s.at < END).length);
  });

  it("截止时刻在一段移动中间：镜头和小炸在截出范围内每一帧都与全片相同", () => {
    const full = parsed(v11());
    const cut = parsed(cutEpisode(v11(), END) as ReturnType<typeof v11>);
    expect(cut.route.camera.keys[cut.route.camera.keys.length - 1].t).toBe(END);
    expect(cut.route.zig.path[cut.route.zig.path.length - 1].t).toBe(END);
    for (let f = 0; f <= END * 60; f++) {
      const t = f / 60;
      const a = sampleCamera(full.route.camera, t);
      const b = sampleCamera(cut.route.camera, t);
      expect(Math.abs(a.x - b.x) + Math.abs(a.y - b.y)).toBeLessThan(0.01);
      expect(Math.abs(a.scale - b.scale)).toBeLessThan(1e-5);
      const zx = (r: typeof full.route) => sampleKeys(r.zig.path.map((k) => ({t: k.t, v: k.x, ease: k.ease})), t);
      expect(Math.abs(zx(full.route) - zx(cut.route))).toBeLessThan(0.01);
    }
  });

  it("旁白在最后一个保留的词和下一个词之间收住", () => {
    const d = v11();
    d.route.audio = [{src: "audio/narration.wav"}];
    const cut = parsed(cutEpisode(d, END) as ReturnType<typeof v11>);
    const kept = cut.words.sentences.flatMap((s) => s.lines.flat());
    const all = parsed(v11()).words.sentences.flatMap((s) => s.lines.flat());
    const lastEnd = kept[kept.length - 1].end;
    const nextStart = all[kept.length].start;
    const audioEnd = cut.route.audio[0].end as number;
    expect(audioEnd).toBeGreaterThan(lastEnd);
    expect(audioEnd).toBeLessThan(nextStart);
    expect(audioEnd).toBeLessThanOrEqual(END);
  });

  it("截止时刻落在句子中间：报错，不截", () => {
    // 第 3 句 “YouTube flipped that with one phone.” 是 11.17–12.9 秒
    expect(() => cutEpisode(v11(), 12.0)).toThrow(/句子/);
  });

  it("句子分界记在下一句第一个词之前：截在分界之后、第一个词出声之前也行，下一句整句去掉", () => {
    const d = v11();
    const all = d.words.sentences;
    const i = all.findIndex((s: any) => s.end <= END && all.indexOf(s) + 1 < all.length && all[all.indexOf(s) + 1].start >= END);
    const next = all[i + 1];
    const firstWord = next.lines.flat()[0];
    const lastWord = all[i].lines.flat().at(-1);
    const end = Math.round(((lastWord.end + firstWord.start) / 2) * 1000) / 1000;
    next.start = end - 0.02; // 分界记得比截止时刻早
    const cut = parsed(cutEpisode(d, end) as ReturnType<typeof v11>);
    expect(cut.words.sentences.length).toBe(i + 1);
    expect(cut.words.sentences.every((s) => s.end <= end)).toBe(true);
  });

  it("speechEnd：字幕和旁白收在句末，画面多留一段无声的尾巴", () => {
    const d = v11();
    d.route.audio = [{src: "audio/narration.wav"}];
    const all = parsed(v11()).words.sentences;
    // 截在下一句的词中间（画面），旁白和字幕收在两句之间
    const nextWords = all.find((s) => s.start >= END)!.lines.flat();
    const end = Math.round((nextWords[0].start + 0.3) * 1000) / 1000;
    expect(() => cutEpisode(d, end)).toThrow(/句子/);
    const cut = parsed(cutEpisode(d, end, END) as ReturnType<typeof v11>);
    expect(cut.route.duration).toBe(end);
    expect(cut.words.sentences).toEqual(all.filter((s) => s.end <= END));
    expect(cut.route.audio[0].end as number).toBeLessThanOrEqual(END);
    expect(cut.route.audio[0].end as number).toBeLessThan(nextWords[0].start);
    expect(() => cutEpisode(v11(), 13, 14)).toThrow(/旁白/);
  });

  it("截止时刻不在片内：报错", () => {
    expect(() => cutEpisode(v11(), 0)).toThrow();
    expect(() => cutEpisode(v11(), 99)).toThrow();
  });
});

describe("audio.end：旁白播到某一时刻收住", () => {
  it("合法；晚于片长时报出位置", () => {
    const d = v11();
    d.route.audio = [{src: "audio/narration.wav", end: 12.5}];
    parsed(d);
    d.route.audio = [{src: "audio/narration.wav", end: 40}];
    const r = validateEpisode(d);
    expect(r.ok).toBe(false);
    if (!r.ok) expect(formatProblems(r.problems)).toMatch(/route\.json › audio\[0\]\.end/);
  });
});

describe("截出命令", () => {
  it("写出三份数据，校验合法；全片数据目录不动", () => {
    const out = mkdtempSync(path.join(tmpdir(), "stage-cut-"));
    const src = path.join(ROOT, "fixtures/v11");
    const before = readFileSync(path.join(src, "route.json"), "utf8");
    const r = spawnSync("npx", ["tsx", "scripts/cut.ts", "--data", src, "--end", "13", "--out", out], {cwd: ROOT, encoding: "utf8"});
    expect(r.status, r.stderr).toBe(0);
    const read = (n: string) => JSON.parse(readFileSync(path.join(out, n), "utf8"));
    const cut = parsed({layout: read("layout.json"), route: read("route.json"), words: read("words.json")});
    expect(cut.route.duration).toBe(13);
    expect(readFileSync(path.join(src, "route.json"), "utf8")).toBe(before);
    // 写到已有数据的目录：拒绝覆盖
    writeFileSync(path.join(out, "keep.txt"), "x");
    const again = spawnSync("npx", ["tsx", "scripts/cut.ts", "--data", src, "--end", "13", "--out", out], {cwd: ROOT, encoding: "utf8"});
    expect(again.status).not.toBe(0);
  });
});
