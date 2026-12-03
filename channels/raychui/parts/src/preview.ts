// 部件预览：samples/ 里每件部件两组数据，拼成一期只有预览的“本期数据”，交给底座渲染。
// 预览只换数据，不改部件代码。命令见 ../README.md「预览」。
import {readFileSync, readdirSync} from "node:fs";
import path from "node:path";

/** 部件目录的条目。uses：预览数据必须用到的部件（parts）和贴图工序（make）。 */
export const CATALOG: Array<{entry: string; title: string; uses: {parts?: string[]; make?: string[]}}> = [
  {entry: "patch", title: "贴片", uses: {parts: ["patch"]}},
  {entry: "tape", title: "胶带", uses: {parts: ["tape"]}},
  {entry: "stamp", title: "印章", uses: {parts: ["stamp"], make: ["stamp"]}},
  {entry: "sticky-note", title: "便签", uses: {parts: ["sticky-note"]}},
  {entry: "edge", title: "撕边与投影", uses: {parts: ["patch"], make: ["edge"]}},
  {entry: "live-sticker", title: "会动的贴纸", uses: {parts: ["live-sticker"]}},
];

export type SampleSet = {
  name: string;
  /** 这组换了什么，给人看 */
  note?: string;
  /** 先跑的贴图工序：每项是 `parts make` 的参数；--out 相对预览素材根，{media} 换成 RAYCHUI_MEDIA_ROOT */
  make?: string[][];
  /** 放进预览站点的元素，坐标相对站点（800×450） */
  elements: any[];
};
export type Sample = {entry: string; sets: SampleSet[]};

export const SAMPLES_DIR = path.resolve(import.meta.dirname, "../samples");

export const loadSamples = (dir = SAMPLES_DIR): Sample[] =>
  readdirSync(dir)
    .filter((f) => f.endsWith(".json"))
    .sort()
    .map((f) => JSON.parse(readFileSync(path.join(dir, f), "utf8")) as Sample);

/** 预览站点大小（画布像素）和每行几个；镜头按 1.6 倍对准一个站点，正好铺满 1280×720 的画面 */
export const CELL = {width: 800, height: 450, cols: 4};
const SCALE = 1280 / CELL.width;
export const FPS = 60;

/** 预览帧的顺序：按部件目录，每件 A、B 两组 */
export const previewOrder = (samples: Sample[]) =>
  CATALOG.flatMap((c) => (samples.find((s) => s.entry === c.entry)?.sets ?? []).map((set) => ({entry: c.entry, set})));

/**
 * 拼成一期：每组一个站点，镜头第 i 帧对准第 i 组。画布纸用 v11 的（预览素材根里的 v11/ 链到 reference/v11/assets），
 * 小炸用一张透明图（预览素材根的 zig/00000.png），没有字幕。
 */
export const buildPreviewEpisode = (samples: Sample[]) => {
  const order = previewOrder(samples);
  const rows = Math.ceil(order.length / CELL.cols);
  const stations = order.map(({entry, set}, i) => ({
    id: `${entry}-${set.name}`,
    title: `${entry} ${set.name}${set.note ? `：${set.note}` : ""}`,
    region: {x: (i % CELL.cols) * CELL.width, y: Math.floor(i / CELL.cols) * CELL.height, width: CELL.width, height: CELL.height},
    elements: set.elements,
  }));
  const duration = order.length / FPS;
  return {
    layout: {
      version: 1,
      canvas: {
        width: CELL.width * CELL.cols,
        height: CELL.height * rows,
        color: "paper",
        paper: {src: "v11/paper/lab-notes-canvas.png"},
      },
      stations,
    },
    route: {
      version: 1,
      duration,
      camera: {
        keys: stations.map((s, i) => ({
          t: i / FPS,
          x: s.region.x + CELL.width / 2,
          y: s.region.y + CELL.height / 2,
          scale: SCALE,
        })),
      },
      zig: {
        height: 1,
        path: [{t: 0, x: 1, y: 1}],
        actions: [{action: "idle", facing: "right", start: 0, end: duration}],
        source: {kind: "sequence", src: "zig/%05d.png", fps: 30, count: 1, sprite: {width: 1, height: 1, feetX: 0, feetY: 1}},
      },
    },
    words: {version: 1, sentences: []},
  };
};
