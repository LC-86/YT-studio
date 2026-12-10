// 快轨生成器：模板数据（spec.json）→ 底座的 layout.json、route.json、words.json，外加本期要做的贴图清单 props.json 和尺寸清单 sizes.json。
// 画布、镜头、小炸路线全由这里按站点表算（结构 8、镜头 1–5），不手调关键帧。
import {readFileSync} from "node:fs";
import path from "node:path";
import {createResolver, type EventDef} from "../anchors/resolve";
import {pairWords, type WordsJson} from "../anchors/words";
import {type El, Kit, SpecError, ink, keys, paper, pop, r3, show, text, toCanvas} from "./kit";
import {CELL, CANVAS_MARGIN, FPS, FRAME, HOLD_SCALE, NARRATION_PAUSE, PAN_PEAK_PX_PER_FRAME, VIEW, ZIG_HEIGHT, ZIG_SPOT} from "./sizes";
import {type Spec, specSchema} from "./spec";
import {type Built, type Ctx, hook, scoreboard, steps} from "./templates";
import {SUBSCRIBE_STICKER, grid} from "./plan";

export {SpecError};

const smooth = (p: number) => p * p * (3 - 2 * p);

/** 一次换站要多久：smoothstep 峰值是平均速度的 1.5 倍，峰值不超过 PAN_PEAK_PX_PER_FRAME 画面像素/帧；取整到帧 */
export const moveDuration = (distance: number) => Math.ceil(((distance * 1.5 * HOLD_SCALE) / PAN_PEAK_PX_PER_FRAME) * 1) / FPS;

export type Output = {layout: any; route: any; words: WordsJson; props: Record<string, unknown>; sizes: Kit["sizes"]; report: string[]};

export const build = (specFile: string): Output => {
  const raw = JSON.parse(readFileSync(specFile, "utf8"));
  const parsed = specSchema.safeParse(raw);
  if (!parsed.success) {
    const lines = parsed.error.issues.map((i) => `spec.json › ${i.path.join(".") || "(根)"}：${i.message}${"keys" in i ? `（${(i as any).keys.join("、")}）` : ""}`);
    throw new SpecError(lines.join("\n"));
  }
  const spec: Spec = parsed.data;
  const dir = path.dirname(specFile);
  const scriptText = readFileSync(path.resolve(dir, spec.script), "utf8");
  const wordsSrc = JSON.parse(readFileSync(path.resolve(dir, spec.words), "utf8")) as WordsJson;
  const report: string[] = [];
  // ---- 口播停顿：超过上限的剪短（剪掉中间），之后所有时刻（词、锚点、=秒）都是剪过之后的成片时刻
  const pause = spec.pauses ?? NARRATION_PAUSE;
  const flat = wordsSrc.sentences.flatMap((s) => s.lines.flat()).sort((a, b) => a.start - b.start);
  const cuts: Array<{from: number; to: number}> = [];
  let spoken = flat.length ? flat[0].end : 0;
  for (const w of flat.slice(1)) {
    if (w.start >= spec.window.to) break;
    const held = "hold" in pause && pause.hold?.some((h) => Math.abs(h - w.start) < 0.05);
    if (!held && w.start - spoken > pause.max + 1e-6) cuts.push({from: r3(spoken + pause.keep / 2), to: r3(w.start - pause.keep / 2)});
    spoken = Math.max(spoken, w.end);
  }
  const shift = (t: number) => {
    let d = 0;
    for (const c of cuts) d += t >= c.to ? c.to - c.from : t > c.from ? t - c.from : 0;
    return r3(t - d);
  };
  const moveWord = <W extends {start: number; end: number}>(w: W): W => ({...w, start: shift(w.start), end: shift(w.end)});
  const wordsAll: WordsJson = {...wordsSrc, sentences: wordsSrc.sentences.map((s) => ({...moveWord(s), lines: s.lines.map((l) => l.map(moveWord))}))};
  if (cuts.length) report.push(`口播停顿超过 ${pause.max} 秒的 ${cuts.length} 处压到 ${pause.keep} 秒，共剪 ${r3(cuts.reduce((a, c) => a + c.to - c.from, 0))} 秒：${cuts.map((c) => `${c.from}–${c.to}`).join("、")}（录音时刻）`);
  const table = pairWords(scriptText, wordsAll);
  const duration = shift(spec.window.to);

  // ---- 画布：蛇形排站
  const ids = spec.stations.map((s) => s.id);
  if (new Set(ids).size !== ids.length) throw new SpecError("spec.json › stations：站号重复");
  const g = grid(spec.stations.length);
  const regions = new Map(
    spec.stations.map((s, i) => {
      const row = Math.floor(i / g.cols);
      const col = row % 2 ? g.cols - 1 - (i % g.cols) : i % g.cols;
      const x = CANVAS_MARGIN + col * CELL.width;
      const y = Math.round((g.canvas.height - g.rows * CELL.height + 120) / 2) + row * CELL.height;
      return [s.id, {x, y, width: VIEW.width, height: VIEW.height}];
    }),
  );
  const center = (id: string) => {
    const r = regions.get(id)!;
    return {x: r.x + r.width / 2, y: r.y + r.height / 2};
  };
  const zigAt = (c: {x: number; y: number}) => ({x: r3(c.x + (ZIG_SPOT.x - FRAME.width / 2) / HOLD_SCALE), y: r3(c.y + (ZIG_SPOT.y - FRAME.height / 2) / HOLD_SCALE)});

  // ---- 换站：先求起步时刻和时长，再当作事件给别处引用（@id、@id.end）
  const plain = createResolver(table, new Map());
  const tv0 = (where: string, v: string | number) => {
    try {
      return plain.value(v);
    } catch (e) {
      throw new SpecError(`spec.json › ${where}：${(e as Error).message}`);
    }
  };
  let at = spec.stations[0].id;
  const moves = spec.moves.map((m, i) => {
    if (!regions.has(m.to)) throw new SpecError(`spec.json › moves[${i}].to：没有站点 "${m.to}"`);
    const from = center(at);
    const to = center(m.to);
    const start = tv0(`moves[${i}].start`, m.start);
    const dur = moveDuration(Math.hypot(to.x - from.x, to.y - from.y));
    const mv = {id: m.id, from, to, fromId: at, toId: m.to, start, end: start + dur};
    at = m.to;
    return mv;
  });
  moves.forEach((m, i) => {
    if (i && m.start < moves[i - 1].end) throw new SpecError(`spec.json › moves[${i}].start：上一次换站 ${moves[i - 1].end} 秒才走完，这次 ${r3(m.start)} 秒就要起步`);
  });
  const events = new Map<string, EventDef[]>(moves.map((m, i) => [m.id, [{at: m.start, end: m.end, where: `moves[${i}]`}]]));
  const resolver = createResolver(table, events);
  const tv = (where: string) => (field: string, v: string | number) => {
    try {
      const t = resolver.value(v);
      if (t < 0 || t > duration) throw new Error(`算出来是 ${r3(t)} 秒，不在 0–${duration} 秒里`);
      return t;
    } catch (e) {
      throw new SpecError(`spec.json › ${where}.${field}：${(e as Error).message}`);
    }
  };

  // ---- 每站按模板摆纸面
  const props: Record<string, unknown> = {};
  const sizes: Kit["sizes"] = [];
  const images = (spec.images ?? {}) as Record<string, Record<string, unknown>>;
  let entrance: Built["entrance"];
  const stations = spec.stations.map((s, i) => {
    const where = `stations[${i}].data`;
    const kit = new Kit(spec.props, `spec.json › ${where}`);
    if (i > 0 && !s.links && !(s.template === "steps" && s.data.chapter)) {
      throw new SpecError(`spec.json › stations[${i}].links：写明这一站接上一站的什么（站点表「接上一站」，A03 V15）；只有章节页签站可以不写`);
    }
    const ctx: Ctx = {kit, t: tv(where), mockups: spec.mockups ?? {}, images, first: i === 0};
    const built = s.template === "hook" ? hook(s.data, ctx) : s.template === "scoreboard" ? scoreboard(s.data, ctx) : steps(s.data, ctx);
    if (built.entrance) entrance = built.entrance;
    for (const [k, v] of kit.props) props[k] = v;
    sizes.push(...kit.sizes);
    return {id: s.id, title: `${s.template}`, region: regions.get(s.id)!, elements: built.elements.map(toCanvas)};
  });

  // ---- 镜头：停住 1.2；换站按 smoothstep 逐帧采样（关键帧之间线性，速度曲线就是 smoothstep）
  const c0 = center(spec.stations[0].id);
  const cam: Array<{t: number; x: number; y: number; scale: number; ease?: "linear"}> = [{t: 0, x: c0.x, y: c0.y, scale: HOLD_SCALE}];
  const zigPath: Array<{t: number; x: number; y: number; ease?: "linear" | "cubic"}> = [];
  const stand0 = zigAt(c0);
  if (entrance) {
    const off = {x: r3(stand0.x + (entrance.fromX - ZIG_SPOT.x) / HOLD_SCALE), y: stand0.y};
    zigPath.push({t: 0, ...off}, {t: entrance.start, ...off}, {t: entrance.end, ...stand0, ease: "linear"});
  } else {
    zigPath.push({t: 0, ...stand0});
  }
  for (const m of moves) {
    const n = Math.round((m.end - m.start) * FPS);
    if (cam[cam.length - 1].t < m.start) cam.push({t: m.start, x: m.from.x, y: m.from.y, scale: HOLD_SCALE});
    const a = zigAt(m.from);
    const b = zigAt(m.to);
    if (zigPath[zigPath.length - 1].t < m.start) zigPath.push({t: m.start, ...a});
    for (let f = 1; f <= n; f++) {
      const p = smooth(f / n);
      const t = m.start + f / FPS; // 不取整：关键帧正好落在帧上，逐帧速度才是 smoothstep
      cam.push({t, x: r3(m.from.x + (m.to.x - m.from.x) * p), y: r3(m.from.y + (m.to.y - m.from.y) * p), scale: HOLD_SCALE, ease: "linear"});
      if (f % 4 === 0 || f === n) zigPath.push({t, x: r3(a.x + (b.x - a.x) * p), y: r3(a.y + (b.y - a.y) * p), ease: "linear"});
    }
  }

  // ---- 小炸的表演：spec 里的动作 + 生成器排的 walk（开场入画、每次换站），首尾相接
  const walks = [
    ...(entrance ? [{start: entrance.start, end: entrance.end, facing: "left" as const, why: "开场入画"}] : []),
    ...moves.map((m) => ({start: m.start, end: m.end, facing: (m.to.x >= m.from.x ? "right" : "left") as "left" | "right", why: `换站到 ${m.toId}`})),
  ];
  const acts = spec.zig.map((z, i) => ({action: z.action, facing: z.facing, start: tv(`zig[${i}]`)("at", z.at)}));
  acts.forEach((a, i) => {
    if (a.action === "walk") throw new SpecError(`spec.json › zig[${i}]：不写 walk，换站和入画的 walk 由生成器排`);
    const hit = walks.find((w) => a.start > w.start + 1e-6 && a.start < w.end - 1e-6);
    if (hit) throw new SpecError(`spec.json › zig[${i}]：${a.start} 秒落在 ${hit.why}的走路里（${hit.start}–${hit.end} 秒），挪到 ${hit.end} 秒以后`);
  });
  // ---- 片中订阅贴纸（结构 5）：固定在停住取景的右上角，弹出 1.15→1，收起前 0.4 秒淡出
  if (spec.subscribe) {
    const t = tv("subscribe");
    const from = t("at", spec.subscribe.at);
    const until = t("until", spec.subscribe.until);
    const S = SUBSCRIBE_STICKER;
    if (until <= from || until - from > S.maxSeconds) {
      throw new SpecError(`spec.json › subscribe.until：贴纸在屏上 ${r3(until - from)} 秒，要在 0–${S.maxSeconds} 秒`);
    }
    const moving = moves.find((m) => until > m.start && from < m.end);
    if (moving) throw new SpecError(`spec.json › subscribe：贴纸要在镜头停住时出现，${r3(from)}–${r3(until)} 秒碰上了换站 ${moving.id}`);
    if (!acts.some((a) => a.action.startsWith("point") && a.start >= from - 0.8 && a.start <= from + 0.05)) {
      throw new SpecError(`spec.json › subscribe.at：贴纸出现前 0.8 秒内要有小炸 point 朝上指一下引出（zig 里加一个 point）`);
    }
    const here = [...moves].reverse().find((m) => m.end <= from)?.toId ?? spec.stations[0].id;
    const kit = new Kit(spec.props, "spec.json › subscribe");
    const sticker: El = {
      type: "group",
      id: S.name,
      x: S.x,
      y: S.y,
      width: S.width,
      height: S.height,
      ...show(from, until),
      opacity: keys([until - 0.4, 1], [until, 0, "cubic"]),
      children: [
        {
          ...paper(kit, {id: `${S.name}-tag`, paper: "kraft", x: 0, y: 0, w: S.width, h: S.height, seed: 151, rotate: -2, tapes: 0, children: [
            ink({x: 18, y: 14, w: 52, h: 52, d: ["M26 6 C14 6 10 16 10 26 L10 36 L4 44 L48 44 L42 36 L42 26 C42 16 38 6 26 6 Z", "M20 48 C22 54 30 54 32 48"], stroke: 4}),
            text(kit, "subscribe", "Subscribe", {x: 78, y: 18, family: "marker", size: 30, width: S.width - 92}),
          ]}),
          ...pop(from, 1.15),
        },
      ],
    };
    stations.find((st) => st.id === here)!.elements.push(toCanvas(sticker));
    for (const [k, v] of kit.props) props[k] = v;
  }

  type Step = {action: string; facing: string; start: number; walk: boolean; end?: number};
  const timeline: Step[] = [...acts.map((a) => ({...a, walk: false})), ...walks.map((w) => ({action: "walk", facing: w.facing, start: w.start, walk: true, end: w.end}))].sort((p, q) => p.start - q.start);
  const actions: Array<{action: string; facing: string; start: number; end: number}> = [];
  timeline.forEach((a, i) => {
    const next = timeline[i + 1]?.start ?? duration;
    actions.push({action: a.action, facing: a.facing, start: r3(a.start), end: r3(next)});
    // 走完到下一个动作之间有空档：接着做走之前的那个动作（不干站）
    if (a.walk && a.end !== undefined && a.end < next - 1e-6) {
      actions[actions.length - 1].end = r3(a.end!);
      const prev = [...timeline.slice(0, i)].reverse().find((p) => !p.walk);
      actions.push({action: prev?.action ?? "idle", facing: "left", start: r3(a.end!), end: r3(next)});
    }
  });
  if (actions[0].start > 0) actions.unshift({action: "idle", facing: "left", start: 0, end: actions[0].start});

  // ---- 音效、旁白
  const sfx = spec.sfx.map((s, i) => ({src: s.src, at: tv(`sfx[${i}]`)("at", s.at), volume: r3(10 ** (s.db / 20))}));

  const canvas = {width: g.canvas.width, height: g.canvas.height, color: "paper", paper: {src: "reference/v11/assets/paper/lab-notes-canvas.png", tile: {width: 3192, height: 1800}}};
  const layout = {version: 1, canvas, stations};
  const route: any = {
    version: 1,
    duration,
    frame: {...FRAME},
    camera: {keys: cam},
    zig: {height: ZIG_HEIGHT, path: zigPath, actions, source: {kind: "library"}},
    ...(spec.audio ? {audio: audioSegments(spec.audio.src)} : {}),
    sfx,
  };
  function audioSegments(src: string) {
    if (!cuts.length) return [{src, end: duration}];
    const keep: Array<[number, number]> = [];
    let s0 = 0;
    for (const c of cuts) {
      keep.push([s0, c.from]);
      s0 = c.to;
    }
    keep.push([s0, spec.window.to]);
    return keep.map(([a, b]) => ({src, at: shift(a), from: r3(a), end: shift(b)}));
  }
  const sentences = wordsAll.sentences.filter((s) => s.end <= duration + 1e-6);
  const dropped = wordsAll.sentences.filter((s) => s.start < duration && s.end > duration + 1e-6);
  if (dropped.length) report.push(`截到 ${duration} 秒：有 ${dropped.length} 句跨过截止时刻，字幕不收`);
  return {layout, route, words: {version: 1, sentences}, props, sizes, report};
};

export type Element = El;
