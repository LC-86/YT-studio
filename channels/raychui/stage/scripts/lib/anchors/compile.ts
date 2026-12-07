// 源数据 + 逐词时间表 → layout.json、route.json（数据进、数据出）。words.json 是正本，这里只读。
import {validateEpisode} from "../../../src/contract/validate";
import {type Collision, type Segment, type SegmentTime, collisionText, expandSegments, holdWarnings, idleWaits, moveDuration} from "./camera-segments";
import {round6} from "./expr";
import {routeConflicts, walkSpeedWarnings} from "./route-checks";
import {type EventDef, ResolveError, type TimeValue, createResolver} from "./resolve";
import {type Slot, childElements, elementTimes, layoutSourceSchema, routeSourceSchema, routeTimes, topElements} from "./source-schema";
import {type WordsJson, pairWords} from "./words";

export const LAYOUT_SRC = "layout.src.json";
export const ROUTE_SRC = "route.src.json";

export type Source = {layout: any; route: any; script: string};
export type CompileProblem = {where: string; message: string};
export type Compiled =
  | {
      ok: true;
      layout: any;
      route: any;
      words: WordsJson;
      warnings: string[];
      /** 路线里互相撞上的时间；validate 开着时有冲突就不会走到这里 */
      conflicts: string[];
      /** 源里的镜头是段表时：每段起止和相撞的运动段 */
      camera?: {segments: SegmentTime[]; collisions: Collision[]};
      /** 只作提醒：规则 11「空白等待」候选 */
      reminders: string[];
      /** 事件的时刻（元素 id、动作 id 等） */
      eventTime: (name: string) => number;
    }
  | {ok: false; problems: CompileProblem[]; warnings: string[]; collisions?: Collision[]};

const roundNumbers = (v: any): any => {
  if (typeof v === "number") return round6(v);
  if (Array.isArray(v)) return v.map(roundNumbers);
  if (v && typeof v === "object") return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, roundNumbers(x)]));
  return v;
};

const label = (file: string, path: string, id?: unknown) => `${file} › ${path}${typeof id === "string" ? `（元素 ${id}）` : ""}`;

/**
 * validate：动作、路径、道具有冲突或产物过不了底座校验就算失败（默认）。自测时镜头不跟着动，产物本来就不成立，
 * 关掉后冲突只列在 conflicts 里。
 * 抛出 WordCountError 表示配音稿和时间表词数不等。
 */
export const compile = (source: Source, words: WordsJson, {validate = true} = {}): Compiled => {
  const table = pairWords(source.script, words);
  const problems: CompileProblem[] = [];

  for (const [file, schema, data] of [
    [LAYOUT_SRC, layoutSourceSchema, source.layout],
    [ROUTE_SRC, routeSourceSchema, source.route],
  ] as const) {
    const r = schema.safeParse(data);
    if (!r.success) for (const i of r.error.issues) problems.push({where: label(file, i.path.join(".")), message: i.message});
  }
  if (problems.length) return {ok: false, problems, warnings: table.warnings};

  const layout = structuredClone(source.layout);
  const route = structuredClone(source.route);

  // 事件：写了 at 的元素 id，和路线顶层的 events
  const events = new Map<string, EventDef[]>();
  const define = (name: string, def: EventDef) => events.set(name, [...(events.get(name) ?? []), def]);
  const collect = ({el, path}: {el: any; path: string}) => {
    if (el.at !== undefined && typeof el.id === "string") define(el.id, {at: el.at, where: label(LAYOUT_SRC, `${path}.at`, el.id)});
    childElements(el, path).forEach(collect);
  };
  topElements(layout).forEach(collect);
  for (const [name, at] of Object.entries<TimeValue>(route.events ?? {})) define(name, {at, where: label(ROUTE_SRC, `events.${name}`)});
  const actions: any[] = route.zig.actions ?? [];
  const items: Array<[string, any[], (item: any, i: number) => {at: TimeValue; end?: TimeValue}]> = [
    ["zig.actions", actions, (a, i) => ({at: a.start, end: i === actions.length - 1 ? a.end : actions[i + 1].start})],
    ["zig.path", route.zig.path ?? [], (k) => ({at: k.t})],
    ["zig.holds", route.zig.holds ?? [], (h) => ({at: h.start, end: h.end})],
    ["sfx", route.sfx ?? [], (s) => ({at: s.at})],
  ];
  /** 编译产物里用事件名指认动作、路径点和道具 */
  const ids = new Map<string, Array<string | undefined>>();
  for (const [path, list, times] of items) {
    ids.set(path, list.map((item) => item.id));
    list.forEach((item, i) => {
      if (item.id !== undefined) define(item.id, {...times(item, i), where: label(ROUTE_SRC, `${path}[${i}]`)});
    });
  }

  // 镜头段：运动段的结束 = 开始 + 采样时长；停留段从上一段结束到下一个运动段开始。内部名字供首尾互相引用
  const segments: Segment[] = route.camera.segments ?? [];
  const internal = (i: number) => `camera#${i}`;
  segments.forEach((s, i) => {
    const where = label(ROUTE_SRC, `camera.segments[${i}]`);
    const next = segments.findIndex((x, j) => j > i && x.kind === "move");
    const def =
      s.kind === "move"
        ? {at: s.start, end: `@${internal(i)}+${round6(moveDuration(s))}`}
        : {at: i === 0 ? 0 : `@${internal(i - 1)}.end`, end: next < 0 ? route.duration : `@${internal(next)}`};
    define(internal(i), {...def, where});
    if (s.id !== undefined) define(s.id, {at: `@${internal(i)}`, end: `@${internal(i)}.end`, where});
  });

  const resolver = createResolver(table, events);
  const attempt = (v: TimeValue, where: string): number | null => {
    try {
      return resolver.value(v);
    } catch (err) {
      problems.push({where, message: (err as Error).message});
      return null;
    }
  };

  /** base：所在元素的 at（null = 数字就是绝对秒） */
  const set = (slot: Slot, base: number | null, where: string) => {
    const v = slot.holder[slot.key];
    if (typeof v === "number") slot.holder[slot.key] = round6((base ?? 0) + v);
    else if (typeof v === "string") {
      const t = attempt(v, where);
      if (t !== null) slot.holder[slot.key] = round6(t);
    }
  };

  const walk = ({el, path}: {el: any; path: string}, inherited: number | null | "broken") => {
    let base = inherited;
    if (el.at !== undefined) {
      const t = attempt(el.at, label(LAYOUT_SRC, `${path}.at`, el.id));
      base = t === null ? "broken" : round6(t);
      delete el.at;
    }
    elementTimes(el, path, (slot) => {
      // at 求不出来时，相对它的数字不再逐个报错；字符串表达式照常查
      if (base === "broken" && typeof slot.holder[slot.key] === "number") return;
      set(slot, base === "broken" ? null : base, label(LAYOUT_SRC, slot.path, el.id));
    });
    childElements(el, path).forEach((c) => walk(c, base));
  };
  topElements(layout).forEach((e) => walk(e, null));

  // 没人引用的具名事件也要求得出来
  for (const [name, at] of Object.entries<TimeValue>(route.events ?? {})) {
    try {
      resolver.value(at);
    } catch (err) {
      // 引用别的事件失败的，被引用处已经报过
      if (!(err instanceof ResolveError && err.upstream)) problems.push({where: label(ROUTE_SRC, `events.${name}`), message: (err as Error).message});
    }
  }
  delete route.events;
  routeTimes(route, (slot) => set(slot, null, label(ROUTE_SRC, slot.path)));
  // 动作首尾相接；id 只在源数据里有
  actions.forEach((a, i) => {
    if (i < actions.length - 1) a.end = actions[i + 1].start;
  });
  for (const [, list] of items) for (const item of list) delete item.id;

  if (problems.length) return {ok: false, problems, warnings: table.warnings};
  const expanded = route.camera.segments ? expandSegments(route.camera.segments, route.duration) : undefined;
  if (expanded) route.camera = {keys: expanded.keys};
  const out = {layout: roundNumbers(layout), route: roundNumbers(route)};

  const conflicts = routeConflicts(out.route, ids);
  const warnings = [...table.warnings, ...walkSpeedWarnings(out.route, ids)];
  let reminders: string[] = [];
  if (expanded) {
    const frameHeight = out.route.frame?.height;
    warnings.push(...expanded.gaps, ...holdWarnings(expanded.times, frameHeight));
    reminders = idleWaits(expanded.times, table.words, [...(out.route.zig.actions ?? []), ...(out.route.front?.actions ?? [])]);
  }
  const collisions = expanded?.collisions ?? [];

  if (validate) {
    const clashes = [...conflicts, ...collisions.map(collisionText)];
    if (clashes.length) return {ok: false, problems: clashes.map((message) => ({where: ROUTE_SRC, message})), warnings, collisions};
    const r = validateEpisode({layout: out.layout, route: out.route, words});
    if (!r.ok) {
      const names: Record<string, string> = {"layout.json": LAYOUT_SRC, "route.json": ROUTE_SRC};
      return {
        ok: false,
        problems: r.problems.map((p) => ({where: label(names[p.file] ?? p.file, p.path), message: `编译产物不合法：${p.message}`})),
        warnings,
      };
    }
  }
  const camera = expanded && {segments: expanded.times, collisions};
  return {ok: true, ...out, words, warnings, conflicts, camera, reminders, eventTime: (name) => resolver.event(name, false)};
};
