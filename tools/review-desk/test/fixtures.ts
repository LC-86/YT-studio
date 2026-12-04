import { execFileSync } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

export function tempDir(prefix = "review-desk-"): string {
  return mkdtempSync(join(tmpdir(), prefix));
}

/** 用 ffmpeg 现场生成几秒钟的小视频（画面带递增时间码，声音为正弦波）。 */
export function makeVideo(
  dir: string,
  name: string,
  opts: { fps?: string; seconds?: number; vcodec?: string; acodec?: string | null } = {},
): string {
  const { fps = "25", seconds = 2, vcodec = "libx264", acodec = "aac" } = opts;
  const out = join(dir, name);
  const args = ["-v", "error", "-y", "-f", "lavfi", "-i", `testsrc2=size=320x180:rate=${fps}:duration=${seconds}`];
  if (acodec) args.push("-f", "lavfi", "-i", `sine=frequency=440:duration=${seconds}`);
  args.push("-c:v", vcodec);
  if (vcodec === "libx264") args.push("-pix_fmt", "yuv420p");
  if (acodec) args.push("-c:a", acodec, "-shortest");
  else args.push("-an");
  args.push(out);
  execFileSync("ffmpeg", args);
  return out;
}

export function shasum(file: string): string {
  return execFileSync("shasum", ["-a", "256", file], { encoding: "utf8" }).split(" ")[0];
}
