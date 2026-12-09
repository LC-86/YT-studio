// 模板共用的零件：纸张（自带投影、胶带）、文字、线稿、动效。坐标一律是停住时的画面像素。
// 动效默认都是过程型（模板通用 7、节奏 4）：画出、擦出、滑入、长大、序列帧；弹出只给印章、数字、拍上去的纸条。
import {HOLD_SCALE, SIZE, FONT_FLOOR, textWidth} from "./sizes";

export type El = Record<string, any>;
export type Track = Record<string, any>;

export class SpecError extends Error {}

/** 一个站点的构建上下文：登记要做的贴图、写进尺寸清单、检查放不放得下 */
export class Kit {
  props = new Map<string, Record<string, unknown>>();
  sizes: Array<{id: string; kind: string; width: number; height: number; font?: number}> = [];
  tapeTurn = 0;
  constructor(
    readonly propsDir: string,
    readonly where: string,
  ) {}

  fail(field: string, message: string): never {
    throw new SpecError(`${this.where}.${field}：${message}`);
  }

  /** 文字必须放进给定宽度，放不下报错（不缩字，尺寸 2） */
  fit(field: string, s: string, family: "marker" | "hand", size: number, width: number) {
    const w = textWidth(s, family, size);
    if (w > width) this.fail(field, `"${s}" 太长，放不下（约 ${Math.round(w)} 像素，这个位置只有 ${Math.round(width)}）；请缩短文字`);
  }

  size(id: string, kind: string, width: number, height: number, font?: number) {
    this.sizes.push({id, kind, width: Math.round(width), height: Math.round(height), ...(font ? {font} : {})});
  }

  /** 纸张贴图：P 型纸张 + 单独的 S2 投影图（颜色 40,30,20，42%，模糊 12，四周大 30，偏移 6,10） */
  /** label：写进贴图右下角的角标（画面像素），和纸算一件东西 */
  sheet(paper: Paper, w: number, h: number, seed: number, label?: {text: string; size: number; right: number; bottom: number; color: string}) {
    const name = `sheet-${paper}-${Math.round(w)}x${Math.round(h)}-${seed}${label ? `-${label.text.toLowerCase().replace(/[^a-z0-9]+/g, "")}` : ""}`;
    this.props.set(name, {kind: "sheet", paper, width: Math.round(w), height: Math.round(h), seed, ...(label ? {label} : {})});
    return {src: `${this.propsDir}/${name}.png`, shadow: `${this.propsDir}/${name}-shadow.png`};
  }

  prop(name: string, spec: Record<string, unknown>) {
    this.props.set(name, spec);
    return `${this.propsDir}/${name}.png`;
  }

  /** 胶带：cream : kraft : sage 约 5 : 2 : 1 轮着用（材质规范 F1） */
  tapeColor(): string {
    const order = ["cream", "kraft", "cream", "sage", "cream", "kraft", "cream", "cream-long"];
    return order[this.tapeTurn++ % order.length];
  }
}

export type Paper = "kraft" | "news" | "lined" | "cream" | "kraft-board";

/** 一张贴在底纸上的纸：投影 → 纸 → 内容 → 胶带（层叠次序 L3） */
export const paper = (
  kit: Kit,
  o: {id: string; paper: Paper; x: number; y: number; w: number; h: number; seed: number; rotate?: number; tapes?: number; children?: El[]; tapeAt?: "corners" | "top"; label?: string},
): El => {
  // 角标字号按画面像素写，贴图按纸的宽高（画布换算前的数）出，所以直接用画面字号
  const img = kit.sheet(o.paper, o.w, o.h, o.seed, o.label ? {text: o.label, size: SIZE.illustration.font, right: 18, bottom: 4, color: "#4A4238"} : undefined);
  const tapes: El[] = [];
  const n = o.tapes ?? (o.w >= 300 ? 2 : 1);
  const tw = Math.max(64, Math.min(150, o.w * 0.28));
  if (n === 0) {
    // 不贴胶带（垫纸、小相纸）
  } else if (o.h <= 120) {
    // 纸条（一行字）：胶带贴在两头、大半露在纸外，不压字（A03 V14）
    tapes.push(tape(kit, -tw * 0.6, o.h / 2 - 22, tw, -62 + (o.seed % 7)));
    if (n >= 2) tapes.push(tape(kit, o.w - tw * 0.4, o.h / 2 - 22, tw, 58 + (o.seed % 9)));
  } else if (n === 1 || o.tapeAt === "top") {
    tapes.push(tape(kit, o.w / 2 - tw / 2, -18, tw, (o.seed % 2 ? 1 : -1) * 6));
  } else {
    tapes.push(tape(kit, -tw * 0.3, -14, tw, -24 - (o.seed % 7)));
    tapes.push(tape(kit, o.w - tw * 0.7, -14, tw, 22 + (o.seed % 9)));
  }
  return {
    type: "group",
    id: o.id,
    x: o.x,
    y: o.y,
    width: o.w,
    height: o.h,
    ...(o.rotate !== undefined ? {rotate: o.rotate} : {}),
    children: [
      {type: "image", src: img.shadow, x: -24, y: -20, width: o.w + 60, height: o.h + 60},
      {type: "image", src: img.src, x: 0, y: 0, width: o.w, height: o.h},
      ...(o.children ?? []),
      ...tapes,
    ],
  };
};

export const tape = (kit: Kit, x: number, y: number, width: number, rotate: number): El => ({
  type: "part",
  part: "tape",
  x,
  y,
  width,
  rotate,
  z: 4,
  params: {color: kit.tapeColor()},
});

export const text = (
  kit: Kit,
  field: string,
  s: string,
  o: {x: number; y: number; family: "marker" | "hand"; size: number; color?: string; width?: number; align?: "left" | "center"},
): El => {
  if (o.size < FONT_FLOOR[o.family]) kit.fail(field, `字号 ${o.size} 低于下限 ${FONT_FLOOR[o.family]}`);
  if (o.width) kit.fit(field, s, o.family, o.size, o.width);
  return {
    type: "text",
    x: o.x,
    y: o.y,
    ...(o.width ? {width: o.width} : {}),
    text: s,
    font: {family: o.family, size: o.size, color: o.color ?? SIZE.ink, lineHeight: 1.1, ...(o.family === "marker" ? {stroke: {width: 0.8, color: o.color ?? SIZE.ink}} : {})},
    ...(o.align === "center" ? {style: {textAlign: "center"}} : {}),
  };
};

/** 手绘线稿（珊瑚色），画布按 viewBox 自动缩放 */
export const ink = (o: {id?: string; x: number; y: number; w: number; h: number; d: string[]; color?: string; stroke?: number; draw?: Track; fill?: string}): El => ({
  type: "path",
  ...(o.id ? {id: o.id} : {}),
  x: o.x,
  y: o.y,
  width: o.w,
  height: o.h,
  viewBox: `0 0 ${o.w} ${o.h}`,
  paths: o.d.map((d) => ({
    d,
    stroke: o.color ?? SIZE.coral,
    strokeWidth: o.stroke ?? SIZE.annotationStroke,
    ...(o.fill ? {fill: o.fill} : {}),
    linecap: "round",
    linejoin: "round",
    ...(o.draw ? {draw: o.draw} : {}),
  })),
});

/** 手画的框（圈出）：略歪、首尾交叠一点 */
export const roughBox = (w: number, h: number, seed: number, pad = 8): string => {
  const j = (k: number) => (((seed * 9301 + k * 49297) % 233280) / 233280 - 0.5) * 6;
  const x0 = pad;
  const y0 = pad;
  const x1 = w - pad;
  const y1 = h - pad;
  return `M${x0 + 14} ${y0 + j(1)} L${x1 + j(2)} ${y0 + j(3)} L${x1 + j(4)} ${y1 + j(5)} L${x0 + j(6)} ${y1 + j(7)} L${x0 + j(8)} ${y0 + 10} L${x0 + 40} ${y0 + j(9) - 2}`;
};

/** 手画的圆角圈：沿圆角矩形走一圈、首尾交叠一点，整圈都在 w×h 里，离边 pad；圈住的东西四角不被切 */
export const roughLoop = (w: number, h: number, pad = 4): string => {
  const r = Math.min(24, h / 4);
  const x0 = pad;
  const y0 = pad;
  const x1 = w - pad;
  const y1 = h - pad;
  const pts: string[] = [];
  const arc = (cx: number, cy: number, a0: number) => {
    for (let k = 0; k <= 4; k++) {
      const a = a0 + (k / 4) * (Math.PI / 2);
      pts.push(`${(cx + Math.cos(a) * r).toFixed(1)} ${(cy + Math.sin(a) * r).toFixed(1)}`);
    }
  };
  arc(x1 - r, y0 + r, -Math.PI / 2);
  arc(x1 - r, y1 - r, 0);
  arc(x0 + r, y1 - r, Math.PI / 2);
  arc(x0 + r, y0 + r, Math.PI);
  pts.push(`${(x1 - r + 2).toFixed(1)} ${(y0 + 1.5).toFixed(1)}`, `${(x1 - r + 30).toFixed(1)} ${(y0 + 3).toFixed(1)}`);
  return `M${pts.join(" L")}`;
};

export const roughEllipse = (w: number, h: number, pad = 8): string => {
  const cx = w / 2;
  const cy = h / 2;
  const rx = w / 2 - pad;
  const ry = h / 2 - pad;
  const pts: string[] = [];
  for (let i = 0; i <= 26; i++) {
    const a = -Math.PI * 0.6 + (i / 24) * Math.PI * 2;
    const k = 1 + 0.03 * Math.sin(i * 1.7);
    pts.push(`${(cx + Math.cos(a) * rx * k).toFixed(1)} ${(cy + Math.sin(a) * ry * k).toFixed(1)}`);
  }
  return `M${pts.join(" L")}`;
};

/** 荧光笔一道（只划浅色纸上的关键词） */
export const highlight = (o: {x: number; y: number; w: number; h: number; at: number}): El => ({
  type: "path",
  x: o.x,
  y: o.y,
  width: o.w,
  height: o.h,
  viewBox: `0 0 ${o.w} ${o.h}`,
  z: -1,
  paths: [
    {
      d: `M6 ${o.h * 0.55} L${o.w - 6} ${o.h * 0.5}`,
      stroke: SIZE.highlight,
      strokeWidth: o.h * 0.8,
      linecap: "round",
      opacity: 0.85,
      draw: draw(o.at, 0.4),
    },
  ],
});

// ---------- 动效（时间是绝对秒） ----------

export const keys = (...pairs: Array<[number, number, ("linear" | "cubic")?]>): Track => ({
  keys: pairs.map(([t, v, ease]) => ({t: r3(t), v: r3(v), ...(ease ? {ease} : {})})),
});
export const r3 = (v: number) => Math.round(v * 1000) / 1000;

export const draw = (t: number, dur: number): Track => keys([t, 0], [t + dur, 1, "cubic"]);
export const wipe = (t: number, dur: number) => ({wipe: keys([t, 0], [t + dur, 1])});
/** 滑入：从偏移处滑到原位（位移，过程型） */
export const slide = (t: number, dx: number, dy: number, dur = 0.45) => ({
  ...(dx ? {translateX: keys([t, dx], [t + dur, 0, "cubic"])} : {}),
  ...(dy ? {translateY: keys([t, dy], [t + dur, 0, "cubic"])} : {}),
});
/** 落下：从上方落下，略过头再回位 */
export const drop = (t: number, dy = -70, dur = 0.38) => ({
  translateY: keys([t, dy], [t + dur * 0.76, 5, "cubic"], [t + dur, 0, "cubic"]),
});
/** 弹出（拍上去的纸条、印章、数字）：1.10 → 0.97 → 1 */
export const pop = (t: number, s0 = 1.12) => ({
  scale: keys([t, s0], [t + 0.16, 0.97, "cubic"], [t + 0.26, 1, "cubic"]),
  opacity: keys([t, 0], [t + 0.08, 1]),
});
export const grow = (t: number, to: number, dur = 0.5) => ({scale: keys([t, 1], [t + dur, to, "cubic"])});
export const show = (from: number, to?: number) => ({show: [{from: r3(from), ...(to !== undefined ? {to: r3(to)} : {})}]});

/** 画面像素 → 画布像素（停住 1.2）。路径靠 viewBox 自己缩放 */
export const toCanvas = (el: El): El => {
  const k = 1 / HOLD_SCALE;
  const out: El = {...el};
  for (const f of ["x", "y", "width", "height", "right", "bottom"]) if (typeof out[f] === "number") out[f] = r3(out[f] * k);
  for (const f of ["translateX", "translateY"]) {
    const tr = out[f];
    if (typeof tr === "number") out[f] = r3(tr * k);
    else if (tr?.keys) out[f] = {...tr, keys: tr.keys.map((q: any) => ({...q, v: r3(q.v * k)}))};
  }
  if (out.font) {
    out.font = {...out.font, size: out.font.size * k};
    if (out.font.stroke) out.font.stroke = {...out.font.stroke, width: r3(out.font.stroke.width * k)};
  }
  if (out.type === "part" && out.params?.width) out.params = {...out.params, width: r3(out.params.width * k)};
  if (out.children) out.children = out.children.map(toCanvas);
  return out;
};
