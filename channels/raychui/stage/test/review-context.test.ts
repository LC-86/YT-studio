// 审片上下文索引：命令的输出（元素在哪、什么时候出现、画面框、镜头段）就是审片工作台看到的全部。
import {spawnSync} from "node:child_process";
import {mkdtempSync, readFileSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";
import type {ReviewContextIndex} from "../scripts/lib/review-context";
import {ROOT, readFixture} from "./support";

const run = (dataDir: string) => {
  const out = path.join(mkdtempSync(path.join(tmpdir(), "stage-review-context-")), "context.json");
  const r = spawnSync("npx", ["tsx", "scripts/review-context.ts", "--data", dataDir, "--out", out], {cwd: ROOT, encoding: "utf8"});
  expect(r.stderr).toBe("");
  expect(r.status).toBe(0);
  return JSON.parse(readFileSync(out, "utf8")) as ReviewContextIndex;
};

/** minimal 示例改几处后写成一份新数据 */
const variant = (edit: (layout: any, route: any) => void) => {
  const dir = mkdtempSync(path.join(tmpdir(), "stage-review-data-"));
  const [layout, route, words] = ["layout.json", "route.json", "words.json"].map((n) => readFixture("minimal", n));
  edit(layout, route);
  for (const [n, v] of Object.entries({layout, route, words})) writeFileSync(path.join(dir, `${n}.json`), JSON.stringify(v));
  return dir;
};

describe("review-context：生成审片上下文索引", () => {
  it("minimal 示例：站点、有 id 的元素（画布坐标）、小炸动作、画面框", () => {
    const index = run("fixtures/minimal");
    expect(index).toMatchObject({version: 1, fps: 60, duration: 6, frame: {width: 1280, height: 720}});
    expect(index.stations.map((s) => s.id)).toEqual(["intro", "note"]);
    expect(index.elements).toEqual([
      {id: "sticky", station: "note", path: "layout.json › stations[1].elements[0]", appear: [[0, null]], canvas: {x: 1780, y: 360, width: null, height: null}},
    ]);
    expect(index.zig[1]).toEqual({action: "walk", facing: "right", from: 2.4, to: 3.8});
    // 每 0.1 秒一个画面框；4.2 秒时镜头中心 (2000, 700)、缩放 0.85，便签在框里
    expect(index.viewport.rects).toHaveLength(61);
    const [x, y, width, height] = index.viewport.rects[42];
    // 画面框保留 1 位小数
    expect(x + width / 2).toBeCloseTo(2000, 0);
    expect(y + height / 2).toBeCloseTo(700, 0);
    expect(width).toBeCloseTo(1280 / 0.85, 0);
    expect(x < 1780 && 1780 < x + width && y < 360 && 360 < y + height).toBe(true);
  });

  it("部件展开后的元素也在，path 指到部件本身；show 是出现时间窗，轨道位置取出现时刻的值", () => {
    const dir = variant((layout) => {
      layout.stations[0].elements.push({
        type: "group",
        id: "board",
        x: 100,
        y: 200,
        show: [{from: 2, to: 5}],
        children: [
          {
            type: "part",
            part: "patch",
            id: "card",
            x: {keys: [{t: 2, v: 40}, {t: 3, v: 90}]},
            y: 10,
            show: [{from: 2}],
            params: {src: "props/a.png", width: 250, children: [{type: "image", id: "card-shadow", src: "props/b.png", x: -20, y: -30}]},
          },
        ],
      });
    });
    const byId = Object.fromEntries(run(dir).elements.map((e) => [e.id, e]));
    expect(byId.board).toMatchObject({appear: [[2, 5]], path: "layout.json › stations[0].elements[2]"});
    expect(byId.card).toEqual({
      id: "card",
      station: "intro",
      path: "layout.json › stations[0].elements[2].children[0]",
      appear: [[2, null]],
      canvas: {x: 140, y: 210, width: 250, height: null},
    });
    expect(byId["card-shadow"]).toMatchObject({path: byId.card.path, canvas: {x: 120, y: 180}});
  });

  it("镜头段按静止口径切：停—移—停，首尾相接盖满全片；慢于 30 画面像素/秒的漂移算停", () => {
    const dir = variant((_layout, route) => {
      route.camera.keys = [
        {t: 0, x: 600, y: 600, scale: 1},
        {t: 2, x: 620, y: 600, scale: 1}, // 10 像素/秒：停
        {t: 3, x: 1620, y: 600, scale: 1}, // 移
        {t: 6, x: 1620, y: 600, scale: 1},
      ];
    });
    expect(run(dir).camera).toEqual([
      {index: 0, kind: "hold", from: 0, to: 2},
      {index: 1, kind: "move", from: 2, to: 3},
      {index: 2, kind: "hold", from: 3, to: 6},
    ]);
  });

  it("画面越高，静止阈值按比例放大；缩放超过每秒 2% 也算移动", () => {
    const pan = (height: number) =>
      variant((_layout, route) => {
        route.frame = {width: (height * 16) / 9, height};
        route.camera.keys = [{t: 0, x: 600, y: 600, scale: 1}, {t: 6, x: 840, y: 600, scale: 1}]; // 40 像素/秒
      });
    expect(run(pan(720)).camera.map((s) => s.kind)).toEqual(["move"]);
    expect(run(pan(1080)).camera.map((s) => s.kind)).toEqual(["hold"]);
    const zoom = variant((_layout, route) => {
      route.camera.keys = [{t: 0, x: 600, y: 600, scale: 1}, {t: 6, x: 600, y: 600, scale: 1.3}];
    });
    expect(run(zoom).camera.map((s) => s.kind)).toEqual(["move"]);
  });

  it("参数不全时退出码 2", () => {
    const r = spawnSync("npx", ["tsx", "scripts/review-context.ts", "--data", "fixtures/minimal"], {cwd: ROOT, encoding: "utf8"});
    expect(r.status).toBe(2);
  });
});
