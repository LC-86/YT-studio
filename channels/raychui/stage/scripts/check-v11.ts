// 验收检查：底座重现 v11。两项都过才算通过（标准和理由见 docs/v11-parity.md）：
//   ① 原片：底座按 fixtures/v11 重渲成片，与主编认可的 v11 原片逐帧比，全片平均 SSIM ≥ 0.989
//   ② 逐像素：同一环境里，底座和未改动的 v11 原代码各渲一遍 PNG 序列，逐帧比，每帧 PSNR ≥ 60 dB
//
//   npm run check:v11                         在参照环境（Docker，linux/amd64，8 核）里跑两项，约 7 分钟
//   npm run check:v11 -- --only ssim|pixels   只跑一项
//   npm run check:v11 -- --local              在本机跑（本机与原片的环境差异让 ① 只有约 0.985，② 不受影响）
//   npm run check:v11 -- --frames 600-899     ② 只比这段帧（排查用，不加则全片）
//   npm run check:v11 -- --keep-frames        ② 比完保留 PNG（默认删除，全片两组约 6 GB）
//
// 需要 RAYCHUI_MEDIA_ROOT：原片、v11 素材和 v11 原代码都在大文件库 reference/v11/，先按清单核对。
import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {cpSync, existsSync, mkdirSync, readFileSync, rmSync, symlinkSync, writeFileSync} from "node:fs";
import path from "node:path";
import {parseArgs} from "node:util";
import {compareFrameDirs, compareVideos, printPixelReport, printReport} from "./compare";
import {STAGE_MANIFEST, mediaRoot, verifyManifest} from "./lib/media";

const ROOT = path.resolve(import.meta.dirname, "..");
/** 纸面部件库（底座的数据格式引用它的部件定义） */
const PARTS = path.resolve(ROOT, "../parts");
const WORKDIR = path.resolve(ROOT, "../../../tools/workdir");
const IMAGE = "mcr.microsoft.com/playwright:v1.64.0-noble";
const SSIM_MIN = 0.989;
const PSNR_MIN = 60;
const V11_COMPOSITION = "ArtifactsOneShot";

const main = async () => {
  const {values: a} = parseArgs({
    options: {local: {type: "boolean"}, only: {type: "string"}, frames: {type: "string"}, "keep-frames": {type: "boolean"}},
  });
  if (a.only && a.only !== "ssim" && a.only !== "pixels") throw new Error("--only 只能是 ssim 或 pixels");
  const media = mediaRoot();
  const problems = await verifyManifest(STAGE_MANIFEST, ["reference/v11/"]);
  if (problems.length) throw new Error(`v11 参考材料与清单不符：\n${problems.join("\n")}`);
  const refDir = path.join(media, "reference/v11");
  const assets = path.join(refDir, "assets");
  const outRoot = path.join(ROOT, a.local ? "out/check-v11-local" : "out/check-v11");
  const env = a.local ? "本机" : "参照环境（linux/amd64，8 核）";

  // 在选定的环境里执行命令：本机直接跑；参照环境用 Docker，依赖装在 .work/linux-amd64/node_modules，锁文件变了才重装
  const nm = path.join(ROOT, ".work/linux-amd64/node_modules");
  const stamp = path.join(ROOT, ".work/linux-amd64/lock.sha256");
  const inEnv = (cwd: string, cmd: string[]) => {
    if (a.local) {
      execFileSync(cmd[0], cmd.slice(1), {stdio: "inherit", cwd});
      return;
    }
    execFileSync(
      "docker",
      [
        "run", "--rm", "--platform", "linux/amd64", "--cpuset-cpus", "0-7",
        "-v", `${ROOT}:${ROOT}`, "-v", `${PARTS}:${PARTS}:ro`, "-v", `${nm}:${path.join(ROOT, "node_modules")}`,
        "-v", `${media}:${media}:ro`, "-e", `RAYCHUI_MEDIA_ROOT=${media}`, "-w", cwd,
        // 渲染脚本要用的工作目录约定；临时文件放容器自己的 /tmp，随 --rm 丢掉
        "-v", `${WORKDIR}:${WORKDIR}:ro`, "-e", "RAYCHUI_TMP=/tmp",
        IMAGE, ...cmd,
      ],
      {stdio: "inherit"},
    );
  };
  if (!a.local) {
    const lockHash = createHash("sha256").update(readFileSync(path.join(ROOT, "package-lock.json"))).digest("hex");
    if (!existsSync(stamp) || readFileSync(stamp, "utf8") !== lockHash) {
      mkdirSync(nm, {recursive: true});
      console.log("参照环境安装依赖（首次较慢）…");
      inEnv(ROOT, ["npm", "ci", "--no-audit", "--no-fund"]);
      writeFileSync(stamp, lockHash);
    }
  }
  const renderStage = (out: string, extra: string[] = []) =>
    inEnv(ROOT, ["npx", "tsx", "scripts/render.ts", "--data", "fixtures/v11", "--assets", assets, "--out", out, ...extra]);

  const results: Array<{name: string; pass: boolean}> = [];

  if (a.only !== "pixels") {
    console.log(`\n① 原片对比：${env}渲染底座成片…`);
    const out = path.join(outRoot, "v11-stage.mp4");
    renderStage(out);
    const r = compareVideos(path.join(refDir, "ray-artifacts-oneshot-opening-v11.mp4"), out, SSIM_MIN, path.join(outRoot, "ssim"));
    printReport(r);
    results.push({name: "① 原片 SSIM", pass: r.pass});
  }

  if (a.only !== "ssim") {
    const work = path.join(ROOT, ".work/check-v11");
    const stageFrames = path.join(work, "frames-stage");
    const v11Frames = path.join(work, "frames-v11");
    const v11Code = path.join(work, "v11-code");
    rmSync(work, {recursive: true, force: true});
    mkdirSync(work, {recursive: true});
    const range = a.frames ? ["--frames", a.frames] : [];

    console.log(`\n② 逐像素对比：${env}渲染底座 PNG 序列…`);
    renderStage(stageFrames, ["--sequence", ...range]);

    // v11 原代码原样复制出来，依赖用底座的（直接依赖版本相同），素材用 v11 public 的副本
    console.log(`② 逐像素对比：${env}渲染 v11 原代码 PNG 序列…`);
    cpSync(path.join(refDir, "code"), v11Code, {recursive: true});
    symlinkSync("../../../node_modules", path.join(v11Code, "node_modules"));
    symlinkSync(assets, path.join(v11Code, "public"));
    inEnv(v11Code, [
      "npx", "remotion", "render", V11_COMPOSITION, v11Frames, "--sequence", "--image-format=png", "--log=error",
      ...(a.frames ? [`--frames=${a.frames}`] : []),
    ]);

    const r = compareFrameDirs(v11Frames, stageFrames, PSNR_MIN, path.join(outRoot, "pixels"));
    printPixelReport(r);
    results.push({name: "② 逐像素", pass: r.pass});
    if (!a["keep-frames"]) rmSync(work, {recursive: true, force: true});
  }

  console.log(`\n${results.map((x) => `${x.name}：${x.pass ? "通过" : "不通过"}`).join("；")}。报告与差异最大的帧：${outRoot}`);
  process.exit(results.every((x) => x.pass) ? 0 : 1);
};

main().catch((err) => {
  console.error(err instanceof Error ? err.message : err);
  process.exit(1);
});
