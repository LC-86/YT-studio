// 时间表达式各写法在编译产物上的结果，和解不出时的报错。
import {describe, expect, it} from "vitest";
import {compile} from "../scripts/lib/anchors/compile";
import {pairWords} from "../scripts/lib/anchors/words";
import {routeWith, script, source, timedWords} from "./anchors-support";

/** 每个表达式写成一个具名事件，用一条音效读出它的值 */
const evaluate = (expr: string, events: Record<string, string | number> = {}) => {
  const route = routeWith({events: {...events, probe: expr}, sfx: [{src: "sfx/pop.wav", at: "@probe", volume: 1}]});
  const r = compile(source({route}), timedWords(), {validate: false});
  if (!r.ok) throw new Error(r.problems.map((p) => `${p.where}：${p.message}`).join("\n"));
  return r.route.sfx[0].at;
};

// 配音稿见 anchors-support.ts：P01 = Pay me now, — then pay later.（6 个词，从 1.0 秒起每词 0.5 秒）
// P02 = Don’t pay twice.（从 5.0 秒起）；OUTRO = Bye now
describe("时间表达式", () => {
  it.each([
    ["P01:pay", 1.0],
    ["P01:pay~", 1.4],
    ["P01:pay#2", 3.0],
    ["P01:pay#2~", 3.4],
    ["P01:Pay-0.3", 0.7],
    ["P01:later+1", 4.5],
    ["P01:[3]", 2.0],
    ["P01:[3]~", 2.4],
    ["P01:now", 2.0], // 单独的 — 并进前一个词
    ["P01:then", 2.5],
    ["P01:^", 1.0],
    ["P01:$", 3.9],
    ["P01:$+0.31", 4.21],
    ["P02:don't", 5.0], // 弯撇号按直撇号比
    ["P02:pay", 5.5],
    ["OUTRO:now", 8.5],
    ["=0", 0],
    ["=623.3", 623.3],
  ])("%s", (expr, expected) => {
    expect(evaluate(expr)).toBeCloseTo(expected, 6);
  });

  it("事件引用事件，名字可以自带 -数字", () => {
    const events = {"card-2": "P02:pay", base: "@card-2-0.5"};
    expect(evaluate("@card-2", events)).toBe(5.5);
    expect(evaluate("@base+0.25", events)).toBe(5.25);
    expect(evaluate("@card-2-1", events)).toBe(4.5);
  });

  it.each([
    ["P01:zzz", /段 P01 里没有词 "zzz"/],
    ["P01:pay#3", /只出现 2 次/],
    ["P09:pay", /没有段 P09/],
    ["P01:[9]", /只有 6 个词/],
    ["@nobody", /没有叫 "nobody" 的事件/],
    ["@other.end", /没有结束时刻/],
    ["12.5", /看不懂的时间表达式/],
  ])("%s 报错", (expr, message) => {
    expect(() => evaluate(expr, {other: "=1"})).toThrow(message);
  });

  it("没人引用的具名事件写错了也要报", () => {
    const r = compile(source({route: routeWith({events: {unused: "P01:zzz"}})}), timedWords(), {validate: false});
    expect(r.ok ? [] : r.problems.map((p) => `${p.where}：${p.message}`)).toEqual([expect.stringMatching(/route\.src\.json › events\.unused：.*zzz/)]);
  });

  it("成环时列出整个环", () => {
    expect(() => evaluate("@a", {a: "@b+1", b: "@c", c: "@a"})).toThrow(/成环：@\w → @\w → @\w → @\w/);
  });
});

describe("配音稿与时间表配对", () => {
  it("时间表少一个正文词时报错，指出第一处", () => {
    const words = timedWords();
    words.sentences[0].lines[0].splice(2, 1);
    expect(() => pairWords(script, words)).toThrow(/词数.*P01 第 3 个词 "now, —"/s);
  });

  it("只改了显示文字时只给警告", () => {
    const words = timedWords();
    words.sentences[0].lines[0][3].text = "than";
    expect(pairWords(script, words).warnings).toEqual([expect.stringContaining('配音稿 "then"，words.json "than"')]);
  });
});
