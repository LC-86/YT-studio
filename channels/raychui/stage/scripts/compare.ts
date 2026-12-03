// 逐帧对比，列出差异最大的时刻并导出对照图。两种用法：
//
//   npm run compare -- --ref <原片.mp4> --test <重渲.mp4> [--min 0.989] [--report <目录>]
//       两支视频：结构相似度（SSIM），全片平均低于 --min 时退出码为 1
//   npm run compare -- --ref <PNG 帧目录> --test <PNG 帧目录> [--min-psnr 60] [--report <目录>]
//       两组 PNG 序列（render --sequence 的输出）：逐像素比，每帧算 PSNR，有一帧低于 --min-psnr 时退出码为 1
//
// 需要系统里的 ffmpeg（带 ssim、psnr 滤镜）；可用环境变量 FFMPEG 指定。
import {execFileSync} from "node:child_process";
import {mkdirSync, readFileSync, readdirSync, statSync, writeFileSync} from "node:fs";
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

// ---------- PNG 序列逐像素对比 ----------

export type PixelReport = {
  ref: string;
  test: string;
  frames: number;
  /** 逐像素完全相同的帧数 */
  identical: number;
  /** 不完全相同的帧的平均 PSNR（dB） */
  meanPsnr: number;
  minPsnr: number;
  threshold: number;
  pass: boolean;
  worstFrames: Array<{frame: number; time: number; psnr: number}>;
};

const sequenceOf = (dir: string) => {
  const files = readdirSync(dir).filter((f) => f.endsWith(".png")).sort();
  const m = files.length ? /^(.*?)(\d+)\.png$/.exec(files[0]) : null;
  if (!m) throw new Error(`没有可用的 PNG 帧：${dir}`);
  return {files, pattern: path.join(dir, `${m[1]}%0${m[2].length}d.png`), start: Number(m[2])};
};

export const compareFrameDirs = (refDir: string, testDir: string, threshold: number, reportDir: string, fps = 60, worstN = 10): PixelReport => {
  const ref = sequenceOf(refDir);
  const test = sequenceOf(testDir);
  if (ref.files.length !== test.files.length || ref.start !== test.start) {
    throw new Error(`两组帧对不上：${refDir} 从 ${ref.start} 起 ${ref.files.length} 帧，${testDir} 从 ${test.start} 起 ${test.files.length} 帧`);
  }
  mkdirSync(reportDir, {recursive: true});
  const stats = path.join(reportDir, "psnr-frames.log");
  const input = (s: typeof ref) => ["-framerate", String(fps), "-start_number", String(s.start), "-i", s.pattern];
  execFileSync(FFMPEG, [
    "-hide_banner", "-loglevel", "error", ...input(test), ...input(ref),
    "-lavfi", `[0:v]format=gbrp[t];[1:v]format=gbrp[r];[t][r]psnr=stats_file=${stats}`, "-f", "null", "-",
  ]);
  const scores = readFileSync(stats, "utf8")
    .trim()
    .split("\n")
    .map((line) => {
      const n = Number(/n:(\d+)/.exec(line)?.[1]);
      const v = /psnr_avg:(inf|[\d.]+)/.exec(line)?.[1];
      const frame = ref.start + n - 1;
      return {frame, time: frame / fps, psnr: v === "inf" ? Number.POSITIVE_INFINITY : Number(v), file: n - 1};
    });
  if (scores.length !== ref.files.length) throw new Error(`ffmpeg 只比了 ${scores.length} 帧，应为 ${ref.files.length} 帧`);
  const finite = scores.filter((x) => Number.isFinite(x.psnr));
  const worst = [...scores].sort((x, y) => x.psnr - y.psnr).slice(0, worstN);
  // 差异最大的三帧：左 ref、中 test、右差异放大 64 倍
  for (const w of worst.slice(0, 3).filter((x) => Number.isFinite(x.psnr))) {
    execFileSync(FFMPEG, [
      "-hide_banner", "-loglevel", "error", "-y",
      "-i", path.join(refDir, ref.files[w.file]), "-i", path.join(testDir, test.files[w.file]), "-filter_complex",
      "[0:v]format=gbrp,split[a][a2];[1:v]format=gbrp,split[b][b2];" +
        "[a2][b2]blend=all_mode=difference,curves=all='0/0 0.015625/1 1/1'[d];[a][b][d]hstack=inputs=3,format=rgb24",
      path.join(reportDir, `worst-frame-${String(w.frame).padStart(5, "0")}.png`),
    ]);
  }
  const minPsnr = worst[0].psnr;
  const report: PixelReport = {
    ref: refDir,
    test: testDir,
    frames: scores.length,
    identical: scores.length - finite.length,
    meanPsnr: finite.length ? finite.reduce((t, x) => t + x.psnr, 0) / finite.length : Number.POSITIVE_INFINITY,
    minPsnr,
    threshold,
    pass: minPsnr >= threshold,
    worstFrames: worst.map(({frame, time, psnr}) => ({frame, time, psnr})),
  };
  writeFileSync(path.join(reportDir, "report.json"), `${JSON.stringify(report, (_k, v) => (v === Number.POSITIVE_INFINITY ? "inf" : v), 2)}\n`);
  return report;
};

const dB = (v: number) => (Number.isFinite(v) ? `${v.toFixed(2)} dB` : "完全相同");

export const printPixelReport = (r: PixelReport) => {
  console.log(
    `逐像素：${r.frames} 帧，完全相同 ${r.identical} 帧，其余平均 PSNR ${dB(r.meanPsnr)}，最低 ${dB(r.minPsnr)}，` +
      `标准每帧 ≥ ${r.threshold} dB → ${r.pass ? "通过" : "不通过"}`,
  );
  console.log(`差异最大的帧：${r.worstFrames.slice(0, 5).map((f) => `#${f.frame}（${f.time.toFixed(2)}s）=${dB(f.psnr)}`).join("，")}`);
};

const isMain = process.argv[1] && path.resolve(process.argv[1]) === path.resolve(import.meta.filename);
if (isMain) {
  const {values: a} = parseArgs({
    options: {ref: {type: "string"}, test: {type: "string"}, min: {type: "string"}, "min-psnr": {type: "string"}, report: {type: "string"}},
  });
  if (!a.ref || !a.test) {
    console.error(
      "用法：npm run compare -- --ref <原片.mp4> --test <重渲.mp4> [--min 0.989] [--report <目录>]\n" +
        "      npm run compare -- --ref <PNG 帧目录> --test <PNG 帧目录> [--min-psnr 60] [--report <目录>]",
    );
    process.exit(2);
  }
  const reportDir = path.resolve(a.report ?? path.join("out", `compare-${path.basename(a.test, ".mp4")}`));
  let pass: boolean;
  if (statSync(a.ref).isDirectory()) {
    const r = compareFrameDirs(path.resolve(a.ref), path.resolve(a.test), Number(a["min-psnr"] ?? 60), reportDir);
    printPixelReport(r);
    pass = r.pass;
  } else {
    const r = compareVideos(path.resolve(a.ref), path.resolve(a.test), Number(a.min ?? 0.989), reportDir);
    printReport(r);
    pass = r.pass;
  }
  console.log(`报告：${reportDir}`);
  process.exit(pass ? 0 : 1);
}
