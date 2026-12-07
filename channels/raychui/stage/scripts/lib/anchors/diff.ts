// 逐值比对：结构和字符串全等，数字差 ≤ 1e-6，键的顺序不计。
export const TOLERANCE = 1e-6;
/** 浮点相减本身的零头 */
const EPS = 1e-9;

export type Diff = {differences: string[]; maxError: number};

export const diffValues = (expected: unknown, actual: unknown): Diff => {
  const differences: string[] = [];
  let maxError = 0;
  const show = (v: unknown) => (v === undefined ? "没有" : JSON.stringify(v).slice(0, 80));
  const walk = (a: any, b: any, path: string) => {
    if (typeof a === "number" && typeof b === "number") {
      const e = Math.abs(a - b);
      maxError = Math.max(maxError, e);
      if (e > TOLERANCE + EPS) differences.push(`${path}：应为 ${a}，编译出 ${b}`);
    } else if (a && b && typeof a === "object" && typeof b === "object" && Array.isArray(a) === Array.isArray(b)) {
      if (Array.isArray(a) && a.length !== b.length) differences.push(`${path}：应有 ${a.length} 项，编译出 ${b.length} 项`);
      for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) {
        walk(a[k], b[k], Array.isArray(a) ? `${path}[${k}]` : path ? `${path}.${k}` : k);
      }
    } else if (a !== b) differences.push(`${path}：应为 ${show(a)}，编译出 ${show(b)}`);
  };
  walk(expected, actual, "");
  return {differences, maxError};
};
