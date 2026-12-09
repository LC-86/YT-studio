// 快轨模板写死的尺寸、镜头和版面（A04 快轨制作卡第 4、5 节；模板通用 1–7）。
// 单期数据只能换文字、图片、数字和时刻，这里的数改不了：模板数据里写宽高、字号会被校验拦下。
// 模板里的坐标一律按停住时的画面像素写（1920×1080，停住缩放 1.2），出数据时再换成画布像素。
import glyphs from "./glyphs.json";

export const FRAME = {width: 1920, height: 1080} as const;

/** 尺寸 1、镜头 1：停住缩放固定 1.2（取景 1600×900 画布像素） */
export const HOLD_SCALE = 1.2;
/** 镜头 2：推近上限 */
export const PUSH_MAX_SCALE = 1.32;
/** 尺寸 1：小炸 zig.height 500 → 屏上 600 */
export const ZIG_HEIGHT = 500;

/** 停住时取景的画布宽高 */
export const VIEW = {width: FRAME.width / HOLD_SCALE, height: FRAME.height / HOLD_SCALE} as const;

/** 模板通用 1：内容区（画面像素）在小炸左边，字幕胶带在 750 以下 */
export const CONTENT = {left: 30, right: 1500, top: 30, bottom: 735} as const;
/** 模板通用 1：小炸站位（画面像素）：脚底中心 */
export const ZIG_SPOT = {x: 1690, y: 950} as const;

/** 结构 8：蛇形画布一站一格，格距 = 取景宽 + 120 共用空白 */
export const CELL = {width: VIEW.width + 120, height: VIEW.height + 120} as const;
/** 画布四周留白（画布像素） */
export const CANVAS_MARGIN = 240;

/** 镜头 3、4：横移标准速度约 400 画布像素/秒；smoothstep 峰值是平均的 1.5 倍；峰值不超过 12 画面像素/帧，留一点余量取 11.8 */
export const PAN_PEAK_PX_PER_FRAME = 11.8;
export const FPS = 60;
/** 口播停顿上限（主编 v6 意见「声音有一段空白」）：超过 max 秒的停顿压到 keep 秒；成片自检 check look --video 再量一遍，中段静音 ≤ 0.8 秒 */
export const NARRATION_PAUSE = {max: 0.7, keep: 0.5} as const;

/** 尺寸 2、3：各类元素的屏上尺寸（画面像素）。模板按这里取值，超出就报错 */
export const SIZE = {
  title: {font: 84, openFont: 108, maxWords: 4},
  hero: {width: 780, maxHeight: 560},
  kraftPad: 0.06,
  slip: {width: 460, titleFont: 40, lineFont: 30},
  key: {font: 100, stopwatch: 120},
  /** 换名条：三条分开排（主编 v6「3 个关键词明显重叠了」），相邻两条按各自倾斜算出的上下沿至少隔 gap */
  nameStrip: {width: 420, height: 56, font: 32, gap: 12, tilt: [-0.8, 0.6, -0.5]},
  question: {width: 980, height: 120, font: 58},
  twist: {width: 460, height: 110, font: 52},
  tab: {width: 110, height: 56, font: 32},
  titleBar: {width: 860, height: 90, font: 44},
  contestant: {width: 520, height: 400, nameFont: 40, scoreFont: 110},
  vs: {size: 140, font: 60},
  evidence: {width: 260, font: 30}, // 260 放得下 ILLUSTRATION（马克笔 30 号约 236 像素）
  ruler: {length: 1250, tickFont: 28, barHeight: 44},
  stepCard: {width: 300, height: 210, labelFont: 28},
  yearFont: 34,
  chapterTitle: {font: 40},
  label: {font: 32},
  numberCard: {width: 560, height: 230, numberFont: 120, titleFont: 36},
  attribution: {font: 28},
  ask: {width: 560, font: 56},
  illustration: {font: 26},
  annotationStroke: 5,
  highlight: "#FFD23F",
  coral: "#D97757",
  ink: "#26231F",
  kraft: "#D3B68A",
} as const;

/** 屏上字号下限（尺寸 3） */
export const FONT_FLOOR = {hand: 26, marker: 28} as const;

/** 字宽估算（em）：Permanent Marker 大写、Kalam 粗体的平均字宽，用来判断文字放不放得下（宁可估宽） */
// 字宽表从字体文件读出（glyphs.json）；表里没有的字（中文、符号）按 1 em 算，偏宽不偏窄。
// 另加 4% 余量：马克笔字有 0.8 px 描边，浏览器排版也会差一两个像素。
const GLYPHS = glyphs as unknown as Record<"marker" | "hand", Record<string, number>>;
export const textWidth = (text: string, family: "marker" | "hand", size: number): number =>
  [...text].reduce((w, ch) => w + (GLYPHS[family][ch] ?? 1), 0) * size * 1.04;
