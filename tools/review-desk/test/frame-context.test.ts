import { describe, expect, it } from "vitest";
import { contextIndexProblem, frameContext, type ContextIndex, type IndexElement } from "../server/frame-context.ts";
import { contextIndex, element } from "./context-index.ts";

const at = (seconds: number, elements: IndexElement[], rect: Parameters<typeof frameContext>[2] = null, over: Partial<ContextIndex> = {}) =>
  frameContext(contextIndex({ elements, ...over }), seconds, rect);

describe("画面上下文：那一刻画面里有什么", () => {
  it("visible：出现时间窗盖住该时刻（含起、不含止）且在画面框里的元素，按出现时刻从晚到早", () => {
    const c = at(10, [
      element("always", { x: 10, y: 10 }),
      element("now", { x: 20, y: 20, appear: [[10, null]] }),
      element("gone", { x: 30, y: 30, appear: [[1, 10]] }),
      element("later", { x: 30, y: 30, appear: [[10.1, null]] }),
      element("again", { x: 40, y: 40, appear: [[1, 2], [8, 12]] }),
      element("outside", { x: 1500, y: 10 }),
    ]);
    expect(c.visible).toEqual(["now", "again", "always"]);
  });

  it("宽高都知道时按矩形相交，缺一个就只看左上角", () => {
    const c = at(1, [
      element("overlaps", { x: -50, y: -50, width: 100, height: 100 }),
      element("only-width", { x: -50, y: 10, width: 100 }),
      element("corner-inside", { x: 999, y: 499 }),
    ]);
    expect(c.visible).toEqual(["overlaps", "corner-inside"]);
  });

  it("最多 40 个可见、8 个刚出现；刚出现只算 5 秒以内的", () => {
    const many = Array.from({ length: 50 }, (_, i) => element(`e${i}`, { x: 10, y: 10, appear: [[i / 10, null]] }));
    const c = at(9, [element("old", { x: 1, y: 1 }), ...many]);
    expect(c.visible).toHaveLength(40);
    expect(c.visible[0]).toBe("e49");
    expect(c.visible).not.toContain("old");
    expect(c.recent).toHaveLength(8);
    const five = at(10, [element("edge", { x: 1, y: 1, appear: [[5, null]] }), element("past", { x: 1, y: 1, appear: [[4.9, null]] })]);
    expect(five.recent).toEqual([{ id: "edge", appearedAt: 5, secondsAgo: 5 }]);
  });

  it("站点取可见元素里归属最多的；页边装饰不算；没有可归属的元素为 null", () => {
    const c = at(1, [element("a1", { x: 1, y: 1, station: "a" }), element("b1", { x: 2, y: 2, station: "b" }), element("b2", { x: 3, y: 3, station: "b" }), element("d", { x: 4, y: 4, station: null })]);
    expect(c.station).toBe("b");
    expect(at(1, [element("d", { x: 4, y: 4, station: null })]).station).toBeNull();
    expect(at(1, []).station).toBeNull();
  });

  it("框选按画面框换算成画布范围；inRect 和 elementPaths", () => {
    // 画面框 (1000, 0) 起 1000×500；框选右半边偏下
    const viewport = { step: 0.1, rects: [[1000, 0, 1000, 500] as [number, number, number, number]] };
    const elements = [
      element("left", { x: 1100, y: 300 }),
      element("picked", { x: 1600, y: 300 }),
      element("wide", { x: 1300, y: 300, width: 300, height: 50 }),
    ];
    const c = at(30, elements, { x: 0.5, y: 0.5, w: 0.4, h: 0.4 }, { viewport });
    expect(c.inRect).toEqual(["picked", "wide"]);
    expect(c.recent).toEqual([]);
    expect(c.elementPaths).toEqual({ picked: "layout.json › picked", wide: "layout.json › wide" });
    expect(at(30, elements, null, { viewport }).inRect).toEqual([]);
  });

  it("画面框按时刻取最近的一格", () => {
    const viewport = { step: 1, rects: [[0, 0, 100, 100], [500, 0, 100, 100]] as [number, number, number, number][] };
    const elements = [element("first", { x: 10, y: 10 }), element("second", { x: 510, y: 10 })];
    expect(at(0.4, elements, null, { viewport }).visible).toEqual(["first"]);
    expect(at(0.6, elements, null, { viewport }).visible).toEqual(["second"]);
    expect(at(99, elements, null, { viewport }).visible).toEqual(["second"]);
  });

  it("镜头段和小炸动作取盖住该时刻的那个；没有动作为 null", () => {
    const camera = [{ index: 0, kind: "hold" as const, from: 0, to: 2 }, { index: 1, kind: "move" as const, from: 2, to: 4 }];
    const zig = [{ action: "slap", facing: "left", from: 1, to: 2 }];
    expect(at(1.5, [], null, { camera, zig })).toMatchObject({ camera: camera[0], zigAction: zig[0] });
    expect(at(2, [], null, { camera, zig })).toMatchObject({ camera: camera[1], zigAction: null });
    expect(at(60, [], null, { camera: [{ index: 0, kind: "hold", from: 0, to: 60 }] }).camera?.index).toBe(0);
  });

  it("索引检查：版本和必需字段", () => {
    expect(contextIndexProblem(contextIndex({}))).toBeNull();
    expect(contextIndexProblem({ ...contextIndex({}), version: 2 })).toMatch(/version/);
    const { viewport: _v, ...noViewport } = contextIndex({});
    expect(contextIndexProblem(noViewport)).toMatch(/viewport/);
    expect(contextIndexProblem(contextIndex({ elements: [{ id: "x" } as IndexElement] }))).toMatch(/elements/);
    expect(contextIndexProblem([])).not.toBeNull();
  });
});
