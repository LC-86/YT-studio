// 某时刻画面在哪（第 11 步找 Shorts 画面、截帧时用）：按真实缓动取镜头，站点重叠时取面积最小的。
import {spawnSync} from "node:child_process";
import path from "node:path";
import {describe, expect, it} from "vitest";
import type {Layout, Route} from "../src/contract/schema";
import {whereAt} from "../scripts/lib/where";

const ROOT = path.resolve(import.meta.dirname, "..");

const station = (id: string, x: number, y: number, width: number, height: number) =>
  ({id, region: {x, y, width, height}, elements: []}) as unknown as Layout["stations"][number];
// 大站点 page 包住小站点 l（第一期 page3 包住 l 的情形）
const layout = {stations: [station("page", 0, 0, 4000, 1000), station("l", 2000, 200, 1000, 600)]};
const route = {
  camera: {
    keys: [
      {t: 0, x: 500, y: 500, scale: 1},
      {t: 10, x: 2500, y: 500, scale: 2, ease: "cubic"},
    ],
  },
} as unknown as Route;

describe("where：某时刻画面在哪", () => {
  it("站点区域重叠时取面积最小的，并列出全部命中的站点", () => {
    const r = whereAt(layout, route, 10);
    expect(r.station?.id).toBe("l");
    expect(r.containing).toEqual(["l", "page"]);
    expect(r.frame).toEqual({x: 2500 - 320, y: 500 - 180, width: 640, height: 360});
  });

  it("按关键帧的缓动取镜头，不是线性插值", () => {
    // cubic 先慢后快再慢：走了 1/4 时间时，离起点远不到 1/4 的路
    const r = whereAt(layout, route, 2.5);
    expect(r.camera.x).toBeLessThan(500 + 2000 * 0.25 - 100);
    expect(r.station?.id).toBe("page");
  });

  it("镜头中心不在任何站点里时报 null", () => {
    const far = {camera: {keys: [{t: 0, x: 5000, y: 5000, scale: 1}]}} as unknown as Route;
    expect(whereAt(layout, far, 0).station).toBeNull();
  });

  it("命令行：时刻超出片长时退出码 1", () => {
    const r = spawnSync("npx", ["tsx", "scripts/where.ts", "--data", "fixtures/minimal", "999"], {cwd: ROOT, encoding: "utf8"});
    expect(r.status).toBe(1);
    expect(r.stderr).toMatch(/超出片长/);
  });
});
