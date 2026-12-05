// 前景小炸（route.json 的 front）和从某一时刻开始播的音频（audio[].at）：格式、校验、位置算法、截取。
// 不写这两个字段时一切照旧（v11 逐像素核对见 npm run check:v11；动作库默认取用逐像素不变见 zig test）。
import {describe, expect, it} from "vitest";
import {cutEpisode} from "../scripts/lib/cut";
import {routeSchema} from "../src/contract/schema";
import {formatProblems, validateEpisode} from "../src/contract/validate";
import {canvasZigOnScreen, frontAt, resolveFrontKeys, toScreen} from "../src/front";
import {sampleCamera} from "../src/Stage";
import {readFixture} from "./support";

const v11 = () => ({layout: readFixture("v11", "layout.json"), route: readFixture("v11", "route.json"), words: readFixture("v11", "words.json")});

/** v11 末尾接一段 3 秒的前景小炸（片长延到 41 秒） */
const withFront = () => {
  const d = v11();
  d.route.duration = 41;
  d.route.front = {
    frame: {width: 1920, height: 1080},
    actions: [
      {action: "jump_in", facing: "left", start: 38, end: 39.1},
      {action: "wave_big", facing: "left", start: 39.1, end: 41},
    ],
    keys: [
      {t: 38.24, from: "canvas"},
      {t: 38.78, x: 1390, y: 930, height: 1010, hop: 260, ease: "linear"},
    ],
  };
  return d;
};

const problems = (d: ReturnType<typeof v11>) => {
  const r = validateEpisode(d);
  return r.ok ? "" : formatProblems(r.problems);
};

describe("前景小炸：格式与校验", () => {
  it("合法；不写 front、audio[].at 时数据里也没有", () => {
    expect(problems(withFront())).toBe("");
    const plain = routeSchema.parse(readFixture("v11", "route.json"));
    expect(plain.front).toBeUndefined();
    expect(plain.audio[0].at).toBeUndefined();
  });

  it("动作不首尾相接、走路、关键帧倒序、超出片长都报出位置", () => {
    const d = withFront();
    d.route.front.actions[1].start = 39.3;
    d.route.front.actions.push({action: "walk", facing: "left", start: 41, end: 41.5});
    d.route.front.keys[1].t = 38.1;
    const text = problems(d);
    expect(text).toMatch(/route\.json › front\.actions\[1\]\.start：前景小炸的动作要首尾相接/);
    expect(text).toMatch(/route\.json › front\.actions\[2\]\.action：前景小炸没有路线，不能走路/);
    expect(text).toMatch(/route\.json › front\.actions\[2\]\.end：时间 41\.5 超出成片总长 41/);
    expect(text).toMatch(/route\.json › front\.keys\[1\]\.t：前景小炸关键帧时间倒序或重复/);
  });

  it("关键帧要么写 x y height，要么写 from: canvas；resolution 在 1–4", () => {
    const d = withFront();
    d.route.front.keys.push({t: 40, x: 1, y: 2});
    d.route.front.resolution = 6;
    const text = problems(d);
    expect(text).toMatch(/front\.keys\[2\]/);
    expect(text).toMatch(/front\.resolution：resolution 要在 1 到 4 之间/);
  });

  it("audio[].at：从这一时刻开始播，end 要晚于它", () => {
    const d = withFront();
    d.route.audio.push({src: "audio/mix.wav", at: 39.3});
    expect(problems(d)).toBe("");
    d.route.audio.push({src: "audio/mix.wav", at: 39.3, end: 39});
    expect(problems(d)).toMatch(/route\.json › audio\[2\]\.end：收住时刻（39）必须晚于开始播放的时刻（39\.3）/);
  });
});

describe("前景小炸：画面上的位置", () => {
  const front = routeSchema.parse(withFront().route).front!;

  it("按 front.frame 写的坐标，在别的画面尺寸下按高度等比缩放、水平居中", () => {
    const same = toScreen(front, {width: 1920, height: 1080});
    expect([same.s, same.x(1390), same.len(930)]).toEqual([1, 1390, 930]);
    const small = toScreen(front, {width: 1280, height: 720});
    expect(small.s).toBeCloseTo(2 / 3);
    expect(small.x(1390)).toBeCloseTo(1390 * (2 / 3));
    const square = toScreen(front, {width: 1440, height: 1080}); // 窄一点的画面：居中
    expect(square.x(960)).toBeCloseTo(720);
  });

  it("from: canvas 取那一刻画布上的小炸在画面上的脚底位置和显示高度", () => {
    const route = routeSchema.parse(withFront().route);
    const frame = {width: 1920, height: 1080};
    const at = canvasZigOnScreen(route, undefined, frame, 38.24);
    const cam = sampleCamera(route.camera, 38.24);
    expect(at.x).toBeCloseTo(960 + (1100 - cam.x) * cam.scale);
    expect(at.y).toBeCloseTo(540 + (1540 - cam.y) * cam.scale);
    expect(at.height).toBeCloseTo(500 * cam.scale);
    const keys = resolveFrontKeys(front, frame, (t) => canvasZigOnScreen(route, undefined, frame, t));
    expect(keys[0]).toMatchObject({x: at.x, y: at.y, height: at.height});
  });

  it("从全景里的他跳到前面：中途在两端连线之上拱起 hop，个子按比例变大，落地后停住", () => {
    const keys = [
      {t: 0, x: 100, y: 500, height: 100, hop: 0},
      {t: 1, x: 900, y: 900, height: 900, hop: 300},
    ];
    const mid = frontAt(keys, 0.5);
    expect(mid.x).toBeCloseTo(500);
    expect(mid.y).toBeCloseTo(700 - 300);
    expect(mid.height).toBeCloseTo(300); // 100 与 900 的等比中项
    expect(frontAt(keys, 0)).toEqual({x: 100, y: 500, height: 100});
    expect(frontAt(keys, 2)).toEqual({x: 900, y: 900, height: 900});
  });
});

describe("截取开头（npm run cut）遇到前景小炸和追加的音频", () => {
  it("截在前景小炸出现之前：整个去掉，之后才开始播的音频也去掉", () => {
    const d = withFront();
    d.route.audio.push({src: "audio/mix.wav", at: 39.3});
    const cut = cutEpisode(d, 36);
    expect(cut.route.front).toBeUndefined();
    expect(cut.route.audio.every((a: {at?: number}) => a.at === undefined)).toBe(true);
    expect(problems(cut as ReturnType<typeof v11>)).toBe("");
  });

  it("截在前景小炸里报错", () => {
    expect(() => cutEpisode(withFront(), 40)).toThrow(/前景小炸/);
  });
});
