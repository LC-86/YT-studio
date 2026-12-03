// Channel look, inherited from the v11 lab-notes sample. Do not retune per episode.
export const FPS = 60;
export const WIDTH = 1280;
export const HEIGHT = 720;

export const COLORS = {
  paper: "#FAF6EC",
  ink: "#1A1A1A",
  navy: "#1B2A4A",
  coral: "#D97757",
  muted: "#6B645C",
  grey: "#8A847A",
  pencil: "#7D776D",
  printBg: "#FCFBF7",
  clipPaper: "#FFFEFA",
  kraft: "#C9A574",
} as const;

export const FONT_MARKER = "Permanent Marker";
export const FONT_HAND = "Kalam";
export const FONT_CAPTION = "Caveat";
export const FONT_PRINT = "Inter";

// Caption tape (v11 lock): Caveat 44, unsaid 600 grey, said 700 wine red.
export const CAPTION = {
  size: 44,
  bottom: 16,
  maxWidth: 1040,
  unsaid: "#4A453F",
  said: "#721F2E",
  weightUnsaid: 600,
  weightSaid: 700,
} as const;

// Zig sprite (v11): 644x874 frames, feet at y=849, 30 fps.
export const ZIG = {
  width: 644,
  height: 874,
  feetY: 849,
  displayH: 420,
  fps: 30,
} as const;

// World layout in canvas pixels. The camera looks at (x, y) at a scale.
export const CLIP = {cx: 1700, cy: 700, w: 720, h: 440, rot: -1.1, printInset: 22} as const;
export const COVER_INSET = 12; // kraft covers everything but a 12 px torn white rim
export const ZIG_POS = {x: 1225, y: 905} as const;
export const STICKY_POS = {left: 846, top: 420, rot: -5, w: 210} as const;
export const STOPWATCH_POS = {cx: 2122, cy: 590} as const;
