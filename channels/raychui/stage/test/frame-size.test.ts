// 画面尺寸从数据读：route.json 可写 frame {width, height}，不写时为 1280×720；字幕像素和预演阈值按画面高度折算。
import {describe, expect, it} from "vitest";
import {routeSchema} from "../src/contract/schema";
import {validateEpisode} from "../src/contract/validate";
import {calculateMetadata} from "../src/Root";
import {captionMetrics, frameOf, frameScale} from "../src/theme";
import {analyzeMotion} from "../scripts/lib/previz-report";
import {readFixture} from "./support";

const v11 = () => ({layout: readFixture("v11", "layout.json"), route: readFixture("v11", "route.json"), words: readFixture("v11", "words.json")});

describe("画面尺寸", () => {
  it("不写 frame 时为 1280×720，倍数 1（v11 照旧）", () => {
    const route = routeSchema.parse(readFixture("v11", "route.json"));
    expect(route.frame).toBeUndefined();
    expect(frameOf(route)).toEqual({width: 1280, height: 720});
    expect(frameScale(route)).toBe(1);
  });

  it("写 1920×1080：合法，倍数 1.5", () => {
    const route = routeSchema.parse({...readFixture("v11", "route.json"), frame: {width: 1920, height: 1080}});
    expect(frameOf(route)).toEqual({width: 1920, height: 1080});
    expect(frameScale(route)).toBe(1.5);
  });

  it("奇数、零、负数、小数或多写字段都不合法", () => {
    for (const frame of [{width: 1921, height: 1080}, {width: 0, height: 1080}, {width: 1920, height: -2}, {width: 1920.5, height: 1080}, {width: 1920, height: 1080, fps: 60}]) {
      const r = validateEpisode({...v11(), route: {...readFixture("v11", "route.json"), frame}});
      expect(r.ok, JSON.stringify(frame)).toBe(false);
    }
  });

  it("渲染尺寸取自数据：v11 为 1280×720，写了 frame 就按 frame", async () => {
    const meta = async (route: unknown) =>
      calculateMetadata({props: {...v11(), route} as never, defaultProps: {} as never, abortSignal: new AbortController().signal, compositionId: "Stage", isRendering: false});
    expect(await meta(readFixture("v11", "route.json"))).toMatchObject({width: 1280, height: 720, durationInFrames: 38 * 60});
    expect(await meta({...readFixture("v11", "route.json"), frame: {width: 1920, height: 1080}})).toMatchObject({width: 1920, height: 1080});
  });
});

describe("字幕按画面高度折算", () => {
  it("720 高、1280 宽：与原来的常数逐项相同", () => {
    const want = {bottom: 16, maxWidth: 1100, enterShift: 8, padding: "8px 28px 10px", fontSize: 44, shadow: "drop-shadow(2px 4px 3px rgba(40, 30, 16, 0.26))"};
    expect(captionMetrics()).toEqual(want);
    expect(captionMetrics(1, 1280)).toEqual(want);
  });

  it("1080 高、1920 宽：全部乘 1.5，和 720 版等比，断行不变", () => {
    expect(captionMetrics(1.5, 1920)).toEqual({
      bottom: 24,
      maxWidth: 1650,
      enterShift: 12,
      padding: "12px 42px 15px",
      fontSize: 66,
      shadow: "drop-shadow(3px 6px 4.5px rgba(40, 30, 16, 0.26))",
    });
  });

  it("窄画面时宽度不超过画面宽减两边各 40×k", () => {
    expect(captionMetrics(1, 960).maxWidth).toBe(880);
    expect(captionMetrics(1.5, 1440).maxWidth).toBe(1320);
  });
});

describe("预演分析的缓移阈值按画面高度折算", () => {
  // 镜头 10 秒匀速平移 360 画布像素、scale 1：每秒 36 画面像素；720 高时阈值 30（不算缓移），1080 高时阈值 45（算缓移）
  const pan = (frame?: {width: number; height: number}) =>
    routeSchema.parse({
      version: 1,
      duration: 10,
      ...(frame ? {frame} : {}),
      camera: {keys: [{t: 0, x: 1000, y: 700, scale: 1}, {t: 10, x: 1360, y: 700, scale: 1}]},
      zig: {height: 500, path: [{t: 0, x: 400, y: 900}], actions: [{action: "idle", facing: "right", start: 0, end: 10}], source: {kind: "library"}},
    });

  it("720 高：每秒 36 画面像素算明显运动", () => {
    expect(analyzeMotion(pan()).share.moving).toBeCloseTo(1, 6);
  });

  it("1080 高：同样的镜头算缓移", () => {
    expect(analyzeMotion(pan({width: 1920, height: 1080})).share.slow).toBeCloseTo(1, 6);
  });
});
