// 动画轨道求值。语义见 docs/data-format.md「动画轨道」。
import {Easing, interpolate, spring} from "remotion";
import type {Track} from "./contract/schema";

export type Clock = {t: number; frame: number; fps: number};
type Key = {t: number; v: number; ease?: "linear" | "cubic"};

const EASE = {linear: Easing.linear, cubic: Easing.inOut(Easing.cubic)} as const;
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

/** 分段插值；每个关键帧的 ease 管「从上一个关键帧到它」这一段，默认 linear。 */
export const sampleKeys = (keys: Key[], x: number): number => {
  if (x <= keys[0].t) return keys[0].v;
  const last = keys[keys.length - 1];
  if (x >= last.t) return last.v;
  for (let i = 0; i < keys.length - 1; i++) {
    const a = keys[i];
    const b = keys[i + 1];
    if (x <= b.t) {
      return interpolate(x, [a.t, b.t], [a.v, b.v], {easing: EASE[b.ease ?? "linear"], ...clamp});
    }
  }
  return last.v;
};

export const evalTrack = (tr: Track, c: Clock): number => {
  if (typeof tr === "number") return tr;
  let v: number;
  if (tr.value !== undefined) {
    v = tr.value;
  } else if (tr.keys) {
    const x = tr.over
      ? interpolate(c.t, [tr.over.start, tr.over.end], [0, 1], {easing: EASE[tr.over.ease ?? "linear"], ...clamp})
      : c.t;
    v = sampleKeys(tr.keys, x);
  } else if (tr.spring) {
    const s = spring({
      fps: c.fps,
      frame: Math.max(0, c.frame - Math.round(tr.spring.start * c.fps)),
      config: {damping: tr.spring.damping, stiffness: tr.spring.stiffness, mass: tr.spring.mass},
    });
    v = (tr.from as number) + ((tr.to as number) - (tr.from as number)) * s;
  } else if (tr.steps) {
    v = stepValue(tr.steps, c.t);
  } else {
    v = 0;
  }
  if (tr.wave && c.t >= tr.wave.from && c.t < tr.wave.to) {
    const w = tr.wave;
    const amp = typeof w.amp === "number" ? w.amp : sampleKeys(w.amp.keys, c.t);
    const fn = w.fn === "sin" ? Math.sin : Math.cos;
    v += fn(c.t * w.freq + (w.phase ?? 0)) * amp;
  }
  return v;
};

/** 阶梯：取最后一个 t ≤ 当前时间的值；早于第一个切换点时取第一个值。 */
export const stepValue = <T>(steps: Array<{t: number; v: T}>, t: number): T => {
  let v = steps[0].v;
  for (const s of steps) {
    if (t >= s.t) v = s.v;
    else break;
  }
  return v;
};

export const evalStr = (tr: string | {steps: Array<{t: number; v: string}>}, t: number): string =>
  typeof tr === "string" ? tr : stepValue(tr.steps, t);

/** 停表时钟：start 前为 0，end 后停在 end − start。 */
export const holdClock = (t: number, start: number, end: number): number => {
  if (t <= start) return 0;
  if (t >= end) return end - start;
  return t - start;
};
