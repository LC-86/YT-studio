// 竖版 Shorts 的分区版式（频道档案「Shorts」）：1080×1920 竖屏分成上区（钩子问题 → 打勾清单）、
// 中间左右贴边的画面条（画布镜头，约 3:2）、字幕区（整条胶带上的大字幕）和平台底栏（近黑底）。
// 这里只放纯计算：版面尺寸、Shorts 时间和全片时间的换算、某一刻该显示的字幕和清单状态。画法在 ShortLayout.tsx。

/** 分区版式的内容（由 scripts/lib/short.ts 按 Shorts 设计写出）。时间都是全片时间轴的秒 */
export type ShortZones = {
  /** 正文在全片时间轴上的起点、止点，片尾引导结束的时刻 */
  from: number;
  to: number;
  duration: number;
  /** 冷开场：先放全片 from–to 这一小段（钩子那一刻），再从正文起点讲起 */
  coldOpen?: {from: number; to: number};
  /** 上区开头的钩子问题：小字 kicker、大字分行，最后一行后面接红框 badge；circle 是手绘圈住的重点数字 */
  hook: {kicker: string; lines: string[]; badge?: string; circle?: string};
  /** 讲到办法时上区换成清单：at 起换；每项 at 起涂黄（正在讲），done 时打勾 */
  list?: {at: number; kicker: string; items: Array<{text: string; at: number; done: number}>};
  /** 片尾引导：字幕区换成红框 badge 和一句引导，箭头往下指相关视频链接 */
  cta: {badge: string; text: string};
};

/** 版面尺寸（画面像素）。平台界面：顶上 0–192 是搜索和菜单，1440 以下是频道名、标题和相关视频链接，右边一列按钮 */
export const ZONES = {
  width: 1080,
  height: 1920,
  /** 上区近黑底的下沿（撕边的平均位置） */
  head: 534,
  /** 画面条：左右贴边，上沿压在上区的撕边下面，下沿压在字幕胶带下面（露出来的约 534–1254） */
  view: {x: 0, y: 522, width: 1080, height: 740},
  /** 画布镜头按这个尺寸渲染（与 Shorts 设计的 frame 一致），再按 0.625 倍缩进画面条 */
  picture: {width: 1728, height: 1184},
  /** 右侧点赞、评论等按钮那一列从这里起（约 880 以下），要看的字和小炸放在它左边 */
  buttons: {x: 940, y: 880},
  /** 字幕区（整条胶带） */
  caption: {top: 1254, bottom: 1440, size: 80},
  /** 平台底栏的近黑底上沿（撕边的平均位置） */
  foot: 1446,
  /** 相关视频链接在手机上的大致位置（片尾箭头指向这里） */
  link: {x: 110, y: 1478},
  colors: {dark: "#1D1C1A", paperText: "#FAF6EC", kick: "#E9875F", dim: "#77716A", tick: "#FF2A1F", highlight: "#F5D547", arrow: "#F5D547"},
} as const;

export const coldLength = (z: ShortZones): number => (z.coldOpen ? z.coldOpen.to - z.coldOpen.from : 0);

/** Shorts 的总长（秒）：冷开场 + 正文 + 片尾引导 */
export const shortLength = (z: ShortZones): number => coldLength(z) + (z.duration - z.from);

/** 冷开场占几帧 */
export const coldFrames = (z: ShortZones, fps: number): number => Math.round(coldLength(z) * fps);

/** Shorts 第 frame 帧对应的全片时间，以及是不是在冷开场里 */
export const filmTimeAt = (z: ShortZones, frame: number, fps: number): {t: number; cold: boolean} => {
  const cf = coldFrames(z, fps);
  if (z.coldOpen && frame < cf) return {t: z.coldOpen.from + frame / fps, cold: true};
  return {t: z.from + (frame - cf) / fps, cold: false};
};

type Word = {text: string; start: number; end: number};
type Chunk = {start: number; end: number; lines: Word[][]};

/** 某一刻显示哪条字幕、正在读第几个词（行内按顺序数，没开口时为 -1）。
 *  冷开场里只显示从冷开场起点开始的字幕：冷开场开头比第一个词早一点时，先把这一条亮出来。 */
export const captionAt = (
  chunks: Chunk[],
  t: number,
  coldOpen?: {from: number; to: number},
): {chunk: Chunk; current: number} | null => {
  let pick: Chunk | undefined;
  if (coldOpen) {
    const inside = chunks.filter((c) => c.start >= coldOpen.from - 0.1 && c.start < coldOpen.to);
    if (!inside.length) return null;
    pick = inside.filter((c) => c.start <= t).pop() ?? inside[0];
    if (t >= pick.end) return null;
  } else {
    pick = chunks.find((c) => c.start - 0.02 <= t && t < c.end);
  }
  if (!pick) return null;
  const words = pick.lines.flat();
  let current = -1;
  words.forEach((w, i) => {
    if (w.start <= t) current = i;
  });
  return {chunk: pick, current};
};

export type ItemState = {text: string; state: "todo" | "active" | "done"; tick: number};

/** 上区在全片时间 t 显示什么：钩子问题，或清单（每项的状态，tick 是打勾笔画画到几成，0–1） */
export const headerAt = (z: ShortZones, t: number, cold: boolean): {mode: "hook"} | {mode: "list"; since: number; items: ItemState[]} => {
  if (cold || !z.list || t < z.list.at) return {mode: "hook"};
  const items = z.list.items.map((it) => {
    const tick = Math.max(0, Math.min(1, (t - it.done) / 0.25));
    const state: ItemState["state"] = t >= it.done ? "done" : t >= it.at ? "active" : "todo";
    return {text: it.text, state, tick};
  });
  return {mode: "list", since: t - z.list.at, items};
};
