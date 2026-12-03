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

// Zig sprite (v11): 644x874 frames, feet at y=849, 30 fps. He stands at the right end of the
// ruler (COMPARE zone). Rest = 1112 (calm smile, arms down). One gesture: cut to 1060 (same
// stance), raise the arm 1057→1045 (contiguous v11 frames), hold, lower 1045→1057, back to rest.
export const ZIG = {width: 644, height: 874, feetY: 849, fps: 30, rest: 1112, armDown: 1057, point: 1045} as const;
export const ZIG_SPOT = {x: 1172, feetY: 432, displayH: 300} as const;
/** Area Zig occupies in the COMPARE zone; flags and the outro note keep clear of it. */
export const ZIG_BOX = {l: 1098, r: 1280, t: 130, b: 440} as const;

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
  label: 25,
  value: 44,
  keyValue: 50,
  note: 26,
  maxW: 330,
} as const;
export const METHOD = {font: 31, maxW: 520, minTravelY: 120} as const;
