// 逐帧对比两支视频的结构相似度（SSIM），列出差异最大的时刻并导出对照图。
//
//   npm run compare -- --ref <原片.mp4> --test <重渲.mp4> [--min 0.99] [--report <目录>]
//
// 需要系统里的 ffmpeg（带 ssim 滤镜）；可用环境变量 FFMPEG 指定。
// 平均值低于 --min 时退出码为 1。
import {execFileSync} from "node:child_process";
import {mkdirSync, readFileSync, writeFileSync} from "node:fs";
import path from "node:path";
import {parseArgs} from "node:util";

const FFMPEG = process.env.FFMPEG ?? "ffmpeg";

export type FrameScore = {frame: number; time: number; ssim: number};
export type CompareReport = {
  ref: string;
  test: string;
  frames: number;
  fps: number;
  mean: number;
  min: number;
  threshold: number;
  pass: boolean;
  worstFrames: FrameScore[];
  worstSeconds: Array<{second: number; mean: number}>;
};

const fpsOf = (file: string): number => {
  const out = execFileSync("ffprobe", ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", file], {
    encoding: "utf8",
  }).trim();
  const [n, d] = out.split("/").map(Number);
  return n / (d || 1);
};

export const compareVideos = (ref: string, test: string, threshold: number, reportDir: string, worstN = 10): CompareReport => {
  mkdirSync(reportDir, {recursive: true});
  const stats = path.join(reportDir, "ssim-frames.log");
  execFileSync(FFMPEG, ["-hide_banner", "-loglevel", "error", "-i", test, "-i", ref, "-lavfi", `[0:v][1:v]ssim=stats_file=${stats}`, "-f", "null", "-"]);
  const fps = fpsOf(ref);
  const scores: FrameScore[] = readFileSync(stats, "utf8")
    .trim()
    .split("\n")
    .map((line) => {
      const n = Number(/n:(\d+)/.exec(line)?.[1]);
      const all = Number(/All:([\d.]+)/.exec(line)?.[1]);
      return {frame: n - 1, time: (n - 1) / fps, ssim: all};
    });
  const mean = scores.reduce((s, x) => s + x.ssim, 0) / scores.length;
  const bySecond = new Map<number, number[]>();
  for (const s of scores) {
    const k = Math.floor(s.time);
    bySecond.set(k, [...(bySecond.get(k) ?? []), s.ssim]);
  }
  const worstSeconds = [...bySecond.entries()]
    .map(([second, v]) => ({second, mean: v.reduce((a, b) => a + b, 0) / v.length}))
    .sort((a, b) => a.mean - b.mean)
    .slice(0, 5);
  const worstFrames = [...scores].sort((a, b) => a.ssim - b.ssim).slice(0, worstN);

  // 差异最大的三帧：左原片、中重渲、右差异放大 16 倍
  for (const w of worstFrames.slice(0, 3)) {
    const png = path.join(reportDir, `worst-frame-${String(w.frame).padStart(5, "0")}.png`);
    execFileSync(FFMPEG, [
      "-hide_banner", "-loglevel", "error", "-y", "-i", ref, "-i", test, "-filter_complex",
      `[0:v]select=eq(n\\,${w.frame}),format=gbrp,split[a][a2];[1:v]select=eq(n\\,${w.frame}),format=gbrp,split[b][b2];` +
        `[a2][b2]blend=all_mode=difference,curves=all='0/0 0.0625/1 1/1'[d];[a][b][d]hstack=inputs=3,format=rgb24`,
      "-frames:v", "1", png,
    ]);
  }

  const report: CompareReport = {
    ref, test, frames: scores.length, fps, mean, min: worstFrames[0].ssim, threshold, pass: mean >= threshold, worstFrames, worstSeconds,
  };
  writeFileSync(path.join(reportDir, "report.json"), `${JSON.stringify(report, null, 2)}\n`);
  return report;
};

export const printReport = (r: CompareReport) => {
  console.log(`逐帧 SSIM：${r.frames} 帧，平均 ${r.mean.toFixed(4)}，最低 ${r.min.toFixed(4)}，标准 ≥ ${r.threshold} → ${r.pass ? "通过" : "不通过"}`);
  console.log(`差异最大的秒：${r.worstSeconds.map((s) => `${s.second}s=${s.mean.toFixed(4)}`).join("，")}`);
  console.log(`差异最大的帧：${r.worstFrames.slice(0, 5).map((f) => `#${f.frame}（${f.time.toFixed(2)}s）=${f.ssim.toFixed(4)}`).join("，")}`);
};

const isMain = process.argv[1] && path.resolve(process.argv[1]) === path.resolve(import.meta.filename);
if (isMain) {
  const {values: a} = parseArgs({options: {ref: {type: "string"}, test: {type: "string"}, min: {type: "string"}, report: {type: "string"}}});
  if (!a.ref || !a.test) {
    console.error("用法：npm run compare -- --ref <原片.mp4> --test <重渲.mp4> [--min 0.99] [--report <目录>]");
    process.exit(2);
  }
  const reportDir = path.resolve(a.report ?? path.join("out", `compare-${path.basename(a.test, ".mp4")}`));
  const r = compareVideos(path.resolve(a.ref), path.resolve(a.test), Number(a.min ?? 0.99), reportDir);
  printReport(r);
  console.log(`报告：${reportDir}`);
  process.exit(r.pass ? 0 : 1);
}
