// 生成 fixtures/previz-12 的占位布局与路线（测试数据，不是本期的正式 06）。
//   npx tsx fixtures/previz-12/generate.ts
// 站点 = 本期十二章（旁白时间表的章节），每个短段一个占位块，标签取旁白时间表的画面提示。
// 回访：P29 回到 G 的首页、P30 回到 H、P41–P42 回到 A 的第三页。
// 两排站点：上排 A–F 从左往右，下排 G–L 从右往左，下排错开半格，上下排之间的路也有横向位移。
import {readFileSync, writeFileSync} from "node:fs";
import path from "node:path";

const HERE = import.meta.dirname;
const TIMES = path.resolve(HERE, "旁白时间表.md");  // 第一期《旁白时间表》的副本（#14 收库时从期目录复制，期目录那份随中间件清理）

const sec = (s: string) => {
  const [m, rest] = s.split(":");
  return Math.round((Number(m) * 60 + Number(rest)) * 1000) / 1000;
};
const md = readFileSync(TIMES, "utf8");
const chapters = [...md.matchAll(/^\| ([A-L]) \| (.+?) \| (P\d+)–(P\d+) \| ([\d:.]+) \| ([\d:.]+) \|$/gm)].map((m) => ({
  id: m[1].toLowerCase(),
  name: m[2],
  first: m[3],
  last: m[4],
  start: sec(m[5]),
  end: sec(m[6]),
}));
const segments = [...md.matchAll(/^\| (P\d+) \| ([\d:.]+) \| ([\d:.]+) \| .+? \| (.+?) \|$/gm)].map((m) => ({
  id: m[1],
  start: sec(m[2]),
  end: sec(m[3]),
  hint: m[4].split(/[；;]/)[0],
}));
if (chapters.length !== 12 || segments.length !== 42) throw new Error(`旁白时间表读到 ${chapters.length} 章、${segments.length} 段`);
const DURATION = 620.8; // 最终整轨 10:20.732（#11 插入留白后的 full-final-paced.wav）

// ---------- 布局 ----------
const STATION = {width: 1600, height: 1000};
const regionOf = (i: number) =>
  i < 6 ? {x: 1000 + i * 1800, y: 200, ...STATION} : {x: 200 + (11 - i) * 1800, y: 1500, ...STATION};
const CANVAS = {width: 11800, height: 2700};
const SPOT = {x: 330, y: 820}; // 小炸脚底在站点里的位置
const VIEW = {x: 800, y: 600, scale: 0.66}; // 停在站点时的取景（相对站点）

// 每段在哪个站点讲：本章站点；回访段落回到首见的站点
const REVISIT: Record<string, {station: string; note: string}> = {
  P29: {station: "g", note: "回访：首页（首见于 P23）"},
  P30: {station: "h", note: "回到 H 揭晓季报用途"},
  P41: {station: "a", note: "回访：第三页（首见于 P01）"},
  P42: {station: "a", note: "回访：第三页"},
};
const stationOfSeg = (p: string) =>
  REVISIT[p]?.station ?? chapters.find((c) => Number(p.slice(1)) >= Number(c.first.slice(1)) && Number(p.slice(1)) <= Number(c.last.slice(1)))!.id;

const segsAt = (id: string) => segments.filter((s) => stationOfSeg(s.id) === id);
const fadeIn = (t: number) => ({
  show: [{from: t}],
  opacity: {keys: [{t, v: 0}, {t: t + 0.4, v: 1, ease: "cubic"}]},
});

// 小炸到达各段站点、开始指的时刻（先算路线，布局里的显现时刻跟着它）
type Visit = {station: string; segs: typeof segments};
const visits: Visit[] = [];
for (const s of segments) {
  const st = stationOfSeg(s.id);
  const last = visits[visits.length - 1];
  if (last && last.station === st) last.segs.push(s);
  else visits.push({station: st, segs: [s]});
}

const spotOf = (id: string) => {
  const r = regionOf(chapters.findIndex((c) => c.id === id));
  return {x: r.x + SPOT.x, y: r.y + SPOT.y};
};
const viewOf = (id: string) => {
  const r = regionOf(chapters.findIndex((c) => c.id === id));
  return {x: r.x + VIEW.x, y: r.y + VIEW.y, scale: VIEW.scale};
};

const WALK_SPEED = 320; // 画布像素/秒（横向），在动作库可调范围内
const walkTime = (from: {x: number}, to: {x: number}) => Math.min(6, Math.max(2.5, Math.abs(to.x - from.x) / WALK_SPEED));
const r3 = (n: number) => Math.round(n * 1000) / 1000;

type Action = {action: string; facing: "right" | "left"; start: number; end: number};
const actions: Action[] = [];
const holds: Array<{item: string; start: number; end: number}> = [];
const path_: Array<{t: number; x: number; y: number; ease?: "linear" | "cubic"}> = [];
const camera: Array<{t: number; x: number; y: number; scale: number; ease?: "linear" | "cubic"}> = [];
const appear = new Map<string, number>(); // 段号 → 占位块显现时刻

const push = (a: Action) => {
  if (a.end - a.start < 0.05) return;
  actions.push({...a, start: r3(a.start), end: r3(a.end)});
};

let t = 0;
visits.forEach((v, vi) => {
  const spot = spotOf(v.station);
  const view = viewOf(v.station);
  let arrive = 0;
  if (vi === 0) {
    path_.push({t: 0, ...spot});
    camera.push({t: 0, ...view});
  } else {
    const from = spotOf(visits[vi - 1].station);
    const leave = v.segs[0].start;
    const dur = walkTime(from, spot);
    arrive = r3(leave + dur);
    push({action: "walk", facing: spot.x >= from.x ? "right" : "left", start: leave, end: arrive});
    path_.push({t: r3(leave), ...from}, {t: arrive, ...spot, ease: "linear"});
    // 镜头晚 0.4 秒起步、晚 0.4 秒到：小炸先到
    const fromView = viewOf(visits[vi - 1].station);
    camera.push({t: r3(leave + 0.4), ...fromView}, {t: r3(arrive + 0.4), ...view, ease: "linear"});
    t = arrive;
  }
  v.segs.forEach((s, si) => {
    const at = si === 0 ? Math.max(s.start, arrive) : s.start;
    if (at > t) push({action: "talk", facing: "right", start: t, end: at});
    const next = si + 1 < v.segs.length ? v.segs[si + 1].start : vi + 1 < visits.length ? visits[vi + 1].segs[0].start : DURATION;
    const room = next - at;
    // 每段开头指向（拿笔）或展示，块随之显现；其余时间讲
    const gesture = si % 3 === 2 ? "present" : "point";
    const g = Math.min(1.4, room);
    push({action: gesture, facing: "right", start: at, end: at + g});
    if (gesture === "point" && g >= 0.8) holds.push({item: "pen", start: r3(at), end: r3(at + g)});
    appear.set(s.id, r3(at + 0.35));
    const rest = vi === visits.length - 1 && si === v.segs.length - 1 ? "idle" : si % 2 ? "think" : "talk";
    if (next - (at + g) >= 0.05) push({action: rest === "think" && next - (at + g) > 3 ? "talk" : rest, facing: "right", start: at + g, end: next});
    t = next;
  });
  if (vi + 1 < visits.length) path_.push({t: r3(visits[vi + 1].segs[0].start), ...spot});
});
path_.push({t: DURATION, ...spotOf(visits[visits.length - 1].station)});
// 片尾拉远看整张画布
camera.push({t: r3(DURATION - 4), ...viewOf(visits[visits.length - 1].station)});
camera.push({t: DURATION, x: CANVAS.width / 2, y: CANVAS.height / 2, scale: 0.105, ease: "cubic"});

// 首尾相接：把相邻动作之间的缝补齐
for (let i = 1; i < actions.length; i++) actions[i].start = actions[i - 1].end;
// 去掉重复的位置关键帧（同一时刻）
const pathKeys = path_.filter((k, i) => i === 0 || k.t > path_[i - 1].t);
const camKeys = camera.filter((k, i) => i === 0 || k.t > camera[i - 1].t);

// ---------- 站点内容 ----------
const blocks = (id: string) => {
  const segs = segsAt(id);
  const n = segs.length;
  const cols = n <= 2 ? n : n <= 4 ? 2 : 3;
  const rows = Math.ceil(n / cols);
  const area = {x: 560, y: 240, width: 1000, height: 560, gap: 30};
  const w = (area.width - (cols - 1) * area.gap) / cols;
  const h = (area.height - (rows - 1) * area.gap) / rows;
  return segs.map((s, i) => ({
    type: "placeholder",
    id: `${id}-${s.id.toLowerCase()}`,
    label: s.id,
    note: REVISIT[s.id]?.note ?? s.hint,
    ...(REVISIT[s.id] ? {color: "coral"} : {}),
    x: Math.round(area.x + (i % cols) * (w + area.gap)),
    y: Math.round(area.y + Math.floor(i / cols) * (h + area.gap)),
    width: Math.round(w),
    height: Math.round(h),
    ...fadeIn(appear.get(s.id)!),
  }));
};

const layout = {
  version: 1,
  canvas: {width: CANVAS.width, height: CANVAS.height, color: "paper", paper: {src: "reference/v11/assets/paper/lab-notes-canvas.png"}},
  decor: [
    {
      id: "route-line",
      elements: [
        {
          type: "path",
          x: 0,
          y: 0,
          width: CANVAS.width,
          height: CANVAS.height,
          viewBox: `0 0 ${CANVAS.width} ${CANVAS.height}`,
          paths: [{d: `M ${visits.map((v) => `${spotOf(v.station).x} ${spotOf(v.station).y + 14}`).join(" L ")}`, stroke: "muted", strokeWidth: 4, opacity: 0.35}],
        },
        {type: "text", text: "PREVIZ · placeholder data", font: {family: "marker", size: 40, color: "muted"}, x: 1000, y: 1290, opacity: 0.6},
      ],
    },
  ],
  stations: chapters.map((c, i) => ({
    id: c.id,
    title: `${c.id.toUpperCase()} · ${c.name}`,
    region: regionOf(i),
    elements: [
      {type: "placeholder", id: `${c.id}-title`, label: `${c.id.toUpperCase()} · ${c.name}`, note: `${c.first}–${c.last}`, color: "ink", x: 560, y: 70, width: 1000, height: 140},
      ...blocks(c.id),
    ],
  })),
};

const route = {
  version: 1,
  duration: DURATION,
  camera: {keys: camKeys},
  zig: {
    height: 500,
    path: pathKeys,
    actions,
    holds,
    source: {
      kind: "library",
      items: {pen: {src: "reference/v11/assets/props/pen.png", dx: -14, dy: -18, width: 92, rotate: -8, transformOrigin: "14% 55%"}},
    },
  },
  audio: [{src: "episodes/01-page-three/narration/full-final-paced.wav"}],
};

const write = (name: string, data: unknown) => writeFileSync(path.join(HERE, name), `${JSON.stringify(data, null, 1)}\n`);
write("layout.json", layout);
write("route.json", route);
console.log(`站点 ${layout.stations.length}，到访 ${visits.length} 次，动作 ${actions.length}，走路 ${actions.filter((a) => a.action === "walk").length} 段`);
