// 预演报告：渲染耗时、滑步路段、站点停留与回访、镜头与小炸的运动。
//
// 停留：小炸脚底在 zig.path 上至少停 0.5 秒的时段。停在哪个站点按脚底落在哪个站点区域里判断。
// 停留时的镜头取景：停留时段内第一个镜头关键帧（镜头追上来停住的取景）；时段内没有关键帧时取离开时刻的镜头。
// 回访：离开一个站点去过别处后又停回这个站点。回访时每个停留点都要与第一次来时的某个停留点一致：
// 小炸位置相差不到 0.5 像素，镜头中心相差不到 0.5 像素、缩放相差不到 0.001。
import {sampleKeys} from "../../src/anim";
import type {Layout, Route} from "../../src/contract/schema";
import {frameScale} from "../../src/theme";
import type {ZigPlan, ZigWalk} from "../../src/zigPlan";

const MIN_STOP = 0.5;
const POS_TOL = 0.5;
const SCALE_TOL = 0.001;

type Cam = {x: number; y: number; scale: number};
export type Stop = {start: number; end: number; x: number; y: number; station: string | null; camera: Cam; cameraAt: number};
export type Revisit = {station: string; visits: number; consistent: boolean; problems: string[]};
export type RouteAnalysis = {stops: Stop[]; revisits: Revisit[]; walks: ZigWalk[]; slides: ZigWalk[]};

const cameraAt = (route: Route, t: number): Cam => {
  const ch = (f: (k: Route["camera"]["keys"][number]) => number) =>
    sampleKeys(route.camera.keys.map((k) => ({t: k.t, v: f(k), ease: k.ease})), t);
  return {x: ch((k) => k.x), y: ch((k) => k.y), scale: ch((k) => k.scale)};
};

const stationAt = (layout: Layout, x: number, y: number): string | null =>
  layout.stations.find((s) => x >= s.region.x && x <= s.region.x + s.region.width && y >= s.region.y && y <= s.region.y + s.region.height)?.id ??
  null;

export const findStops = (layout: Layout, route: Route): Stop[] => {
  const keys = route.zig.path;
  // 首个关键帧之前和最后一个之后，小炸停在那一点
  const pts = [{t: 0, x: keys[0].x, y: keys[0].y}, ...keys, {t: route.duration, x: keys[keys.length - 1].x, y: keys[keys.length - 1].y}];
  const raw: Array<{start: number; end: number; x: number; y: number}> = [];
  for (let i = 0; i + 1 < pts.length; i++) {
    const a = pts[i];
    const b = pts[i + 1];
    if (a.x !== b.x || a.y !== b.y || b.t <= a.t) continue;
    const prev = raw[raw.length - 1];
    if (prev && prev.end === a.t && prev.x === a.x && prev.y === a.y) prev.end = b.t;
    else raw.push({start: a.t, end: b.t, x: a.x, y: a.y});
  }
  return raw
    .filter((s) => s.end - s.start >= MIN_STOP)
    .map((s) => {
      const key = route.camera.keys.find((k) => k.t >= s.start && k.t <= s.end);
      const at = key ? key.t : s.end;
      return {...s, station: stationAt(layout, s.x, s.y), camera: cameraAt(route, at), cameraAt: at};
    });
};

const same = (a: Stop, b: Stop) =>
  Math.hypot(a.x - b.x, a.y - b.y) < POS_TOL &&
  Math.hypot(a.camera.x - b.camera.x, a.camera.y - b.camera.y) < POS_TOL &&
  Math.abs(a.camera.scale - b.camera.scale) < SCALE_TOL;

const fmt = (n: number) => String(Math.round(n * 100) / 100);
const where = (s: Stop) => `小炸 (${fmt(s.x)}, ${fmt(s.y)})，镜头 (${fmt(s.camera.x)}, ${fmt(s.camera.y)}) ×${fmt(s.camera.scale)}`;

export const findRevisits = (stops: Stop[]): Revisit[] => {
  // 连续停在同一站点的几次停留算一次到访
  const visits: Array<{station: string; stops: Stop[]}> = [];
  for (const s of stops) {
    if (!s.station) continue;
    const last = visits[visits.length - 1];
    if (last && last.station === s.station) last.stops.push(s);
    else visits.push({station: s.station, stops: [s]});
  }
  const out: Revisit[] = [];
  for (const id of [...new Set(visits.map((v) => v.station))]) {
    const vs = visits.filter((v) => v.station === id);
    if (vs.length < 2) continue;
    const problems: string[] = [];
    for (const v of vs.slice(1)) {
      for (const s of v.stops) {
        if (!vs[0].stops.some((f) => same(f, s))) {
          problems.push(`${fmt(s.start)} 秒回访停在 ${where(s)}；第一次来时是 ${vs[0].stops.map(where).join("；")}`);
        }
      }
    }
    out.push({station: id, visits: vs.length, consistent: problems.length === 0, problems});
  }
  return out;
};

export const analyzeRoute = (layout: Layout, route: Route, plan?: ZigPlan): RouteAnalysis => {
  const stops = findStops(layout, route);
  const walks = plan?.walks ?? [];
  return {stops, revisits: findRevisits(stops), walks, slides: walks.filter((w) => w.mode === "slide")};
};

// ---------- 镜头与小炸的运动 ----------
//
// 逐帧（60 fps）取相邻两帧的镜头，算画面上的平移速度（镜头中心位移 × 两帧平均缩放 × fps，画面像素/秒）
// 和缩放速度（|ln 缩放比| × fps，每秒变化比例）：
// - 完全静止：两帧之间镜头中心和缩放都没有变化（只容浮点误差）；
// - 缓移：有变化，但平移不到 30 画面像素/秒、缩放不到每秒 2%（检查工具按这个标准把镜头算作“静止”，不去判定它为什么动）；
// - 明显运动：其余。
// 原地站立：zig.path 上小炸脚底位置不变的时段（不设最短时长）；片尾那一段若最长，另给不算片尾的最长一段。

const MOTION_FPS = 60;
const STILL_EPS = 1e-6; // 两帧之间画面像素 / ln 缩放比，只容浮点误差
const SLOW_PAN = 30; // 画面像素/秒（720 高的画面；画面更高时按高度折算：1080 高为 45）
const SLOW_ZOOM = 0.02; // 每秒 2%
export const LONG_STILL = 6; // 秒，超过的静止段逐段列出

export type Span = {start: number; end: number};
export type Stand = Span & {x: number; y: number};
export type Motion = {
  duration: number;
  /** 三类时长占全片的比例，0–1 */
  share: {still: number; slow: number; moving: number};
  /** 完全静止的连续时段（按时间先后） */
  stills: Span[];
  longestStill: Span | null;
  longestStand: Stand | null;
  /** 最长那段站立是片尾那一段时，不算片尾的最长一段；否则 null */
  longestStandBeforeEnd: Stand | null;
};

const len = (s: Span) => s.end - s.start;
const longest = <T extends Span>(xs: T[]): T | null => xs.reduce<T | null>((m, s) => (!m || len(s) > len(m) + 1e-9 ? s : m), null);

export const analyzeMotion = (route: Route, fps = MOTION_FPS): Motion => {
  const n = Math.round(route.duration * fps);
  const slowPan = SLOW_PAN * frameScale(route);
  const cams = Array.from({length: n + 1}, (_, i) => cameraAt(route, i / fps));
  let still = 0;
  let slow = 0;
  const stills: Span[] = [];
  for (let i = 0; i < n; i++) {
    const a = cams[i];
    const b = cams[i + 1];
    const move = Math.hypot(b.x - a.x, b.y - a.y) * ((a.scale + b.scale) / 2);
    const zoom = Math.abs(Math.log(b.scale / a.scale));
    if (move < STILL_EPS && zoom < STILL_EPS) {
      still++;
      const last = stills[stills.length - 1];
      if (last && Math.abs(last.end - i / fps) < 1e-9) last.end = (i + 1) / fps;
      else stills.push({start: i / fps, end: (i + 1) / fps});
    } else if (move * fps < slowPan && zoom * fps < SLOW_ZOOM) slow++;
  }
  const keys = route.zig.path;
  const end = route.duration;
  const pts = [{t: 0, x: keys[0].x, y: keys[0].y}, ...keys, {t: end, x: keys[keys.length - 1].x, y: keys[keys.length - 1].y}];
  const stands: Stand[] = [];
  for (let i = 0; i + 1 < pts.length; i++) {
    const a = pts[i];
    const b = pts[i + 1];
    if (a.x !== b.x || a.y !== b.y || b.t <= a.t) continue;
    const last = stands[stands.length - 1];
    if (last && last.end === a.t && last.x === a.x && last.y === a.y) last.end = b.t;
    else stands.push({start: a.t, end: b.t, x: a.x, y: a.y});
  }
  const top = longest(stands);
  const atEnd = top !== null && Math.abs(top.end - end) < 1e-9;
  return {
    duration: route.duration,
    share: {still: still / n, slow: slow / n, moving: (n - still - slow) / n},
    stills,
    longestStill: longest(stills),
    longestStand: top,
    longestStandBeforeEnd: atEnd ? longest(stands.filter((s) => s !== top)) : null,
  };
};

// ---------- 报告 ----------

const REASON: Record<NonNullable<ZigWalk["reason"]>, string> = {
  "too-fast": "太快，步子跟不上",
  "too-slow": "太慢，步子收不住",
  backward: "移动方向与朝向相反",
  "no-travel": "横向没有移动",
};

export const clock = (secs: number) => {
  const s = Math.round(secs * 10) / 10;
  const m = Math.floor(s / 60);
  return `${m}:${(s - m * 60).toFixed(1).padStart(4, "0")}`;
};

export type ReportInput = {
  dataDir: string;
  out: string;
  duration: number;
  stations: number;
  frames: number;
  timings: {check: number; zig: number; bundle: number; render: number; total: number};
  analysis: RouteAnalysis;
  /** 镜头与小炸的运动：本片，以及 v11 的同样几个数作对照 */
  motion?: {film: Motion; reference?: Motion};
};

const pct = (v: number) => `${Math.round(v * 1000) / 10}%`;
const span = (s: Span | null) => (s ? `${fmt(len(s))} 秒（${clock(s.start)}–${clock(s.end)}）` : "没有");
const stand = (m: Motion) =>
  m.longestStand
    ? `${span(m.longestStand)}${m.longestStandBeforeEnd ? `，是片尾那一段；不算片尾 ${span(m.longestStandBeforeEnd)}` : ""}`
    : "没有";

export const formatMotion = (film: Motion, reference?: Motion): string[] => {
  const lines = ["## 镜头与小炸的运动", ""];
  lines.push(
    "镜头逐帧分三类：完全静止（两帧之间一点没动）、缓移（平移不到 30 画面像素/秒且缩放不到每秒 2%；30 是 720 高画面的数，画面更高时按高度等比折算，1080 高为 45）、明显运动。原地站立指小炸脚底位置不变的时段。",
    "",
    "| | 镜头完全静止 | 缓移 | 明显运动 | 最长静止段 | 静止段（超过 6 秒的） | 小炸最长原地站立 |",
    "|---|---:|---:|---:|---|---:|---|",
  );
  const row = (name: string, m: Motion) =>
    `| ${name} | ${pct(m.share.still)} | ${pct(m.share.slow)} | ${pct(m.share.moving)} | ${span(m.longestStill)} | ` +
    `${m.stills.length}（${m.stills.filter((s) => len(s) > LONG_STILL).length}） | ${stand(m)} |`;
  lines.push(row("本片", film));
  if (reference) lines.push(row(`v11（${clock(reference.duration)}）`, reference));
  const long = film.stills.filter((s) => len(s) > LONG_STILL);
  lines.push("", `### 超过 ${LONG_STILL} 秒的静止段`, "");
  if (long.length === 0) lines.push("没有。");
  else for (const s of long) lines.push(`- ${clock(s.start)}–${clock(s.end)}：${fmt(len(s))} 秒`);
  return lines;
};

export const formatReport = (r: ReportInput): string => {
  const a = r.analysis;
  const t = r.timings;
  const lines: string[] = [];
  const hour = t.total <= 3600;
  lines.push(
    "# 预演报告",
    "",
    `- 数据：\`${r.dataDir}\``,
    `- 预演片：\`${r.out}\``,
    `- 成片长 ${clock(r.duration)}（${r.frames} 帧），${r.stations} 个站点，停留 ${a.stops.length} 次，走路 ${a.walks.length} 段`,
    `- 渲染耗时 ${clock(t.total)}（${hour ? "一小时内" : "超过一小时"}）：校验 ${t.check.toFixed(1)} 秒，小炸取用 ${t.zig.toFixed(1)} 秒，` +
      `打包 ${t.bundle.toFixed(1)} 秒，渲染 ${t.render.toFixed(1)} 秒（每秒 ${(r.frames / Math.max(t.render, 0.001)).toFixed(1)} 帧）`,
    "",
    "## 滑步路段",
    "",
  );
  if (a.slides.length === 0) lines.push("没有。所有走路段动作库都按步子走到，脚不打滑。");
  else {
    lines.push(
      "动作库的步子跟不上路线要的速度，这些路段小炸按路线匀速滑过去（同 v11）。要脚踩实，就放宽时间或缩短距离：",
      "",
      "| 时间 | 从 → 到 | 路线要的横向速度 | 动作库最快/实际 | 原因 |",
      "|---|---|---:|---:|---|",
    );
    for (const w of a.slides) {
      lines.push(
        `| ${clock(w.start)}–${clock(w.end)} | (${fmt(w.from.x)}, ${fmt(w.from.y)}) → (${fmt(w.to.x)}, ${fmt(w.to.y)}) | ${fmt(w.needed)} 像素/秒 | ` +
          `${w.speed ? `${fmt(w.speed)} 像素/秒` : "—"} | ${REASON[w.reason ?? "too-fast"]} |`,
      );
    }
  }
  lines.push("", "## 走路", "");
  if (a.walks.length === 0) lines.push("没有走路段。");
  else {
    lines.push("| 时间 | 朝向 | 横向距离 | 速度 | 每秒步数 | 每步 | 脚 |", "|---|---|---:|---:|---:|---:|---|");
    for (const w of a.walks) {
      lines.push(
        `| ${clock(w.start)}–${clock(w.end)} | ${w.facing === "right" ? "右" : "左"} | ${fmt(Math.abs(w.to.x - w.from.x))} | ${fmt(w.needed)} | ` +
          `${w.mode === "steps" ? fmt(w.cadence) : "—"} | ${w.mode === "steps" ? fmt(w.stride) : "—"} | ${w.mode === "steps" ? "踩实" : "滑步"} |`,
      );
    }
  }
  lines.push("", "## 停留与回访", "");
  const rv = a.revisits;
  if (rv.length === 0) lines.push("没有回访的站点。");
  else {
    for (const v of rv) {
      lines.push(`- ${v.station}：到访 ${v.visits} 次，${v.consistent ? "每次回到同一个位置和取景" : "**回访位置不一致**"}`);
      for (const p of v.problems) lines.push(`  - ${p}`);
    }
  }
  lines.push("", "| 时间 | 站点 | 小炸脚底 | 镜头（取景时刻） |", "|---|---|---|---|");
  for (const s of a.stops) {
    lines.push(
      `| ${clock(s.start)}–${clock(s.end)} | ${s.station ?? "（不在站点内）"} | (${fmt(s.x)}, ${fmt(s.y)}) | ` +
        `(${fmt(s.camera.x)}, ${fmt(s.camera.y)}) ×${fmt(s.camera.scale)}（${clock(s.cameraAt)}） |`,
    );
  }
  if (r.motion) lines.push("", ...formatMotion(r.motion.film, r.motion.reference));
  return `${lines.join("\n")}\n`;
};
