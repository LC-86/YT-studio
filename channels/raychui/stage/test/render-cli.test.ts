// 验收：数据不合法时渲染命令报错退出，不产出视频。
import {spawnSync} from "node:child_process";
import {cpSync, existsSync, mkdtempSync, readFileSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";

const ROOT = path.resolve(import.meta.dirname, "..");
const FIX = path.join(ROOT, "fixtures/v11");

const brokenDataDir = (mutate: (name: string, data: Record<string, any>) => void) => {
  const dir = mkdtempSync(path.join(tmpdir(), "stage-bad-"));
  cpSync(FIX, dir, {recursive: true});
  for (const name of ["layout.json", "route.json", "words.json"]) {
    const file = path.join(dir, name);
    const data = JSON.parse(readFileSync(file, "utf8"));
    mutate(name, data);
    writeFileSync(file, JSON.stringify(data));
  }
  return dir;
};

const render = (dataDir: string, out: string) =>
  spawnSync("npx", ["tsx", "scripts/render.ts", "--data", dataDir, "--assets", dataDir, "--out", out], {
    cwd: ROOT,
    encoding: "utf8",
  });

describe("渲染命令遇到不合法数据", () => {
  it("时间倒序：报出位置，退出码非 0，不产出视频", () => {
    const dir = brokenDataDir((name, d) => {
      if (name === "route.json") d.camera.keys[3].t = 1.0;
    });
    const out = path.join(dir, "out.mp4");
    const r = render(dir, out);
    expect(r.status).not.toBe(0);
    expect(r.stderr).toContain("route.json › camera.keys[3].t");
    expect(existsSync(out)).toBe(false);
  });

  it("缺文件：指明缺哪一份", () => {
    const dir = brokenDataDir(() => {});
    const out = path.join(dir, "out.mp4");
    const r = spawnSync("npx", ["tsx", "scripts/render.ts", "--data", path.join(dir, "nope"), "--assets", dir, "--out", out], {
      cwd: ROOT,
      encoding: "utf8",
    });
    expect(r.status).not.toBe(0);
    expect(r.stderr).toContain("layout.json");
    expect(existsSync(out)).toBe(false);
  });

  it("素材缺失：指明哪个字段引用了缺失的文件", () => {
    const dir = brokenDataDir(() => {});
    const out = path.join(dir, "out.mp4");
    // 素材根指向数据目录本身，里面没有任何图片
    const r = render(dir, out);
    expect(r.status).not.toBe(0);
    expect(r.stderr).toMatch(/layout\.json › canvas\.paper\.src：素材不存在/);
    expect(existsSync(out)).toBe(false);
  });
});
