// 竖版 Shorts（npm run short）：字幕分条和改排数据。第一期试跑时修过的问题各留一条：孤零零的短胶带、切在句子中间。
import {describe, expect, it} from "vitest";
import {buildShort, chunkSentence, ShortError} from "../scripts/lib/short";
import {captionAt, filmTimeAt, headerAt, shortLength, type ShortZones, ZONES} from "../src/shortZones";
import {formatProblems, validateEpisode} from "../src/contract/validate";
import {readFixture, v11LibraryRouteRaw} from "./support";

/** 按词长给一句话排上时间：每个字符 0.05 秒，词间 0.02 秒 */
const sentence = (text: string, start = 0) => {
  let t = start;
  const words = text.split(" ").map((w) => {
    const word = {text: w, start: +t.toFixed(3), end: +(t + w.length * 0.05).toFixed(3)};
    t = word.end + 0.02;
    return word;
  });
  return {start, end: +(t + 0.2).toFixed(3), lines: [words]};
};

describe("字幕分条 chunkSentence", () => {
  const s = sentence("Say you ask AI to fill in last quarter’s template with this quarter’s numbers.");
  const chunks = chunkSentence(s, 18, 2);
  const text = (c: any) => c.lines.map((l: any[]) => l.map((w) => w.text).join(" "));

  it("每行不超过 maxChars，每条不超过 maxLines，词一个不丢、顺序不变", () => {
    for (const c of chunks) {
      expect(c.lines.length).toBeLessThanOrEqual(2);
      for (const l of text(c)) expect(l.length).toBeLessThanOrEqual(18);
    }
    expect(chunks.flatMap((c) => c.lines.flat().map((w: any) => w.text)).join(" ")).toBe(s.lines[0].map((w) => w.text).join(" "));
  });

  it("不留只有一个词的孤条（之前分出过单独的 “numbers.”）", () => {
    for (const c of chunks) expect(c.lines.flat().length).toBeGreaterThan(1);
  });

  it("同一句的各条首尾相接，从句子的 start 到 end", () => {
    expect(chunks[0].start).toBe(s.start);
    expect(chunks.at(-1).end).toBe(s.end);
    for (let i = 1; i < chunks.length; i++) expect(chunks[i].start).toBe(chunks[i - 1].end);
  });
});

describe("改排数据 buildShort", () => {
  const full = () => ({layout: readFixture("v11", "layout.json"), route: v11LibraryRouteRaw(), words: readFixture("v11", "words.json")});
  // v11 的前三句：0.28 秒开口（句子 start 0.28），第三句最后一个词 12.62 秒说完
  const spec = {
    version: 1,
    name: "t",
    from: 0.28,
    to: 12.62,
    captions: {scale: 2, bottom: 520, maxChars: 18},
    keep: {stations: ["hook", "analogy"]},
    zig: [{from: 0, dx: 0, dy: 0}],
    camera: [{t: 0, x: 820, y: 636, scale: 0.76}],
    tail: {duration: 2, actions: [{action: "point", facing: "right", duration: 2}]},
  };

  it("写出的数据过底座校验：竖版画面、字幕设置、只留整句、音轨清空", () => {
    const {data, plan} = buildShort(full(), spec);
    const r = validateEpisode(data as never);
    if (!r.ok) throw new Error(formatProblems(r.problems));
    expect(data.route.frame).toEqual({width: 1080, height: 1920});
    expect(data.route.captions).toEqual({scale: 2, bottom: 520, seamless: true});
    expect(data.route.audio).toEqual([]);
    expect(data.route.sfx).toEqual([]);
    expect(data.layout.stations.map((s: any) => s.id)).toEqual(["hook", "analogy"]);
    expect(plan.duration).toBe(14.62);
    expect(plan.frames).toEqual([Math.round(0.28 * 60), Math.round(14.62 * 60) - 1]);
    // 说的词都在 from–to 里；胶带可以停到句子自己的 end（句尾的停顿），不超过片尾
    for (const s of data.words.sentences) {
      expect(s.start).toBeGreaterThanOrEqual(0.28);
      expect(s.end).toBeLessThanOrEqual(plan.duration);
      for (const w of s.lines.flat()) expect(w.end).toBeLessThanOrEqual(12.62 + 1e-6);
    }
  });

  it("起止切在句子中间报错（起点 3 秒在第一句里）", () => {
    expect(() => buildShort(full(), {...spec, from: 3})).toThrow(ShortError);
    expect(() => buildShort(full(), {...spec, from: 3})).toThrow(/句子边界/);
  });

  it("超过 60 秒报错：正文本身超，或正文加片尾引导超", () => {
    expect(() => buildShort(full(), {...spec, to: 61})).toThrow(/超过 60 秒/);
    expect(() => buildShort(full(), {...spec, to: 58.5, tail: {...spec.tail, duration: 2}})).toThrow("正文加片尾引导共 60.22 秒，超过 60 秒");
  });
});

describe("分区版式 zones", () => {
  const full = () => ({layout: readFixture("v11", "layout.json"), route: v11LibraryRouteRaw(), words: readFixture("v11", "words.json")});
  const zones = {
    coldOpen: {from: 5, to: 6.2},
    hook: {kicker: "YOUR BOSS ASKS:", lines: ["WHY DID THIS", "NUMBER"], badge: "DROP?"},
    list: {at: 8, kicker: "ASK AI:", items: [{text: "A", at: 8.5, done: 9.5}, {text: "B", at: 9.6, done: 10.4}]},
    cta: {badge: "FULL VIDEO", text: "TAP THE LINK"},
  };
  const spec = {
    version: 1,
    name: "z",
    from: 0.28,
    to: 12.62,
    frame: {...ZONES.picture},
    captions: {maxChars: 18, maxLines: 2},
    keep: {stations: ["hook", "analogy"]},
    zig: [{from: 0, dx: 0, dy: 0}],
    camera: [{t: 0, x: 820, y: 636, scale: 0.76}],
    tail: {duration: 2, actions: [{action: "point", facing: "right", duration: 2}]},
    zones,
  };

  it("总长把冷开场算进去，写出 zones，不再写全片的字幕设置", () => {
    const {data, plan, zones: z} = buildShort(full(), spec);
    expect(plan.length).toBe(1.2 + 14.62 - 0.28);
    expect(z?.coldOpen).toEqual({from: 5, to: 6.2});
    expect(shortLength(z!)).toBeCloseTo(plan.length, 6);
    expect(data.route.captions).toBeUndefined();
  });

  it("frame 不是画面条的渲染尺寸、清单打勾不晚于开始涂黄、冷开场超过 3 秒都报错", () => {
    expect(() => buildShort(full(), {...spec, frame: {width: 1440, height: 1080}})).toThrow(`${ZONES.picture.width}×${ZONES.picture.height}`);
    const bad = {...zones.list, items: [{text: "A", at: 9, done: 9}]};
    expect(() => buildShort(full(), {...spec, zones: {...zones, list: bad}})).toThrow(/done（9）要晚于 at（9）/);
    expect(() => buildShort(full(), {...spec, zones: {...zones, coldOpen: {from: 5, to: 8.5}}})).toThrow(/最多 3 秒/);
  });

  const z: ShortZones = {from: 0.28, to: 12.62, duration: 14.62, ...zones};

  it("冷开场先放 5–6.2 秒那一段，之后从正文起点 0.28 秒接着放", () => {
    expect(filmTimeAt(z, 0, 60)).toEqual({t: 5, cold: true});
    expect(filmTimeAt(z, 71, 60).cold).toBe(true);
    expect(filmTimeAt(z, 72, 60)).toEqual({t: 0.28, cold: false});
  });

  it("冷开场里只亮冷开场那句字幕：开头比第一个词早一点就先亮出来，前一句不出现", () => {
    const w = (text: string, start: number) => ({text, start, end: start + 0.3});
    const chunks = [
      {start: 4.2, end: 5.0, lines: [[w("before", 4.3)]]},
      {start: 5.05, end: 6.1, lines: [[w("Why", 5.1), w("drop?", 5.5)]]},
    ];
    expect(captionAt(chunks, 5, zones.coldOpen)).toEqual({chunk: chunks[1], current: -1});
    expect(captionAt(chunks, 5.6, zones.coldOpen)?.current).toBe(1);
    expect(captionAt(chunks, 4.5)?.chunk).toBe(chunks[0]);
  });

  it("清单：冷开场和 at 之前是钩子；讲到一项时涂黄，done 后 0.25 秒画完勾", () => {
    expect(headerAt(z, 9, true).mode).toBe("hook");
    expect(headerAt(z, 7.9, false).mode).toBe("hook");
    const h = headerAt(z, 9.6, false);
    if (h.mode !== "list") throw new Error("应是清单");
    expect(h.items.map((i) => i.state)).toEqual(["done", "active"]);
    expect(h.items[0].tick).toBeCloseTo(0.4, 6);
    expect(h.items[1].tick).toBe(0);
  });
});
