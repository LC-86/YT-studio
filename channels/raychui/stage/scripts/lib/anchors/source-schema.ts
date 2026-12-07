// 源数据的格式，以及“哪些位置是时间”。
//
// layout.src.json、route.src.json 与原格式同形状，区别只有：时间位置允许写字符串表达式；布局元素允许 at；
// 路线顶层允许 events。这里只查这些多出来的写法；其余结构由底座自己的校验查编译产物（src/contract/），
// 两边路径一一对应，不在这里抄一份格式。
//
// 时间位置按 docs/data-format.md 和部件参数逐项列出，不按键名猜（弹簧的 from/to 是值、over 下的 keys[].t 是进度）。
import {z} from "zod";

const timeValue = z.union([z.number(), z.string()]);

const sourceElement: z.ZodType = z.lazy(() =>
  z.looseObject({
    at: timeValue.optional(),
    children: z.array(sourceElement).optional(),
    params: z
      .looseObject({
        children: z.array(sourceElement).optional(),
        before: z.array(sourceElement).optional(),
        tapes: z.array(sourceElement).optional(),
      })
      .optional(),
  }),
);

const group = z.looseObject({elements: z.array(sourceElement)});

export const layoutSourceSchema = z.looseObject({decor: z.array(group).optional(), stations: z.array(group)});

const eventName = z.string().regex(/^\S+$/, "事件名不能含空格");
/** zig.actions、zig.path、zig.holds、sfx 的项可写 id 成为事件 */
const named = z.looseObject({id: eventName.optional()});

/** 源里的动作不写 end（= 下一个的开始），只有最后一个写 */
const actions = z.array(z.looseObject({id: eventName.optional(), end: timeValue.optional()})).superRefine((list, ctx) => {
  list.forEach((a, i) => {
    const last = i === list.length - 1;
    if (last && a.end === undefined) ctx.addIssue({code: "custom", path: [i, "end"], message: "最后一个动作要写 end"});
    if (!last && a.end !== undefined) ctx.addIssue({code: "custom", path: [i, "end"], message: "动作不写 end（结束 = 下一个动作的开始），只有最后一个写"});
  });
});

/** 镜头段表。samples、drift 里只有数字（和缓动名），运动段内部放不进可伸缩的点 */
const point = z.union([
  z.tuple([z.number(), z.number(), z.number(), z.number()]),
  z.tuple([z.number(), z.number(), z.number(), z.number(), z.enum(["linear", "cubic"])]),
]);
const segment = z.discriminatedUnion("kind", [
  z.strictObject({
    id: eventName.optional(),
    kind: z.literal("move"),
    start: timeValue,
    samples: z
      .array(point)
      .min(1)
      .refine((s) => s[0][0] === 0 && s.every((p, i) => i === 0 || p[0] - s[i - 1][0] > 1e-6), "采样的秒数要从 0 开始、严格递增"),
  }),
  z.strictObject({
    id: eventName.optional(),
    kind: z.literal("hold"),
    drift: z
      .array(point)
      .min(1)
      .refine((d) => d.every((p, i) => p[0] >= 0 && p[0] <= 1 && (i === 0 || p[0] >= d[i - 1][0])), "进度要在 0–1 之间、从小到大"),
  }),
]);
const camera = z
  .looseObject({keys: z.array(z.unknown()).optional(), segments: z.array(segment).min(1).optional()})
  .refine((c) => (c.keys === undefined) !== (c.segments === undefined), "camera 要写 keys 或 segments，二选一");

export const routeSourceSchema = z.looseObject({
  camera,
  events: z.record(eventName, timeValue).optional(),
  zig: z.looseObject({actions: actions.optional(), path: z.array(named).optional(), holds: z.array(named).optional()}),
  sfx: z.array(named).optional(),
});

// ---------- 时间位置 ----------

export type Slot = {
  holder: Record<string, any>;
  key: string;
  path: string;
  /** 阶梯写法 steps 的第一项 */
  firstStep?: boolean;
};
export type Visit = (slot: Slot) => void;

const isObject = (v: unknown): v is Record<string, any> => typeof v === "object" && v !== null && !Array.isArray(v);

const field = (holder: unknown, key: string, path: string, visit: Visit, firstStep?: boolean) => {
  if (isObject(holder) && holder[key] !== undefined) visit({holder, key, path: `${path}.${key}`, ...(firstStep ? {firstStep} : {})});
};

const each = (list: unknown, path: string, fn: (item: any, path: string, i: number) => void) => {
  if (Array.isArray(list)) list.forEach((item, i) => fn(item, `${path}[${i}]`, i));
};

/** 动画轨道（以及 background、src 的 {steps}） */
const trackTimes = (track: unknown, path: string, visit: Visit) => {
  if (!isObject(track)) return;
  if (track.over) {
    field(track.over, "start", `${path}.over`, visit);
    field(track.over, "end", `${path}.over`, visit);
  } else each(track.keys, `${path}.keys`, (k, p) => field(k, "t", p, visit));
  field(track.spring, "start", `${path}.spring`, visit);
  each(track.steps, `${path}.steps`, (s, p, i) => field(s, "t", p, visit, i === 0));
  if (isObject(track.wave)) {
    field(track.wave, "from", `${path}.wave`, visit);
    field(track.wave, "to", `${path}.wave`, visit);
    each(track.wave.amp?.keys, `${path}.wave.amp.keys`, (k, p) => field(k, "t", p, visit));
  }
};

const ELEMENT_TRACKS = ["x", "y", "opacity", "rotate", "scale", "translateX", "translateY", "wipe", "background", "src"];

/** 一个元素自己的时间位置（不含子元素） */
export const elementTimes = (el: Record<string, any>, path: string, visit: Visit) => {
  each(el.show, `${path}.show`, (w, p) => {
    field(w, "from", p, visit);
    field(w, "to", p, visit);
  });
  for (const name of ELEMENT_TRACKS) trackTimes(el[name], `${path}.${name}`, visit);
  each(el.paths, `${path}.paths`, (line, p) => {
    trackTimes(line.draw, `${p}.draw`, visit);
    trackTimes(line.opacity, `${p}.opacity`, visit);
  });
  field(el.clock, "start", `${path}.clock`, visit);
  field(el.clock, "end", `${path}.clock`, visit);
  if (el.type === "part" && isObject(el.params)) {
    trackTimes(el.params.src, `${path}.params.src`, visit);
    field(el.params.clip, "start", `${path}.params.clip`, visit);
    field(el.params.clip, "end", `${path}.params.clip`, visit);
  }
};

export const childElements = (el: Record<string, any>, path: string): Array<{el: Record<string, any>; path: string}> => {
  const out: Array<{el: Record<string, any>; path: string}> = [];
  const add = (list: unknown, p: string) => each(list, p, (child, cp) => out.push({el: child, path: cp}));
  add(el.children, `${path}.children`);
  for (const name of ["before", "tapes", "children"]) add(el.params?.[name], `${path}.params.${name}`);
  return out;
};

export const topElements = (layout: Record<string, any>): Array<{el: Record<string, any>; path: string}> =>
  ["decor", "stations"].flatMap((section) =>
    (layout[section] ?? []).flatMap((g: any, i: number) =>
      g.elements.map((el: any, j: number) => ({el, path: `${section}[${i}].elements[${j}]`})),
    ),
  );

export const layoutTimes = (layout: Record<string, any>, visit: Visit) => {
  const walk = ({el, path}: {el: Record<string, any>; path: string}) => {
    elementTimes(el, path, visit);
    childElements(el, path).forEach(walk);
  };
  topElements(layout).forEach(walk);
};

export const routeTimes = (route: Record<string, any>, visit: Visit) => {
  const top = (key: string) => {
    if (route[key] !== undefined) visit({holder: route, key, path: key});
  };
  const list = (items: unknown, path: string, keys: string[]) => each(items, path, (item, p) => keys.forEach((k) => field(item, k, p, visit)));
  top("duration");
  list(route.camera?.keys, "camera.keys", ["t"]);
  list(route.camera?.segments, "camera.segments", ["start"]);
  list(route.zig?.path, "zig.path", ["t"]);
  list(route.zig?.actions, "zig.actions", ["start", "end"]);
  list(route.zig?.holds, "zig.holds", ["start", "end", "until", "from"]);
  each(route.zig?.holds, "zig.holds", (h, p) => trackTimes(h.rotate, `${p}.rotate`, visit));
  list(route.front?.actions, "front.actions", ["start", "end"]);
  list(route.front?.keys, "front.keys", ["t"]);
  field(route.front?.backdrop, "from", "front.backdrop", visit);
  field(route.front?.backdrop, "to", "front.backdrop", visit);
  field(route.front?.buttons, "from", "front.buttons", visit);
  field(route.front?.buttons, "to", "front.buttons", visit);
  list(route.front?.buttons?.items, "front.buttons.items", ["at"]);
  list(route.audio, "audio", ["at", "end"]);
  list(route.sfx, "sfx", ["at"]);
};
