// 检查工具要知道小炸每帧脚底在哪。按动作库取用时位置要由动作库的步子算出，校验命令可以把它写出来。
// 需要 RAYCHUI_MEDIA_ROOT 和 uv（从动作库取用，结果缓存在 .work/zig/）。
import {spawnSync} from "node:child_process";
import {mkdtempSync, readFileSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {beforeAll, describe, expect, it} from "vitest";
import {pathAt, zigAt} from "../src/zigPlan";
import {takeZig} from "../scripts/lib/zig-take";
import {ROOT, readFixture, v11LibraryRoute, v11LibraryRouteRaw} from "./support";

type ZigOut = {fps: number; scale: number; sprite: {width: number; height: number; feetX: number; feetY: number}; feet: Array<[number, number]>};

const validate = (data: string) => {
  const out = path.join(mkdtempSync(path.join(tmpdir(), "stage-zig-")), "zig.json");
  const r = spawnSync("npx", ["tsx", "scripts/validate.ts", "--data", data, "--zig", out], {cwd: ROOT, encoding: "utf8"});
  return {r, read: (): ZigOut => JSON.parse(readFileSync(out, "utf8"))};
};

describe("校验时写出小炸每帧的脚底位置（--zig）", () => {
  let dir: string;
  beforeAll(() => {
    dir = mkdtempSync(path.join(tmpdir(), "stage-v11-library-"));
    for (const f of ["layout.json", "words.json"]) writeFileSync(path.join(dir, f), JSON.stringify(readFixture("v11", f)));
    writeFileSync(path.join(dir, "route.json"), JSON.stringify(v11LibraryRouteRaw()));
  });

  it("按动作库取用：每帧（60 fps，含末尾一帧）一个位置，与底座画小炸的位置相同；附精灵尺寸和缩放", async () => {
    const {r, read} = validate(dir);
    expect(r.status, r.stderr).toBe(0);
    const z = read();
    const route = v11LibraryRoute();
    const plan = await takeZig(route);
    expect(z.fps).toBe(60);
    expect(z.feet).toHaveLength(Math.round(route.duration * 60) + 1);
    expect(z.sprite).toEqual({width: 644, height: 874, feetX: 322, feetY: 849});
    expect(z.scale).toBeCloseTo(500 / 874, 9);
    for (const i of [0, 852, 960, 1000, 2279]) {
      const p = zigAt(route.zig, plan, i / 60);
      expect(z.feet[i][0]).toBeCloseTo(p.x, 2);
      expect(z.feet[i][1]).toBeCloseTo(p.y, 2);
    }
  }, 300_000);

  it("整段序列帧：位置就是 zig.path，精灵取 source.sprite", () => {
    const {r, read} = validate(path.join(ROOT, "fixtures/v11"));
    expect(r.status, r.stderr).toBe(0);
    const z = read();
    const route = readFixture("v11", "route.json");
    expect(z.sprite).toEqual(route.zig.source.sprite);
    const p = pathAt(route.zig.path, 1000 / 60);
    expect(z.feet[1000][0]).toBeCloseTo(p.x, 2);
  });

  it("没有设 RAYCHUI_MEDIA_ROOT 时说清楚为什么算不了", () => {
    const out = path.join(mkdtempSync(path.join(tmpdir(), "stage-zig-")), "zig.json");
    const env = {...process.env};
    delete env.RAYCHUI_MEDIA_ROOT;
    const r = spawnSync("npx", ["tsx", "scripts/validate.ts", "--data", dir, "--zig", out], {cwd: ROOT, encoding: "utf8", env});
    expect(r.status).toBe(1);
    expect(r.stderr).toMatch(/RAYCHUI_MEDIA_ROOT/);
  });
});
