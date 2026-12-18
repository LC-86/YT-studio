// 频道级常量：成片格式、调色板、字体、字幕样式。不放任何单期内容或时间。

export const VIDEO = {width: 1280, height: 720, fps: 60} as const;

/** 画面尺寸：route.json 的 frame，不写时为 VIDEO。以像素计的画面量（字幕尺寸、屏速阈值）按 1280×720 定，按画面高度折算 */
export const frameOf = (route: {frame?: {width: number; height: number}}): {width: number; height: number} =>
  route.frame ?? {width: VIDEO.width, height: VIDEO.height};

/** 画面高度相对 720 的倍数：1280×720 时为 1，1920×1080 时为 1.5 */
export const frameScale = (route: {frame?: {width: number; height: number}}): number => frameOf(route).height / VIDEO.height;

/** 实验室手账调色板；数据里的颜色可写这些名字 */
export const PALETTE = {
  paper: "#FAF6EC",
  ink: "#1A1A1A",
  inkWarm: "#26231F",
  highlight: "#FFD23F",
  bannerRed: "#B23A2B",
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

/** 字体分区的唯一真源。改后运行 npm run font-zones，同步给素材审计和 Python 硬检。 */
export const FONT_ZONES = {
  demo_title: ["Permanent Marker", "Anton"],
  demo_note: ["Kalam"],
  demo_note_weight: 700,
  caption_tape: ["Caveat"],
  ui_chrome: ["SF Pro", "SF Pro Text", "SF Pro Display", "SF Mono", "Inter", "JetBrains Mono", "Menlo",
    "Consolas", "Helvetica Neue", "Helvetica", "Arial", "system-ui", "sans-serif", "monospace",
    ".AppleSystemUIFont", "Arial Unicode MS", "Courier New"],
} as const;

/** 数据里的字体名 → CSS 字体族与默认字重（hand 只有 700 一档） */
export const FONTS = {
  marker: {family: FONT_ZONES.demo_title[0], weight: undefined},
  hand: {family: FONT_ZONES.demo_note[0], weight: FONT_ZONES.demo_note_weight},
  caption: {family: FONT_ZONES.caption_tape[0], weight: undefined},
} as const;

/** 字体文件，位于频道大文件库 stage/fonts/ */
export const FONT_FACES = [
  {file: "fonts/Anton-Regular.ttf", family: FONT_ZONES.demo_title[1], weight: "400"},
  {file: "fonts/PermanentMarker-Regular.ttf", family: FONTS.marker.family, weight: "400"},
  {file: "fonts/Kalam-Bold.ttf", family: FONTS.hand.family, weight: String(FONTS.hand.weight)},
  {file: "fonts/Caveat-SemiBold.ttf", family: FONTS.caption.family, weight: "600"},
  {file: "fonts/Caveat-Bold.ttf", family: FONTS.caption.family, weight: "700"},
] as const;

/**
 * 字幕：整句写在米白胶带上，Caveat；未读到的字深灰 600，读到的字酒红并加粗到 700。
 * 安全区：胶带贴画面底边（bottom 16px），每行约 51px，加上下内边距 18px。
 * 两行句子占底部约 150px，三行约 210px，镜头要给这条带留位置。
 * 以上像素都按 720 高的画面定；画面更高时（route.json 的 frame）全部按 frameScale 等比放大，1080 高时是 1.5 倍。
 * maxWidth 另外不超过画面宽减去两边各 maxWidthMargin（按 720 高折算后）。
 */
export const CAPTION = {
  bottom: 16,
  maxWidth: 1100,
  maxWidthMargin: 40,
  rotateDeg: 1.4,
  font: FONTS.caption.family,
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

/**
 * 字幕在给定画面下的像素量：CAPTION 里的像素数按 720 高定义，乘 k（画面高 / 720，或 route.json 的 captions.scale）。
 * bottom（可省）：胶带下沿离画面底边的距离，写了就不按 k 折算（route.json 的 captions.bottom，竖版 Shorts 用）。
 * 宽度另外不超过画面宽减去两边各 maxWidthMargin × k。k = 1、画面 1280 宽时与原来的常数完全相同。
 */
export const captionMetrics = (k = 1, frameWidth?: number, bottom?: number) => {
  const px = (v: number) => v * k;
  const maxWidth = px(CAPTION.maxWidth);
  return {
    bottom: bottom ?? px(CAPTION.bottom),
    maxWidth: frameWidth === undefined ? maxWidth : Math.min(maxWidth, frameWidth - 2 * px(CAPTION.maxWidthMargin)),
    enterShift: px(8),
    padding: `${px(8)}px ${px(28)}px ${px(10)}px`,
    fontSize: px(CAPTION.size),
    shadow: `drop-shadow(${px(2)}px ${px(4)}px ${px(3)}px rgba(40, 30, 16, 0.26))`,
  };
};

/**
 * 竖版 Shorts（流程第 12 步，频道档案「Shorts」）：画面 1080×1920。
 * safe：平台界面会盖住的边（画面像素）。顶上是搜索和菜单，底下是频道名、标题、音乐和相关视频链接，
 * 右边是点赞、评论、分享一列。重要内容和字幕都放在这几条边以内；npm run short -- stills 的总览图把它们涂红。
 */
export const SHORTS = {width: 1080, height: 1920, safe: {top: 192, bottom: 480, right: 140, left: 48}} as const;
