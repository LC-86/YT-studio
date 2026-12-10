import {existsSync, readdirSync, readFileSync} from "node:fs";
import path from "node:path";
import {describe, expect, it} from "vitest";
import {checkCaptions, formatCaptionProblems, tapeBox} from "../scripts/lib/caption-fit";

const route = {frame: {width: 1920, height: 1080}};
let t = 0;
const block = (...lines: string[]) => {
  const start = t;
  const ls = lines.map((l) => l.split(" ").map((text) => ({text, start: t, end: (t += 0.3)})));
  return {start, end: t, lines: ls};
};
const rules = (...blocks: ReturnType<typeof block>[]) => checkCaptions({words: {sentences: blocks}, route}).map((p) => p.rule);

describe("字幕排版检查", () => {
  it("一句拆成 3 行 + 1 行时报尾巴单挂（第二期 1:44 那句）", () => {
    const problems = checkCaptions({
      words: {
        sentences: [
          block("Anyone can get a decent-looking site in a", "few minutes now, so sites are starting to", "look alike, and nobody wants their site to"),
          block("look AI-made."),
        ],
      },
      route,
    });
    expect(problems.map((p) => [p.rule, p.text])).toEqual([["tail", "look AI-made."]]);
    expect(formatCaptionProblems(problems)).toContain("拆成 3 + 1 行 2 块");
  });

  it("拆成 2 行 + 2 行、各句收在句末标点上时通过", () => {
    expect(
      rules(
        block("Anyone can get a decent-looking site in a", "few minutes now,"),
        block("so sites are starting to look alike, and", "nobody wants their site to look AI-made."),
        block("But if the look keeps changing."),
      ),
    ).toEqual([]);
  });

  it("一块超过 3 行时报 lines", () => {
    expect(rules(block("one two.", "three four.", "five six.", "seven eight."))).toEqual(["lines"]);
  });

  it("一行比胶带最大宽还宽时报 frame", () => {
    expect(rules(block(Array(30).fill("Wonderful").join(" ") + "."))).toEqual(["frame"]);
  });

  it("三行胶带倾斜后四角仍在 1920×1080 画面内", () => {
    const box = tapeBox(block("a".repeat(40), "b".repeat(40), "c".repeat(40) + "."), {words: {sentences: []}, route});
    expect(Math.max(...box.corners.map((c) => c.y))).toBeLessThanOrEqual(1080);
    expect(Math.min(...box.corners.map((c) => c.y))).toBeGreaterThan(1080 - 330);
  });

  // 每一期的数据都要过：仓库里所有 channels/raychui/episodes/*/data
  const episodes = path.resolve(import.meta.dirname, "../../episodes");
  // 按路径快检时，ci.sh 已逐期运行同一条字幕规则。
  const episodeNames = process.env.YT_STUDIO_SCOPED_QUICK === "1" ? [] : readdirSync(episodes).sort();
  for (const ep of episodeNames) {
    const data = path.join(episodes, ep, "data");
    if (!existsSync(path.join(data, "words.json")) || !existsSync(path.join(data, "route.json"))) continue;
    it(`${ep} 的字幕全部排得下`, () => {
      const read = (name: string) => JSON.parse(readFileSync(path.join(data, name), "utf8"));
      const problems = checkCaptions({words: read("words.json"), route: read("route.json")});
      expect(formatCaptionProblems(problems)).toBe("");
    });
  }
});
