// 源数据 + 逐词时间表 → layout.json、route.json（数据进、数据出）。words.json 是正本，这里只读。
import {validateEpisode} from "../../../src/contract/validate";
import {round6} from "./expr";
import {type EventDef, ResolveError, type TimeValue, createResolver} from "./resolve";
import {type Slot, childElements, elementTimes, layoutSourceSchema, routeSourceSchema, routeTimes, topElements} from "./source-schema";
import {type WordsJson, pairWords} from "./words";

export const LAYOUT_SRC = "layout.src.json";
export const ROUTE_SRC = "route.src.json";

export type Source = {layout: any; route: any; script: string};
export type CompileProblem = {where: string; message: string};
export type Compiled =
  | {ok: true; layout: any; route: any; words: WordsJson; warnings: string[]}
  | {ok: false; problems: CompileProblem[]; warnings: string[]};

const roundNumbers = (v: any): any => {
  if (typeof v === "number") return round6(v);
  if (Array.isArray(v)) return v.map(roundNumbers);
  if (v && typeof v === "object") return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, roundNumbers(x)]));
  return v;
};

const label = (file: string, path: string, id?: unknown) => `${file} › ${path}${typeof id === "string" ? `（元素 ${id}）` : ""}`;

/**
 * validate：用底座的校验查编译产物（默认查）。平移自测时路线不跟着动，产物本来就不成立，关掉。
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

  if (problems.length) return {ok: false, problems, warnings: table.warnings};
  const out = {layout: roundNumbers(layout), route: roundNumbers(route)};

  if (validate) {
    const r = validateEpisode({layout: out.layout, route: out.route, words});
    if (!r.ok) {
      const names: Record<string, string> = {"layout.json": LAYOUT_SRC, "route.json": ROUTE_SRC};
      return {
        ok: false,
        problems: r.problems.map((p) => ({where: label(names[p.file] ?? p.file, p.path), message: `编译产物不合法：${p.message}`})),
        warnings: table.warnings,
      };
    }
  }
  return {ok: true, ...out, words, warnings: table.warnings};
};
