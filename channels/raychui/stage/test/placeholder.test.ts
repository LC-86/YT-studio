// 占位块：预演时代替还没做的内容，写明这里将放什么。
import {describe, expect, it} from "vitest";
import {formatProblems, validateEpisode} from "../src/contract/validate";
import {readFixture} from "./support";

const withBlock = (block: Record<string, unknown>) => {
  const d = {layout: readFixture("v11", "layout.json"), route: readFixture("v11", "route.json"), words: readFixture("v11", "words.json")};
  d.layout.stations[0].elements.push(block);
  const r = validateEpisode(d);
  return r.ok ? "" : formatProblems(r.problems);
};

describe("占位块", () => {
  it("写明标题、说明和大小即可", () => {
    expect(withBlock({type: "placeholder", label: "P03 季报三项决定", note: "变化 · 原因 · 行动", x: 100, y: 120, width: 640, height: 360})).toBe("");
    expect(withBlock({type: "placeholder", label: "首页", color: "coral", x: 100, y: 120, width: 640, height: 360, opacity: 0.8})).toBe("");
  });

  it("缺标题或大小、颜色名写错时指明位置", () => {
    const n = 7; // v11 hook 站点原有 7 个元素，新加的是第 8 个
    expect(withBlock({type: "placeholder", x: 0, y: 0, width: 100, height: 100})).toMatch(new RegExp(`stations\\[0\\]\\.elements\\[${n}\\]\\.label：`));
    expect(withBlock({type: "placeholder", label: "x", x: 0, y: 0, width: 100})).toMatch(new RegExp(`stations\\[0\\]\\.elements\\[${n}\\]\\.height：`));
    expect(withBlock({type: "placeholder", label: "x", color: "pink", x: 0, y: 0, width: 100, height: 100})).toMatch(/未知颜色名“pink”/);
  });
});
