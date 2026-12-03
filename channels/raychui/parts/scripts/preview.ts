// 用底座渲出部件目录的预览图：parts preview
//
// 读 samples/ 里每件部件的两组数据，先跑各组的贴图工序（parts make），再拼成一期交给底座
// （channels/raychui/stage 的 render 命令，PNG 序列，每组一帧），最后把每件的 A、B 两组并排存成 previews/<部件>.jpg。
// 两组渲出来一样时报错（说明换的数据没生效）。全程不改部件代码。
//
// 需要 RAYCHUI_MEDIA_ROOT、ffmpeg、stage 下 npm ci 过。临时文件在 parts/.work/preview/（不进 Git）。
import {execFileSync} from "node:child_process";
import {existsSync, mkdirSync, readFileSync, readdirSync, rmSync, symlinkSync, writeFileSync} from "node:fs";
import path from "node:path";
import {buildPreviewEpisode, loadSamples, previewOrder} from "../src/preview";

const HERE = path.resolve(import.meta.dirname, "..");
const STAGE = path.resolve(HERE, "../stage");
const WORK = path.join(HERE, ".work/preview");
const OUT = path.join(HERE, "previews");

const media = process.env.RAYCHUI_MEDIA_ROOT;
if (!media) {
  console.error("缺少环境变量 RAYCHUI_MEDIA_ROOT（频道大文件库位置）");
  process.exit(1);
}

const run = (cmd: string, args: string[], cwd: string) => execFileSync(cmd, args, {cwd, stdio: ["ignore", "pipe", "inherit"]});

const samples = loadSamples();
const order = previewOrder(samples);

rmSync(WORK, {recursive: true, force: true});
const assets = path.join(WORK, "assets");
const data = path.join(WORK, "data");
const frames = path.join(WORK, "frames");
mkdirSync(path.join(assets, "zig"), {recursive: true});
mkdirSync(data, {recursive: true});

// 预览素材根：v11/ → v11 素材（画布纸、v11 自己的贴图和画面）；zig/ → 一张透明图（预览里不要小炸）
symlinkSync(path.join(media, "reference/v11/assets"), path.join(assets, "v11"));
run("ffmpeg", ["-v", "error", "-f", "lavfi", "-i", "color=c=black@0.0:s=2x2,format=rgba", "-frames:v", "1", path.join(assets, "zig/00000.png")], WORK);

console.log("贴图工序…");
for (const {entry, set} of order) {
  for (const step of set.make ?? []) {
    const args = step.map((a) => a.replaceAll("{media}", media));
    run(path.join(HERE, "parts"), ["make", ...args], assets);
    console.log(`  ${entry} ${set.name}：parts make ${step.join(" ")}`);
  }
}

const ep = buildPreviewEpisode(samples);
writeFileSync(path.join(data, "layout.json"), JSON.stringify(ep.layout, null, 2));
writeFileSync(path.join(data, "route.json"), JSON.stringify(ep.route, null, 2));
writeFileSync(path.join(data, "words.json"), JSON.stringify(ep.words, null, 2));

console.log(`底座渲染 ${order.length} 帧…`);
execFileSync("npx", ["tsx", "scripts/render.ts", "--data", data, "--assets", assets, "--out", frames, "--sequence"], {
  cwd: STAGE,
  stdio: "inherit",
});

const files = readdirSync(frames)
  .filter((f) => f.endsWith(".png"))
  .sort((a, b) => Number(a.match(/(\d+)\.png$/)?.[1]) - Number(b.match(/(\d+)\.png$/)?.[1]));
if (files.length !== order.length) throw new Error(`渲出 ${files.length} 帧，应为 ${order.length}`);

mkdirSync(OUT, {recursive: true});
const problems: string[] = [];
for (const entry of [...new Set(order.map((o) => o.entry))]) {
  const idx = order.flatMap((o, i) => (o.entry === entry ? [i] : []));
  const [a, b] = idx.map((i) => path.join(frames, files[i]));
  if (readFileSync(a).equals(readFileSync(b))) problems.push(`${entry}：A、B 两组渲出来完全一样`);
  const out = path.join(OUT, `${entry}.jpg`);
  run(
    "ffmpeg",
    ["-v", "error", "-y", "-i", a, "-i", b, "-filter_complex", "[0]scale=640:-1:flags=lanczos[a];[1]scale=640:-1:flags=lanczos[b];[a][b]hstack", "-q:v", "3", out],
    WORK,
  );
  console.log(`  ${path.relative(process.cwd(), out)}（左 A，右 B）`);
}
if (problems.length) {
  console.error(problems.join("\n"));
  process.exit(1);
}
if (!process.argv.includes("--keep")) rmSync(WORK, {recursive: true, force: true});
console.log(existsSync(OUT) ? "预览完成。" : "");
