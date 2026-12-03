// 预演报告：列出滑步路段；同一站点被多次回访时，小炸和镜头是否回到同一个位置。
import {describe, expect, it} from "vitest";
import {layoutSchema, routeSchema} from "../src/contract/schema";
import {analyzeRoute} from "../scripts/lib/previz-report";
import {takeZig} from "../scripts/lib/zig-take";
import {readFixture, v11LibraryRoute} from "./support";

describe("预演报告", () => {
  it("列出动作库步子跟不上路线速度的走路段（v11 的路线）", async () => {
    const route = v11LibraryRoute();
    const plan = await takeZig(route);
    const r = analyzeRoute(layoutSchema.parse(readFixture("v11", "layout.json")), route, plan);
    expect(r.slides.map((w) => [w.start, w.reason])).toEqual([
      [6.2, "too-fast"], // 1.9 秒走 960 像素
      [21.6, "backward"], // 朝右却往左移
      [30.2, "too-fast"], // 1.7 秒走 918 像素
    ]);
  }, 300_000);

  // 两个站点，小炸在 A 停两次：第二次停的位置或镜头不同就报出来
  const layout = layoutSchema.parse({
    version: 1,
    canvas: {width: 3200, height: 1800, color: "paper", paper: {src: "p.png"}},
    stations: [
      {id: "a", region: {x: 0, y: 0, width: 1600, height: 1800}, elements: []},
      {id: "b", region: {x: 1600, y: 0, width: 1600, height: 1800}, elements: []},
    ],
  });
  const route = (back: {x: number; camX: number}) =>
    routeSchema.parse({
      version: 1,
      duration: 12,
      camera: {
        keys: [
          {t: 0, x: 600, y: 700, scale: 0.8},
          {t: 4, x: 2200, y: 700, scale: 0.8, ease: "cubic"},
          {t: 8, x: back.camX, y: 700, scale: 0.8, ease: "cubic"},
        ],
      },
      zig: {
        height: 500,
        path: [
          {t: 0, x: 400, y: 900},
          {t: 2, x: 400, y: 900},
          {t: 4, x: 2000, y: 900},
          {t: 6, x: 2000, y: 900},
          {t: 8, x: back.x, y: 900},
          {t: 12, x: back.x, y: 900},
        ],
        actions: [{action: "idle", facing: "right", start: 0, end: 12}],
        source: {kind: "library"},
      },
    });

  it("回到同一站点时位置和镜头都一样：记为一致", () => {
    const r = analyzeRoute(layout, route({x: 400, camX: 600}));
    expect(r.stops.map((s) => s.station)).toEqual(["a", "b", "a"]);
    expect(r.revisits).toEqual([expect.objectContaining({station: "a", visits: 2, consistent: true})]);
  });

  it("回到同一站点却停在别处，或镜头没回到原来的取景：报出来", () => {
    expect(analyzeRoute(layout, route({x: 500, camX: 600})).revisits[0].consistent).toBe(false);
    expect(analyzeRoute(layout, route({x: 400, camX: 640})).revisits[0].consistent).toBe(false);
  });
});
