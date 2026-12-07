// npm run short -- list 的算法：全片这一段里镜头看过的站点、其中的顶层元素、小炸和段内音效，写 Shorts 设计时对照。
//
// - 元素的时刻：added 是加进画布（show 第一段的起点，没写就是开头）；visible 是第一次看得见：不透明度、缩放、划开（wipe）
//   都刚大于 0 的那一帧。元素加进画布后先停在别处、过一会儿才平移回原位的（例如压在季报后面、后来滑出来的记录卡），
//   看得见按滑出开始算，enter 是滑出的起止。被别的元素挡住这件事算不出来，所以只认这种“先偏开、再移回原位”的移入。
//   moves 是段内其他位置动画（例如往旁边让开）的起止。
// - 小炸：to 那一刻脚底在哪、朝哪边、在做什么动作；正在走时报这段路的起止。Shorts 的小炸动作截到 to，停在这个位置
//   （再加上设计文件 zig 的平移），片尾引导的取景按它定。
import {evalTrack} from "../../src/anim";
import {sampleCamera} from "../../src/camera";

type Raw = {layout: any; route: any; words?: any};
type Win = [number, number];

const FPS = 60;
const r2 = (v: number) => Math.round(v * 100) / 100;
/** 移入：位置动画开始时偏开原位至少这么多画布像素，结束时回到原位附近 */
const ENTER_MIN = 60;

const at = (tr: any, t: number) => evalTrack(tr, {t, frame: Math.round(t * FPS), fps: FPS});

/** 一条动画轨道在哪些时段里在变（关键帧之间值不同、弹簧没停、按进度播、抖动） */
const changing = (tr: any): Win[] => {
  if (tr === undefined || typeof tr === "number" || tr.value !== undefined) return [];
  const out: Win[] = [];
  if (tr.keys) {
    if (tr.over) out.push([tr.over.start, tr.over.end]);
    else for (let i = 1; i < tr.keys.length; i++) if (tr.keys[i].v !== tr.keys[i - 1].v) out.push([tr.keys[i - 1].t, tr.keys[i].t]);
  } else if (tr.spring) {
    // 弹簧：从 start 起，到离终值不到 0.5 个单位且之后不再超出为止（最多看 5 秒）
    const end = tr.to as number;
    let last = tr.spring.start;
    for (let t = tr.spring.start; t <= tr.spring.start + 5; t += 1 / FPS) if (Math.abs(at(tr, t) - end) > 0.5) last = t + 1 / FPS;
    out.push([tr.spring.start, last]);
  } else if (tr.steps) {
    for (let i = 1; i < tr.steps.length; i++) if (tr.steps[i].v !== tr.steps[i - 1].v) out.push([tr.steps[i].t, tr.steps[i].t]);
  }
  if (tr.wave) out.push([tr.wave.from, tr.wave.to]);
  return out;
};

/** 把相接或重叠的时段并成一段 */
const merge = (ws: Win[]): Win[] => {
  const s = [...ws].sort((p, q) => p[0] - q[0]);
  const out: Win[] = [];
  for (const w of s) {
    const last = out[out.length - 1];
    if (last && w[0] <= last[1] + 0.05) last[1] = Math.max(last[1], w[1]);
    else out.push([...w] as Win);
  }
  return out;
};

export type ElementTiming = {
  /** 加进画布的时刻（show 第一段的起点）；没写 show 时不写，即开头就在 */
  added?: number;
  /** 第一次看得见的时刻；到 until 都看不见时不写 */
  visible?: number;
  /** 先偏开原位、再移回原位的那段移入（起止）；没有时不写 */
  enter?: Win;
  /** 和 [from, until] 有交集的其他位置动画（起止） */
  moves: Win[];
};

/** 一个元素什么时候看得见、什么时候在动（时间都是全片秒） */
export const elementTiming = (el: any, from: number, until: number): ElementTiming => {
  const show: Array<{from?: number; to?: number}> | undefined = Array.isArray(el.show) && el.show.length ? el.show : undefined;
  const added: number | undefined = show ? (show[0].from ?? 0) : undefined;
  const inShow = (t: number) => !show || show.some((w) => t >= (w.from ?? 0) - 1e-9 && (w.to === undefined || t < w.to));
  const seen = (t: number) => inShow(t) && ["opacity", "scale", "wipe"].every((k) => el[k] === undefined || at(el[k], t) > 0.01);
  let visible: number | undefined;
  for (let f = Math.round((added ?? 0) * FPS); f / FPS <= until + 1e-9; f++) {
    if (seen(f / FPS)) {
      visible = r2(f / FPS);
      break;
    }
  }
  const pos = merge(["translateX", "translateY", "x", "y"].flatMap((k) => changing(el[k])));
  // 移入：加进画布之后的第一段位置动画，开始时偏开原位（平移量）够远、结束时回到原位附近
  const off = (t: number) => Math.hypot(el.translateX === undefined ? 0 : at(el.translateX, t), el.translateY === undefined ? 0 : at(el.translateY, t));
  const first = pos.find((w) => w[0] >= (added ?? 0) - 1e-6);
  let enter: Win | undefined;
  if (first && visible !== undefined && first[0] >= visible - 0.5) {
    const a = off(first[0]);
    if (a >= ENTER_MIN && off(first[1]) <= a / 4) enter = [r2(first[0]), r2(first[1])];
  }
  if (enter && visible !== undefined) visible = Math.max(visible, enter[0]);
  const moves = pos.filter((w) => w[1] > from && w[0] < until && !(enter && w[0] === enter[0])).map((w) => [r2(w[0]), r2(w[1])] as Win);
  return {...(added !== undefined ? {added} : {}), ...(visible !== undefined ? {visible} : {}), ...(enter ? {enter} : {}), moves};
};

export type ZigAt = {
  t: number;
  x: number;
  y: number;
  facing?: string;
  action?: string;
  /** to 落在一段走路（两个位置不同的关键帧）中间时，这段路的起止；站着时为 null */
  walking: {from: {t: number; x: number; y: number}; to: {t: number; x: number; y: number}} | null;
};

/** 小炸在 t 时刻的脚底（画布坐标）、朝向、动作 */
export const zigAt = (zig: any, t: number): ZigAt => {
  const path: any[] = zig.path;
  const ch = (f: "x" | "y") => at({keys: path.map((k) => ({t: k.t, v: k[f], ease: k.ease}))}, t);
  const acts: any[] = zig.actions ?? [];
  const act = acts.find((a) => a.start <= t + 1e-9 && t < a.end - 1e-9) ?? acts.filter((a) => a.start <= t + 1e-9).pop();
  let walking: ZigAt["walking"] = null;
  for (let i = 1; i < path.length; i++) {
    const a = path[i - 1];
    const b = path[i];
    if (a.t <= t + 1e-9 && t < b.t - 1e-9 && (a.x !== b.x || a.y !== b.y)) {
      walking = {from: {t: a.t, x: a.x, y: a.y}, to: {t: b.t, x: b.x, y: b.y}};
      break;
    }
  }
  return {t, x: Math.round(ch("x")), y: Math.round(ch("y")), ...(act ? {facing: act.facing, action: act.action} : {}), walking};
};

export type SegmentElement = {id: string; kind: string; x?: number; y?: number; width?: number; height?: number} & ElementTiming;

export type Segment = {
  /** 全片镜头在这一段看过的画布范围 */
  view: {x0: number; y0: number; x1: number; y1: number};
  stations: Array<{id: string; title?: string; region: {x: number; y: number; width: number; height: number}; elements: SegmentElement[]}>;
  decor: Array<{id: string; count: number}>;
  zig: {height: number; keys: Array<{t: number; x: number; y: number}>; atTo: ZigAt};
  sfx: Array<{at: number; src: string}>;
};

/** list 的全部内容：镜头看过的画布范围、站点和顶层元素、页边装饰组、小炸、段内音效 */
export const listSegment = (full: Raw, from: number, to: number): Segment => {
  const f = full.route.frame ?? {width: 1280, height: 720};
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (let t = from; t <= to; t += 0.5) {
    const c = sampleCamera(full.route.camera, t);
    x0 = Math.min(x0, c.x - f.width / 2 / c.scale);
    x1 = Math.max(x1, c.x + f.width / 2 / c.scale);
    y0 = Math.min(y0, c.y - f.height / 2 / c.scale);
    y1 = Math.max(y1, c.y + f.height / 2 / c.scale);
  }
  const hit = (r: {x: number; y: number; width: number; height: number}) => r.x < x1 && r.x + r.width > x0 && r.y < y1 && r.y + r.height > y0;
  const num = (v: unknown) => (typeof v === "number" ? v : undefined);
  const stations = full.layout.stations
    .filter((s: any) => hit(s.region))
    .map((s: any) => {
      const elements: SegmentElement[] = [];
      for (const el of s.elements) {
        const gx = typeof el.x === "number" ? s.region.x + el.x : undefined;
        const gy = typeof el.y === "number" ? s.region.y + el.y : undefined;
        const inView = gx === undefined || gy === undefined || (gx < x1 && gx > x0 - 2000 && gy < y1 && gy > y0 - 1500);
        const showFrom = Array.isArray(el.show) && el.show.length ? (el.show[0].from ?? 0) : undefined;
        if (!inView || (showFrom !== undefined && showFrom >= to)) continue;
        elements.push({id: String(el.id ?? `(${el.type})`), kind: String(el.part ?? el.type), x: gx, y: gy, width: num(el.width), height: num(el.height), ...elementTiming(el, from, to)});
      }
      return {id: s.id as string, title: s.title as string | undefined, region: s.region, elements};
    });
  const decor = full.layout.decor.map((g: any) => ({id: g.id as string, count: g.elements.length as number}));
  const keys = full.route.zig.path.filter((k: any) => k.t >= from - 3 && k.t <= to + 1);
  const sfx = (full.route.sfx ?? []).filter((s: any) => s.at >= from && s.at <= to + 0.35).map((s: any) => ({at: s.at as number, src: s.src as string}));
  return {
    view: {x0: Math.round(x0), y0: Math.round(y0), x1: Math.round(x1), y1: Math.round(y1)},
    stations,
    decor,
    zig: {height: full.route.zig.height as number, keys: keys as Array<{t: number; x: number; y: number}>, atTo: zigAt(full.route.zig, to)},
    sfx,
  };
};

/** 候选对照图截哪 4 帧：起点后 1.5 秒、35%、65%、终点前 1 秒（段很短时按比例缩） */
export const sheetTimes = (from: number, to: number): number[] => {
  const len = to - from;
  return [from + Math.min(1.5, len * 0.1), from + len * 0.35, from + len * 0.65, to - Math.min(1, len * 0.1)].map((t) => Math.round(t * 1000) / 1000);
};
