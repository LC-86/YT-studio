import {Easing, interpolate} from "remotion";

// Motion helpers from the P31 revision (seconds in, 0..1 out).
const cubic = Easing.inOut(Easing.cubic);

export const appear = (t: number, start: number, dur = 0.35) =>
  interpolate(t, [start, start + dur], [0, 1], {easing: cubic, extrapolateLeft: "clamp", extrapolateRight: "clamp"});

export const progress = (t: number, a: number, b: number, ease = cubic) =>
  interpolate(t, [a, b], [0, 1], {easing: ease, extrapolateLeft: "clamp", extrapolateRight: "clamp"});

/** Small overshoot pop used when a pin, card or stamp lands. */
export const pop = (t: number, start: number) => {
  if (t < start) return 0;
  return interpolate(t - start, [0, 0.12, 0.24, 0.34], [0.4, 1.12, 0.97, 1], {extrapolateRight: "clamp"});
};
