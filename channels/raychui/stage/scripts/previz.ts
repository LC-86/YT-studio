// 预演：从本期数据渲出整片预演，并在预演片旁边写预演报告（渲染耗时、滑步路段、站点停留与回访、镜头与小炸的运动）。
//
//   npm run previz -- --data <数据目录> --out <预演片.mp4> [--assets <素材根>] [--manifest <期目录的 media.sha256>]
//                     [--frames 0-599] [--concurrency 8] [--zig-cache <目录>]
//
// 超过 30 秒（1800 帧）的渲染自动排队（tools/render-queue），并发由队列定；--concurrency 只对 30 秒以内的短渲染有效（默认 2、最高 4）。
// 渲染与 render 相同（数据不合法时列出全部问题、退出码 1、不出片）；报告写到 <预演片>.report.md 和 .report.json。
// 用法和数据怎么写见 docs/previz.md。
import {readFileSync, writeFileSync} from "node:fs";
import path from "node:path";
import {parseArgs} from "node:util";
import {routeSchema} from "../src/contract/schema";
import {analyzeMotion, analyzeRoute, clock, formatReport} from "./lib/previz-report";
import {renderEpisode} from "./lib/render-episode";

const fail = (msg: string): never => {
  console.error(msg);
  process.exit(1);
};

// 镜头与小炸的运动拿 v11 的路线作对照
const V11_ROUTE = path.resolve(import.meta.dirname, "../fixtures/v11/route.json");

const main = async () => {
  const {values: a} = parseArgs({
    options: {
      data: {type: "string"},
      assets: {type: "string"},
      out: {type: "string"},
      manifest: {type: "string"},
      frames: {type: "string"},
      concurrency: {type: "string"},
      "zig-cache": {type: "string"},
    },
  });
  if (!a.data || !a.out) fail("用法：npm run previz -- --data <数据目录> --out <预演片.mp4> [--assets <素材根>] [--manifest <清单>]");
  const dataDir = path.resolve(a.data as string);
  const out = path.resolve(a.out as string);
  const r = await renderEpisode({
    dataDir,
    out,
    assetsDir: path.resolve(a.assets ?? path.join(dataDir, "assets")),
    manifest: a.manifest ? path.resolve(a.manifest) : undefined,
    frames: a.frames ? (a.frames.split("-").map(Number) as [number, number]) : null,
    concurrency: a.concurrency ? Number(a.concurrency) : null,
    zigCache: a["zig-cache"] ? path.resolve(a["zig-cache"]) : undefined,
  });
  if (!r.ok) return fail(r.message);

  const analysis = analyzeRoute(r.data.layout, r.data.route, r.zig);
  const base = out.replace(/\.mp4$/i, "");
  const input = {
    dataDir,
    out,
    duration: r.data.route.duration,
    stations: r.data.layout.stations.length,
    frames: r.frames,
    timings: r.timings,
    analysis,
    motion: {film: analyzeMotion(r.data.route), reference: analyzeMotion(routeSchema.parse(JSON.parse(readFileSync(V11_ROUTE, "utf8"))))},
  };
  writeFileSync(`${base}.report.md`, formatReport(input));
  writeFileSync(`${base}.report.json`, `${JSON.stringify(input, null, 1)}\n`);
  const bad = analysis.revisits.filter((v) => !v.consistent).length;
  const m = input.motion.film;
  console.log(
    `完成：${out}（用时 ${clock(r.timings.total)}）\n` +
      `报告：${base}.report.md —— 滑步 ${analysis.slides.length} 段，回访站点 ${analysis.revisits.length} 个${bad ? `，其中 ${bad} 个位置不一致` : ""}；` +
      `镜头完全静止 ${Math.round(m.share.still * 1000) / 10}%，最长静止 ${m.longestStill ? (m.longestStill.end - m.longestStill.start).toFixed(2) : 0} 秒，` +
      `小炸最长原地站立 ${m.longestStand ? (m.longestStand.end - m.longestStand.start).toFixed(2) : 0} 秒`,
  );
};

main().catch((err) => {
  console.error(err instanceof Error ? err.message : err);
  process.exit(1);
});
