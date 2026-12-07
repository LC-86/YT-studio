// 从现有 route.json 生成源数据（迁移）：时间挂到词或事件上，镜头切成段表（lift-camera.ts）。
// 每类对象的基准按固定顺序挑，命中即用。
//
// 两条贯穿全部规则的限制：
//   不晚于第一个词的时间（0 秒起点）写死成 "=秒数"，不跟配音走；
//   钉死的事件不能给别人当基准（否则挂在上面的时间跟着钉死），落到下一条规则。
import {round6} from "./expr";
import {type UnfollowedMove, liftCamera} from "./lift-camera";
import {type Appearance, offsetText, wordRef} from "./lift-layout";
import {type AnchorWord, type WordTable} from "./words";

/** 这么近的词头优先于更近的词尾；写成词而离最近词边界超过它的列进报告 */
const NEAR = 0.6;
/** 动作结束后这么久以内出现的元素算它触发的 */
const TRIGGER_AFTER = 0.5;
/** 道具起止离动作边界这么近时挂边界 */
const HOLD_EDGE = 0.3;
/** 音效离元素出现或触发动作开始这么近时挂上去 */
const SFX_NEAR = 0.5;
const EPS = 1e-6;

export const TRIGGERS = new Set(["slap", "point", "present", "push"]);

export type FarRouteAnchor = {path: string; time: number; distance: number};

const pad = (prefix: string, i: number) => `${prefix}${String(i).padStart(3, "0")}`;
const ref = (name: string, offset: number) => `@${name}${offsetText(round6(offset))}`;
const nearest = <T>(list: T[], distance: (x: T) => number): T | undefined =>
  list.reduce<T | undefined>((best, x) => (best === undefined || distance(x) < distance(best) - 1e-9 ? x : best), undefined);

/** 时刻 → 词引用：NEAR 以内取最近的词头，否则最近的词边界 */
const wordAnchor = (table: WordTable, t: number) => {
  const edges = table.words.flatMap((w) => [
    {w, tail: false, at: w.start},
    {w, tail: true, at: w.end},
  ]);
  const d = (e: {at: number}) => Math.abs(e.at - t);
  const any = nearest(edges, d);
  if (!any) throw new Error("words.json 里没有词，无法绑定时间");
  const pick: {w: AnchorWord; tail: boolean; at: number} = nearest(edges.filter((e) => !e.tail && d(e) <= NEAR + 1e-9), d) ?? any;
  return {expr: `${wordRef(pick.w, pick.tail)}${offsetText(round6(t - pick.at))}`, distance: round6(d(any))};
};

export type LiftedCamera = {counts: Record<string, number>; unfollowed: UnfollowedMove[]};

export const liftRoute = (
  route: any,
  table: WordTable,
  appearances: Appearance[],
): {route: any; far: FarRouteAnchor[]; camera: LiftedCamera} => {
  const out = structuredClone(route);
  const far: FarRouteAnchor[] = [];
  const firstWord = Math.min(...table.words.map((w) => w.start));
  const fixed = (t: number) => t <= firstWord + EPS;
  const abs = (t: number) => `=${round6(t)}`;
  const word = (t: number, path: string): string => {
    if (fixed(t)) return abs(t);
    const a = wordAnchor(table, t);
    if (a.distance > NEAR) far.push({path, time: t, distance: a.distance});
    return a.expr;
  };
  /** 事件名 → 它自己是不是钉死的 */
  const pinned = new Set<string>();
  const anchor = (name: string, expr: string) => {
    if (expr.startsWith("=")) pinned.add(name);
    return expr;
  };

  const outroStart: number | undefined = route.front?.actions[0].start;
  const inOutro = (t: number) => outroStart !== undefined && t >= outroStart - EPS;
  const outro = (t: number) => ref("outro", t - outroStart!);
  /** 结束语之后的跟结束语，其余按词 */
  const outroOrWord = (t: number, path: string) => (inOutro(t) ? outro(t) : word(t, path));
  if (outroStart !== undefined) {
    const last = [...table.segments.keys()].filter((s) => s !== "OUTRO").pop()!;
    const segment = table.segments.get(last)!;
    const events = {outro: `${last}:$${offsetText(round6(outroStart - segment[segment.length - 1].end))}`};
    out.events = {...out.events, ...events};
    for (const f of [...out.front.actions, ...out.front.keys]) {
      for (const k of ["start", "end", "t"]) if (f[k] !== undefined) f[k] = outro(f[k]);
    }
    for (const part of [out.front.backdrop, out.front.buttons]) {
      if (part) {
        part.from = outro(part.from);
        part.to = outro(part.to);
      }
    }
    for (const item of out.front.buttons?.items ?? []) item.at = outro(item.at);
  }

  // ---------- 路径关键帧 ----------
  // 运动段时长不变：起点和中间点都写成“下一个点减原时长”，整段移动的时长和形状不随配音变
  const path: any[] = route.zig.path;
  const same = (a: any, b: any) => a.x === b.x && a.y === b.y;
  const arrives = path.map((k, i) => i > 0 && !same(k, path[i - 1]));
  const departs = path.map((k, i) => i < path.length - 1 && !same(k, path[i + 1]));
  const pathId = path.map((_, i) => pad("k", i));
  const pathExpr: Array<string | undefined> = path.map(() => undefined);
  const setPath = (i: number, expr: string) => (pathExpr[i] = anchor(pathId[i], expr));
  path.forEach((k, i) => {
    if (fixed(k.t)) setPath(i, abs(k.t));
    // 连续移动（中间不停）只把终点挂到词上
    else if (arrives[i] && !departs[i]) setPath(i, outroOrWord(k.t, `zig.path[${i}].t`));
  });
  path.forEach((k, i) => {
    if (pathExpr[i] === undefined && departs[i]) setPath(i, ref(pathId[i + 1], k.t - path[i + 1].t));
  });
  path.forEach((k, i) => {
    if (pathExpr[i] !== undefined) return;
    const next = [i - 1, i + 1].find((j) => (arrives[j] || departs[j]) && !pinned.has(pathId[j]));
    setPath(i, next === undefined ? outroOrWord(k.t, `zig.path[${i}].t`) : ref(pathId[next], k.t - path[next].t));
  });
  out.zig.path = path.map((k, i) => ({id: pathId[i], ...k, t: pathExpr[i]}));

  // ---------- 动作 ----------
  const actions: any[] = route.zig.actions;
  const actionId = actions.map((_, i) => pad("a", i));
  const stationElements = appearances.filter((a) => a.station).sort((a, b) => a.time - b.time);
  const actionExpr = (a: any, i: number): string => {
    if (fixed(a.start)) return abs(a.start);
    if (inOutro(a.start)) return outro(a.start);
    if (a.action === "walk") {
      const from = nearest(
        path.map((_, j) => j).filter((j) => departs[j] && !pinned.has(pathId[j])),
        (j) => Math.abs(path[j].t - a.start),
      );
      if (from !== undefined && Math.abs(path[from].t - a.start) <= NEAR) return ref(pathId[from], a.start - path[from].t);
    }
    if (TRIGGERS.has(a.action)) {
      const shown = stationElements.find((e) => e.time >= a.start - EPS && e.time <= a.end + TRIGGER_AFTER + EPS);
      if (shown) return ref(shown.id, a.start - shown.time);
    }
    const prev = actions[i - 1];
    if (prev && (prev.action === "walk" || TRIGGERS.has(prev.action)) && !pinned.has(actionId[i - 1])) {
      return ref(actionId[i - 1], a.start - prev.start);
    }
    return word(a.start, `zig.actions[${i}].start`);
  };
  const starts = actions.map((a, i) => anchor(actionId[i], actionExpr(a, i)));
  out.zig.actions = actions.map((a, i) => ({
    id: actionId[i],
    action: a.action,
    facing: a.facing,
    start: starts[i],
    ...(i === actions.length - 1 ? {end: outroOrWord(a.end, `zig.actions[${i}].end`)} : {}),
  }));

  // ---------- 道具 ----------
  /** 能当基准的动作边界：每个动作的开始，加最后一个的结束 */
  const edges = actions.map((a, i) => ({name: actionId[i], at: a.start as number, pinned: pinned.has(actionId[i])}));
  const tail = actions[actions.length - 1];
  edges.push({name: `${actionId[actions.length - 1]}.end`, at: tail.end, pinned: fixed(tail.end)});
  const onAction = (t: number): {name: string; at: number} | undefined => {
    const edge = nearest(
      edges.filter((e) => !e.pinned && Math.abs(e.at - t) <= HOLD_EDGE + EPS),
      (e) => Math.abs(e.at - t),
    );
    if (edge) return edge;
    const i = actions.findIndex((a) => t >= a.start - EPS && t < a.end);
    return i < 0 || edges[i].pinned ? undefined : edges[i];
  };
  out.zig.holds = (route.zig.holds ?? []).map((h: any, i: number) => {
    const id = pad("h", i);
    const where = `zig.holds[${i}]`;
    const held = (t: number, key: string, on = onAction(t)) => (fixed(t) || !on ? word(t, `${where}.${key}`) : ref(on.name, t - on.at));
    const start = anchor(id, held(h.start, "start"));
    const next: any = {id, ...structuredClone(h), start, end: held(h.end, "end")};
    if (h.until !== undefined) next.until = held(h.until, "until", onAction(h.end));
    // 道具上的转角关键帧跟着道具自己走
    for (const k of next.rotate?.keys ?? next.rotate?.steps ?? []) {
      k.t = fixed(k.t) || pinned.has(id) ? word(k.t, `${where}.rotate`) : ref(id, k.t - h.start);
    }
    return next;
  });
  if (!route.zig.holds) delete out.zig.holds;

  // ---------- 音效、音轨、片长 ----------
  const elements = appearances.filter((a) => !fixed(a.time));
  const triggers = actions.map((a, i) => ({id: actionId[i], time: a.start as number, action: a.action})).filter((a) => TRIGGERS.has(a.action) && !pinned.has(a.id));
  out.sfx = (route.sfx ?? []).map((s: any, i: number) => {
    const id = pad("s", i);
    const d = (x: {time: number}) => Math.abs(x.time - s.at);
    const close = (list: Array<{id: string; time: number}>) => nearest(list.filter((x) => d(x) <= SFX_NEAR + EPS), d);
    let at: string;
    if (fixed(s.at)) at = abs(s.at);
    else if (inOutro(s.at)) at = outro(s.at);
    else {
      const on = close(elements) ?? close(triggers);
      at = on ? ref(on.id, s.at - on.time) : word(s.at, `sfx[${i}].at`);
    }
    return {id, ...s, at};
  });
  if (!route.sfx) delete out.sfx;
  (route.audio ?? []).forEach((a: any, i: number) => {
    for (const key of ["at", "end"]) {
      if (a[key] !== undefined) out.audio[i][key] = outroOrWord(a[key], `audio[${i}].${key}`);
    }
  });
  out.duration = outroOrWord(route.duration, "duration");

  // ---------- 镜头 ----------
  const camera = liftCamera(route.camera.keys, route.duration, route.frame?.height, {
    walks: path.flatMap((k, i) => (departs[i] && !pinned.has(pathId[i]) ? [{id: pathId[i], start: k.t, end: path[i + 1].t}] : [])),
    actions: actions.map((a, i) => ({id: actionId[i], action: a.action, start: a.start})).filter((a) => !pinned.has(a.id)),
    fixed,
    word,
  });
  out.camera = {...out.camera, segments: camera.segments};
  delete out.camera.keys;
  return {route: out, far, camera: {counts: camera.counts, unfollowed: camera.unfollowed}};
};
