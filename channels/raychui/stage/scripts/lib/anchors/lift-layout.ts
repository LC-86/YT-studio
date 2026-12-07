// 从现有 layout.json 生成源数据（迁移）。
// 布局：每个带时间的元素绑到一个词上（at），自己的时间改成相对 at 的秒数。路线见 lift-route.ts。
import {round6} from "./expr";
import {type Slot, childElements, elementTimes, topElements} from "./source-schema";
import {type AnchorWord, type WordTable} from "./words";

/** at 之后多远以内的词头优先；离最近词边界超过它的列进报告 */
const NEAR = 0.6;

export type FarAnchor = {id: string | null; path: string; time: number; distance: number};
/** 有自己 at 的元素：什么时候出现、在不在站点里（路线的动作和音效挂在它上面） */
export type Appearance = {id: string; time: number; station: boolean};

export const offsetText = (d: number) => (d === 0 ? "" : d > 0 ? `+${d}` : `${d}`);

export const wordRef = (w: AnchorWord, tail: boolean) => {
  const word = w.norm ? `${w.norm}${w.count > 1 ? `#${w.nth}` : ""}` : `[${w.index}]`;
  return `${w.segment}:${word}${tail ? "~" : ""}`;
};

/** 时刻 → 词引用 ± 偏移；distance 是离最近词边界的距离 */
export const anchorFor = (table: WordTable, t: number): {expr: string; distance: number} => {
  let head: AnchorWord | undefined;
  let near: {w: AnchorWord; tail: boolean; d: number} | undefined;
  for (const w of table.words) {
    const ahead = w.start - t;
    if (ahead >= -1e-9 && ahead <= NEAR + 1e-9 && (!head || w.start < head.start)) head = w;
    for (const tail of [false, true]) {
      const d = Math.abs((tail ? w.end : w.start) - t);
      if (!near || d < near.d - 1e-9) near = {w, tail, d};
    }
  }
  if (!near) throw new Error("words.json 里没有词，无法绑定时间");
  const pick = head ? {w: head, tail: false} : near;
  const offset = round6(t - (pick.tail ? pick.w.end : pick.w.start));
  return {expr: `${wordRef(pick.w, pick.tail)}${offsetText(offset)}`, distance: round6(near.d)};
};

/** 把 at 放在 type / part / id 后面，读起来顺 */
const withAt = (el: Record<string, any>, at: string) => {
  const entries = Object.entries(el);
  const head = entries.filter(([k]) => k === "type" || k === "part" || k === "id");
  const rest = entries.filter(([k]) => k !== "type" && k !== "part" && k !== "id");
  for (const k of Object.keys(el)) delete el[k];
  Object.assign(el, Object.fromEntries([...head, ["at", at], ...rest]));
};

export const liftLayout = (layout: any, table: WordTable): {layout: any; far: FarAnchor[]; appearances: Appearance[]} => {
  const out = structuredClone(layout);
  const far: FarAnchor[] = [];
  const appearances: Appearance[] = [];

  const walk = ({el, path}: {el: any; path: string}, inherited: number | null) => {
    const slots: Slot[] = [];
    elementTimes(el, path, (s) => slots.push(s));

    // 有 show 用 show[0].from；没有 show 的沿用祖先，没有祖先可沿用时取自己最早的时间
    let own: number | undefined = el.show?.[0]?.from;
    if (own === undefined && inherited === null && slots.length) own = Math.min(...slots.map((s) => s.holder[s.key]));

    let base = inherited;
    let expr: string | undefined;
    if (own !== undefined) {
      const a = anchorFor(table, own);
      expr = a.expr;
      base = own;
      if (typeof el.id === "string") appearances.push({id: el.id, time: own, station: path.startsWith("stations")});
      if (a.distance > NEAR) far.push({id: el.id ?? null, path, time: own, distance: a.distance});
    }
    for (const s of slots) {
      const v: number = s.holder[s.key];
      // 阶梯第一项的 0 是“从第 0 帧起的初始状态”，写死成 "=0"，不随配音移动
      s.holder[s.key] = s.firstStep && v === 0 ? "=0" : round6(v - base!);
    }
    childElements(el, path).forEach((c) => walk(c, base));
    if (expr !== undefined) withAt(el, expr);
  };
  topElements(out).forEach((e) => walk(e, null));
  return {layout: out, far, appearances};
};
