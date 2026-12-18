// 从本期数据渲出成片。数据不合法时列出全部问题并退出，不产出视频。
//
//   npm run render -- --data <数据目录> --out <输出.mp4> [--assets <素材根>] [--manifest <清单>]
//                     [--frames 0-599] [--concurrency 8] [--sequence] [--zig-cache <目录>]
//
// 超过 30 秒（1800 帧）的渲染自动排队（tools/render-queue），并发由队列定；--concurrency 只对 30 秒以内的短渲染有效（默认 2、最高 4）。
// --sequence 不压视频，把每帧存成 PNG（--out 是目录，文件名 element-<帧号>.png），用于逐像素对比
// --data     放 layout.json、route.json、words.json 的目录
// --assets   本期素材根（数据里的素材路径都相对它），默认 <数据目录>/assets
// --manifest 另一份要先核对的清单（shasum 格式，如期目录的 media.sha256）
// --zig-cache 小炸按动作库取用时，取用结果的缓存目录（默认 .work/zig）
// 需要环境变量 RAYCHUI_MEDIA_ROOT（频道大文件库，底座的字体和字幕胶带在 stage/ 下，部件库贴图在 paper/ 下）。
// 渲染前按底座清单 media.sha256 核对底座素材；素材根在大文件库里且登记在该清单时一并核对。
// 预演片（多出预演报告）用 scripts/previz.ts。
import path from "node:path";
import {parseArgs} from "node:util";
import {renderEpisode} from "./lib/render-episode";

const fail = (msg: string): never => {
  console.error(msg);
  process.exit(1);
};

const main = async () => {
  const {values: a} = parseArgs({
    options: {
      "allow-software-chrome": {type: "boolean"},
      data: {type: "string"},
      assets: {type: "string"},
      out: {type: "string"},
      manifest: {type: "string"},
      frames: {type: "string"},
      concurrency: {type: "string"},
      sequence: {type: "boolean"},
      "video-only": {type: "boolean"},
      "job-id": {type: "string"}, epoch: {type: "string"}, "master-out": {type: "string"},
      "zig-cache": {type: "string"},
    },
  });
  if (process.env.RAYCHUI_RENDER_CHROME_MODE === "chrome-for-testing" &&
      !process.env.VITEST && !a["allow-software-chrome"]) {
    fail("软件 Chrome 需显式指定 --allow-software-chrome");
  }
  if (!a.data || !a.out) fail("用法：npm run render -- --data <数据目录> --out <输出.mp4> [--assets <素材根>]");
  if (a.sequence && a["video-only"]) fail("--video-only 不能与 --sequence 一起用");
  const dataDir = path.resolve(a.data as string);
  const out = path.resolve(a.out as string);
  const r = await renderEpisode({
    dataDir,
    out,
    assetsDir: path.resolve(a.assets ?? path.join(dataDir, "assets")),
    manifest: a.manifest ? path.resolve(a.manifest) : undefined,
    frames: a.frames ? (a.frames.split("-").map(Number) as [number, number]) : null,
    concurrency: a.concurrency ? Number(a.concurrency) : null,
    sequence: a.sequence,
    videoOnly: a["video-only"], jobId: a["job-id"], epoch: Number(a.epoch ?? 1),
    masterOut: a["master-out"] && path.resolve(a["master-out"]),
    zigCache: a["zig-cache"] ? path.resolve(a["zig-cache"]) : undefined,
  });
  if (!r.ok) fail(r.message);
  else console.log(`完成：${out}${a.sequence ? "（PNG 序列）" : ""}（用时 ${r.timings.total.toFixed(1)} 秒）`);
};

main().catch((err) => {
  console.error(err instanceof Error ? err.message : err);
  process.exit(1);
});
