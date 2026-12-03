// 底座按路线从动作库取用小炸来渲染，不依赖整段序列帧。
// 需要 RAYCHUI_MEDIA_ROOT、uv（动作库）和 ffmpeg；渲两小段 v11，约一分钟。
import {spawnSync} from "node:child_process";
import {cpSync, mkdirSync, mkdtempSync, readdirSync, symlinkSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {beforeAll, describe, expect, it} from "vitest";
import {compareFrameDirs} from "../scripts/compare";
import {ROOT, v11LibraryRouteRaw} from "./support";

const V11_ASSETS = path.join(process.env.RAYCHUI_MEDIA_ROOT ?? "", "reference/v11/assets");
const FRAMES = [750, 960]; // 12.5 秒停在产品区展示（不拿笔）；16.0 秒正走下坡

const render = (dataDir: string, assetsDir: string, out: string) =>
  spawnSync(
    "npx",
    ["tsx", "scripts/render.ts", "--data", dataDir, "--assets", assetsDir, "--out", out, "--sequence", "--frames", `${FRAMES[0]}-${FRAMES[1]}`],
    {cwd: ROOT, encoding: "utf8"},
  );

/** 只取指定帧放进新目录，供逐像素对比 */
const pick = (dir: string, frame: number, dest: string) => {
  mkdirSync(dest, {recursive: true});
  const f = readdirSync(dir).find((n) => n === `element-${frame}.png` || n === `element-${String(frame).padStart(4, "0")}.png`);
  if (!f) throw new Error(`${dir} 里没有第 ${frame} 帧`);
  cpSync(path.join(dir, f), path.join(dest, `element-${frame}.png`));
  return dest;
};

describe("小炸按动作库取用渲染", () => {
  const tmp = mkdtempSync(path.join(tmpdir(), "stage-library-"));
  const ref = path.join(tmp, "v11-sequence");
  const lib = path.join(tmp, "v11-library");

  beforeAll(() => {
    // 本期素材根：v11 的全部素材，唯独没有小炸整段序列帧 zig/
    const assets = path.join(tmp, "assets");
    mkdirSync(assets);
    for (const name of readdirSync(V11_ASSETS)) if (name !== "zig") symlinkSync(path.join(V11_ASSETS, name), path.join(assets, name));
    const data = path.join(tmp, "data");
    mkdirSync(data);
    for (const name of ["layout.json", "words.json"]) cpSync(path.join(ROOT, "fixtures/v11", name), path.join(data, name));
    writeFileSync(path.join(data, "route.json"), JSON.stringify(v11LibraryRouteRaw()));

    const a = render(path.join(ROOT, "fixtures/v11"), V11_ASSETS, ref);
    expect(a.status, a.stderr).toBe(0);
    const b = render(data, assets, lib);
    expect(b.status, b.stderr).toBe(0);
  }, 600_000);

  it("停住时的小炸与 v11 原片逐像素一致", () => {
    const r = compareFrameDirs(pick(ref, FRAMES[0], path.join(tmp, "a0")), pick(lib, FRAMES[0], path.join(tmp, "b0")), 60, path.join(tmp, "r0"));
    expect(r.pass, `最低 ${r.minPsnr} dB`).toBe(true);
  });

  it("走路时画的是动作库按路线速度取用的步子，不是原来的整段序列帧", () => {
    const r = compareFrameDirs(pick(ref, FRAMES[1], path.join(tmp, "a1")), pick(lib, FRAMES[1], path.join(tmp, "b1")), 60, path.join(tmp, "r1"));
    expect(r.pass).toBe(false);
  });
});
