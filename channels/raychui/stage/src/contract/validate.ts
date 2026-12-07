// 校验本期数据：先查结构（缺字段、类型），再查语义（时间倒序、超出画布、跨文件一致）。
// 每条问题都指明文件和字段位置。
import {z} from "zod";
import {PALETTE} from "../theme";
import {
  type Element,
  type EpisodeData,
  type Layout,
  type Route,
  type Track,
  type Words,
  PARTS,
  layoutSchema,
  routeSchema,
  wordsSchema,
} from "./schema";

z.config(z.locales.zhCN());

export type DataFile = "layout.json" | "route.json" | "words.json";
export type Problem = {file: DataFile; path: string; message: string};
export type ValidationResult = {ok: true; data: EpisodeData} | {ok: false; problems: Problem[]};

export const formatPath = (path: ReadonlyArray<PropertyKey>): string =>
  path.reduce<string>((acc, p) => (typeof p === "number" ? `${acc}[${p}]` : acc ? `${acc}.${String(p)}` : String(p)), "");

export const formatProblems = (problems: Problem[]): string =>
  problems.map((p) => `${p.file} › ${p.path || "（顶层）"}：${p.message}`).join("\n");

const structural = <T>(file: DataFile, schema: z.ZodType<T>, raw: unknown, out: Problem[]): T | null => {
  const r = schema.safeParse(raw);
  if (r.success) return r.data;
  for (const issue of r.error.issues) {
    // discriminatedUnion 在 type 不认识时给出整体报错，补上可选值
    out.push({file, path: formatPath(issue.path), message: issue.message});
  }
  return null;
};

// ---------- 语义检查 ----------

type Ctx = {file: DataFile; out: Problem[]};
const add = (c: Ctx, path: string, message: string) => c.out.push({file: c.file, path, message});

const checkAscending = (c: Ctx, path: string, ts: number[], what: string, strict = true) => {
  for (let i = 1; i < ts.length; i++) {
    if (strict ? ts[i] <= ts[i - 1] : ts[i] < ts[i - 1]) {
      add(c, `${path}[${i}].t`, `${what}时间倒序或重复（${ts[i]} 不晚于上一个 ${ts[i - 1]}）`);
    }
  }
};

/** 轨道可能取到的数值（用于画布范围检查） */
const trackValues = (tr: Track | string): number[] => {
  if (typeof tr === "string") return [];
  if (typeof tr === "number") return [tr];
  if (tr.value !== undefined) return [tr.value];
  if (tr.keys) return tr.keys.map((k) => k.v);
  if (tr.steps) return tr.steps.map((s) => s.v);
  return [];
};

const checkTrack = (c: Ctx, path: string, tr: Track | string | undefined) => {
  if (tr === undefined || typeof tr === "number" || typeof tr === "string") return;
  if (tr.keys) checkAscending(c, `${path}.keys`, tr.keys.map((k) => k.t), "关键帧");
  if (tr.steps) checkAscending(c, `${path}.steps`, tr.steps.map((s) => s.t), "切换点");
  if (tr.over && tr.over.end <= tr.over.start) add(c, `${path}.over`, `end（${tr.over.end}）必须晚于 start（${tr.over.start}）`);
  if (tr.wave) {
    if (tr.wave.to <= tr.wave.from) add(c, `${path}.wave`, `to（${tr.wave.to}）必须晚于 from（${tr.wave.from}）`);
    if (typeof tr.wave.amp !== "number") checkAscending(c, `${path}.wave.amp.keys`, tr.wave.amp.keys.map((k) => k.t), "关键帧");
  }
};

const isColorOk = (v: string) => v.startsWith("#") || v.startsWith("rgb") || v === "transparent" || v in PALETTE;
const checkColor = (c: Ctx, path: string, v: string | undefined) => {
  if (v !== undefined && !isColorOk(v)) {
    add(c, path, `未知颜色名“${v}”（可用：${Object.keys(PALETTE).join("、")}，或写 #RRGGBB）`);
  }
};

const TRACK_FIELDS = ["x", "y", "opacity", "rotate", "scale", "translateX", "translateY", "wipe"] as const;

const checkElement = (c: Ctx, path: string, el: Element) => {
  for (const f of TRACK_FIELDS) checkTrack(c, `${path}.${f}`, el[f]);
  if (el.background !== undefined) {
    if (typeof el.background === "string") checkColor(c, `${path}.background`, el.background);
    else {
      checkAscending(c, `${path}.background.steps`, el.background.steps.map((s) => s.t), "切换点");
      el.background.steps.forEach((s, i) => checkColor(c, `${path}.background.steps[${i}].v`, s.v));
    }
  }
  el.show?.forEach((w, i) => {
    if (w.from !== undefined && w.to !== undefined && w.to <= w.from) {
      add(c, `${path}.show[${i}]`, `to（${w.to}）必须晚于 from（${w.from}）`);
    }
  });
  switch (el.type) {
    case "image":
      if (typeof el.src !== "string") checkAscending(c, `${path}.src.steps`, el.src.steps.map((s) => s.t), "切换点");
      break;
    case "text":
      checkColor(c, `${path}.font.color`, el.font.color);
      checkColor(c, `${path}.font.stroke.color`, el.font.stroke?.color);
      break;
    case "frames":
      if (el.clock.end <= el.clock.start) add(c, `${path}.clock`, `end（${el.clock.end}）必须晚于 start（${el.clock.start}）`);
      break;
    case "path":
      el.paths.forEach((p, i) => {
        checkTrack(c, `${path}.paths[${i}].opacity`, p.opacity);
        checkTrack(c, `${path}.paths[${i}].draw`, p.draw);
        checkColor(c, `${path}.paths[${i}].stroke`, p.stroke);
        checkColor(c, `${path}.paths[${i}].fill`, p.fill);
      });
      break;
    case "inkCard":
      checkColor(c, `${path}.fill`, el.fill);
      break;
    case "placeholder":
      checkColor(c, `${path}.color`, el.color);
      break;
  }
  if (el.type === "group" || el.type === "inkCard") {
    el.children?.forEach((ch, i) => checkElement(c, `${path}.children[${i}]`, ch));
  }
};

/** 顶层元素的锚点（left/top）换算到画布坐标后不得超出画布 */
const checkInCanvas = (c: Ctx, path: string, el: Element, ox: number, oy: number, W: number, H: number) => {
  for (const [axis, origin, limit] of [
    ["x", ox, W],
    ["y", oy, H],
  ] as const) {
    const tr = el[axis];
    if (tr === undefined) continue;
    for (const v of trackValues(tr)) {
      const abs = origin + v;
      if (abs < 0 || abs > limit) {
        add(c, `${path}.${axis}`, `位置超出画布（换算到画布是 ${abs}，画布范围 0–${limit}）`);
        break;
      }
    }
  }
};

const checkLayout = (layout: Layout, out: Problem[]) => {
  const c: Ctx = {file: "layout.json", out};
  const {width: W, height: H} = layout.canvas;
  checkColor(c, "canvas.color", layout.canvas.color);
  const ids = new Set<string>();
  const uniq = (path: string, id: string) => {
    if (ids.has(id)) add(c, path, `id “${id}” 重复`);
    ids.add(id);
  };
  layout.decor.forEach((d, di) => {
    uniq(`decor[${di}].id`, d.id);
    d.elements.forEach((el, i) => {
      checkElement(c, `decor[${di}].elements[${i}]`, el);
      checkInCanvas(c, `decor[${di}].elements[${i}]`, el, 0, 0, W, H);
    });
  });
  layout.stations.forEach((s, si) => {
    const p = `stations[${si}]`;
    uniq(`${p}.id`, s.id);
    const r = s.region;
    if (r.width <= 0 || r.height <= 0) add(c, `${p}.region`, "region 的宽高必须大于 0");
    if (r.x < 0 || r.y < 0 || r.x + r.width > W || r.y + r.height > H) {
      add(c, `${p}.region`, `站点区域超出画布（${r.x},${r.y} 起 ${r.width}×${r.height}，画布 ${W}×${H}）`);
    }
    s.elements.forEach((el, i) => {
      checkElement(c, `${p}.elements[${i}]`, el);
      checkInCanvas(c, `${p}.elements[${i}]`, el, r.x, r.y, W, H);
    });
  });
};

const checkRoute = (route: Route, layout: Layout | null, out: Problem[]) => {
  const c: Ctx = {file: "route.json", out};
  const D = route.duration;
  const inDur = (path: string, t: number) => {
    if (t > D) add(c, path, `时间 ${t} 超出成片总长 ${D}`);
  };
  const cam = route.camera.keys;
  checkAscending(c, "camera.keys", cam.map((k) => k.t), "镜头关键帧");
  const zp = route.zig.path;
  checkAscending(c, "zig.path", zp.map((k) => k.t), "小炸位置关键帧");
  cam.forEach((k, i) => inDur(`camera.keys[${i}].t`, k.t));
  zp.forEach((k, i) => inDur(`zig.path[${i}].t`, k.t));
  if (layout) {
    const {width: W, height: H} = layout.canvas;
    const inCanvas = (path: string, x: number, y: number, what: string) => {
      if (x < 0 || x > W) add(c, `${path}.x`, `${what}超出画布（x=${x}，画布宽 ${W}）`);
      if (y < 0 || y > H) add(c, `${path}.y`, `${what}超出画布（y=${y}，画布高 ${H}）`);
    };
    cam.forEach((k, i) => inCanvas(`camera.keys[${i}]`, k.x, k.y, "镜头中心"));
    zp.forEach((k, i) => inCanvas(`zig.path[${i}]`, k.x, k.y, "小炸位置"));
  }
  const acts = route.zig.actions;
  acts.forEach((a, i) => {
    const p = `zig.actions[${i}]`;
    if (a.end <= a.start) add(c, `${p}.end`, `动作结束（${a.end}）必须晚于开始（${a.start}）`);
    inDur(`${p}.end`, a.end);
    if (i > 0 && a.start < acts[i - 1].end) {
      add(c, `${p}.start`, `动作时间倒序或重叠（${a.start} 早于上一个动作结束 ${acts[i - 1].end}）`);
    }
    // 动作库里一个动作持续到下一个开始，所以按动作取用时动作要首尾相接
    if (route.zig.source.kind === "library" && i > 0 && a.start > acts[i - 1].end) {
      add(c, `${p}.start`, `按动作库取用时动作要首尾相接（${a.start} 晚于上一个动作结束 ${acts[i - 1].end}）`);
    }
  });
  route.zig.holds.forEach((h, i) => {
    const p = `zig.holds[${i}]`;
    if (h.end <= h.start) add(c, `${p}.end`, `结束（${h.end}）必须晚于开始（${h.start}）`);
    inDur(`${p}.end`, h.end);
    if (!(h.item in route.zig.source.items)) add(c, `${p}.item`, `小炸来源里没有道具“${h.item}”`);
    if (route.zig.source.kind !== "library" && (h.rotate !== undefined || h.onPage !== undefined)) {
      add(c, p, "rotate、onPage 只能在按动作库取用小炸时用（zig.source.kind = library）");
    }
    if (h.until !== undefined) {
      if (h.onPage !== true && h.onPage !== "after") add(c, `${p}.until`, "until 只和 onPage: true 或 \"after\" 一起用（放下后留在纸上到这一刻）");
      if (h.until <= h.end) add(c, `${p}.until`, `until（${h.until}）必须晚于放下的时刻 end（${h.end}）`);
      inDur(`${p}.until`, h.until);
      if (h.fade !== undefined && h.until - h.fade < h.end) add(c, `${p}.fade`, `fade（${h.fade}）不能长过放下到 until 之间（${Math.round((h.until - h.end) * 1000) / 1000} 秒）`);
    } else if (h.fade !== undefined) {
      add(c, `${p}.fade`, "fade 只和 until 一起用（留在纸上的最后几秒淡出）");
    }
    if (h.from !== undefined) {
      if (h.onPage !== true && h.onPage !== "before") add(c, `${p}.from`, "from 只和 onPage: true 或 \"before\" 一起用（拿起之前从这一刻起留在纸上）");
      if (h.from >= h.start) add(c, `${p}.from`, `from（${h.from}）必须早于拿起的时刻 start（${h.start}）`);
      if (h.fadeIn !== undefined && h.from + h.fadeIn > h.start) add(c, `${p}.fadeIn`, `fadeIn（${h.fadeIn}）不能长过 from 到拿起之间（${Math.round((h.start - h.from) * 1000) / 1000} 秒）`);
    } else if (h.fadeIn !== undefined) {
      add(c, `${p}.fadeIn`, "fadeIn 只和 from 一起用（拿起之前留在纸上的头几秒淡入）");
    }
    checkTrack(c, `${p}.rotate`, h.rotate);
  });
  route.sfx.forEach((s, i) => inDur(`sfx[${i}].at`, s.at));
  route.audio.forEach((a, i) => {
    if (a.at !== undefined) inDur(`audio[${i}].at`, a.at);
    if (a.end === undefined) return;
    if (a.at === undefined && a.end <= 0) add(c, `audio[${i}].end`, `收住时刻（${a.end}）必须大于 0`);
    if (a.at !== undefined && a.end <= a.at) add(c, `audio[${i}].end`, `收住时刻（${a.end}）必须晚于开始播放的时刻（${a.at}）`);
    inDur(`audio[${i}].end`, a.end);
  });
  if (route.front) checkFront(c, route.front, inDur);
};

/** 前景小炸：动作首尾相接、不走路；关键帧时间递增；都在片长以内 */
const checkFront = (c: Ctx, front: NonNullable<Route["front"]>, inDur: (path: string, t: number) => void) => {
  front.actions.forEach((a, i) => {
    const p = `front.actions[${i}]`;
    if (a.end <= a.start) add(c, `${p}.end`, `动作结束（${a.end}）必须晚于开始（${a.start}）`);
    inDur(`${p}.end`, a.end);
    if (a.action === "walk") add(c, `${p}.action`, "前景小炸没有路线，不能走路（位置用 front.keys 写）");
    if (i > 0 && a.start !== front.actions[i - 1].end) {
      add(c, `${p}.start`, `前景小炸的动作要首尾相接（${a.start} 不等于上一个动作结束 ${front.actions[i - 1].end}）`);
    }
  });
  checkAscending(c, "front.keys", front.keys.map((k) => k.t), "前景小炸关键帧");
  front.keys.forEach((k, i) => inDur(`front.keys[${i}].t`, k.t));
  if (front.backdrop) {
    if (front.backdrop.to <= front.backdrop.from) add(c, "front.backdrop.to", `虚化完成（${front.backdrop.to}）必须晚于开始（${front.backdrop.from}）`);
    inDur("front.backdrop.to", front.backdrop.to);
  }
  if (front.buttons) {
    const b = front.buttons;
    if (b.to <= b.from) add(c, "front.buttons.to", `按钮淡入完成（${b.to}）必须晚于开始（${b.from}）`);
    inDur("front.buttons.to", b.to);
    b.items.forEach((it, i) => {
      inDur(`front.buttons.items[${i}].at`, it.at);
      if (it.at < b.to) add(c, `front.buttons.items[${i}].at`, `按钮 ${it.id} 被点（${it.at}）早于按钮淡入完成（${b.to}）`);
    });
  }
};

const checkWords = (words: Words, route: Route | null, out: Problem[]) => {
  const c: Ctx = {file: "words.json", out};
  let prevEnd = -Infinity;
  let prevWordStart = -Infinity;
  words.sentences.forEach((s, si) => {
    const p = `sentences[${si}]`;
    if (s.end <= s.start) add(c, `${p}.end`, `句子结束（${s.end}）必须晚于开始（${s.start}）`);
    if (s.start < prevEnd) add(c, `${p}.start`, `句子时间倒序或重叠（${s.start} 早于上一句结束 ${prevEnd}）`);
    if (route && s.end > route.duration) add(c, `${p}.end`, `时间 ${s.end} 超出成片总长 ${route.duration}`);
    prevEnd = s.end;
    s.lines.forEach((line, li) =>
      line.forEach((w, wi) => {
        const wp = `${p}.lines[${li}][${wi}]`;
        if (w.end < w.start) add(c, `${wp}.end`, `词“${w.text}”结束（${w.end}）早于开始（${w.start}）`);
        if (w.start < prevWordStart) add(c, `${wp}.start`, `词“${w.text}”时间倒序（${w.start} 早于前一个词 ${prevWordStart}）`);
        if (w.start < s.start || w.end > s.end) {
          add(c, wp, `词“${w.text}”（${w.start}–${w.end}）不在所属句子的时间（${s.start}–${s.end}）内`);
        }
        prevWordStart = w.start;
      }),
    );
  });
};

// ---------- 纸面部件展开 ----------

/** 部件元素换成它展开出的基本元素（递归：展开结果和容器里还可能有部件）。部件上的共用字段落在展开结果的最外层。 */
const expandElement = (el: Element): Element => {
  if (el.type === "part") {
    const {type: _type, part, params, ...base} = el;
    return expandElement(PARTS[part].expand(params, base));
  }
  if ((el.type === "group" || el.type === "inkCard") && el.children) return {...el, children: el.children.map(expandElement)};
  return el;
};

/** 布局里的部件全部展开；之后的语义检查、素材检查和渲染都只看基本元素。 */
export const expandLayout = (layout: Layout): Layout => ({
  ...layout,
  decor: layout.decor.map((d) => ({...d, elements: d.elements.map(expandElement)})),
  stations: layout.stations.map((s) => ({...s, elements: s.elements.map(expandElement)})),
});

export const validateEpisode = (raw: {layout: unknown; route: unknown; words: unknown}): ValidationResult => {
  const problems: Problem[] = [];
  const parsed = structural("layout.json", layoutSchema, raw.layout, problems);
  const layout = parsed && expandLayout(parsed);
  const route = structural("route.json", routeSchema, raw.route, problems);
  const words = structural("words.json", wordsSchema, raw.words, problems);
  if (layout) checkLayout(layout, problems);
  if (route) checkRoute(route, layout, problems);
  if (words) checkWords(words, route, problems);
  if (problems.length || !layout || !route || !words) return {ok: false, problems};
  return {ok: true, data: {layout, route, words}};
};

/** 单独校验逐词时间表（还没有路线时用；不查是否超出成片总长）。 */
export const validateWords = (raw: unknown): {ok: true; data: Words} | {ok: false; problems: Problem[]} => {
  const problems: Problem[] = [];
  const words = structural("words.json", wordsSchema, raw, problems);
  if (words) checkWords(words, null, problems);
  if (problems.length || !words) return {ok: false, problems};
  return {ok: true, data: words};
};

// ---------- 素材引用 ----------

export type AssetRef = {file: DataFile; path: string; asset: string};

const framePath = (pattern: string, index: number) =>
  pattern.replace(/%0(\d+)d/, (_m, d: string) => String(index).padStart(Number(d), "0"));

/** 列出数据引用的全部素材（序列帧只列首尾两帧） */
export const listAssets = (data: EpisodeData): AssetRef[] => {
  const refs: AssetRef[] = [];
  const L = (path: string, asset: string) => refs.push({file: "layout.json", path, asset});
  const R = (path: string, asset: string) => refs.push({file: "route.json", path, asset});
  L("canvas.paper.src", data.layout.canvas.paper.src);
  const walk = (path: string, el: Element) => {
    if (el.type === "image") {
      if (typeof el.src === "string") L(`${path}.src`, el.src);
      else el.src.steps.forEach((s, i) => L(`${path}.src.steps[${i}].v`, s.v));
    }
    if (el.type === "frames") {
      L(`${path}.src`, framePath(el.src, 0));
      L(`${path}.src`, framePath(el.src, el.count - 1));
    }
    if (el.type === "group" || el.type === "inkCard") el.children?.forEach((ch, i) => walk(`${path}.children[${i}]`, ch));
  };
  data.layout.decor.forEach((d, di) => d.elements.forEach((el, i) => walk(`decor[${di}].elements[${i}]`, el)));
  data.layout.stations.forEach((s, si) => s.elements.forEach((el, i) => walk(`stations[${si}].elements[${i}]`, el)));
  const src = data.route.zig.source;
  if (src.kind === "sequence") {
    R("zig.source.src", framePath(src.src, 0));
    R("zig.source.src", framePath(src.src, src.count - 1));
  }
  for (const [name, item] of Object.entries(src.items)) R(`zig.source.items.${name}.src`, item.src);
  data.route.audio.forEach((a, i) => R(`audio[${i}].src`, a.src));
  data.route.sfx.forEach((s, i) => R(`sfx[${i}].src`, s.src));
  data.route.front?.buttons?.items.forEach((b, i) => {
    R(`front.buttons.items[${i}].off`, b.off);
    R(`front.buttons.items[${i}].on`, b.on);
    if (b.burst) R(`front.buttons.items[${i}].burst.src`, b.burst.src);
  });
  return refs;
};

export {framePath};
