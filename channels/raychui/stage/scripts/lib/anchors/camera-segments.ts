// 镜头段表：把 camera.keys 切成“运动段”和“停留段”，以及把段表展开回 camera.keys。
//   运动段 move：start 是时间表达式，samples 是相对 start 的采样，时长写死，里面没有任何可伸缩的点。
//   停留段 hold：从上一段结束到下一个运动段开始，时长的变化全由它吸收；drift 按进度 0–1 写。
import {sampleKeys} from "../../../src/anim";
import {round6} from "./expr";

export type Ease = "linear" | "cubic";
/** [相对运动段开始的秒（停留段：进度 0–1）, x, y, scale, 缓动（不写为 linear）] */
export type Point = [number, number, number, number] | [number, number, number, number, Ease];
export type MoveSegment<T = string | number> = {id?: string; kind: "move"; start: T; samples: Point[]};
export type HoldSegment = {id?: string; kind: "hold"; drift: Point[]};
export type Segment<T = string | number> = MoveSegment<T> | HoldSegment;
export type CameraKey = {t: number; x: number; y: number; scale: number; ease?: Ease};

/** 同 channels/raychui/checks/checkkit：60 fps 逐帧；平移阈值按 720 高定义，按画面高折算 */
const FPS = 60;
const STILL_PAN_SPEED = 30;
const STILL_ZOOM_SPEED = 0.02;
const DEFAULT_HEIGHT = 720;
/** 停留段短于它给警告 */
const SHORT_HOLD = 0.2;
const EPS = 1e-6;

export const panLimit = (frameHeight: number | undefined) => (STILL_PAN_SPEED * (frameHeight ?? DEFAULT_HEIGHT)) / DEFAULT_HEIGHT;

export const moveDuration = (s: {samples: Point[]}) => s.samples[s.samples.length - 1][0];

/** 逐帧取镜头（第 first 帧到第 last 帧，两头都含） */
const frames = (keys: CameraKey[], first: number, last: number) => {
  let i = 0;
  return Array.from({length: Math.max(0, last - first + 1)}, (_, n) => {
    const t = (first + n) / FPS;
    while (i < keys.length - 2 && t > keys[i + 1].t) i++;
    const pair = keys.slice(i, i + 2);
    const at = (field: "x" | "y" | "scale") => sampleKeys(pair.map((k) => ({t: k.t, v: k[field], ease: k.ease})), t);
    return {x: at("x"), y: at("y"), scale: at("scale")};
  });
};

/** 第 f 帧到第 f+1 帧的平移速度（画面像素/秒）和缩放速度（ln 比/秒） */
const frameSpeeds = (keys: CameraKey[], first: number, last: number) => {
  const c = frames(keys, first, last);
  return c.slice(1).map((b, f) => ({
    pan: Math.hypot(b.x - c[f].x, b.y - c[f].y) * b.scale * FPS,
    zoom: Math.abs(Math.log(b.scale / c[f].scale)) * FPS,
  }));
};

/** 切段：每个运动段在 keys 里的首尾下标。边界吸附到最近的原采样点；吸附后接上的两段并成一段。 */
export const motionSpans = (keys: CameraKey[], duration: number, frameHeight: number | undefined): Array<[number, number]> => {
  const limit = panLimit(frameHeight);
  const runs: Array<[number, number]> = [];
  frameSpeeds(keys, 0, Math.round(duration * FPS)).forEach(({pan, zoom}, f) => {
    if (pan < limit && zoom < STILL_ZOOM_SPEED) return;
    const last = runs[runs.length - 1];
    if (last && last[1] === f) last[1] = f + 1;
    else runs.push([f, f + 1]);
  });
  const nearestKey = (t: number) => {
    let lo = 0;
    let hi = keys.length - 1;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (keys[mid].t < t) lo = mid + 1;
      else hi = mid;
    }
    return lo > 0 && t - keys[lo - 1].t <= keys[lo].t - t ? lo - 1 : lo;
  };
  const spans: Array<[number, number]> = [];
  for (const [from, to] of runs) {
    const a = nearestKey(from / FPS);
    const b = nearestKey(to / FPS);
    if (b <= a) continue;
    const last = spans[spans.length - 1];
    if (last && a <= last[1]) last[1] = Math.max(last[1], b);
    else spans.push([a, b]);
  }
  return spans;
};

/** linear 省掉不写；全片第一个关键帧例外：它写没写 ease 要原样留住（见 expandSegments） */
const point = (first: number, k: CameraKey, opening: boolean): Point =>
  k.ease === "cubic" || (opening && k.ease) ? [first, k.x, k.y, k.scale, k.ease!] : [first, k.x, k.y, k.scale];

/** keys + 运动段下标 → 段表（段按出现顺序编号 c000…；startOf 给运动段的开始挑表达式） */
export const toSegments = (
  keys: CameraKey[],
  duration: number,
  spans: Array<[number, number]>,
  startOf: (id: string, start: number, end: number) => string,
): Segment[] => {
  const out: Segment[] = [];
  const id = () => `c${String(out.length).padStart(3, "0")}`;
  const hold = (from: number, to: number) => {
    if (to - from <= EPS) return;
    const drift = keys
      .filter((k) => k.t >= from - EPS && k.t <= to + EPS)
      .map((k) => point(Math.round(((k.t - from) / (to - from)) * 1e9) / 1e9, k, k === keys[0]));
    out.push({id: id(), kind: "hold", drift});
  };
  let cursor = 0;
  for (const [a, b] of spans) {
    hold(cursor, keys[a].t);
    const name = id();
    out.push({
      id: name,
      kind: "move",
      start: startOf(name, keys[a].t, keys[b].t),
      samples: keys.slice(a, b + 1).map((k) => point(round6(k.t - keys[a].t), k, k === keys[0])),
    });
    cursor = keys[b].t;
  }
  hold(cursor, duration);
  return out;
};

export type SegmentTime = {
  name: string;
  kind: "move" | "hold";
  start: number;
  end: number;
  /** 停留段自己的关键帧（绝对时间） */
  drift?: CameraKey[];
};
/** 两段运动撞在一起：前一段 first 还没完，后一段 second 就要开始（second 为 null：撞上片尾） */
export type Collision = {first: SegmentTime; second: SegmentTime | null; short: number};

const segmentName = (s: Segment<number>, i: number) => s.id ?? `camera.segments[${i}]`;

/** 段表（时间已求出）→ camera.keys，以及每段起止、相撞和空档 */
export const expandSegments = (segments: Segment<number>[], duration: number) => {
  const keys: Array<CameraKey & {move: boolean}> = [];
  const toKey = (t: number, p: Point): CameraKey => ({t: round6(t), x: p[1], y: p[2], scale: p[3], ...(p[4] ? {ease: p[4]} : {})});
  /** 段交界处的重复点只留一个；撞车时运动段的采样照样全部写出 */
  const push = (t: number, p: Point, move: boolean) => {
    const key = {...toKey(t, p), move};
    const last = keys[keys.length - 1];
    if (!last || Math.abs(key.t - last.t) > EPS) keys.push(key);
    else if (move && !last.move) keys[keys.length - 1] = key;
  };

  const times: SegmentTime[] = [];
  const collisions: Collision[] = [];
  const gaps: string[] = [];
  let cursor = 0;
  let lastMove: SegmentTime | undefined;
  segments.forEach((s, i) => {
    const name = segmentName(s, i);
    if (s.kind === "hold") {
      const next = segments.slice(i + 1).find((x): x is MoveSegment<number> => x.kind === "move");
      const end = next ? next.start : duration;
      const at = (p: Point) => cursor + p[0] * Math.max(0, end - cursor);
      times.push({name, kind: "hold", start: cursor, end: round6(end), drift: s.drift.map((p) => toKey(at(p), p))});
      for (const p of s.drift) push(at(p), p, false);
      cursor = round6(end);
      return;
    }
    const time: SegmentTime = {name, kind: "move", start: s.start, end: round6(s.start + moveDuration(s))};
    // 停留段已经把 cursor 带到这段的开始，缺多少要和前一个运动段的结束比
    const busy = lastMove?.end ?? 0;
    if (lastMove && time.start < busy - EPS) collisions.push({first: lastMove, second: time, short: round6(busy - time.start)});
    else if (time.start > cursor + EPS) gaps.push(`${name} 前面没有停留段，空出 ${round6(time.start - cursor)} 秒（第一段要从 0 开始）`);
    times.push(time);
    for (const p of s.samples) push(time.start + p[0], p, true);
    cursor = time.end;
    lastMove = time;
  });
  if (lastMove && lastMove.end > duration + EPS) collisions.push({first: lastMove, second: null, short: round6(lastMove.end - duration)});
  // 不写缓动就是 linear，产物里写明；第一个关键帧的缓动不起作用，源里没写就不补
  return {keys: keys.map(({move: _, ...k}, i) => (i === 0 || k.ease ? k : {...k, ease: "linear" as const})), times, collisions, gaps};
};

export const collisionText = (c: Collision) =>
  `运动相撞：${c.first.name}（${c.first.start}–${c.first.end} 秒）和 ${c.second ? `${c.second.name}（${c.second.start} 秒开始）` : "片尾"}，缺 ${c.short} 秒`;

/** 停留段的两项警告：太短；缓移在现在的时长下快到会被检查工具判成镜头移动 */
export const holdWarnings = (times: SegmentTime[], frameHeight: number | undefined): string[] => {
  const limit = panLimit(frameHeight);
  return times.flatMap((s) => {
    if (s.kind !== "hold") return [];
    const length = round6(s.end - s.start);
    if (length < 0) return [];
    const out: string[] = [];
    if (length < SHORT_HOLD) out.push(`停留段太短：${s.name} 只有 ${length} 秒（${s.start} 秒起）`);
    // 只看整帧落在停留段里的：跨交界的帧混着运动段
    const inside = frameSpeeds(s.drift!, Math.ceil((s.start - EPS) * FPS), Math.floor((s.end + EPS) * FPS));
    const pan = Math.max(0, ...inside.map((v) => v.pan));
    const zoom = Math.max(0, ...inside.map((v) => v.zoom));
    if (pan >= limit || zoom >= STILL_ZOOM_SPEED) {
      out.push(
        `缓移会被判成镜头移动：${s.name}（${s.start}–${s.end} 秒）最快平移 ${pan.toFixed(1)} 画面像素/秒（阈值 ${limit}）、缩放每秒 ${(zoom * 100).toFixed(2)}%（阈值 2%）`,
      );
    }
    return out;
  });
};

type Span = {start: number; end: number};
/** a 里去掉 b 盖住的部分 */
const subtract = (a: Span[], b: Span[]): Span[] => {
  const sorted = [...b].sort((x, y) => x.start - y.start);
  return a.flatMap((span) => {
    const out: Span[] = [];
    let from = span.start;
    for (const cut of sorted) {
      if (cut.end <= from || cut.start >= span.end) continue;
      if (cut.start > from) out.push({start: from, end: cut.start});
      from = Math.max(from, cut.end);
    }
    if (from < span.end) out.push({start: from, end: span.end});
    return out;
  });
};

/** 规则 11「空白等待」候选：镜头停着、没有口播词、小炸没有动作或只是 idle，连续超过 1.5 秒 */
export const idleWaits = (times: SegmentTime[], words: Span[], actions: Array<Span & {action: string}>): string[] => {
  const holds: Span[] = [];
  for (const s of times) {
    if (s.kind !== "hold" || s.end <= s.start) continue;
    const last = holds[holds.length - 1];
    if (last && s.start - last.end <= EPS) last.end = s.end;
    else holds.push({start: s.start, end: s.end});
  }
  const busy = [...words, ...actions.filter((a) => a.action !== "idle")];
  return subtract(holds, busy)
    .filter((s) => s.end - s.start > 1.5 + EPS)
    .map((s) => `${round6(s.start)}–${round6(s.end)} 秒（${(s.end - s.start).toFixed(2)} 秒）：镜头停着、没有口播、小炸没在做事`);
};
