import {balancedWrap, measure, widest} from "./fit";
import {STAMP_TEXT, makeAxis, type Axis, type ComparisonInput} from "./input";
import {FLAG, FONT_HAND, FONT_MARKER, METHOD, RULER, WIDTH, ZIG, ZIG_BODY, ZIG_STAND, ZIG_TIP} from "./theme";

/*
 * Automatic placement in the COMPARE zone (its own screen pixels). Producers never set
 * coordinates: flag sides and heights come from the values, the text widths and the method path.
 */
export type FlagBox = {x: number; side: -1 | 1; left: number; top: number; w: number; h: number; valueSize: number};
export type MethodGeom = {d: string; head: string; labelX: number; labelY: number; labelW: number};
export type OutroGeom = {left: number; top: number; w: number; h: number; lines: string[]};
/**
 * Zig stands beside the key value, at the ruler end it is nearer to, facing the ruler (side -1 = stands
 * left, faces right). feetX is chosen so the pen tip of his pointing pose lands just over the key card's
 * outer edge when that card hangs toward him; the same screen spot is used in the title framing.
 */
export type ZigGeom = {side: -1 | 1; feetX: number; tip: {x: number; y: number}; body: {l: number; r: number; t: number; b: number}; touchesKey: boolean};
export type Layout = {
  axis: Axis;
  flags: FlagBox[];
  arrowsY: number[];
  method: MethodGeom;
  outro: OutroGeom | null;
  caption: string;
  source: string;
  zig: ZigGeom;
};

export const OUTRO = {size: 34, maxW: 330, right: 1186, top: RULER.y + 78} as const;

type Rect = {l: number; r: number; t: number; b: number};
const hit = (a: Rect, b: Rect) => a.l < b.r && b.l < a.r && a.t < b.b && b.t < a.b;

const cardSize = (input: ComparisonInput, i: number, isKey: boolean) => {
  const it = input.items[i];
  const valueSize = isKey ? FLAG.keyValue : FLAG.value;
  const textW = Math.max(
    measure(`${it.label}:`, `700 ${FLAG.label}px ${FONT_HAND}`),
    measure(it.value, `400 ${valueSize}px ${FONT_MARKER}`),
    it.note ? measure(it.note, `700 ${FLAG.note}px ${FONT_HAND}`) : 0,
  );
  const w = Math.max(150, Math.ceil(textW + 28 + 18));
  const h = Math.ceil(20 + FLAG.label + 6 + valueSize * 1.05 + (it.note ? 4 + FLAG.note * 1.1 : 0) + 12);
  if (w > FLAG.maxW) {
    throw new Error(`items[${i}]: "${it.label}: ${it.value}" is too wide for a flag (${w} px > ${FLAG.maxW}); shorten label, value or note`);
  }
  return {w, h, valueSize};
};

/** Catmull-Rom through the points → smooth cubic path. */
const smooth = (pts: Array<[number, number]>): string => {
  let d = `M${pts[0][0].toFixed(1)},${pts[0][1].toFixed(1)}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)];
    const p1 = pts[i];
    const p2 = pts[i + 1];
    const p3 = pts[Math.min(pts.length - 1, i + 2)];
    const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
    const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
    d += ` C${c1[0].toFixed(1)},${c1[1].toFixed(1)} ${c2[0].toFixed(1)},${c2[1].toFixed(1)} ${p2[0].toFixed(1)},${p2[1].toFixed(1)}`;
  }
  return d;
};

const zigAt = (side: -1 | 1, feetX: number, touchesKey: boolean): ZigGeom => ({
  side,
  feetX,
  tip: {x: feetX - side * ZIG_TIP.dx, y: ZIG.standY + ZIG_TIP.dy},
  body:
    side === -1
      ? {l: feetX + ZIG_BODY.l, r: feetX + ZIG_BODY.r, t: ZIG.standY + ZIG_BODY.t, b: ZIG.standY + ZIG_BODY.b}
      : {l: feetX - ZIG_BODY.r, r: feetX - ZIG_BODY.l, t: ZIG.standY + ZIG_BODY.t, b: ZIG.standY + ZIG_BODY.b},
  touchesKey,
});

export const makeLayout = (input: ComparisonInput, keyIndex: number): Layout => {
  const items = input.items;
  // Ruler ends: Zig takes the end nearer to the key value; the ruler starts far enough from him that the
  // key card can hang toward him, between his pen and its pole.
  const unit = makeAxis(input);
  const frac = (unit.x(items[keyIndex].seconds) - unit.x0) / (unit.x1 - unit.x0);
  const side: -1 | 1 = frac <= 0.5 ? -1 : 1;
  const near = side === -1 ? frac : 1 - frac;
  const kw = cardSize(input, keyIndex, true).w;
  const S = ZIG_STAND;
  const inset = Math.min(S.nearMax, Math.max(S.nearMin, (S.cardLeft + kw + 1 - near * S.farEnd) / (1 - near)));
  const axis = side === -1 ? makeAxis(input, inset, S.farEnd) : makeAxis(input, WIDTH - S.farEnd, WIDTH - inset);
  // Feet: pen tip over the key card's outer edge (card hung toward Zig on tier 0), kept inside the frame.
  const keyX = axis.x(items[keyIndex].seconds);
  const minFeet = S.minEdge - ZIG_BODY.l;
  const feetNear = side === -1 ? keyX - kw - 1 + S.overlap - ZIG_TIP.dx : WIDTH - (keyX + kw + 1 - S.overlap + ZIG_TIP.dx);
  const feetMirror = Math.max(minFeet, Math.min(inset - 140, feetNear));
  const feetX = side === -1 ? feetMirror : WIDTH - feetMirror;
  const zigBox: Rect = (() => {
    const z = zigAt(side, feetX, false).body;
    return {l: z.l - 8, r: z.r + 8, t: z.t, b: z.b};
  })();
  const xs = items.map((it) => axis.x(it.seconds));
  const m = input.method;
  const dir: -1 | 1 = xs[m.to] < xs[m.from] ? -1 : 1;
  const mid = (axis.x0 + axis.x1) / 2;
  // Every item may hang its card left or right of its pole, on tier 0 or 1. Try all
  // combinations (at most 4^3) and keep the cheapest one where no card covers another card or pole.
  type Opt = {box: FlagBox; card: Rect; pole: Rect; cost: number};
  const optionsFor = (horizontalPad: number): Opt[][] => items.map((_, i) => {
    const {w, h, valueSize} = cardSize(input, i, i === keyIndex);
    const x = xs[i];
    // The key hangs toward Zig (his pen meets it); the method's target hangs away from the incoming
    // path; others face the middle.
    const pref: -1 | 1 = i === keyIndex ? side : i === m.to ? dir : x > mid ? -1 : 1;
    const opts: Opt[] = [];
    for (let tier = 0; tier < FLAG.tiers; tier++) {
      for (const side of [pref, -pref as -1 | 1]) {
        const top = RULER.y - FLAG.gap - tier * FLAG.tierStep - h;
        const left = side === 1 ? x + 1 : x - w - 1;
        if (left < FLAG.marginX || left + w > WIDTH - FLAG.marginX || top < FLAG.minTop) continue;
        opts.push({
          box: {x, side, left, top, w, h, valueSize},
          card: {l: left - horizontalPad, r: left + w + horizontalPad, t: top - FLAG.pad, b: top + h + FLAG.pad},
          pole: {l: x - 6, r: x + 6, t: top, b: RULER.y},
          cost: tier * 10 + (side === pref ? 0 : 1),
        });
      }
    }
    return opts;
  });
  let best: Opt[] | null = null;
  let bestCost = Infinity;
  const search = (options: Opt[][], i: number, chosen: Opt[], cost: number) => {
    if (cost >= bestCost) return;
    if (i === items.length) {
      best = [...chosen];
      bestCost = cost;
      return;
    }
    for (const o of options[i]) {
      if (hit(o.card, zigBox) || chosen.some((c) => hit(c.card, o.card) || hit(c.card, o.pole) || hit(c.pole, o.card))) continue;
      chosen.push(o);
      search(options, i + 1, chosen, cost + o.cost);
      chosen.pop();
    }
  };
  search(optionsFor(FLAG.pad), 0, [], 0);
  // For closely spaced poles, try a narrower horizontal safety margin before rejecting
  // the copy. Keep vertical spacing, text size, ruler scale and actor clearance intact.
  if (!best) search(optionsFor(FLAG.compactPadX), 0, [], 0);
  if (!best) {
    throw new Error(
      `No room for all ${items.length} flags: some values sit too close together on this ruler (${items.map((it) => it.value).join(", ")}). ` +
        `Shorten the labels, or compare values that are further apart.`,
    );
  }
  const flags: FlagBox[] = (best as Opt[]).map((o) => o.box);
  const kf = flags[keyIndex];
  const touchesKey = kf.side === side && kf.top + kf.h > ZIG.standY + ZIG_TIP.dy && kf.top < ZIG.standY + ZIG_TIP.dy;
  const zig = zigAt(side, feetX, touchesKey);

  // Straight arrows ride just above the ruler, stacked if several.
  let n = 0;
  const arrowsY = items.map((it) => (it.from === undefined ? 0 : RULER.y - 24 - 16 * n++));

  // Method path: rises from the source pole, loops once (searching), travels above the
  // cards in between, then drops onto the target spot from the side away from its card.
  const A = flags[m.from];
  const B = flags[m.to];
  const lo = Math.min(A.x, B.x) - 40;
  const hi = Math.max(A.x, B.x) + 40;
  const between = flags.filter((f, i) => i !== m.to && f.left + f.w > lo && f.left < hi);
  const travelY = Math.max(METHOD.minTravelY, Math.min(...between.map((f) => f.top)) - 60);
  const D = Math.abs(B.x - A.x);
  const approach = -B.side;
  const lc = {x: A.x + dir * Math.max(70, 0.22 * D), y: travelY - 22};
  const r = 30;
  const loop: Array<[number, number]> = [0, 1, 2, 3, 4].map((k) => {
    const th = ((90 - dir * 90 * k) * Math.PI) / 180;
    const rr = k === 4 ? r * 1.12 : r;
    return [lc.x + Math.cos(th) * rr, lc.y + Math.sin(th) * rr];
  });
  const end: [number, number] = [B.x + approach * 8, RULER.y - 16];
  const pts: Array<[number, number]> = [
    [A.x - dir * 8, A.top - 6],
    [A.x + dir * Math.max(24, 0.08 * D), travelY + 14],
    ...loop,
    [A.x + dir * 0.6 * D, travelY + 4],
    [B.x + approach * 70, travelY + 46],
    end,
  ];
  // Drop the mid point when the gap is short so the curve does not fold back.
  const path = D < 260 ? pts.filter((_, i) => i !== 7) : pts;
  const prev = path[path.length - 2];
  const ang = Math.atan2(end[1] - prev[1], end[0] - prev[0]);
  const wing = (s: number): string => {
    const a = ang + Math.PI + s * 0.5;
    return `${(end[0] + Math.cos(a) * 22).toFixed(1)},${(end[1] + Math.sin(a) * 22).toFixed(1)}`;
  };
  const head = `M${wing(1)} L${end[0].toFixed(1)},${end[1].toFixed(1)} L${wing(-1)}`;
  const labelW = Math.ceil(measure(m.text, `700 ${METHOD.font}px ${FONT_HAND}`));
  if (labelW > METHOD.maxW) throw new Error(`method.text is too long (${labelW} px > ${METHOD.maxW}); keep it to a few words`);
  const cx = (A.x + B.x) / 2;
  const labelX =
    side === -1 ? Math.max(zig.body.r + 20, Math.min(WIDTH - 30 - labelW, cx - labelW / 2)) : Math.min(zig.body.l - 20 - labelW, Math.max(30, cx - labelW / 2));
  const labelY = travelY - 100;
  // Index line (stamp + "title · quantity (unit)" + source) and the outro note share the row under the ruler.
  const ev = input.evidence;
  const caption = axis.caption;
  const source = ev.source ?? "";
  const indexRight =
    90 + measure(STAMP_TEXT[ev.kind], `400 27px ${FONT_MARKER}`) + 22 + 16 + Math.max(measure(caption, `700 25px ${FONT_HAND}`), source ? measure(source, `700 22px ${FONT_HAND}`) : 0);
  let outro: OutroGeom | null = null;
  if (input.outro) {
    const font = `700 ${OUTRO.size}px ${FONT_HAND}`;
    const lines = balancedWrap(input.outro.text, font, OUTRO.maxW);
    if (lines.length > 2) throw new Error(`outro.text needs ${lines.length} lines on its note; keep it to a few words (the caption carries the sentence)`);
    const w = Math.max(220, Math.ceil(widest(lines, font) + 64));
    const h = Math.ceil(lines.length * OUTRO.size * 1.2 + 58);
    const left = OUTRO.right - w;
    if (left < indexRight + 24) {
      throw new Error(`outro.text ("${input.outro.text}") does not fit beside the index line; shorten it, the title/quantity or evidence.source`);
    }
    outro = {left, top: OUTRO.top, w, h, lines};
  }
  return {axis, flags, arrowsY, method: {d: smooth(path), head, labelX, labelY, labelW}, outro, caption, source, zig};
};
