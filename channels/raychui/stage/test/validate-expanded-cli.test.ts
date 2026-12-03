// 检查工具（channels/raychui/checks）要看部件展开后的画布布局，校验命令可以把它写出来。
import {spawnSync} from "node:child_process";
import {mkdtempSync, readFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";

const ROOT = path.resolve(import.meta.dirname, "..");
const V11 = path.join(ROOT, "fixtures/v11");

const types = (els: any[]): string[] => els.flatMap((e) => [e.type, ...types(e.children ?? [])]);

describe("校验时写出展开后的画布布局", () => {
  it("--expanded：合法时把部件全部展开后的 layout 写到文件，站点和顶层元素一一对应", () => {
    const out = path.join(mkdtempSync(path.join(tmpdir(), "stage-expanded-")), "layout.json");
    const r = spawnSync("npx", ["tsx", "scripts/validate.ts", "--data", V11, "--expanded", out], {cwd: ROOT, encoding: "utf8"});
    expect(r.status).toBe(0);
    const raw = JSON.parse(readFileSync(path.join(V11, "layout.json"), "utf8"));
    const expanded = JSON.parse(readFileSync(out, "utf8"));
    const rawEls = raw.stations.flatMap((s: any) => s.elements);
    expect(types(rawEls)).toContain("part");
    expect(types(expanded.stations.flatMap((s: any) => s.elements))).not.toContain("part");
    expect(expanded.stations.map((s: any) => s.elements.length)).toEqual(raw.stations.map((s: any) => s.elements.length));
  });
});
