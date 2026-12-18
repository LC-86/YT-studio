// 从本期数据渲出成片（render 与 previz 命令共用）。
// 步骤：校验数据与素材 → 核对大文件清单 → 小炸按动作库取用（kind library）→ 打包底座 → 渲染。
// 任何一步不合法都不产出输出文件。
// 超过 30 秒的整片在开渲前经 render-queue 排队（lib/render-queue.ts），所有渲染入口都走这里；静帧不排队。
// 整片视频超过一段（1 分钟）的分段渲染、断点续渲（lib/segments.ts），RAYCHUI_RENDER_SEGMENTS=off 时一口气渲。
import {existsSync, mkdirSync, readdirSync, renameSync, rmSync, symlinkSync} from "node:fs";
import path from "node:path";
import type {ChromeMode} from "@remotion/renderer";
import {useWorkTmp} from "../../../../../tools/workdir/work-root";
import {formatProblems} from "../../src/contract/validate";
import type {EpisodeData} from "../../src/contract/schema";
import {PUBLIC} from "../../src/theme";
import type {ZigPlan} from "../../src/zigPlan";
import {remotionBrowserOptions} from "./browser-options";
import {loadEpisode} from "./episode";
import {mediaRoot, verifyForRender} from "./media";
import {browserPath, probeProblem, probeRaf} from "./raf-probe";
import {announcePreparing, queueToolProblem, recordStall, type QueueSlot, requestSlot} from "./render-queue";
import {type BrowserOptions, dropSegments, localIdentity, renderSegments, segmentFrames, segmentsEnabled} from "./segments";
import {exportJob, type Target} from "./video-job";
import {renderOne, verifySegment} from "../remote-agent";
import {takeFrontWithDir, takeZigWithDir, ZigTakeError} from "./zig-take";
import {FRONT_PUBLIC} from "../../src/FrontZig";
import type {FrontPlan} from "../../src/front";

const ROOT = path.resolve(import.meta.dirname, "../..");

export type RenderOptions = {
  dataDir: string;
  assetsDir: string;
  out: string;
  manifest?: string;
  frames?: [number, number] | null;
  concurrency?: number | null;
  /** 不压视频，把每帧存成 PNG（out 是目录） */
  sequence?: boolean;
  /** 输出是纯画面任务目录；传 target 只打包，不在本机渲画面。masterOut 永远在包外。 */
  videoOnly?: boolean;
  target?: Target;
  masterOut?: string;
  jobId?: string;
  epoch?: number;
  /** 只渲这几帧，各存一张 PNG（out 是目录，文件名 <帧号>.png）；截帧检查用，打包只做一次 */
  stills?: number[];
  /** 动作库取用结果的缓存目录，默认 .work/zig */
  zigCache?: string;
  /** 渲哪个合成：Stage（画布底座，默认）或 Short（竖版 Shorts 的分区版式，另要 props.short） */
  composition?: "Stage" | "Short";
  /** 另外传给合成的输入（Short 合成的 short：分区版式） */
  props?: Record<string, unknown>;
  log?: (line: string) => void;
};

/** 各步用时（秒） */
export type Timings = {check: number; zig: number; bundle: number; render: number; total: number};

export type RenderResult =
  | {ok: true; data: EpisodeData; zig?: ZigPlan; front?: FrontPlan; frames: number; timings: Timings}
  | {ok: false; message: string};

const since = (t: number) => (Date.now() - t) / 1000;

/**
 * Remotion 渲完不等浏览器关完就返回；浏览器退出途中还在往 TMPDIR 里写，此时删临时目录会报 ENOTEMPTY。
 * 它在 Chrome 进程退出后才删掉用户资料目录，所以等这些目录消失。超时就照常往下走。
 */
const browsersExited = async (tmpDir: string, timeoutMs = 10_000) => {
  const end = Date.now() + timeoutMs;
  while (readdirSync(tmpDir).some((n) => n.startsWith("puppeteer_dev_chrome_profile-")) && Date.now() < end) {
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
};

/** 打包和渲染的临时文件跟着 TMPDIR 走：指到本机工作目录下本次专用的目录，渲完删掉 */
export const renderEpisode = async (o: RenderOptions): Promise<RenderResult> => {
  const tmp = useWorkTmp("raychui-render-");
  try {
    return await renderInWorkTmp(o);
  } finally {
    await browsersExited(tmp.dir);
    tmp.done();
  }
};

const renderInWorkTmp = async (o: RenderOptions): Promise<RenderResult> => {
  const log = o.log ?? ((l: string) => console.log(l));
  const t0 = Date.now();
  const timings: Timings = {check: 0, zig: 0, bundle: 0, render: 0, total: 0};

  const needsSlot = !o.stills && !(o.target && !o.masterOut);
  const queueProblem = needsSlot ? queueToolProblem() : undefined;
  if (queueProblem) return {ok: false, message: queueProblem};
  if (needsSlot) announcePreparing(o.out, log);
  const loaded = loadEpisode(o.dataDir, o.assetsDir);
  if (!loaded.ok) return {ok: false, message: `本期数据不合法，未渲染：\n${formatProblems(loaded.problems)}`};
  const mediaProblems = await verifyForRender(o.assetsDir, o.manifest);
  if (mediaProblems.length) return {ok: false, message: `大文件库与清单不符，未渲染：\n${mediaProblems.join("\n")}`};
  timings.check = since(t0);

  const chromeMode: ChromeMode = process.env.RAYCHUI_RENDER_CHROME_MODE === "chrome-for-testing" ? "chrome-for-testing" : "headless-shell";
  // 打包、排队、开渲之前先看浏览器出不出帧；停帧时渲染只会干等超时
  const probe = await probeRaf(chromeMode);
  const stall = probeProblem(probe);
  if (stall) {
    recordStall({out: o.out, verdict: probe.verdict, frames: probe.frames}, log);
    return {ok: false, message: stall};
  }

  let zig: ZigPlan | undefined;
  let zigDir: string | undefined;
  if (loaded.data.route.zig.source.kind === "library") {
    const tz = Date.now();
    log("小炸：按路线从动作库取用…");
    try {
      const got = await takeZigWithDir(loaded.data.route, o.zigCache);
      zig = got.plan;
      zigDir = got.dir;
    } catch (err) {
      if (err instanceof ZigTakeError) return {ok: false, message: `本期数据不合法，未渲染：\n${formatProblems(err.problems)}`};
      throw err;
    }
    timings.zig = since(tz);
    const slides = zig.walks.filter((w) => w.mode === "slide").length;
    log(`  ${zig.frames.length} 帧，走路 ${zig.walks.length} 段${slides ? `，其中 ${slides} 段滑步（见预演报告）` : ""}（${timings.zig.toFixed(1)} 秒）`);
  }

  let front: FrontPlan | undefined;
  let frontDir: string | undefined;
  if (loaded.data.route.front) {
    const tf = Date.now();
    log("前景小炸：从动作库按大尺寸重画取用…");
    try {
      const got = await takeFrontWithDir(loaded.data.route.front, o.zigCache);
      front = got.plan;
      frontDir = got.dir;
    } catch (err) {
      if (err instanceof ZigTakeError) return {ok: false, message: `本期数据不合法，未渲染：\n${formatProblems(err.problems)}`};
      throw err;
    }
    log(`  ${front.frames.length} 帧，精灵 ${front.sprite.width}×${front.sprite.height}（${since(tf).toFixed(1)} 秒）`);
    timings.zig += since(tf);
  }

  // 临时 public：episode → 本期素材根，stage → 底座素材，paper → 部件库贴图，zig-take → 小炸取用结果。符号链接直接转进打包结果，不复制大文件。
  const work = path.join(ROOT, ".work", `public-${process.pid}`);
  rmSync(work, {recursive: true, force: true});
  mkdirSync(work, {recursive: true});
  const link = (target: string, name: string) => symlinkSync(path.resolve(target), path.join(work, name), process.platform === "win32" ? "junction" : "dir");
  link(o.assetsDir, PUBLIC.episode);
  link(path.join(mediaRoot(), "stage"), PUBLIC.stage);
  link(path.join(mediaRoot(), "paper"), PUBLIC.paper);
  if (zigDir) link(zigDir, PUBLIC.zig);
  if (frontDir) link(frontDir, FRONT_PUBLIC);

  const tmpOut = `${o.out}.part-${process.pid}.mp4`;
  let slot: QueueSlot | undefined;
  // 只有走到出片才改成 0；提前返回和抛错都按失败回报（render.ts 退出码 1）
  let exitCode = 1;
  try {
    const {bundle} = await import("@remotion/bundler");
    const {renderFrames, renderMedia, renderStill, selectComposition} = await import("@remotion/renderer");
    const tb = Date.now();
    log("打包底座…");
    const serveUrl = await bundle({
      entryPoint: path.join(ROOT, "src/index.ts"),
      // 导出时打包空目录，避免 index.html 嵌入整库（包括音频/证据）的文件名。
      publicDir: o.videoOnly ? path.join(work, "empty") : work,
      onSymlinkDetected: () => {},
    });
    if (o.videoOnly) symlinkSync(work, path.join(serveUrl, "public"), process.platform === "win32" ? "junction" : "dir");
    const inputProps = {...loaded.raw, ...(zig ? {zig} : {}), ...(front ? {front} : {}), ...(o.props ?? {})};
    const browserOptions: BrowserOptions =
      chromeMode === "chrome-for-testing"
        // 测试用完整版 Chrome 时用软件绘制，稳定逐像素检查。
        ? {chromeMode: "chrome-for-testing", chromiumOptions: {flags: {"disable-gpu": true}}}
        : remotionBrowserOptions(chromeMode);
    if (!browserOptions.browserExecutable) browserOptions.browserExecutable = await browserPath(chromeMode);
    const composition = await selectComposition({serveUrl, id: o.composition ?? "Stage", inputProps, ...browserOptions});
    timings.bundle = since(tb);
    const frameRange = o.frames ?? null;
    const nFrames = o.stills ? o.stills.length : frameRange ? frameRange[1] - frameRange[0] + 1 : composition.durationInFrames;
    // 校验、取素材、打包都已做完，到这里才占位置
    if (needsSlot) {
      const got = await requestSlot({frames: nFrames, out: o.out}, log);
      if (!got.ok) return {ok: false, message: got.message};
      slot = got.slot;
    }
    log(`渲染 ${nFrames} 帧（${composition.width}×${composition.height}，${composition.fps}fps）…`);
    let lastPct = -10;
    const tr = Date.now();
    // 整片用队列给的并发；短段不排队，默认 2、最高 4
    const concurrency = slot?.concurrency ?? Math.min(o.concurrency ?? 2, 4);
    if (slot?.concurrency) log(`整片渲染独占机器：并发 ${concurrency}${o.concurrency ? `（忽略 --concurrency ${o.concurrency}）` : ""}`);
    const onProgress = (progress: number) => {
      const pct = Math.floor(progress * 100);
      if (pct >= lastPct + 10) {
        lastPct = pct;
        log(`  ${pct}%（${since(tr).toFixed(0)} 秒）`);
        slot?.progress(pct);
      }
    };
    if (o.videoOnly) {
      const target = o.target ?? {...localIdentity(browserOptions), job_id: o.jobId ?? path.basename(o.out), epoch: o.epoch ?? 1};
      const j = await exportJob(o.out, target, serveUrl, work, loaded.data, zig, front, composition, frameRange ?? [0, composition.durationInFrames - 1]);
      if (o.masterOut && (loaded.data.route.audio.length || loaded.data.route.sfx.length)) {
        if (!path.relative(o.out, o.masterOut).startsWith(`..${path.sep}`)) throw Error("母带禁止写入任务包");
        await renderMedia({composition, serveUrl, inputProps, ...browserOptions, codec: "wav", sampleRate: 48000,
          outputLocation: o.masterOut, frameRange, concurrency});
      }
      if (!o.target) for (const i of j.segments.keys()) {
        try { await verifySegment(o.out, j, i); } catch { await renderOne(o.out, j, i, browserOptions.browserExecutable, concurrency); }
        onProgress((i + 1) / j.segments.length);
      }
    } else if (o.stills) {
      mkdirSync(o.out, {recursive: true});
      for (const [i, f] of o.stills.entries()) {
        await renderStill({composition, serveUrl, inputProps, ...browserOptions, frame: f, output: path.join(o.out, `${String(f).padStart(6, "0")}.png`), imageFormat: "png"});
        onProgress((i + 1) / o.stills.length);
      }
    } else if (o.sequence) {
      if (existsSync(o.out) && readdirSync(o.out).length) return {ok: false, message: `输出目录不是空的，不覆盖：${o.out}`};
      mkdirSync(o.out, {recursive: true});
      await renderFrames({
        composition,
        serveUrl,
        inputProps,
        ...browserOptions,
        outputDir: o.out,
        imageFormat: "png",
        frameRange,
        concurrency,
        onStart: () => {},
        onFrameUpdate: (n) => onProgress(n / nFrames),
      });
    } else if (slot?.concurrency && segmentsEnabled() && nFrames > segmentFrames()) {
      // 队列判为整片且超过一段：分段渲，中断后重跑只补没渲完的段
      mkdirSync(path.dirname(o.out), {recursive: true});
      await renderSegments({
        composition,
        serveUrl,
        inputProps,
        browserOptions,
        frames: frameRange ?? [0, composition.durationInFrames - 1],
        concurrency,
        slot,
        out: o.out,
        tmpOut,
        publicDir: work,
        assetsDir: o.assetsDir,
        manifest: o.manifest,
        onProgress,
        log,
      });
      renameSync(tmpOut, o.out);
      dropSegments(o.out);
    } else {
      mkdirSync(path.dirname(o.out), {recursive: true});
      await renderMedia({
        composition,
        serveUrl,
        codec: "h264",
        imageFormat: "jpeg",
        outputLocation: tmpOut,
        inputProps,
        ...browserOptions,
        frameRange,
        concurrency,
        onProgress: ({progress}) => onProgress(progress),
      });
      renameSync(tmpOut, o.out);
    }
    timings.render = since(tr);
    timings.total = since(t0);
    exitCode = 0;
    return {ok: true, data: loaded.data, zig, ...(front ? {front} : {}), frames: nFrames, timings};
  } finally {
    rmSync(tmpOut, {force: true});
    rmSync(work, {recursive: true, force: true});
    await slot?.release(exitCode);
  }
};
