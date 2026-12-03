// 预演报告：列出滑步路段；同一站点被多次回访时，小炸和镜头是否回到同一个位置；镜头与小炸的运动。
import {describe, expect, it} from "vitest";
import {layoutSchema, routeSchema} from "../src/contract/schema";
import {analyzeMotion, analyzeRoute, formatMotion} from "../scripts/lib/previz-report";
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

  describe("镜头与小炸的运动", () => {
    // 15 秒：镜头 0–7 秒不动，7–11 秒缓缓挪 40 画布像素，11–13 秒匀速横移 1560 像素，13–15 秒不动；
    // 小炸 0–3 秒站在原地，3–5 秒走开，5 秒起站到片尾
    const motionRoute = routeSchema.parse({
      version: 1,
      duration: 15,
      camera: {
        keys: [
          {t: 0, x: 600, y: 700, scale: 0.8},
          {t: 7, x: 600, y: 700, scale: 0.8},
          {t: 11, x: 640, y: 700, scale: 0.8, ease: "cubic"},
          {t: 13, x: 2200, y: 700, scale: 0.8},
          {t: 15, x: 2200, y: 700, scale: 0.8},
        ],
      },
      zig: {
        height: 500,
        path: [
          {t: 0, x: 400, y: 900},
          {t: 3, x: 400, y: 900},
          {t: 5, x: 800, y: 900},
        ],
        actions: [{action: "idle", facing: "right", start: 0, end: 15}],
        source: {kind: "library"},
      },
    });

    it("镜头逐帧分完全静止、缓移、明显运动，列出静止段；小炸最长原地站立是片尾时另给不算片尾的一段", () => {
      const m = analyzeMotion(motionRoute);
      expect(m.share.still).toBeCloseTo(9 / 15, 6);
      expect(m.share.slow).toBeCloseTo(4 / 15, 6);
      expect(m.share.moving).toBeCloseTo(2 / 15, 6);
      expect(m.stills).toEqual([
        {start: 0, end: 7},
        {start: 13, end: 15},
      ]);
      expect(m.longestStill).toEqual({start: 0, end: 7});
      expect(m.longestStand).toEqual({start: 5, end: 15, x: 800, y: 900});
      expect(m.longestStandBeforeEnd).toEqual({start: 0, end: 3, x: 400, y: 900});
    });

    it("v11 的镜头一直在动；小炸最长原地站立是片尾 5.8 秒，不算片尾是 3.8 秒", () => {
      const m = analyzeMotion(routeSchema.parse(readFixture("v11", "route.json")));
      expect(m.share.still).toBe(0);
      expect(m.longestStill).toBeNull();
      expect(m.longestStand).toMatchObject({start: 32.2, end: 38});
      expect(m.longestStandBeforeEnd).toMatchObject({start: 2.4, end: 6.2});
    });

    it("报告写出本片和 v11 两行，并逐段列出超过 6 秒的静止段", () => {
      const film = analyzeMotion(motionRoute);
      const text = formatMotion(film, analyzeMotion(routeSchema.parse(readFixture("v11", "route.json")))).join("\n");
      expect(text).toContain("## 镜头与小炸的运动");
      expect(text).toContain("| 本片 | 60% | 26.7% | 13.3% | 7 秒（0:00.0–0:07.0） | 2（1） | 10 秒（0:05.0–0:15.0），是片尾那一段；不算片尾 3 秒（0:00.0–0:03.0） |");
      expect(text).toMatch(/\| v11（0:38\.0） \| 0% \|/);
      expect(text).toContain("- 0:00.0–0:07.0：7 秒");
      expect(text).not.toContain("0:13.0–0:15.0：");
    });
  });
});
