// 频道级常量：成片格式、调色板、字体、字幕样式。不放任何单期内容或时间。

export const VIDEO = {width: 1280, height: 720, fps: 60} as const;

/** 实验室手账调色板；数据里的颜色可写这些名字 */
export const PALETTE = {
  paper: "#FAF6EC",
  ink: "#1A1A1A",
  navy: "#1B2A4A",
  navySoft: "#24345A",
  coral: "#D97757",
  coralDark: "#B0543A",
  yellow: "#F2D246",
  red: "#E03A2F",
  tapeSage: "#A8B596",
  tapeKraft: "#C49A60",
  muted: "#6B645C",
  grey: "#8A847A",
  card: "#FFFDF8",
  kraft: "#F4E6D4",
} as const;

export const resolveColor = (c: string): string => (c in PALETTE ? PALETTE[c as keyof typeof PALETTE] : c);

/** 数据里的字体名 → CSS 字体族与默认字重（hand 只有 700 一档） */
export const FONTS = {
  marker: {family: "Permanent Marker", weight: undefined},
  hand: {family: "Kalam", weight: 700},
  caption: {family: "Caveat", weight: undefined},
} as const;

/** 字体文件，位于频道大文件库 stage/fonts/ */
export const FONT_FACES = [
  {file: "fonts/PermanentMarker-Regular.ttf", family: "Permanent Marker", weight: "400"},
  {file: "fonts/Kalam-Bold.ttf", family: "Kalam", weight: "700"},
  {file: "fonts/Caveat-SemiBold.ttf", family: "Caveat", weight: "600"},
  {file: "fonts/Caveat-Bold.ttf", family: "Caveat", weight: "700"},
] as const;

/**
 * 字幕：整句写在米白胶带上，Caveat；未读到的字深灰 600，读到的字酒红并加粗到 700。
 * 安全区：胶带贴画面底边（bottom 16px），每行约 51px，加上下内边距 18px。
 * 两行句子占底部约 150px，三行约 210px，镜头要给这条带留位置。
 */
export const CAPTION = {
  bottom: 16,
  maxWidth: 1100,
  rotateDeg: 1.4,
  font: "Caveat",
  size: 44,
  lineHeight: 1.16,
  weightUnsaid: 600,
  weightSaid: 700,
  unsaid: "#4A453F",
  said: "#721F2E",
  tape: "caption/cream-tape-fill.png",
  /** 进场 4 帧、退场 3 帧 */
  enterFrames: 4,
  leaveFrames: 3,
  /** 句子开始前这么多秒内提前显示 */
  preRoll: 0.02,
} as const;

/** 底座运行时的素材前缀（渲染脚本把这些目录接进 Remotion 的 public） */
/** zig：按动作库取用的小炸画面（取用目录） */
export const PUBLIC = {episode: "episode", stage: "stage", paper: "paper", zig: "zig-take"} as const;

/** 素材路径以此开头时指纸面部件库的贴图（频道大文件库 paper/），其余相对本期素材根 */
export const PAPER_PREFIX = "@paper/";

/** 小炸压在所有纸面内容之上 */
export const ZIG_Z = 30;
