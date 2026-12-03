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

// Zig sprite (v11): 644x874 frames, feet at y=849, 30 fps. Idle run 1112-1139 (calm smile).
export const ZIG = {width: 644, height: 874, feetY: 849, displayH: 440, fps: 30, idle: [1112, 1139]} as const;

/*
 * One sheet, two framings, no cuts. World = screen size stacked vertically:
 * INTRO zone is world y 0-720 (title, optional lead card, Zig);
 * COMPARE zone starts at world y COMPARE_Y and is laid out in its own screen pixels.
 */
export const COMPARE_Y = 700;
export const RULER = {x0: 240, x1: 1200, y: 400} as const;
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
