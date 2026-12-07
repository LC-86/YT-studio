// 时间表达式的解析。写法：
//   表达式   := 基准 [("+"|"-") 秒数]
//   词引用   := 段号:词[#次数][~] | 段号:[序号][~] | 段号:^ | 段号:$
//   事件引用 := @事件名[.end]
//   绝对秒   := =秒数
// 事件名（元素 id）可以自带 "-数字" 结尾（如 P10-dec-2）：整串正好是一个事件名时按事件名算（exact），
// 否则末尾的 ±秒数是偏移。要写“事件 X 减 1 秒”而另有事件叫 X-1 时，写 @X-1.0。

export const round6 = (v: number): number => {
  const r = Math.round(v * 1e6) / 1e6;
  return r === 0 ? 0 : r;
};

export type WordTarget =
  | {kind: "token"; token: string; nth: number}
  | {kind: "index"; index: number}
  | {kind: "first"}
  | {kind: "last"};

export type Expr =
  | {kind: "abs"; t: number; offset: number}
  | {kind: "word"; segment: string; target: WordTarget; tail: boolean; offset: number}
  | {kind: "event"; name: string; end: boolean; offset: number; exact?: string};

/** 词的比较口径：小写、弯撇号换直撇号、去掉 a-z0-9' 以外的字符 */
export const normalizeWord = (s: string): string => s.toLowerCase().replace(/’/g, "'").replace(/[^a-z0-9']/g, "");

const NUM = "\\d+(?:\\.\\d+)?";
const OFFSET = `([+-]${NUM})?`;
const ABS = new RegExp(`^=(${NUM})${OFFSET}$`);
const SEGMENT = "(P\\d{2,3}|OUTRO)";
const EDGE = new RegExp(`^${SEGMENT}:([\\^$])${OFFSET}$`);
const INDEX = new RegExp(`^${SEGMENT}:\\[(\\d+)\\](~?)${OFFSET}$`);
const TOKEN = new RegExp(`^${SEGMENT}:([^\\s#~+\\[\\]^$]+?)(?:#(\\d+))?(~?)${OFFSET}$`);
const EVENT_END = new RegExp(`^@(\\S+?)\\.end${OFFSET}$`);
const EVENT = new RegExp(`^@(\\S+?)${OFFSET}$`);

export const parseExpr = (source: string): Expr => {
  const offset = (s: string | undefined) => (s === undefined ? 0 : Number(s));
  let m: RegExpExecArray | null;
  if ((m = ABS.exec(source))) return {kind: "abs", t: Number(m[1]), offset: offset(m[2])};
  if ((m = EDGE.exec(source))) {
    return {kind: "word", segment: m[1], target: {kind: m[2] === "^" ? "first" : "last"}, tail: m[2] === "$", offset: offset(m[3])};
  }
  if ((m = INDEX.exec(source))) {
    return {kind: "word", segment: m[1], target: {kind: "index", index: Number(m[2])}, tail: m[3] === "~", offset: offset(m[4])};
  }
  if ((m = TOKEN.exec(source))) {
    const token = normalizeWord(m[2]);
    if (token) {
      const nth = m[3] === undefined ? 1 : Number(m[3]);
      return {kind: "word", segment: m[1], target: {kind: "token", token, nth}, tail: m[4] === "~", offset: offset(m[5])};
    }
  }
  if ((m = EVENT_END.exec(source))) return {kind: "event", name: m[1], end: true, offset: offset(m[2])};
  if ((m = EVENT.exec(source))) {
    return {kind: "event", name: m[1], end: false, offset: offset(m[2]), ...(m[2] === undefined ? {} : {exact: source.slice(1)})};
  }
  throw new Error(`看不懂的时间表达式 "${source}"（写法：P06:pay[#2][~]、P06:[14]、P06:^、P06:$、@事件名[.end]、=秒数，后面可加 ±秒数）`);
};
