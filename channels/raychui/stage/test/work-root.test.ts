// 验收：本机工作目录所在的盘没挂载时，渲染命令报错退出，不退回系统临时目录。
import {spawnSync} from "node:child_process";
import {existsSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";

const ROOT = path.resolve(import.meta.dirname, "..");
const FIX = path.join(ROOT, "fixtures/v11");

describe("RAYCHUI_TMP 指到没挂载的盘", () => {
  it("渲染命令说明原因，退出码非 0，不产出视频", () => {
    const out = path.join(tmpdir(), "no-disk.mp4");
    const r = spawnSync("npx", ["tsx", "scripts/render.ts", "--data", FIX, "--assets", FIX, "--out", out], {
      cwd: ROOT,
      encoding: "utf8",
      env: {...process.env, RAYCHUI_TMP: "/Volumes/raychui-no-such-disk/tmp"},
    });
    expect(r.status).not.toBe(0);
    expect(r.stderr).toContain("/Volumes/raychui-no-such-disk 没有挂载");
    expect(existsSync(out)).toBe(false);
  });
});
