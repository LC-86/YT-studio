// 审片上下文索引：把一期数据算成审片工作台认的通用 JSON（站点、元素、镜头段、画面框、小炸动作）。
// 工作台只认这个文件，不认频道数据；格式见 docs/agents/review-desk.md 和 tools/review-desk/server/frame-context.ts。
import {evalTrack} from "../../src/anim";
import type {Element, EpisodeData, Layout, Route, Track} from "../../src/contract/schema";
import {frameOf, VIDEO} from "../../src/theme";
import {whereAt} from "./where";

/** 画面框每隔这么多秒取一次 */
const VIEWPORT_STEP = 0.1;
// 镜头静止的口径同 checks/checkkit/criteria.py 的 STILL_PAN_SPEED、STILL_ZOOM_SPEED：画面像素按 720 高定义
const STILL_PAN_SPEED = 30;
const STILL_ZOOM_SPEED = 0.02;

export type IndexElement = {
  id: string;
  station: string | null;
  path: string;
  appear: Array<[number, number | null]>;
  canvas: {x: number; y: number; width: number | null; height: number | null};
};

export type CameraSegment = {index: number; kind: "hold" | "move"; from: number; to: number};

export type ReviewContextIndex = {
  version: 1;
  fps: number;
  duration: number;
  frame: {width: number; height: number};
  stations: Array<{id: string; title: string | null}>;
  elements: IndexElement[];
  camera: CameraSegment[];
  viewport: {step: number; rects: Array<[number, number, number, number]>};
  zig: Array<{action: string; facing: string; from: number; to: number}>;
};

const round = (v: number, digits = 3) => Math.round(v * 10 ** digits) / 10 ** digits;

/** 只带 t 前后两个关键帧的路线：取值和整份 keys 相同（缓动只看这一段的两端），几万帧逐个取也不慢 */
const near = (route: Route, t: number): Pick<Route, "camera" | "frame"> => {
  const keys = route.camera.keys;
  let lo = 0;
  let hi = keys.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (keys[mid].t <= t) lo = mid;
    else hi = mid;
  }
  return {camera: {keys: keys.slice(lo, hi + 1)}, frame: route.frame};
};

const shot = (route: Route, t: number) => whereAt({stations: []}, near(route, t), t);

/** 镜头段：60 fps 逐帧判静止，连续非静止帧为一段 move，其余为 hold；首尾相接盖满 0 到 duration */
export const cameraSegments = (route: Route): CameraSegment[] => {
  const fps = VIDEO.fps;
  const n = Math.max(1, Math.round(route.duration * fps));
  const maxPan = STILL_PAN_SPEED * (frameOf(route).height / 720);
  const segments: CameraSegment[] = [];
  let a = shot(route, 0).camera;
  for (let i = 0; i < n; i++) {
    const b = shot(route, (i + 1) / fps).camera;
    const pan = Math.hypot(b.x - a.x, b.y - a.y) * b.scale * fps;
    const zoom = Math.abs(Math.log(b.scale / a.scale)) * fps;
    const kind = pan < maxPan && zoom < STILL_ZOOM_SPEED ? "hold" : "move";
    if (segments.at(-1)?.kind !== kind) segments.push({index: segments.length, kind, from: round(i / fps), to: 0});
    a = b;
  }
  segments.forEach((s, i) => (s.to = segments[i + 1]?.from ?? route.duration));
  return segments;
};

type Box = {x: number; y: number; width: number | null; height: number | null};

/** 元素左上角相对父级的一个方向：数字或轨道取 t 时刻的值；百分比和 right/bottom 要父级尺寸已知；都算不出时贴父级起点 */
const offset = (pos: Track | string | undefined, far: number | string | undefined, own: number | null, parent: number | null, t: number): number => {
  const len = (v: number | string) => (typeof v === "number" ? v : parent === null ? 0 : (parseFloat(v) / 100) * parent);
  if (pos !== undefined) return typeof pos === "string" ? len(pos) : evalTrack(pos, {t, frame: Math.round(t * VIDEO.fps), fps: VIDEO.fps});
  if (far !== undefined && own !== null && parent !== null) return parent - own - len(far);
  return 0;
};

const dimension = (v: unknown, parent: number | null): number | null => {
  if (typeof v === "number") return v;
  return typeof v === "string" && v.endsWith("%") && parent !== null ? (parseFloat(v) / 100) * parent : null;
};

const children = (el: Element): Element[] => (el.type === "group" || el.type === "inkCard" ? (el.children ?? []) : []);

/** 部件展开后有 id 的元素。raw 是未展开的布局（给出 path），data.layout 是展开后的布局，两者在部件以外的层级一一对应 */
export const indexElements = (raw: Layout, layout: Layout): IndexElement[] => {
  const out: IndexElement[] = [];
  const walk = (rawEl: Element | null, el: Element, path: string, station: string | null, parent: Box) => {
    // rawEl 为 null 表示在某个部件内部。部件元素上没写宽高、但部件参数里写了的（如贴片的 width），取参数
    const params: Record<string, unknown> = rawEl?.type === "part" ? rawEl.params : {};
    const appear = el.show?.map((w): [number, number | null] => [w.from ?? 0, w.to ?? null]) ?? [[0, null] as [number, number | null]];
    const t = appear[0][0];
    const width = dimension(el.width ?? params.width, parent.width);
    const height = dimension(el.height ?? params.height, parent.height);
    const box: Box = {
      x: parent.x + offset(el.x, el.right, width, parent.width, t),
      y: parent.y + offset(el.y, el.bottom, height, parent.height, t),
      width,
      height,
    };
    if (el.id !== undefined) {
      out.push({id: el.id, station, path, appear, canvas: {x: round(box.x, 1), y: round(box.y, 1), width, height}});
    }
    // 部件内部的元素 path 一律指到部件本身
    const inPart = rawEl === null || rawEl.type === "part";
    children(el).forEach((child, i) =>
      walk(inPart ? null : children(rawEl)[i], child, inPart ? path : `${path}.children[${i}]`, station, box),
    );
  };
  const canvas: Box = {x: 0, y: 0, width: layout.canvas.width, height: layout.canvas.height};
  layout.decor.forEach((d, di) =>
    d.elements.forEach((el, i) => walk(raw.decor![di].elements[i], el, `layout.json › decor[${di}].elements[${i}]`, null, canvas)),
  );
  layout.stations.forEach((s, si) =>
    s.elements.forEach((el, i) => walk(raw.stations[si].elements[i], el, `layout.json › stations[${si}].elements[${i}]`, s.id, s.region)),
  );
  return out;
};

export const buildReviewContext = (rawLayout: Layout, data: EpisodeData): ReviewContextIndex => {
  const {layout, route} = data;
  const frame = frameOf(route);
  const count = Math.floor(route.duration / VIEWPORT_STEP + 1e-6) + 1;
  const rects = Array.from({length: count}, (_, i): [number, number, number, number] => {
    const f = shot(route, i * VIEWPORT_STEP).frame;
    return [round(f.x, 1), round(f.y, 1), round(f.width, 1), round(f.height, 1)];
  });
  return {
    version: 1,
    fps: VIDEO.fps,
    duration: route.duration,
    frame: {width: frame.width, height: frame.height},
    stations: layout.stations.map((s) => ({id: s.id, title: s.title ?? null})),
    elements: indexElements(rawLayout, layout),
    camera: cameraSegments(route),
    viewport: {step: VIEWPORT_STEP, rects},
    zig: route.zig.actions.map((a) => ({action: a.action, facing: a.facing, from: a.start, to: a.end})),
  };
};
