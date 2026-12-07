// 表达式求值。事件可以引用事件：按需沿依赖求值，成环时报错并列出环。
import {type Expr, parseExpr} from "./expr";
import {type WordTable, wordTime} from "./words";

/** 时间表达式（字符串）或绝对秒（数字） */
export type TimeValue = string | number;

export type EventDef = {
  at: TimeValue;
  /** 有结束时刻的事件才能写 @名字.end */
  end?: TimeValue;
  /** 定义在哪里（文件 › 字段路径），报错用 */
  where: string;
};

export class ResolveError extends Error {
  /** upstream：错在被引用的事件上，那个事件自己会单独报出来 */
  constructor(
    message: string,
    readonly upstream = false,
  ) {
    super(message);
  }
}

export const createResolver = (table: WordTable, events: Map<string, EventDef[]>) => {
  const done = new Map<string, number>();
  const failed = new Map<string, string>();
  const stack: string[] = [];

  const event = (name: string, end: boolean): number => {
    const key = end ? `${name}.end` : name;
    const cached = done.get(key);
    if (cached !== undefined) return cached;
    const bad = failed.get(key);
    if (bad !== undefined) throw new ResolveError(bad, true);
    const defs = events.get(name);
    if (!defs) throw new ResolveError(`没有叫 "${name}" 的事件`);
    if (defs.length > 1) throw new ResolveError(`事件名 "${name}" 有 ${defs.length} 处定义（${defs.map((d) => d.where).join("；")}），引用不明`);
    const expr = end ? defs[0].end : defs[0].at;
    if (expr === undefined) throw new ResolveError(`事件 "${name}" 没有结束时刻，不能写 .end`);
    if (stack.includes(key)) {
      const loop = [...stack.slice(stack.indexOf(key)), key].map((n) => `@${n}`).join(" → ");
      throw new ResolveError(`事件互相引用成环：${loop}`);
    }
    stack.push(key);
    try {
      const t = value(expr);
      done.set(key, t);
      return t;
    } catch (err) {
      const message = `引用的事件 "${name}"（${defs[0].where}）求不出时间：${(err as Error).message}`;
      failed.set(key, message);
      // 成环要把整条环原样带出去
      if ((err as Error).message.startsWith("事件互相引用成环")) throw err;
      throw new ResolveError(message, true);
    } finally {
      stack.pop();
    }
  };

  const evaluate = (e: Expr): number => {
    if (e.kind === "abs") return e.t + e.offset;
    if (e.kind === "word") return wordTime(table, e.segment, e.target, e.tail) + e.offset;
    if (e.exact !== undefined && events.has(e.exact)) return event(e.exact, false);
    return event(e.name, e.end) + e.offset;
  };

  const value = (v: TimeValue): number => (typeof v === "number" ? v : evaluate(parseExpr(v)));

  return {value, event};
};
