// 竖版 Shorts（npm run short）：字幕分条和改排数据。第一期试跑时修过的问题各留一条：孤零零的短胶带、切在句子中间。
// 删句：接缝的切点、拼接后每一帧对应的全片时间、音轨和画面在同一帧切换。
import {describe, expect, it} from "vitest";
import {buildShort, chunkSentence, jointCut, ShortError} from "../scripts/lib/short";
import {audioPieces, JOINT_FADE} from "../scripts/lib/short-audio";
import {captionAt, filmTimeAt, headerAt, pieceFrames, shortFrames, shortLength, shortTimeOf, type ShortZones, ZONES} from "../src/shortZones";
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

describe("删句 drop", () => {
  const full = () => ({layout: readFixture("v11", "layout.json"), route: v11LibraryRouteRaw(), words: readFixture("v11", "words.json")});
  // v11 前三句：第一句 5.62 秒说完；第二句（6.5–11.05）6.56 秒开口、10.78 秒说完；第三句 11.28 秒开口、12.62 秒说完
  const spec = {
    version: 1,
    name: "d",
    from: 0.28,
    to: 12.62,
    frame: {...ZONES.picture},
    captions: {maxChars: 18, maxLines: 2},
    keep: {stations: ["hook", "analogy"]},
    zig: [{from: 0, dx: 0, dy: 0}],
    camera: [{t: 0, x: 820, y: 636, scale: 0.76}],
    tail: {duration: 2, actions: [{action: "point", facing: "right", duration: 2}]},
    drop: [{from: 6.5, to: 11.05, why: "举例重复"}],
    zones: {coldOpen: {from: 2, to: 3}, hook: {kicker: "K", lines: ["L"]}, cta: {badge: "FULL VIDEO", text: "TAP"}},
  };

  it("切点：停顿取前后两处里长的（最长 0.6 秒）前后各半，不碰被删句子的字，对齐到帧", () => {
    // 前面停 0.94 秒、后面停 0.5 秒 → 接缝停 0.6 秒：前一句说完后留 0.3 秒，后一句开口前留 0.3 秒，再对齐到 1/60 秒
    expect(jointCut(5.62, 6.56, 10.78, 11.28)).toEqual({end: 5.917, start: 10.983, pause: 0.594});
    // 后面只停 0.19 秒（第一期第 3、4 句）：后一句开口前只留 0.13 秒，不带进被删句子的余音，前一句多留一点补上
    const c = jointCut(9.75, 10.81, 12.87, 13.06);
    expect(c.start).toBeGreaterThanOrEqual(12.87 + 0.06 - 1 / 120);
    expect(c.pause).toBeCloseTo(0.6, 1);
    // 前后都几乎不停：切不开，报错
    expect(() => jointCut(5, 5.05, 7, 7.04)).toThrow(/接缝太挤/);
  });

  it("切点取整到帧之后，停顿也不超过 0.6 秒（第一期 s1 第二处接缝取整后报过 0.61）", () => {
    // 前一截取整往后进了、后一截取整往前进了：两头的取整误差叠在一起
    expect(jointCut(1.01, 2, 3, 4.005).pause).toBeLessThanOrEqual(0.6);
    for (let p = 0; p < 1; p += 0.0037) {
      for (let q = 0; q < 1; q += 0.031) {
        const c = jointCut(10 + p, 11.5, 13, 14 + q);
        expect(c.pause).toBeLessThanOrEqual(0.6);
        // 切点仍在帧上
        expect(Math.abs(c.end * 60 - Math.round(c.end * 60))).toBeLessThan(0.07);
        expect(Math.abs(c.start * 60 - Math.round(c.start * 60))).toBeLessThan(0.07);
      }
    }
  });

  it("删掉的句子不出字幕；正文变成两段；总长按删后算", () => {
    const {data, plan, zones} = buildShort(full(), spec);
    const words = data.words.sentences.flatMap((s: any) => s.lines.flat());
    expect(words.some((w: any) => w.start > 6 && w.start < 11)).toBe(false);
    expect(words.some((w: any) => w.start >= 11.28)).toBe(true);
    expect(plan.pieces).toEqual([{from: 0.28, to: 5.917}, {from: 10.983, to: 14.62}]);
    expect(zones?.pieces).toEqual(plan.pieces);
    expect(plan.length).toBeCloseTo(1 + (5.917 - 0.28) + (14.62 - 10.983), 6);
    expect(plan.joints).toHaveLength(1);
    expect(plan.joints[0]).toMatchObject({cut: [5.917, 10.983], pause: 0.594, why: "举例重复"});
    expect(plan.joints[0].dropped.startsWith("Twenty years ago")).toBe(true);
  });

  const z = (): ShortZones => buildShort(full(), spec).zones!;

  it("拼接后的时刻：接缝前一帧还是前一段，接缝那一帧起是后一段；Shorts 的帧数是各段之和", () => {
    const ps = pieceFrames(z(), 60);
    // 冷开场 1 秒 = 60 帧；首段全片第 17–355 帧（0.28–5.917 秒），后一段从全片第 659 帧（10.983 秒）起
    expect(ps).toEqual([
      {from: 17, to: 355, at: 60},
      {from: 659, to: 877, at: 398},
    ]);
    expect(filmTimeAt(z(), 397, 60).t).toBeCloseTo(0.28 + 337 / 60, 6);
    expect(filmTimeAt(z(), 397, 60).t).toBeLessThan(5.917);
    expect(filmTimeAt(z(), 398, 60)).toEqual({t: 10.983, cold: false});
    expect(shortFrames(z(), 60)).toBe(398 + 877 - 659);
    expect(shortTimeOf(z(), 8, 60)).toBeNull();
    expect(shortTimeOf(z(), 12, 60)).toBeCloseTo(398 / 60 + (12 - 10.983), 6);
    expect(buildShort(full(), spec).plan.joints[0].at).toBeCloseTo(398 / 60, 3);
  });

  it("音画对齐：每段声音从画面那一段的第一帧起放，取的正是那一帧的全片时间；接缝两边各多取半个淡化", () => {
    const zz = z();
    const audio = audioPieces({...zz, audioTo: 12.97});
    const ps = pieceFrames(zz, 60);
    expect(audio[0]).toEqual({src: [2, 3], at: 0, fadeIn: 0.01, fadeOut: 0.08});
    const main = audio.slice(1);
    expect(main).toHaveLength(ps.length);
    main.forEach((a, i) => {
      const pre = i === 0 ? 0 : JOINT_FADE / 2;
      // 声音在 Shorts 里的位置 = 画面那一段开始的帧
      expect(a.at + pre).toBeCloseTo(ps[i].at / 60, 9);
      // 取的成片时刻 = 画面那一帧对应的全片时刻
      expect(a.src[0] + pre).toBeCloseTo(ps[i].from / 60, 9);
      expect(a.src[0] + pre).toBeCloseTo(filmTimeAt(zz, ps[i].at, 60).t, 2);
    });
    // 前一段多取半个淡化，正好和后一段早取的半个重叠
    expect(main[0].src[1] - main[0].src[0]).toBeCloseTo((ps[0].to - ps[0].from) / 60 + JOINT_FADE / 2, 9);
    expect(main[0].at + (main[0].src[1] - main[0].src[0])).toBeCloseTo(main[1].at + JOINT_FADE, 9);
    expect(main[1].src[1]).toBe(12.97);
  });

  it("删半句、删第一句、清单落在删掉的句子里、冷开场用了删掉的句子，都报错", () => {
    expect(() => buildShort(full(), {...spec, drop: [{from: 8, to: 11.05, why: "x"}]})).toThrow(/删句要删整句/);
    expect(() => buildShort(full(), {...spec, drop: [{from: 0.28, to: 6, why: "x"}]})).toThrow(/第一句或最后一句/);
    const list = {at: 8, kicker: "K", items: [{text: "A", at: 11.5, done: 12}]};
    expect(() => buildShort(full(), {...spec, zones: {...spec.zones, list}})).toThrow(/zones.list.at（8）落在删掉的句子里/);
    expect(() => buildShort(full(), {...spec, zones: {...spec.zones, coldOpen: {from: 7, to: 8}}})).toThrow(/冷开场.*删掉的句子/);
  });
});
