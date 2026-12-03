// 从本期数据渲出成片。数据不合法时列出全部问题并退出，不产出视频。
//
//   npm run render -- --data <数据目录> --out <输出.mp4> [--assets <素材根>] [--manifest <清单>]
//                     [--frames 0-599] [--concurrency 8] [--sequence]
//
// --sequence 不压视频，把每帧存成 PNG（--out 是目录，文件名 element-<帧号>.png），用于逐像素对比
// --data     放 layout.json、route.json、words.json 的目录
// --assets   本期素材根（数据里的素材路径都相对它），默认 <数据目录>/assets
// --manifest 另一份要先核对的清单（shasum 格式，如期目录的 media.sha256）
// 需要环境变量 RAYCHUI_MEDIA_ROOT（频道大文件库，底座的字体和字幕胶带在 stage/ 下，部件库贴图在 paper/ 下）。
// 渲染前按底座清单 media.sha256 核对底座素材；素材根在大文件库里且登记在该清单时一并核对。
import {existsSync, mkdirSync, readdirSync, renameSync, rmSync, symlinkSync} from "node:fs";
import path from "node:path";
import {parseArgs} from "node:util";
import {formatProblems} from "../src/contract/validate";
import {PUBLIC} from "../src/theme";
import {loadEpisode} from "./lib/episode";
import {mediaRoot, verifyForRender} from "./lib/media";

const ROOT = path.resolve(import.meta.dirname, "..");

const fail = (msg: string): never => {
  console.error(msg);
  process.exit(1);
};

const main = async () => {
  const {values: a} = parseArgs({
    options: {
      data: {type: "string"},
      assets: {type: "string"},
      out: {type: "string"},
      manifest: {type: "string"},
      frames: {type: "string"},
      concurrency: {type: "string"},
      sequence: {type: "boolean"},
    },
  });
  if (!a.data || !a.out) fail("用法：npm run render -- --data <数据目录> --out <输出.mp4> [--assets <素材根>]");
  const dataDir = path.resolve(a.data as string);
  const out = path.resolve(a.out as string);
  const assetsDir = path.resolve(a.assets ?? path.join(dataDir, "assets"));

  const loaded = loadEpisode(dataDir, assetsDir);
  if (!loaded.ok) fail(`本期数据不合法，未渲染：\n${formatProblems(loaded.problems)}`);
  if (!loaded.ok) return;

  const mediaProblems = await verifyForRender(assetsDir, a.manifest ? path.resolve(a.manifest) : undefined);
  if (mediaProblems.length) fail(`大文件库与清单不符，未渲染：\n${mediaProblems.join("\n")}`);

  // 临时 public：episode → 本期素材根，stage → 底座素材。符号链接直接转进打包结果，不复制大文件。
  const work = path.join(ROOT, ".work", `public-${process.pid}`);
  rmSync(work, {recursive: true, force: true});
  mkdirSync(work, {recursive: true});
  symlinkSync(assetsDir, path.join(work, PUBLIC.episode));
  symlinkSync(path.join(mediaRoot(), "stage"), path.join(work, PUBLIC.stage));
  symlinkSync(path.join(mediaRoot(), "paper"), path.join(work, PUBLIC.paper));

  const tmpOut = `${out}.part-${process.pid}.mp4`;
  try {
    const {bundle} = await import("@remotion/bundler");
    const {renderFrames, renderMedia, selectComposition} = await import("@remotion/renderer");
    console.log("打包底座…");
    const serveUrl = await bundle({
      entryPoint: path.join(ROOT, "src/index.ts"),
      publicDir: work,
      onSymlinkDetected: () => {},
    });
    const inputProps = loaded.raw;
    const composition = await selectComposition({serveUrl, id: "Stage", inputProps});
    const frameRange = a.frames ? (a.frames.split("-").map(Number) as [number, number]) : null;
    const nFrames = frameRange ? frameRange[1] - frameRange[0] + 1 : composition.durationInFrames;
    console.log(`渲染 ${nFrames} 帧（${composition.width}×${composition.height}，${composition.fps}fps）…`);
    let lastPct = -10;
    const started = Date.now();
    const concurrency = a.concurrency ? Number(a.concurrency) : null;
    const onProgress = (progress: number) => {
      const pct = Math.floor(progress * 100);
      if (pct >= lastPct + 10) {
        lastPct = pct;
        console.log(`  ${pct}%`);
      }
    };
    if (a.sequence) {
      if (existsSync(out) && readdirSync(out).length) fail(`输出目录不是空的，不覆盖：${out}`);
      mkdirSync(out, {recursive: true});
      await renderFrames({
        composition,
        serveUrl,
        inputProps,
        outputDir: out,
        imageFormat: "png",
        frameRange,
        concurrency,
        onStart: () => {},
        onFrameUpdate: (n) => onProgress(n / nFrames),
      });
      console.log(`完成：${out}（PNG 序列，用时 ${((Date.now() - started) / 1000).toFixed(1)} 秒）`);
      return;
    }
    mkdirSync(path.dirname(out), {recursive: true});
    await renderMedia({
      composition,
      serveUrl,
      codec: "h264",
      imageFormat: "jpeg",
      outputLocation: tmpOut,
      inputProps,
      frameRange,
      concurrency,
      onProgress: ({progress}) => onProgress(progress),
    });
    renameSync(tmpOut, out);
    console.log(`完成：${out}（用时 ${((Date.now() - started) / 1000).toFixed(1)} 秒）`);
  } finally {
    rmSync(tmpOut, {force: true});
    rmSync(work, {recursive: true, force: true});
  }
};

main().catch((err) => {
  console.error(err instanceof Error ? err.message : err);
  process.exit(1);
});
