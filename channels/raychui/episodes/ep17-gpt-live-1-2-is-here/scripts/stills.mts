// 一次打包、四个浏览器并行抽静帧（自查用；不压视频，不进渲染队列）。
// 用法（在装好依赖的 stage 目录）：STAGE=<stage> npx tsx <本文件> <数据目录> <输出目录> <缩放> <秒,秒,…>
import {mkdirSync, rmSync, symlinkSync} from "node:fs";
import path from "node:path";
import {createRequire} from "node:module";

const ROOT = process.env.STAGE ?? path.resolve(import.meta.dirname, "../../../stage");
const imp = (p: string) => import(path.join(ROOT, p));
const {loadEpisode} = await imp("scripts/lib/episode.ts");
const {mediaRoot} = await imp("scripts/lib/media.ts");
const {remotionBrowserOptions} = await imp("scripts/lib/browser-options.ts");
const {takeFrontWithDir, takeZigWithDir} = await imp("scripts/lib/zig-take.ts");
const {PUBLIC} = await imp("src/theme.ts");
const {FRONT_PUBLIC} = await imp("src/FrontZig.tsx");
const need = createRequire(path.join(ROOT, "package.json"));
const {bundle} = need("@remotion/bundler");
const {openBrowser, renderStill, selectComposition} = need("@remotion/renderer");
const [dataDir, out, sc, list] = process.argv.slice(2);
const assets = path.join(dataDir, "assets");
const got = loadEpisode(dataDir, assets);
if (!got.ok) { console.error(got.problems.slice(0, 20)); process.exit(1); }
const z = await takeZigWithDir(got.data.route);
const f = got.data.route.front ? await takeFrontWithDir(got.data.route.front) : undefined;
const work = path.join(ROOT, ".work", `stills-${process.pid}`);
mkdirSync(work, {recursive: true});
mkdirSync(out, {recursive: true});
symlinkSync(assets, path.join(work, PUBLIC.episode));
symlinkSync(path.join(mediaRoot(), "stage"), path.join(work, PUBLIC.stage));
symlinkSync(path.join(mediaRoot(), "paper"), path.join(work, PUBLIC.paper));
symlinkSync(z.dir, path.join(work, PUBLIC.zig));
if (f) symlinkSync(f.dir, path.join(work, FRONT_PUBLIC));
try {
  const serveUrl = await bundle({entryPoint: path.join(ROOT, "src/index.ts"), publicDir: work, onSymlinkDetected: () => {}});
  const inputProps = {...got.raw, zig: z.plan, ...(f ? {front: f.plan} : {})};
  const opts: any = remotionBrowserOptions("headless-shell");
  const composition = await selectComposition({serveUrl, id: "Stage", inputProps, ...opts});
  const todo = list.split(",").map(Number);
  await Promise.all(Array.from({length: Math.min(4, todo.length)}, async () => {
    const puppeteerInstance = await openBrowser("chrome", opts);
    for (let t; (t = todo.shift()) !== undefined;) {
      await renderStill({composition, serveUrl, inputProps, ...opts, puppeteerInstance, frame: Math.min(composition.durationInFrames - 1, Math.round(t * composition.fps)), scale: Number(sc),
        output: path.join(out, `${t.toFixed(2).padStart(7, "0")}.png`), imageFormat: "png"});
    }
    await puppeteerInstance.close({silent: true});
  }));
} finally { rmSync(work, {recursive: true, force: true}); }
process.exit(0);
