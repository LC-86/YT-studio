/**
 * 画面上下文：标注那一刻画面里有什么。输入是频道层命令生成的“上下文索引”（通用格式，工作台只认它，不认频道数据），
 * 全是纯函数：检查索引、按时刻和框选算出一条标注的上下文。
 */
export interface IndexElement {
  id: string;
  station: string | null;
  path: string;
  /** 出现时间窗 [起, 止)；止为 null 表示一直在。 */
  appear: [number, number | null][];
  /** 画布坐标下的左上角和宽高；宽高不知道时为 null。 */
  canvas: { x: number; y: number; width: number | null; height: number | null };
}

export interface CameraSegment {
  index: number;
  kind: "hold" | "move";
  from: number;
  to: number;
}

export interface ZigAction {
  action: string;
  facing: string;
  from: number;
  to: number;
}

export interface ContextIndex {
  version: 1;
  fps: number;
  duration: number;
  frame: { width: number; height: number };
  stations: { id: string; title: string | null }[];
  elements: IndexElement[];
  camera: CameraSegment[];
  /** 每 step 秒一项：画面框住的画布范围 [x, y, width, height]。 */
  viewport: { step: number; rects: [number, number, number, number][] };
  zig: ZigAction[];
}

export interface FrameContext {
  station: string | null;
  camera: CameraSegment | null;
  zigAction: ZigAction | null;
  /** 那一刻在画面框里的元素，按出现时刻从晚到早，最多 40 个。 */
  visible: string[];
  /** visible 里 5 秒内刚出现的，最多 8 个。 */
  recent: { id: string; appearedAt: number; secondsAgo: number }[];
  /** 框选里大概是哪些（按元素左上角和已知宽高估的，是近似）；没有框选为 []。 */
  inRect: string[];
  /** recent 和 inRect 里每个元素在布局数据里的位置。 */
  elementPaths: Record<string, string>;
}

const MAX_VISIBLE = 40;
const MAX_RECENT = 8;
const RECENT_SECONDS = 5;

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null && !Array.isArray(v);
const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);
const isStr = (v: unknown): v is string => typeof v === "string";
const orNull = (v: unknown, ok: (v: unknown) => boolean) => v === null || ok(v);
const listOf = (v: unknown, ok: (item: Record<string, unknown>) => boolean) => Array.isArray(v) && v.every((x) => isObj(x) && ok(x));

/** 检查 version 和必需字段；不合格返回原因，合格返回 null。 */
export function contextIndexProblem(v: unknown): string | null {
  if (!isObj(v)) return "内容必须是 JSON 对象";
  if (v.version !== 1) return "version 必须是 1";
  if (!isNum(v.fps) || v.fps <= 0) return "fps 必须是大于 0 的数";
  if (!isNum(v.duration) || v.duration <= 0) return "duration 必须是大于 0 的数";
  if (!isObj(v.frame) || !isNum(v.frame.width) || !isNum(v.frame.height)) return "frame 必须是 {width, height}";
  if (!listOf(v.stations, (s) => isStr(s.id))) return "stations 必须是 [{id, title}]";
  const element = (e: Record<string, unknown>) =>
    isStr(e.id) &&
    orNull(e.station, isStr) &&
    isStr(e.path) &&
    Array.isArray(e.appear) &&
    e.appear.every((w) => Array.isArray(w) && isNum(w[0]) && orNull(w[1], isNum)) &&
    isObj(e.canvas) &&
    isNum(e.canvas.x) &&
    isNum(e.canvas.y) &&
    orNull(e.canvas.width, isNum) &&
    orNull(e.canvas.height, isNum);
  if (!listOf(v.elements, element)) return "elements 必须是 [{id, station, path, appear, canvas}]";
  if (!listOf(v.camera, (c) => isNum(c.index) && (c.kind === "hold" || c.kind === "move") && isNum(c.from) && isNum(c.to)))
    return "camera 必须是 [{index, kind: hold|move, from, to}]";
  const vp = v.viewport;
  const rect = (r: unknown) => Array.isArray(r) && r.length === 4 && r.every(isNum);
  if (!isObj(vp) || !isNum(vp.step) || vp.step <= 0 || !Array.isArray(vp.rects) || vp.rects.length === 0 || !vp.rects.every(rect))
    return "viewport 必须是 {step, rects: [[x, y, width, height], …]}，且至少一项";
  if (!listOf(v.zig, (a) => isStr(a.action) && isStr(a.facing) && isNum(a.from) && isNum(a.to))) return "zig 必须是 [{action, facing, from, to}]";
  return null;
}

interface Area {
  x: number;
  y: number;
  width: number;
  height: number;
}

/** 元素在不在这块画布范围里：宽高都知道时看矩形是否相交，否则看左上角是否落在其内。 */
function touches({ x, y, width, height }: IndexElement["canvas"], area: Area): boolean {
  if (width !== null && height !== null) return x < area.x + area.width && x + width > area.x && y < area.y + area.height && y + height > area.y;
  return x >= area.x && x <= area.x + area.width && y >= area.y && y <= area.y + area.height;
}

const round = (n: number) => Math.round(n * 1000) / 1000;

/** 某一时刻（秒）的画面上下文；rect 是框选，占画面宽高的 0–1 比例。 */
export function frameContext(index: ContextIndex, seconds: number, rect: { x: number; y: number; w: number; h: number } | null): FrameContext {
  const { step, rects } = index.viewport;
  const [x, y, width, height] = rects[Math.min(rects.length - 1, Math.max(0, Math.round(seconds / step)))];
  const view = { x, y, width, height };

  const shown = index.elements
    .flatMap((element) => {
      const window = element.appear.find(([from, to]) => seconds >= from && (to === null || seconds < to));
      return window && touches(element.canvas, view) ? [{ element, appearedAt: window[0] }] : [];
    })
    .sort((a, b) => b.appearedAt - a.appearedAt)
    .slice(0, MAX_VISIBLE);

  // 一样多时取先出现在 visible 里的（最近出现的元素所在的站点）：Map 保持插入顺序，排序是稳定的
  const counts = new Map<string, number>();
  for (const { element } of shown) if (element.station !== null) counts.set(element.station, (counts.get(element.station) ?? 0) + 1);
  const station = [...counts].sort((a, b) => b[1] - a[1])[0]?.[0] ?? null;

  const recent = shown.filter((s) => seconds - s.appearedAt <= RECENT_SECONDS).slice(0, MAX_RECENT);
  const picked = rect && { x: x + rect.x * width, y: y + rect.y * height, width: rect.w * width, height: rect.h * height };
  const inRect = picked ? shown.filter((s) => touches(s.element.canvas, picked)) : [];

  const last = seconds >= index.duration ? index.camera.at(-1) : undefined;
  return {
    station,
    camera: index.camera.find((c) => seconds >= c.from && seconds < c.to) ?? last ?? null,
    zigAction: index.zig.find((a) => seconds >= a.from && seconds < a.to) ?? null,
    visible: shown.map((s) => s.element.id),
    recent: recent.map((s) => ({ id: s.element.id, appearedAt: s.appearedAt, secondsAgo: round(seconds - s.appearedAt) })),
    inRect: inRect.map((s) => s.element.id),
    elementPaths: Object.fromEntries([...recent, ...inRect].map((s) => [s.element.id, s.element.path])),
  };
}
