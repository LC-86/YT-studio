// 逐像素对比（check:v11 第 ② 项）：完全相同时通过，有一处像素不同就报出来。需要系统 ffmpeg。
import {execFileSync} from "node:child_process";
import {cpSync, mkdirSync, mkdtempSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {describe, expect, it} from "vitest";
import {compareFrameDirs} from "../scripts/compare";

const FFMPEG = process.env.FFMPEG ?? "ffmpeg";

/** 3 帧 64×36 的纯色 PNG，文件名同 render --sequence：element-10.png … element-12.png */
const frames = (dir: string, filter = "null") => {
  mkdirSync(dir, {recursive: true});
  execFileSync(FFMPEG, [
    "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0xF4EFE6:s=64x36:r=60:d=0.05",
    "-vf", filter, "-frames:v", "3", "-start_number", "10", path.join(dir, "element-%02d.png"),
  ]);
};

describe("PNG 序列逐像素对比", () => {
  const root = mkdtempSync(path.join(tmpdir(), "stage-frames-"));
  frames(path.join(root, "a"));

  it("完全相同：每帧都记为相同，通过", () => {
    cpSync(path.join(root, "a"), path.join(root, "same"), {recursive: true});
    const r = compareFrameDirs(path.join(root, "a"), path.join(root, "same"), 60, path.join(root, "r1"));
    expect(r.frames).toBe(3);
    expect(r.identical).toBe(3);
    expect(r.pass).toBe(true);
  });

  it("有一小块不同：报出帧号，不通过", () => {
    frames(path.join(root, "b"), "drawbox=x=10:y=10:w=2:h=2:color=0x721F2E:t=fill");
    const r = compareFrameDirs(path.join(root, "a"), path.join(root, "b"), 60, path.join(root, "r2"));
    expect(r.pass).toBe(false);
    expect(r.minPsnr).toBeLessThan(60);
    expect(r.worstFrames[0].frame).toBeGreaterThanOrEqual(10);
  });
});
