// 全片结构模板（A04 快轨制作卡第 2 节）：一次排好冷开场、章节、片中订阅句、片尾结束语和片尾画面，以及蛇形画布的格数。
import {CANVAS_MARGIN, CELL} from "./sizes";

/** 结束语 13.6 秒（硬规则 10，固定资产 channels/raychui/outro/）；片尾画面方案 B1：订阅圆倒数 8.5 秒、推荐视频倒数 8.0 秒 */
export const OUTRO_SECONDS = 13.6;
export const END_SCREEN = {subscribe: 8.5, video: 8.0} as const;
export const COLD_OPEN = 30;
/** 片长区间（频道档案「片长区间」，主编 2026-12-10 定）：9–15 分钟，按内容定，10 分钟左右即可；低于 9 或超过 15 不通过 */
export const LENGTH_MINUTES = {min: 9, target: 10, max: 15} as const;
/** 片尾画面 B1 对角的位置（画面像素，左上角）：推荐视频 (40, 24)，订阅圆 (1586, 610) */
export const END_SCREEN_SPOTS = {video: {x: 40, y: 24, width: 615, height: 345}, subscribe: {x: 1586, y: 610, diameter: 294}} as const;
/** 片中订阅贴纸（结构 5）：取景右上，屏上约 260×80 */
export const SUBSCRIBE_STICKER = {name: "subscribe-sticker", x: 1600, y: 40, width: 260, height: 80, maxSeconds: 8} as const;

/** 结构 8：画布 16:9，格距 1720×1020；取最少的列数，让行数装得下 */
export const grid = (stations: number) => {
  for (let cols = 1; cols <= stations; cols++) {
    const rows = Math.ceil(stations / cols);
    const width = cols * CELL.width + CANVAS_MARGIN * 2;
    const height = width * (9 / 16);
    if (rows * CELL.height + CANVAS_MARGIN * 2 - 120 <= height) return {cols, rows, canvas: {width, height: Math.round(height)}};
  }
  throw new Error("排不下");
};

export const plan = (minutes: number, stations?: number, chapters?: number) => {
  const total = Math.round(minutes * 60 * 1000) / 1000;
  const outro = {from: total - OUTRO_SECONDS, to: total};
  const body = {from: COLD_OPEN, to: outro.from};
  const n = chapters ?? Math.min(8, Math.max(6, Math.round((body.to - body.from) / 105)));
  const len = (body.to - body.from) / n;
  const chs = Array.from({length: n}, (_, i) => ({no: i + 1, from: round(body.from + i * len), to: round(body.from + (i + 1) * len)}));
  // 片中订阅句：落进 30–40% 的第一个章末（两段之间），不在前 60 秒，≤ 8 秒
  const lo = Math.max(total * 0.3, 60);
  const hi = total * 0.4;
  const end = chs.map((c) => c.to).find((t) => t >= lo && t + 8 <= hi) ?? lo;
  const subscribe = {from: round(end), to: round(end + 8), after: chs.find((c) => c.to === end)?.no ?? null};
  const st = stations ?? Math.round(total / 26);
  return {
    total,
    coldOpen: {from: 0, to: COLD_OPEN},
    chapters: chs,
    subscribe,
    outro,
    endScreen: {subscribe: {from: round(total - END_SCREEN.subscribe), to: total, ...END_SCREEN_SPOTS.subscribe}, video: {from: round(total - END_SCREEN.video), to: total, ...END_SCREEN_SPOTS.video}},
    subscribeSticker: SUBSCRIBE_STICKER,
    stations: st,
    grid: {cols: grid(st).cols, rows: grid(st).rows},
    canvas: grid(st).canvas,
  };
};

const round = (v: number) => Math.round(v * 1000) / 1000;
