// Lab-notes v11 look, as used by the accepted P31 revision. Do not retune per episode:
// a new comparison changes inputs/*.json only.
export const FPS = 60;
export const WIDTH = 1280;
export const HEIGHT = 720;

export const COLORS = {
  paper: "#FAF6EC",
  ink: "#1A1A1A",
  navy: "#1B2A4A",
  coral: "#D97757",
  coralDark: "#B0543A",
  yellow: "#F2D246",
  muted: "#6B645C",
  card: "#FFFDF8",
} as const;

// Flag fills by meaning (see README "状态词与颜色").
export const FLAG_FILL = {actual: "#F6DCCF", target: "#DFE5F0", key: "#F8E7A0"} as const;

export const FONT_MARKER = "Permanent Marker";
export const FONT_HAND = "Kalam";
export const FONT_CAPTION = "Caveat";

export const CAPTION = {
  size: 44,
  bottom: 16,
  maxWidth: 1120,
  unsaid: "#4A453F",
  said: "#721F2E",
} as const;

// Zig sprite (v11): 644x874 frames, feet at (322, 849), 30 fps. Poses used (contiguous v11 frames):
//   rest 1112 (calm smile) · point: raise 1057→1045, hold 1045 (grin, fist at HAND) · think 585→598 ("?" at 592).
// The v11 pen (props/pen.png) is drawn in the fist only on the pointing hold, as in v11 ZigActor (HAND, showPen).
export const ZIG = {
  width: 644,
  height: 874,
  feetX: 322,
  feetY: 849,
  fps: 30,
  rest: 1112,
  armDown: 1057,
  point: 1045,
  think0: 585,
  think1: 598,
  hand: {x: 500, y: 568},
  /** v11 scale (displayH 500, visible body ~335 px); the actor reads at this size, not as a corner sticker. */
  displayH: 470,
  /** Feet line in zone pixels (title and compare framings share it: the paper scrolls behind him). */
  standY: 432,
  pen: {w: 88, rot: -8},
} as const;
export const ZIG_SCALE = ZIG.displayH / ZIG.height;
/** Pen tip relative to the feet, facing right (v11 pen geometry: tip at 97%/47% of the image, pivot 14%/55%). */
export const ZIG_TIP = (() => {
  const S = ZIG_SCALE;
  const w = ZIG.pen.w;
  const h = (w * 120) / 280;
  const ox = ZIG.hand.x * S - 14 + 0.14 * w;
  const oy = ZIG.hand.y * S - 18 + 0.55 * h;
  const dx = (0.968 - 0.14) * w;
  const dy = (0.467 - 0.55) * h;
  const a = (ZIG.pen.rot * Math.PI) / 180;
  return {dx: ox + dx * Math.cos(a) - dy * Math.sin(a) - ZIG.feetX * S, dy: oy + dx * Math.sin(a) + dy * Math.cos(a) - ZIG.feetY * S};
})();
/** Body extent around the feet (widest of rest/point/think), facing right; the pen goes beyond `r`. */
export const ZIG_BODY = {l: -(ZIG.feetX - 100) * ZIG_SCALE, r: (516 - ZIG.feetX) * ZIG_SCALE, t: -(ZIG.feetY - 255) * ZIG_SCALE, b: 18} as const;
/** Where Zig stands: beside the key value, his pen tip just over its card's outer edge. */
export const ZIG_STAND = {cardLeft: 300, overlap: 14, minEdge: 20, farEnd: 1180, nearMin: 420, nearMax: 640} as const;

/*
 * One sheet, no cuts. Zones are laid out in their own screen pixels and placed on the sheet:
 *   TITLE zone   world (0, 0)              title, optional lead card, early evidence stamp
 *   RECAP zone   world (RECAP_X, 0)        optional callback to the previous section (camera starts here)
 *   COMPARE zone world (0, COMPARE_Y)      ruler, flags, method path, Zig, outro note
 * COMPARE_Y lets the two framings share 120 px of blank paper: at rest neither shows a sliver of
 * the other (Zig's head stays below the title framing), and mid-move the ruler and Zig enter
 * together while the title leaves (no empty frame).
 */
export const COMPARE_Y = 600;
export const RECAP_X = 1340;
export const RULER = {x0: 240, x1: 1060, y: 400} as const;
export const FLAG = {
  gap: 72, // ruler → bottom of a tier-0 card (room for the straight arrow)
  tierStep: 140,
  tiers: 2,
  minTop: 40,
  marginX: 24,
  pad: 12,
  compactPadX: 8,
  label: 25,
  value: 44,
  keyValue: 50,
  note: 26,
  maxW: 330,
} as const;
export const METHOD = {font: 31, maxW: 520, minTravelY: 120} as const;
