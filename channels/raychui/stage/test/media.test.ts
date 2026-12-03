// 清单与实际文件不符时报错（频道章程“存储与目录”）。
import {mkdirSync, mkdtempSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";
import {verifyManifest} from "../scripts/lib/media";

const setup = () => {
  const root = mkdtempSync(path.join(tmpdir(), "stage-media-"));
  mkdirSync(path.join(root, "stage/fonts"), {recursive: true});
  writeFileSync(path.join(root, "stage/fonts/a.ttf"), "font-a");
  writeFileSync(path.join(root, "stage/fonts/b.ttf"), "font-b");
  // sha256("font-a")、sha256("font-b")
  const manifest = path.join(root, "media.sha256");
  const write = (lines: string[]) => writeFileSync(manifest, `${lines.join("\n")}\n`);
  return {root, manifest, write};
};
const A = "2e0b5e8a4b9fcd4e2b2ee3e5d6c8e9a3f7f8a1d1a0f6e0b9a6b1e3c0b7f6a5d4";

describe("大文件清单核对", () => {
  it("一致时没有问题", async () => {
    const {root, manifest, write} = setup();
    const {createHash} = await import("node:crypto");
    const h = (s: string) => createHash("sha256").update(s).digest("hex");
    write([`${h("font-a")}  stage/fonts/a.ttf`, `${h("font-b")}  stage/fonts/b.ttf`]);
    expect(await verifyManifest(manifest, undefined, root)).toEqual([]);
  });

  it("文件被改过、缺文件时逐个报出", async () => {
    const {root, manifest, write} = setup();
    write([`${A}  stage/fonts/a.ttf`, `${A}  stage/fonts/missing.ttf`]);
    const problems = await verifyManifest(manifest, undefined, root);
    expect(problems).toHaveLength(2);
    expect(problems.join("\n")).toMatch(/校验值不符：.*stage\/fonts\/a\.ttf/);
    expect(problems.join("\n")).toMatch(/缺文件：.*stage\/fonts\/missing\.ttf/);
  });
});
