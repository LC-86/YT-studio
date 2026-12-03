// 验收：数据不合法时（缺字段、时间倒序、位置超出画布）给出指明位置的报错。
import {readFileSync} from "node:fs";
import path from "node:path";
import {describe, expect, it} from "vitest";
import {formatProblems, validateEpisode} from "../src/contract/validate";

const FIX = path.resolve(import.meta.dirname, "../fixtures/v11");
const load = () => ({
  layout: JSON.parse(readFileSync(path.join(FIX, "layout.json"), "utf8")),
  route: JSON.parse(readFileSync(path.join(FIX, "route.json"), "utf8")),
  words: JSON.parse(readFileSync(path.join(FIX, "words.json"), "utf8")),
});

/** 改坏一份 v11 数据，返回格式化后的报错文本 */
const errorsAfter = (mutate: (d: ReturnType<typeof load>) => void): string => {
  const d = load();
  mutate(d);
  const r = validateEpisode(d);
  if (r.ok) throw new Error("预期不合法，但校验通过了");
  return formatProblems(r.problems);
};

describe("本期数据校验", () => {
  it("说明文档引用的最小样例合法", () => {
    const dir = path.resolve(import.meta.dirname, "../fixtures/minimal");
    const read = (n: string) => JSON.parse(readFileSync(path.join(dir, n), "utf8"));
    const r = validateEpisode({layout: read("layout.json"), route: read("route.json"), words: read("words.json")});
    if (!r.ok) throw new Error(formatProblems(r.problems));
  });

  it("v11 的三份数据合法", () => {
    const r = validateEpisode(load());
    if (!r.ok) throw new Error(formatProblems(r.problems));
    expect(r.data.layout.stations.map((s) => s.id)).toEqual(["hook", "analogy", "update", "product", "close"]);
  });

  describe("缺字段", () => {
    it("路线缺镜头", () => {
      expect(errorsAfter((d) => delete d.route.camera)).toMatch(/^route\.json › camera：/m);
    });
    it("站点里的图片缺 src", () => {
      expect(errorsAfter((d) => delete d.layout.stations[1].elements[1].src)).toMatch(
        /^layout\.json › stations\[1\]\.elements\[1\]\.src：/m,
      );
    });
    it("词缺结束时间", () => {
      expect(errorsAfter((d) => delete d.words.sentences[2].lines[0][3].end)).toMatch(
        /^words\.json › sentences\[2\]\.lines\[0\]\[3\]\.end：/m,
      );
    });
    it("元素类型写错，指出位置和类型字段", () => {
      expect(errorsAfter((d) => (d.layout.stations[0].elements[0].type = "picture"))).toMatch(
        /^layout\.json › stations\[0\]\.elements\[0\]\.type：/m,
      );
    });
  });

  describe("时间倒序", () => {
    it("镜头关键帧倒序", () => {
      const msg = errorsAfter((d) => (d.route.camera.keys[3].t = 1.0));
      expect(msg).toMatch(/^route\.json › camera\.keys\[3\]\.t：.*倒序/m);
    });
    it("小炸位置关键帧倒序", () => {
      const msg = errorsAfter((d) => (d.route.zig.path[5].t = 2.0));
      expect(msg).toMatch(/^route\.json › zig\.path\[5\]\.t：.*倒序/m);
    });
    it("小炸动作重叠", () => {
      const msg = errorsAfter((d) => (d.route.zig.actions[4].start = 4.0));
      expect(msg).toMatch(/^route\.json › zig\.actions\[4\]\.start：.*倒序或重叠/m);
    });
    it("词的时间倒序", () => {
      const msg = errorsAfter((d) => (d.words.sentences[1].lines[0][2].start = 6.6));
      expect(msg).toMatch(/^words\.json › sentences\[1\]\.lines\[0\]\[2\]\.start：.*倒序/m);
    });
    it("句子重叠", () => {
      const msg = errorsAfter((d) => (d.words.sentences[3].start = 12.0));
      expect(msg).toMatch(/^words\.json › sentences\[3\]\.start：.*倒序或重叠/m);
    });
    it("元素动画关键帧倒序", () => {
      const msg = errorsAfter((d) => (d.layout.stations[3].elements[2].opacity.keys[2].t = 20));
      expect(msg).toMatch(/^layout\.json › stations\[3\]\.elements\[2\]\.opacity\.keys\[2\]\.t：.*倒序/m);
    });
  });

  describe("位置超出画布", () => {
    it("镜头中心在画布外", () => {
      const msg = errorsAfter((d) => (d.route.camera.keys[6].x = 3600));
      expect(msg).toMatch(/^route\.json › camera\.keys\[6\]\.x：.*超出画布/m);
    });
    it("小炸走出画布", () => {
      const msg = errorsAfter((d) => (d.route.zig.path[2].y = -40));
      expect(msg).toMatch(/^route\.json › zig\.path\[2\]\.y：.*超出画布/m);
    });
    it("站点区域伸出画布", () => {
      const msg = errorsAfter((d) => (d.layout.stations[2].region.width = 1200));
      expect(msg).toMatch(/^layout\.json › stations\[2\]\.region：.*超出画布/m);
    });
    it("站点里的元素放到画布外", () => {
      const msg = errorsAfter((d) => (d.layout.stations[1].elements[0].x = 1700));
      expect(msg).toMatch(/^layout\.json › stations\[1\]\.elements\[0\]\.x：.*超出画布/m);
    });
  });

  it("多处错误一次全部列出", () => {
    const msg = errorsAfter((d) => {
      d.route.camera.keys[3].t = 1.0;
      d.layout.stations[2].region.width = 1200;
      delete d.words.sentences[0].lines;
    });
    expect(msg.split("\n").length).toBeGreaterThanOrEqual(3);
  });
});
