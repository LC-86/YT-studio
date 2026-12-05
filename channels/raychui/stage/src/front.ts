// 前景小炸（route.json 的 front，片尾结束语用）：在画面坐标里的位置和大小怎么算。说明见 docs/data-format.md「前景小炸」。
//
// - 关键帧按 front.frame 的画面尺寸写；实际画面（route.json 的 frame）不同时按高度等比缩放、水平居中，
//   所以同一份结束语在 1920×1080 和 1280×720 下位置比例相同。不写 front.frame 时就是实际画面像素。
// - {from: "canvas"} 的关键帧取那一刻画布上的小炸在画面上的脚底位置和显示高度（镜头 × zig.path），
//   前景小炸从全景里他所在的地方接过他；前景小炸出现的同一刻画布上的他消失（Stage.tsx）。
// - x、y 按关键帧的 ease 插值；height 按对数插值（等比变大，朝镜头跳过来时越近长得越快，读起来像透视）；
//   hop 在那一段路上加一条向上拱起的抛物线（段中点最高）。
import {sampleKeys} from "./anim";
import type {Front, Route} from "./contract/schema";
import {sampleCamera} from "./camera";
import {type ZigPlan, pathAt, zigAt} from "./zigPlan";

/** 动作库取用结果，压缩成底座用的样子 */
export type FrontPlan = {
  fps: number;
  /** 第一帧的动作库帧号 */
  first: number;
  sprite: {width: number; height: number; feetX: number; feetY: number};
  /** 画面文件，相对取用目录 */
  files: string[];
  /** 每个动作库帧用哪个文件 */
  frames: number[];
};

export type Frame = {width: number; height: number};
/** 脚底在画面上的位置和精灵显示高度（画面像素） */
export type OnScreen = {x: number; y: number; height: number};

export const DEFAULT_FRONT_RESOLUTION = 2;

/** 前景小炸出现（画布上的小炸消失）的时刻 */
export const frontStart = (front: Front): number => front.actions[0].start;

/** front.frame 写的坐标 → 实际画面像素 */
export const toScreen = (front: Front, frame: Frame) => {
  const ref = front.frame ?? frame;
  const s = frame.height / ref.height;
  const ox = (frame.width - ref.width * s) / 2;
  return {s, x: (v: number) => ox + v * s, len: (v: number) => v * s};
};

/** 画布上的小炸在 t 时刻的画面位置和显示高度 */
export const canvasZigOnScreen = (route: Route, plan: ZigPlan | undefined, frame: Frame, t: number): OnScreen => {
  const cam = sampleCamera(route.camera, t);
  const feet = route.zig.source.kind === "library" && plan ? zigAt(route.zig, plan, t) : pathAt(route.zig.path, t);
  return {
    x: frame.width / 2 + (feet.x - cam.x) * cam.scale,
    y: frame.height / 2 + (feet.y - cam.y) * cam.scale,
    height: route.zig.height * cam.scale,
  };
};

type Resolved = {t: number; x: number; y: number; height: number; ease?: "linear" | "cubic"; hop: number};

/** 关键帧换成实际画面像素（from: "canvas" 取那一刻画布小炸的位置） */
export const resolveFrontKeys = (front: Front, frame: Frame, canvasAt: (t: number) => OnScreen): Resolved[] => {
  const m = toScreen(front, frame);
  return front.keys.map((k) => {
    const hop = m.len(k.hop ?? 0);
    if ("from" in k) return {...canvasAt(k.t), t: k.t, ease: k.ease, hop};
    return {t: k.t, x: m.x(k.x), y: m.len(k.y), height: m.len(k.height), ease: k.ease, hop};
  });
};

/** t 时刻前景小炸的脚底位置和精灵显示高度（画面像素） */
export const frontAt = (keys: Resolved[], t: number): OnScreen => {
  const ch = (f: (k: Resolved) => number) => sampleKeys(keys.map((k) => ({t: k.t, v: f(k), ease: k.ease})), t);
  let y = ch((k) => k.y);
  for (let i = 1; i < keys.length; i++) {
    const a = keys[i - 1];
    const b = keys[i];
    if (t > a.t && t < b.t && b.hop) {
      const u = (t - a.t) / (b.t - a.t);
      y -= b.hop * 4 * u * (1 - u);
    }
  }
  const first = keys[0];
  const last = keys[keys.length - 1];
  // 两端取关键帧的原值（不经对数往返），交接那一刻和画布上的他一样大
  const height = t <= first.t ? first.height : t >= last.t ? last.height : Math.exp(ch((k) => Math.log(k.height)));
  return {x: ch((k) => k.x), y, height};
};

/** t 秒显示的动作库帧号 */
export const frontFrame = (plan: FrontPlan, t: number): number => {
  const n = Math.floor(t * plan.fps + 1e-6);
  return Math.max(plan.first, Math.min(plan.first + plan.frames.length - 1, n));
};
