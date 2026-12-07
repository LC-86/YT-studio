// 从全片数据改排出一条竖版 Shorts 的数据（流程第 12 步）。全片数据不动，规则写在一份 Shorts 设计（short.json）里。
//
// 时间轴沿用全片：Shorts 是全片时间轴上 from–to 这一段，加上片尾引导 tail 秒。渲染时用 --frames 只渲这一段，
// 所以纸面内容的显现、小炸的动作、字幕都和全片同一时刻，不用改时间。
//
// - 画布布局：只留 keep 里的站点和页边装饰组；hide 里的元素（任何一层）去掉；moves 把顶层元素整块平移，
//   把横着排的内容改排成竖着排；set 改写元素的字段（例如滑出的方向）；to 之后才出现的元素（show 从 to 之后开始）去掉；
//   cards 是 Shorts 自己的卡片（开头的钩子卡、片尾的引导卡），按频道样式生成，放进页边装饰组 short-cards。
// - 路线：画面改成 frame（默认 1080×1920）；镜头换成 camera；小炸的脚底按 zig 的时间段平移，to 之后停住，
//   动作截到 to、接上 tail.actions；字幕大小和位置按 captions；前景小炸（结束语）去掉；
//   旁白和音效清空（成片的混音由 short-audio 从成片里取，见 scripts/lib/short-audio.ts）。
// - 逐词时间表：只留 from–to 里的句子，每句按 captions.maxChars、maxLines 重新分成一条条短胶带。
// - 分区版式（zones，频道档案「Shorts」）：竖屏分成近黑上区（钩子问题 → 随口播打勾的清单）、左右贴边的画面条、
//   整条胶带上的大字幕和近黑平台底栏。这时 frame 是画面条的渲染尺寸（ZONES.picture，1728×1184），底座只画画面，版面由 Short 合成画
//   （src/ShortLayout.tsx）；coldOpen 是冷开场：先放全片里钩子那一小段，再从 from 讲起。
// - 删句（drop，只用于分区版式）：正文里拖沓的整句删掉，正文变成几段全片时间首尾相接。切点按 jointCut 定（停顿接近原来的、
//   不带进被删句子的起音和余音、对齐到帧），画面和音轨按同样的帧拼（src/shortZones.ts 的 pieceFrames），被删的句子不出字幕。
import {z} from "zod";
import {sampleKeys} from "../../src/anim";
import {shortLength, shortTimeOf, type ShortZones, ZONES} from "../../src/shortZones";
import {cutKeys} from "./cut";

type Raw = {layout: any; route: any; words: any};

const FPS = 60;
const r3 = (v: number) => Math.round(v * 1e3) / 1e3;
const num = () => z.number().refine(Number.isFinite, "必须是有限数字");

const cardSchema = z.strictObject({
  id: z.string().regex(/^[a-z0-9-]+$/, "卡片 id 只用小写字母、数字和短横"),
  /** 卡片左上角，画布坐标 */
  x: num(),
  y: num(),
  width: num().refine((v) => v >= 300, "卡片宽至少 300"),
  rotate: num().optional(),
  /** 小字（珊瑚色马克笔），可省 */
  kicker: z.string().optional(),
  /** 大字（近黑马克笔），\n 换行 */
  headline: z.string().min(1),
  /** 卡片下方画一个珊瑚色手绘箭头，可省 */
  arrow: z.enum(["down", "left", "right"]).optional(),
  /** 出现时刻（全片时间轴）。不写时开头就在纸上（钩子卡）；写了就在这一刻贴上纸（片尾引导卡，由小炸的 slap 拍上去） */
  appear: num().optional(),
  seed: z.number().int().optional(),
  /** 大字字号（画布像素），默认 74；小字按 0.54 倍 */
  size: num().refine((v) => v >= 40 && v <= 160, "字号 40–160").optional(),
});

export const shortSpecSchema = z.strictObject({
  version: z.literal(1),
  /** 文件名，小写字母、数字、短横，如 s1-boss-asks-why */
  name: z.string().regex(/^[a-z0-9-]+$/, "name 只用小写字母、数字和短横"),
  /** 全片时间轴上的起止：from 是第一句的 start，to 是最后一句最后一个词的 end */
  from: num().refine((v) => v >= 0, "from 不能为负"),
  to: num(),
  frame: z
    .strictObject({width: z.number().int(), height: z.number().int()})
    .default({width: 1080, height: 1920}),
  captions: z.strictObject({
    /** 字幕像素量相对 720 高画面的倍数（字号 = 44 × scale）；分区版式不用（字幕在字幕区，大小固定） */
    scale: num().refine((v) => v > 0, "scale 必须大于 0").optional(),
    /** 胶带下沿离画面底边（画面像素）；分区版式不用 */
    bottom: num().refine((v) => v >= 0, "bottom 不能为负").optional(),
    /** 每行最多几个字符（含空格和标点） */
    maxChars: z.number().int().min(8),
    /** 每条胶带最多几行 */
    maxLines: z.number().int().min(1).max(3).default(2),
  }),
  keep: z.strictObject({stations: z.array(z.string()).min(1), decor: z.array(z.string()).default([])}),
  hide: z.array(z.string()).default([]),
  moves: z.array(z.strictObject({ids: z.array(z.string()).min(1), dx: num(), dy: num()})).default([]),
  /** 改写元素（任何一层）的字段：fields 里的值覆盖原值，写 null 删掉该字段。改排后动画方向要跟着变时用（例如横着滑出改成竖着滑出） */
  set: z.array(z.strictObject({id: z.string(), fields: z.record(z.string(), z.unknown())})).default([]),
  /** 小炸脚底的平移：每段从 from 秒起用这一组 dx dy，直到下一段（按路线关键帧的时刻取） */
  zig: z.array(z.strictObject({from: num(), dx: num(), dy: num()})).min(1),
  camera: z
    .array(z.strictObject({t: num(), x: num(), y: num(), scale: num().refine((v) => v > 0, "scale 必须大于 0"), ease: z.enum(["linear", "cubic"]).optional()}))
    .min(1),
  cards: z.array(cardSchema).default([]),
  tail: z.strictObject({
    /** 片尾引导的长度（秒） */
    duration: num().refine((v) => v >= 1 && v <= 5, "片尾引导 1–5 秒"),
    /** 片尾引导里小炸的动作，从 to 起首尾相接；最后一个延到片尾 */
    actions: z.array(z.strictObject({action: z.string().min(1), facing: z.enum(["right", "left"]), duration: num().refine((v) => v > 0)})).min(1),
    /** 片尾引导的音效：at 相对 to（秒），rel_db 是比人声低多少（负数，频道档案「频道声音」的电平规定） */
    sfx: z.array(z.strictObject({src: z.string().min(1), at: num(), rel_db: num().refine((v) => v < 0, "rel_db 要是负数")})).default([]),
  }),
  /** 删句（只用于分区版式）：正文里删掉的整句。每段 from 是第一句的 start、to 是最后一句的 end（同 words.json，可以连删几句），
   *  why 写为什么删（写进报告和 Shorts.md）。不能删第一句和最后一句（改 from、to 就行）；两段之间至少留一句 */
  drop: z.array(z.strictObject({from: num(), to: num(), why: z.string().min(1)})).default([]),
  /** 分区版式（频道档案「Shorts」）。写了就按分区版式出片：frame 要是画面条的渲染尺寸 ZONES.picture（1728×1184） */
  zones: z
    .strictObject({
      /** 冷开场：先放全片里 from–to 这一小段（钩子那一刻，1–3 秒），再从正文起点讲起 */
      coldOpen: z.strictObject({from: num(), to: num()}).optional(),
      /** 上区开头的钩子问题：kicker 小字，lines 大字（1–2 行），badge 接在最后一行后面的红框字，circle 手绘圈住的重点数字 */
      hook: z.strictObject({
        kicker: z.string().min(1),
        lines: z.array(z.string().min(1)).min(1).max(2),
        badge: z.string().min(1).optional(),
        circle: z.string().min(1).optional(),
      }),
      /** 讲到办法时上区换成清单：at 起换；每项 at 起涂黄（正在讲），done 时打勾。时间都是全片时间轴 */
      list: z
        .strictObject({
          at: num(),
          kicker: z.string().min(1),
          items: z.array(z.strictObject({text: z.string().min(1), at: num(), done: num()})).min(1).max(4),
        })
        .optional(),
      /** 片尾引导：字幕区换成红框 badge 和一句引导（\n 换行），箭头往下指相关视频链接 */
      cta: z.strictObject({badge: z.string().min(1), text: z.string().min(1)}),
    })
    .optional(),
});
export type ShortSpec = z.infer<typeof shortSpecSchema>;
type Card = z.infer<typeof cardSchema>;

export type ShortPlan = {
  name: string;
  from: number;
  to: number;
  duration: number;
  /** 分区版式的冷开场（全片时间轴），没有时不写 */
  coldOpen?: {from: number; to: number};
  /** 成片长度（秒）：冷开场 + 正文（删句后）+ 片尾引导 */
  length: number;
  /** 删句后正文的各段（全片时间，切点对齐到帧）；没删句时不写 */
  pieces?: Array<{from: number; to: number}>;
  /** 每处删句的接缝：at 是成片里的秒，cut 是全片里前一段的止点和后一段的起点，pause 是接缝处前后两句之间的停顿 */
  joints: Joint[];
  /** 渲染的帧范围（含两端），给 npm run render 的 --frames */
  frames: [number, number];
  /** 成片音轨取 [audioFrom, audioTo]，audioTo 留一点句尾余音，不带下一句 */
  audioFrom: number;
  audioTo: number;
  captions: number;
  warnings: string[];
};

export type Joint = {at: number; cut: [number, number]; pause: number; dropped: string; why: string};

class ShortError extends Error {}
const fail = (msg: string): never => {
  throw new ShortError(msg);
};

/** 一个元素树里所有的时间（显现、动画关键帧、时间窗） */
const timesIn = (o: unknown, acc: number[] = []): number[] => {
  if (Array.isArray(o)) for (const v of o) timesIn(v, acc);
  else if (o && typeof o === "object") {
    for (const [k, v] of Object.entries(o)) {
      if (["t", "start", "end", "from", "to", "at"].includes(k) && typeof v === "number") acc.push(v);
      else timesIn(v, acc);
    }
  }
  return acc;
};

/** 去掉 hide 里的元素和只在 to 之后才出现的元素（任何一层）；found 记下 hide 里找到的 id */
const prune = (els: any[], hide: Set<string>, to: number, found: Set<string>, dropped: string[]): any[] =>
  els.flatMap((el) => {
    if (el.id && hide.has(el.id)) {
      found.add(el.id);
      return [];
    }
    if (Array.isArray(el.show) && el.show.length && el.show.every((w: any) => w.from >= to)) {
      dropped.push(el.id ?? `(${el.type})`);
      return [];
    }
    const out = {...el};
    if (Array.isArray(el.children)) out.children = prune(el.children, hide, to, found, dropped);
    if (el.type === "part" && el.params && Array.isArray(el.params.children)) {
      out.params = {...el.params, children: prune(el.params.children, hide, to, found, dropped)};
    }
    return [out];
  });

/** 位置量（数或动画轨道）整体加 d */
const shift = (v: any, d: number, where: string): any => {
  if (typeof v === "number") return v + d;
  if (v && typeof v === "object") {
    if (Array.isArray(v.keys) && !v.over) return {...v, keys: v.keys.map((k: any) => ({...k, v: k.v + d}))};
    if (v.over && Array.isArray(v.keys)) return {...v, keys: v.keys.map((k: any) => ({...k, v: k.v + d}))};
    if (v.spring) return {...v, from: v.from + d, to: v.to + d};
    if (Array.isArray(v.steps)) return {...v, steps: v.steps.map((s: any) => ({...s, v: s.v + d}))};
    if (typeof v.value === "number") return {...v, value: v.value + d};
  }
  return fail(`${where}：位置不是数或动画轨道（${JSON.stringify(v)}），不能平移；改用 hide 去掉，或换一个能平移的上层元素`);
};

/** 频道样式的 Shorts 卡片：米白卡纸、手绘墨线框、胶带，马克笔大字。坐标是画布坐标 */
export const cardElements = (c: Card): any => {
  const lines = c.headline.split("\n");
  const big = c.size ?? 74;
  const small = Math.round(big * 0.54);
  const pad = Math.round(big * 0.62);
  const height = Math.round(pad * 2 + (c.kicker ? small * 1.25 + 10 : 0) + lines.length * big * 1.08);
  const kids: any[] = [];
  if (c.kicker) kids.push({type: "text", text: c.kicker, font: {family: "marker", size: small, color: "coral"}, style: {marginBottom: 10}});
  kids.push({
    type: "text",
    text: c.headline,
    font: {family: "marker", size: big, color: "ink", lineHeight: 1.08, stroke: {width: 2, color: "ink"}},
    style: {whiteSpace: "pre-line"},
  });
  const children: any[] = [
    {
      type: "inkCard",
      seed: c.seed ?? 12,
      heavy: true,
      fill: "card",
      x: 0,
      y: 0,
      width: c.width,
      height,
      children: [{type: "group", x: pad, y: pad, right: pad, children: kids}],
    },
    {type: "image", src: "@paper/tape/cream-long.png", x: c.width / 2 - 110, y: -30, width: 220, rotate: -3},
  ];
  if (c.arrow) {
    const w = 150;
    const h = 150;
    const d =
      c.arrow === "down"
        ? "M75 8 C70 50 80 90 75 128 M40 96 L75 134 L110 92"
        : c.arrow === "right"
          ? "M8 75 C50 70 90 80 128 75 M96 40 L134 75 L92 110"
          : "M142 75 C100 70 60 80 22 75 M54 40 L16 75 L58 110";
    children.push({
      type: "path",
      x: c.arrow === "down" ? c.width / 2 - w / 2 : c.arrow === "right" ? c.width - 30 : -w + 30,
      y: c.arrow === "down" ? height - 10 : height / 2 - h / 2,
      width: w,
      height: h,
      viewBox: `0 0 ${w} ${h}`,
      paths: [{d, stroke: "coral", strokeWidth: 9, linecap: "round", linejoin: "round"}],
    });
  }
  const el: any = {type: "group", id: c.id, x: c.x, y: c.y, width: c.width, height, children};
  if (c.rotate !== undefined) el.rotate = c.rotate;
  if (c.appear !== undefined) {
    // 拍上纸：从 appear 起出现，不透明度和缩放用同一个弹簧（频道“贴上去”的写法）
    el.show = [{from: c.appear}];
    const spring = {start: c.appear, damping: 12, stiffness: 220, mass: 0.45};
    el.opacity = {spring, from: 0, to: 1};
    el.scale = {spring, from: 0.7, to: 1};
  }
  return el;
};

/** 把一句话的词分成一条条胶带：每行不超过 maxChars 个字符，每条不超过 maxLines 行。
 *  在所有分法里挑代价最小的：条数少、每条不太短、不留单个词、断在标点处；每条里的行按长度均分。 */
export const chunkSentence = (s: any, maxChars: number, maxLines: number): any[] => {
  const words: any[] = s.lines.flat().map((w: any) => ({...w}));
  const len = (ws: any[]) => ws.reduce((n, w, i) => n + w.text.length + (i ? 1 : 0), 0);
  const punct = (w: any) => (/[.?!]["”’]?$/.test(w.text) ? 2 : /[,;:—]["”’]?$/.test(w.text) ? 1 : 0);
  /** 一条胶带里的分行：放得下就一行，否则在最均匀、尽量带标点的地方断开；放不下返回 null */
  const lines = (ws: any[], n: number): any[][] | null => {
    if (len(ws) <= maxChars) return [ws];
    if (n <= 1) return null;
    let best: any[][] | null = null;
    let bestCost = Infinity;
    for (let k = 1; k < ws.length; k++) {
      const head = ws.slice(0, k);
      if (len(head) > maxChars) break;
      const rest = lines(ws.slice(k), n - 1);
      if (!rest) continue;
      const cost = Math.max(len(head), ...rest.map(len)) - Math.min(len(head), ...rest.map(len)) - punct(ws[k - 1]) * 3;
      if (cost < bestCost) {
        bestCost = cost;
        best = [head, ...rest];
      }
    }
    return best;
  };
  const n = words.length;
  const best: Array<{cost: number; from: number; ls: any[][]} | null> = Array(n + 1).fill(null);
  best[0] = {cost: 0, from: -1, ls: []};
  for (let i = 1; i <= n; i++) {
    for (let j = i - 1; j >= 0; j--) {
      if (!best[j]) continue;
      const ws = words.slice(j, i);
      const ls = lines(ws, maxLines);
      if (!ls) {
        if (len(ws) > maxChars * maxLines) break;
        continue;
      }
      const last = i === n;
      const c =
        best[j]!.cost +
        10 +
        (ws.length === 1 ? 40 : 0) +
        Math.max(0, maxChars * maxLines * 0.75 - len(ws)) ** 2 / 8 +
        (last ? 0 : [8, 0, -4][punct(ws[ws.length - 1])]);
      if (!best[i] || c < best[i]!.cost) best[i] = {cost: c, from: j, ls};
    }
  }
  if (!best[n]) return fail(`这句话有词比一行还长（每行 ${maxChars} 个字符）：${words.map((w) => w.text).join(" ")}`);
  const chunks: any[][][] = [];
  for (let i = n; i > 0; i = best[i]!.from) chunks.unshift(best[i]!.ls);
  return chunks.map((ls, i) => {
    const first = ls[0][0];
    const next = chunks[i + 1]?.[0][0];
    const start = i === 0 ? s.start : first.start;
    const end = next ? next.start : s.end;
    for (const l of ls) for (const w of l) if (w.end > end) w.end = end;
    return {start: r3(start), end: r3(end), lines: ls};
  });
};

/** 接缝处的停顿最长几秒 */
export const JOINT_MAX_PAUSE = 0.6;
/** 切点离被删句子的字至少几秒：不带进它的起音和余音（逐词时间表的词尾常比真正的余音早几十毫秒） */
const JOINT_EDGE = 0.06;
/** 切点离留下的字至少几秒 */
const JOINT_KEEP = 0.03;

/** 删句的切点。prevEnd 是前一句（留下的）最后一个词说完，dropStart、dropEnd 是被删的句子开口和说完，nextStart 是后一句（留下的）开口。
 *  接缝处的停顿取原来前后两处停顿里长的那个（最长 JOINT_MAX_PAUSE），前后各分一半，不够分时不越过被删句子的字；切点对齐到帧。
 *  取整到帧后停顿超过 JOINT_MAX_PAUSE 时，把取整往外进得多的那一头往里收一帧（收了会碰到字就收另一头），停顿仍不超过最长值。
 *  返回前一段的止点、后一段的起点（全片时间）和接缝处实际的停顿 */
export const jointCut = (prevEnd: number, dropStart: number, dropEnd: number, nextStart: number, fps = FPS): {end: number; start: number; pause: number} => {
  const before = dropStart - prevEnd;
  const after = nextStart - dropEnd;
  const pause = Math.min(JOINT_MAX_PAUSE, Math.max(before, after));
  const b = Math.max(0, Math.min(pause / 2, after - JOINT_EDGE));
  const a = Math.max(0, Math.min(pause - b, before - JOINT_EDGE));
  const ok = (fe: number, fs: number) =>
    fe / fps >= prevEnd + JOINT_KEEP && fe / fps <= dropStart - JOINT_EDGE / 2 && fs / fps <= nextStart - JOINT_KEEP && fs / fps >= dropEnd + JOINT_EDGE / 2;
  /** 报出来的停顿（切点按毫秒记） */
  const pauseOf = (fe: number, fs: number) => r3(r3(fe / fps) - prevEnd + (nextStart - r3(fs / fps)));
  let fe = Math.round((prevEnd + a) * fps);
  let fs = Math.round((nextStart - b) * fps);
  if (pauseOf(fe, fs) > JOINT_MAX_PAUSE + 1e-9) {
    // 前一截往后进了多少、后一截往前进了多少：先收进得多的那头
    const tries: Array<[number, number]> = fe / fps - (prevEnd + a) >= nextStart - b - fs / fps ? [[fe - 1, fs], [fe, fs + 1]] : [[fe, fs + 1], [fe - 1, fs]];
    const pick = tries.find(([e, s]) => ok(e, s));
    if (pick) [fe, fs] = pick;
  }
  if (!ok(fe, fs)) {
    return fail(`删句的接缝太挤（前一句 ${prevEnd} 秒说完、被删的 ${dropStart}–${dropEnd} 秒、后一句 ${nextStart} 秒开口）：前后停顿不够切，换一处删`);
  }
  const end = r3(fe / fps);
  const start = r3(fs / fps);
  return {end, start, pause: pauseOf(fe, fs)};
};

export const buildShort = (d: Raw, specIn: unknown): {data: Raw; plan: ShortPlan; zones?: ShortZones} => {
  const parsed = shortSpecSchema.safeParse(specIn);
  if (!parsed.success) {
    return fail(`Shorts 设计不合法：\n${parsed.error.issues.map((i) => `  ${i.path.join(".")}：${i.message}`).join("\n")}`);
  }
  const spec = parsed.data;
  const {layout, route, words} = structuredClone(d);
  const {from, to} = spec;
  if (!(to > from)) fail(`to（${to}）要晚于 from（${from}）`);
  const drops = [...spec.drop].sort((x, y) => x.from - y.from);
  if (!drops.length && to - from > 60) fail(`正文 ${r3(to - from)} 秒，超过 60 秒（加上片尾引导也不超过 60 秒）`);
  const duration = r3(to + spec.tail.duration);
  const zs = spec.zones;
  if (drops.length && !zs) fail("删句 drop 只用于分区版式（Shorts 设计里写 zones）");
  const cold = zs?.coldOpen;
  const coldLen = cold ? r3(cold.to - cold.from) : 0;
  if (!drops.length && duration - from + coldLen > 60) fail(`${cold ? "冷开场、" : ""}正文加片尾引导共 ${r3(duration - from + coldLen)} 秒，超过 60 秒`);
  if (!zs && (spec.captions.scale === undefined || spec.captions.bottom === undefined)) fail("captions 要写 scale 和 bottom（分区版式 zones 才不用写）");
  if (zs) {
    const {width, height} = ZONES.picture;
    if (spec.frame.width !== width || spec.frame.height !== height) fail(`分区版式的 frame 要是画面条的渲染尺寸 ${width}×${height}（现在是 ${spec.frame.width}×${spec.frame.height}）`);
    if (cold) {
      if (!(cold.to > cold.from)) fail(`zones.coldOpen 的 to（${cold.to}）要晚于 from（${cold.from}）`);
      if (cold.from < from || cold.to > to) fail(`zones.coldOpen（${cold.from}–${cold.to}）要在正文 ${from}–${to} 里面`);
      if (coldLen > 3) fail(`冷开场 ${coldLen} 秒，最多 3 秒`);
    }
    if (zs.list) {
      if (zs.list.at < from || zs.list.at > to) fail(`zones.list.at（${zs.list.at}）要在正文 ${from}–${to} 里面`);
      zs.list.items.forEach((it, i) => {
        if (it.at < zs.list!.at) fail(`zones.list.items[${i}] 的 at（${it.at}）要不早于清单出现的 at（${zs.list!.at}）`);
        if (!(it.done > it.at)) fail(`zones.list.items[${i}] 的 done（${it.done}）要晚于 at（${it.at}）`);
        if (it.done > to) fail(`zones.list.items[${i}] 的 done（${it.done}）要在正文止点 ${to} 之前`);
        const prev = zs.list!.items[i - 1];
        if (prev && it.at < prev.at) fail(`zones.list.items[${i}] 的 at 要不早于上一项`);
      });
    }
  }
  const warnings: string[] = [];

  // ---- 逐词时间表：from–to 里的整句；句子跨过 from 或 to 时报错 ----
  const all: any[] = words.sentences;
  const kept: any[] = [];
  /** 每段删句里删掉的句子 */
  const droppedBy: any[][] = drops.map(() => []);
  const span = (s: any) => {
    const ws = s.lines.flat();
    return {a: ws[0].start as number, b: ws[ws.length - 1].end as number, text: ws.map((w: any) => w.text).join(" ")};
  };
  all.forEach((s, i) => {
    const {a, b} = span(s);
    if (a >= from - 1e-6 && b <= to + 1e-6) {
      const k = drops.findIndex((d) => b > d.from + 1e-6 && a < d.to - 1e-6);
      if (k < 0) kept.push(s);
      else if (a >= drops[k].from - 1e-6 && b <= drops[k].to + 1e-6) droppedBy[k].push(s);
      else fail(`sentences[${i}]（${a}–${b} 秒说）跨过了删句 drop[${k}] 的起止 ${drops[k].from}–${drops[k].to}：删句要删整句，起止落在句子边界`);
    } else if (b > from + 1e-6 && a < to - 1e-6) fail(`sentences[${i}]（${a}–${b} 秒说）跨过了起止 ${from}–${to}，起止要落在句子边界`);
  });
  if (!kept.length) fail(`${from}–${to} 里没有完整的句子`);

  // ---- 删句：每段删句前后留下的句子之间切开，正文变成几段 ----
  const cuts: Array<{end: number; start: number; pause: number; dropped: string; why: string}> = [];
  drops.forEach((d, k) => {
    if (!droppedBy[k].length) fail(`drop[${k}]（${d.from}–${d.to}）里没有完整的句子`);
    const first = span(droppedBy[k][0]);
    const last = span(droppedBy[k][droppedBy[k].length - 1]);
    const prev = kept.filter((s) => span(s).b <= first.a + 1e-6).pop();
    const next = kept.find((s) => span(s).a >= last.b - 1e-6);
    if (!prev || !next) fail(`drop[${k}] 删到了正文的第一句或最后一句：改 from、to 就行，不用删句`);
    if (cuts.length && span(prev).b < cuts[cuts.length - 1].start) fail(`drop[${k - 1}] 和 drop[${k}] 之间没有留下的句子：连着删就写成一段`);
    const c = jointCut(span(prev).b, first.a, last.b, span(next).a);
    cuts.push({...c, dropped: droppedBy[k].map((s) => span(s).text).join(" "), why: d.why});
  });
  const pieces = drops.length
    ? cuts.reduce<Array<{from: number; to: number}>>((ps, c) => [...ps.slice(0, -1), {...ps[ps.length - 1], to: c.end}, {from: c.start, to: duration}], [{from, to: duration}])
    : undefined;
  /** 全片时间 t 是不是在删掉的那几段里 */
  const isDropped = (t: number) => cuts.some((c) => t > c.end + 1e-6 && t < c.start - 1e-6);
  if (drops.length) {
    const total = r3(coldLen + pieces!.reduce((n, p) => n + p.to - p.from, 0));
    if (total > 60) fail(`删句后${cold ? "冷开场、" : ""}正文加片尾引导共 ${total} 秒，超过 60 秒`);
    if (cold && cuts.some((c) => cold.to > c.end + 1e-6 && cold.from < c.start - 1e-6)) fail(`冷开场（${cold.from}–${cold.to}）不能用删掉的句子`);
    if (zs?.list) {
      if (isDropped(zs.list.at)) fail(`zones.list.at（${zs.list.at}）落在删掉的句子里`);
      zs.list.items.forEach((it, i) => {
        if (isDropped(it.at) || isDropped(it.done)) fail(`zones.list.items[${i}] 的 at 或 done 落在删掉的句子里`);
      });
    }
  }
  const firstWord = kept[0].lines.flat()[0];
  const lastWords = kept[kept.length - 1].lines.flat();
  const lastWord = lastWords[lastWords.length - 1];
  if (firstWord.start - from > 1.0) warnings.push(`第一个词在 ${firstWord.start} 秒才开口，比 from 晚 ${r3(firstWord.start - from)} 秒：开头 1–2 秒的钩子要靠画面`);
  const sentences = kept.flatMap((s) => {
    const clipped = {...s, start: Math.max(s.start, from), end: Math.min(s.end, duration)};
    return chunkSentence(clipped, spec.captions.maxChars, spec.captions.maxLines);
  });
  const allWords = all.flatMap((s) => s.lines.flat());
  const nextWord = allWords[allWords.indexOf(lastWord) + 1];
  const audioTo = r3(Math.min(to + 0.35, nextWord ? nextWord.start - 0.06 : to + 0.35, duration));

  // ---- 画布布局 ----
  const stationIds = new Set(layout.stations.map((s: any) => s.id));
  for (const id of spec.keep.stations) if (!stationIds.has(id)) fail(`keep.stations 里的站点 ${id} 不存在（有：${[...stationIds].join("、")}）`);
  const decorIds = new Set(layout.decor.map((g: any) => g.id));
  for (const id of spec.keep.decor) if (!decorIds.has(id)) fail(`keep.decor 里的页边装饰组 ${id} 不存在（有：${[...decorIds].join("、")}）`);
  const hide = new Set(spec.hide);
  const found = new Set<string>();
  const dropped: string[] = [];
  layout.stations = layout.stations
    .filter((s: any) => spec.keep.stations.includes(s.id))
    .map((s: any) => ({...s, elements: prune(s.elements, hide, to, found, dropped)}));
  layout.decor = layout.decor
    .filter((g: any) => spec.keep.decor.includes(g.id))
    .map((g: any) => ({...g, elements: prune(g.elements, hide, to, found, dropped)}));
  for (const id of hide) if (!found.has(id)) fail(`hide 里的元素 ${id} 在保留的站点和页边装饰里找不到`);
  if (dropped.length) warnings.push(`to 之后才出现的 ${dropped.length} 个元素已去掉：${dropped.join("、")}`);

  const tops = new Map<string, {el: any; where: string}>();
  for (const s of layout.stations) s.elements.forEach((el: any, i: number) => el.id && tops.set(el.id, {el, where: `站点 ${s.id}.elements[${i}]`}));
  for (const g of layout.decor) g.elements.forEach((el: any, i: number) => el.id && tops.set(el.id, {el, where: `页边装饰 ${g.id}.elements[${i}]`}));
  const moved = new Set<string>();
  for (const m of spec.moves) {
    for (const id of m.ids) {
      const hit = tops.get(id);
      if (!hit) fail(`moves 里的 ${id} 不是保留站点或页边装饰的顶层元素`);
      if (moved.has(id)) fail(`moves 里 ${id} 出现了两次`);
      moved.add(id);
      const {el, where} = hit!;
      if (el.x === undefined && el.right === undefined) fail(`${where}（${id}）没有写 x，不能平移`);
      if (el.y === undefined && el.bottom === undefined) fail(`${where}（${id}）没有写 y，不能平移`);
      if (el.x !== undefined) el.x = shift(el.x, m.dx, `${where}.x`);
      else el.right = shift(el.right, -m.dx, `${where}.right`);
      if (el.y !== undefined) el.y = shift(el.y, m.dy, `${where}.y`);
      else el.bottom = shift(el.bottom, -m.dy, `${where}.bottom`);
    }
  }
  for (const st of spec.set) {
    let hit = false;
    const visit = (els: any[]) => {
      for (const el of els) {
        if (el.id === st.id) {
          hit = true;
          for (const [k, v] of Object.entries(st.fields)) {
            if (v === null) delete el[k];
            else el[k] = v;
          }
        }
        if (Array.isArray(el.children)) visit(el.children);
        if (el.type === "part" && el.params && Array.isArray(el.params.children)) visit(el.params.children);
      }
    };
    for (const s of layout.stations) visit(s.elements);
    for (const g of layout.decor) visit(g.elements);
    if (!hit) fail(`set 里的元素 ${st.id} 在保留的站点和页边装饰里找不到`);
  }
  // 保留下来、在片尾引导里还在动的元素：提醒看一眼
  const late: string[] = [];
  for (const [id, {el}] of tops) if (timesIn(el).some((t) => t > to + 1e-6 && t < duration)) late.push(id);
  if (late.length) warnings.push(`这些元素在片尾引导（${to}–${duration} 秒）里还有动画，截帧看一眼，需要时放进 hide：${late.join("、")}`);
  if (spec.cards.length) layout.decor.push({id: "short-cards", z: 25, elements: spec.cards.map(cardElements)});

  // ---- 路线 ----
  const offsets = [...spec.zig].sort((a, b) => a.from - b.from);
  const offsetAt = (t: number) => offsets.filter((o) => o.from <= t + 1e-9).pop() ?? offsets[0];
  const acts: any[] = route.zig.actions.filter((a: any) => a.end > from && a.start < to).map((a: any) => ({...a, end: Math.min(a.end, to)}));
  if (!acts.length || acts[0].start > from + 1e-6) fail(`${from} 秒时小炸没有动作，路线不完整`);
  let t = to;
  for (const a of spec.tail.actions) {
    acts.push({action: a.action, facing: a.facing, start: r3(t), end: r3(t + a.duration)});
    t += a.duration;
  }
  acts[acts.length - 1].end = duration;
  const pathFrom = Math.min(acts[0].start, from);
  let pathKeys = cutKeys(route.zig.path, to, ["x", "y"]);
  const before = pathKeys.filter((k: any) => k.t <= pathFrom).pop();
  pathKeys = pathKeys.filter((k: any) => k.t >= pathFrom);
  if (before && (!pathKeys.length || pathKeys[0].t > pathFrom)) pathKeys.unshift(before);
  pathKeys = pathKeys.map((k: any) => {
    const o = offsetAt(k.t);
    return {...k, x: r3(k.x + o.dx), y: r3(k.y + o.dy)};
  });
  const lastKey = pathKeys[pathKeys.length - 1];
  if (lastKey.t < duration) pathKeys.push({t: duration, x: lastKey.x, y: lastKey.y});
  const holds = (route.zig.holds ?? [])
    .filter((h: any) => h.end > from && h.start < to)
    .map((h: any) => {
      const out = {...h, end: Math.min(h.end, to)};
      if (out.until !== undefined && out.until <= out.end) delete out.until;
      if (out.until === undefined) delete out.fade;
      return out;
    });
  const cam = spec.camera;
  if (cam[0].t > from + 1e-6) fail(`镜头第一个关键帧（${cam[0].t} 秒）要不晚于 from（${from}）`);
  if (cam[cam.length - 1].t < to) warnings.push(`镜头最后一个关键帧在 ${cam[cam.length - 1].t} 秒，片尾引导里镜头不动`);
  const out = {
    version: route.version,
    duration,
    frame: spec.frame,
    ...(zs ? {} : {captions: {scale: spec.captions.scale, bottom: spec.captions.bottom, seamless: true}}),
    camera: {keys: cam.map((k) => ({...k}))},
    zig: {...route.zig, path: pathKeys, actions: acts, holds},
    audio: [],
    sfx: [],
  };
  // 小炸每秒在画面里的位置：脚底落在画面外时提醒
  for (let s = Math.ceil(from); s <= duration; s += 1) {
    if (isDropped(s)) continue;
    const c = {
      x: sampleKeys(cam.map((k) => ({t: k.t, v: k.x, ease: k.ease})), s),
      y: sampleKeys(cam.map((k) => ({t: k.t, v: k.y, ease: k.ease})), s),
      scale: sampleKeys(cam.map((k) => ({t: k.t, v: k.scale, ease: k.ease})), s),
    };
    const fx = sampleKeys(pathKeys.map((k: any) => ({t: k.t, v: k.x, ease: k.ease})), s);
    const fy = sampleKeys(pathKeys.map((k: any) => ({t: k.t, v: k.y, ease: k.ease})), s);
    const px = spec.frame.width / 2 + (fx - c.x) * c.scale;
    const head = spec.frame.height / 2 + (fy - route.zig.height * 0.75 - c.y) * c.scale;
    if (px < 0 || px > spec.frame.width || head < 0 || head > spec.frame.height) {
      warnings.push(`${s} 秒：小炸不在画面里（脚底横向 ${Math.round(px)}、头部纵向 ${Math.round(head)} 画面像素）`);
    }
  }

  const zones: ShortZones | undefined = zs
    ? {from, to, duration, ...(cold ? {coldOpen: {...cold}} : {}), ...(pieces ? {pieces} : {}), hook: zs.hook, ...(zs.list ? {list: zs.list} : {}), cta: zs.cta}
    : undefined;
  const joints: Joint[] = cuts.map((c) => ({at: r3(shortTimeOf(zones!, c.start, FPS)!), cut: [c.end, c.start], pause: c.pause, dropped: c.dropped, why: c.why}));
  const plan: ShortPlan = {
    name: spec.name,
    from,
    to,
    duration,
    ...(cold ? {coldOpen: {...cold}} : {}),
    length: r3(zones ? shortLength(zones) : duration - from),
    ...(pieces ? {pieces} : {}),
    joints,
    frames: [Math.round(from * FPS), Math.round(duration * FPS) - 1],
    audioFrom: from,
    audioTo,
    captions: sentences.length,
    warnings,
  };
  return {data: {layout, route: out, words: {...words, sentences}}, plan, ...(zones ? {zones} : {})};
};

export {ShortError};
