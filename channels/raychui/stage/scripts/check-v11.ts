// 验收检查：用底座按 fixtures/v11 的数据重渲 v11，与主编认可的原片逐帧对比（平均 SSIM ≥ 0.99）。
//
//   npm run check:v11             在参照环境（Docker，linux/amd64，8 核）里渲染后对比
//   npm run check:v11 -- --local  在本机渲染后对比（本机与原片的环境差异本身就让 SSIM 降到约 0.985）
//
// 为什么要参照环境：同一份 v11 代码在 macOS 上重渲，对原片只有 0.9845；在 linux/amd64、8 核
// （原片的 x264 写着 threads=12，即 8 核机器）里重渲是 0.9904。差异来自 Chrome 光栅化与 x264 的
// 随机放大，不是画面内容。详见 docs/v11-parity.md。
import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {existsSync, mkdirSync, readFileSync, writeFileSync} from "node:fs";
import path from "node:path";
import {parseArgs} from "node:util";
import {compareVideos, printReport} from "./compare";
import {STAGE_MANIFEST, mediaRoot, verifyManifest} from "./lib/media";

const ROOT = path.resolve(import.meta.dirname, "..");
const IMAGE = "mcr.microsoft.com/playwright:v1.64.0-noble";
const THRESHOLD = 0.99;

const run = (cmd: string, args: string[]) => execFileSync(cmd, args, {stdio: "inherit", cwd: ROOT});

const main = async () => {
  const {values: a} = parseArgs({options: {local: {type: "boolean"}}});
  const media = mediaRoot();
  const problems = await verifyManifest(STAGE_MANIFEST, ["reference/v11/"]);
  if (problems.length) throw new Error(`v11 参考材料与清单不符：\n${problems.join("\n")}`);
  const refDir = path.join(media, "reference/v11");
  const original = path.join(refDir, "ray-artifacts-oneshot-opening-v11.mp4");
  const out = path.join(ROOT, a.local ? "out/v11-stage-local.mp4" : "out/v11-stage.mp4");
  const renderArgs = [
    "tsx", "scripts/render.ts",
    "--data", "fixtures/v11",
    "--assets", path.join(refDir, "assets"),
    "--out", out,
  ];

  if (a.local) {
    run("npx", renderArgs);
  } else {
    // 参照环境的依赖装在 .work/linux-amd64/node_modules，锁文件变了才重装
    const nm = path.join(ROOT, ".work/linux-amd64/node_modules");
    const stamp = path.join(ROOT, ".work/linux-amd64/lock.sha256");
    const lockHash = createHash("sha256").update(readFileSync(path.join(ROOT, "package-lock.json"))).digest("hex");
    const docker = (extra: string[], cmd: string[]) =>
      run("docker", [
        "run", "--rm", "--platform", "linux/amd64", "--cpuset-cpus", "0-7",
        "-v", `${ROOT}:${ROOT}`, "-v", `${nm}:${path.join(ROOT, "node_modules")}`,
        "-v", `${media}:${media}:ro`, "-e", `RAYCHUI_MEDIA_ROOT=${media}`, "-w", ROOT,
        ...extra, IMAGE, ...cmd,
      ]);
    if (!existsSync(stamp) || readFileSync(stamp, "utf8") !== lockHash) {
      mkdirSync(nm, {recursive: true});
      console.log("参照环境安装依赖（首次较慢）…");
      docker([], ["npm", "ci", "--no-audit", "--no-fund"]);
      writeFileSync(stamp, lockHash);
    }
    console.log("参照环境渲染（linux/amd64，8 核）…");
    docker([], ["npx", ...renderArgs]);
  }

  const reportDir = path.join(ROOT, a.local ? "out/check-v11-local" : "out/check-v11");
  const r = compareVideos(original, out, THRESHOLD, reportDir);
  printReport(r);
  console.log(`报告与差异最大的帧：${reportDir}`);
  process.exit(r.pass ? 0 : 1);
};

main().catch((err) => {
  console.error(err instanceof Error ? err.message : err);
  process.exit(1);
});
