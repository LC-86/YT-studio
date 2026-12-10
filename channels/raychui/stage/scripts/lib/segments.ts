// 整片分段渲染：每段只有画面，渲完一段存一段；声音整片单独出一条无损音轨。全部齐了不重编码拼画面、声音只压一次 AAC。
// 中途停掉后重跑同一条命令，只补没渲完的段。段文件按数据指纹分目录，数据、素材、代码或渲染设置一变就是新目录。
import {createHash} from "node:crypto";
import {existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync} from "node:fs";
import path from "node:path";
import {RenderInternals, openBrowser, renderFrames, renderMedia, stitchFramesToVideo} from "@remotion/renderer";
import type {ChromeMode, ChromiumOptions} from "@remotion/renderer";
import type {VideoConfig} from "remotion/no-react";
import {VERSION as REMOTION_VERSION} from "remotion/version";
import {requireDisk} from "../../../../../tools/workdir/work-root";
import {assetFile} from "./episode";
import {PARTS_MANIFEST, SFX_MANIFEST, STAGE_MANIFEST, sha256File} from "./media";

/** 一段的帧数（60 帧/秒下 1 分钟）。只在这里定义；环境变量只给测试调小。 */
const SEGMENT_FRAMES = 3600;
export const segmentFrames = (): number => Number(process.env.RAYCHUI_RENDER_SEGMENT_FRAMES) || SEGMENT_FRAMES;
export const segmentsEnabled = (): boolean => process.env.RAYCHUI_RENDER_SEGMENTS !== "off";

const DEFAULT_ROOT = "/Volumes/MySSD/80-Runtime/render-segments";
/** 段文件格式或拼接做法变了就加一，旧段整体作废 */
const FORMAT = 1;
const KEEP_MS = 7 * 24 * 3600 * 1000;
/** libfdk_aac 在开头多出的采样数；和 Remotion 一口气渲时一样往回拨（见 @remotion/renderer aac-priming） */
const AAC_PRIMING = 2048;

export type BrowserOptions = {chromeMode: ChromeMode; chromiumOptions?: ChromiumOptions};

export type SegmentJob = {
  composition: VideoConfig;
  serveUrl: string;
  inputProps: Record<string, unknown>;
  browserOptions: BrowserOptions;
  frames: [number, number];
  concurrency: number;
  /** 最终成片路径；只用来认出同一输出的旧段 */
  out: string;
  /** 拼接结果先写到这里，核对过了由调用方改名成 out */
  tmpOut: string;
  /** 打包时用的临时 public 目录和本期素材根：指纹按它们里面会读到的文件算 */
  publicDir: string;
  assetsDir: string;
  manifest?: string;
  onProgress: (progress: number) => void;
  log: (line: string) => void;
};

const since = (t: number) => ((Date.now() - t) / 1000).toFixed(1);
const sha = (text: string) => createHash("sha256").update(text).digest("hex");
const readJson = (file: string): any => {
  try {
    return JSON.parse(readFileSync(file, "utf8"));
  } catch {
    return undefined;
  }
};
const writeJson = (file: string, data: unknown) => {
  writeFileSync(`${file}.tmp`, `${JSON.stringify(data, null, 1)}\n`);
  renameSync(`${file}.tmp`, file);
};
const stable = (v: unknown): string => {
  if (Array.isArray(v)) return `[${v.map(stable).join(",")}]`;
  if (v && typeof v === "object")
    return `{${Object.entries(v)
      .filter(([, x]) => x !== undefined)
      .sort(([a], [b]) => (a < b ? -1 : 1))
      .map(([k, x]) => `${JSON.stringify(k)}:${stable(x)}`)
      .join(",")}}`;
  return JSON.stringify(v) ?? "null";
};

/** 目录下全部文件（符号链接跟进去） */
const walk = (dir: string): string[] => {
  if (!existsSync(dir)) return [];
  return readdirSync(dir).flatMap((name) => {
    const p = path.join(dir, name);
    return statSync(p).isDirectory() ? walk(p) : [p];
  });
};

const hashAll = async (files: Array<[string, string]>): Promise<Record<string, string>> => {
  const out: Record<string, string> = {};
  const queue = [...files];
  await Promise.all(
    Array.from({length: 8}, async () => {
      for (let f = queue.shift(); f; f = queue.shift()) out[f[0]] = await sha256File(f[1]);
    }),
  );
  return out;
};

/** 输入里引用到的本期素材和部件库贴图（序列帧按占位符展开全部帧） */
const referencedFiles = (inputProps: unknown, assetsDir: string): string[] => {
  const found = new Set<string>();
  const visit = (v: unknown) => {
    if (v && typeof v === "object") return Object.values(v).forEach(visit);
    if (typeof v !== "string" || !v || v.length > 512 || v.includes("\n")) return;
    const file = assetFile(v, assetsDir);
    if (!file) return;
    const pattern = /%0?(\d*)d/.exec(path.basename(file));
    try {
      if (!pattern) {
        if (statSync(file).isFile()) found.add(file);
        return;
      }
      const [head, tail] = path.basename(file).split(pattern[0]);
      for (const name of readdirSync(path.dirname(file))) {
        if (name.startsWith(head) && name.endsWith(tail) && /^\d+$/.test(name.slice(head.length, name.length - tail.length))) {
          found.add(path.join(path.dirname(file), name));
        }
      }
    } catch {
      // 不是路径的字符串（字幕文字等）
    }
  };
  visit(inputProps);
  return [...found];
};

const sources = async (job: SegmentJob) => {
  const bundleDir = job.serveUrl;
  const code = walk(bundleDir)
    .map((f) => [path.relative(bundleDir, f), f] as [string, string])
    // public/ 是素材链接（另算）；index.html 里是素材清单和本机路径，.map 不参与画面
    .filter(([rel]) => !rel.startsWith(`public${path.sep}`) && rel !== "index.html" && !rel.endsWith(".map"));
  const bundled = ["stage", "paper", "zig-take", "zig-front"].flatMap((dir) =>
    walk(path.join(job.publicDir, dir)).map((f) => [path.relative(job.publicDir, f), f] as [string, string]),
  );
  const referenced = referencedFiles(job.inputProps, job.assetsDir).map(
    (f) => [`引用/${path.relative(job.assetsDir, f)}`, f] as [string, string],
  );
  const manifests = [STAGE_MANIFEST, PARTS_MANIFEST, SFX_MANIFEST, ...(job.manifest ? [job.manifest] : [])];
  const {id, width, height, fps, durationInFrames} = job.composition;
  return {
    inputProps: Object.fromEntries(Object.entries(job.inputProps).map(([k, v]) => [k, sha(stable(v))])),
    composition: {id, width, height, fps, durationInFrames},
    frames: job.frames,
    code: await hashAll(code),
    manifests: manifests.map((f) => sha(readFileSync(f, "utf8"))),
    assets: await hashAll([...bundled, ...referenced]),
    settings: {
      ...job.browserOptions,
      codec: "h264",
      imageFormat: "jpeg",
      remotion: REMOTION_VERSION,
      segmentFrames: segmentFrames(),
      format: FORMAT,
    },
  };
};

const dirSize = (dir: string) => walk(dir).reduce((n, f) => n + statSync(f).size, 0);

/** 删掉太久没用的目录，和登记着同一输出但指纹不同的旧目录 */
const sweep = (root: string, current: string, out: string, log: (l: string) => void) => {
  let removed = 0;
  let freed = 0;
  for (const name of readdirSync(root)) {
    const dir = path.join(root, name);
    if (!/^[0-9a-f]{16}$/.test(name) || name === current) continue;
    const info = readJson(path.join(dir, "info.json"));
    if (Date.now() - (info?.lastUsed ?? statSync(dir).mtimeMs) > KEEP_MS) {
      removed += 1;
      freed += dirSize(dir);
      rmSync(dir, {recursive: true, force: true});
    } else if (info?.out === out) {
      const n = readdirSync(dir).filter((f) => /^seg-\d+-\d+\.json$/.test(f)).length;
      log(`数据、代码或渲染设置变了，旧的 ${n} 段作废（${dir}）`);
      rmSync(dir, {recursive: true, force: true});
    }
  }
  if (removed) log(`清掉 ${removed} 个超过 7 天没用的分段目录，腾出 ${(freed / 1e6).toFixed(0)} MB`);
};

const ff = (bin: "ffmpeg" | "ffprobe", args: string[]) =>
  RenderInternals.callFf({bin, args, indent: false, logLevel: "error", binariesDirectory: null, cancelSignal: undefined});

const probe = async (file: string, args: string[]): Promise<any> =>
  JSON.parse(String((await ff("ffprobe", ["-v", "error", ...args, "-of", "json", file])).stdout));

const videoPackets = async (file: string): Promise<number> =>
  Number((await probe(file, ["-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets"])).streams[0]?.nb_read_packets);

const recordOf = (file: string) => file.replace(/\.[^.]+$/, ".json");

const record = async (file: string, extra: Record<string, unknown>) => {
  writeJson(recordOf(file), {...extra, bytes: statSync(file).size, sha256: await sha256File(file), finishedAt: new Date().toISOString()});
};

/** 文件和完成记录对得上时返回 undefined，否则返回哪条不符 */
const mismatch = async (file: string): Promise<string | undefined> => {
  if (!existsSync(file)) return "段文件不在";
  const rec = readJson(recordOf(file));
  if (!rec) return "没有完成记录";
  if (statSync(file).size !== rec.bytes) return `字节数与记录不符（记录 ${rec.bytes}，实际 ${statSync(file).size}）`;
  if ((await sha256File(file)) !== rec.sha256) return "sha256 与记录不符";
  return undefined;
};

const checkSegment = async (file: string, frames: number): Promise<string | undefined> => {
  const bad = await mismatch(file);
  if (bad) return bad;
  const n = await videoPackets(file).catch(() => Number.NaN);
  return n === frames ? undefined : `视频包数 ${n}，应为 ${frames}`;
};

/** 切点对齐到从第 0 帧起的整数倍；指定帧范围时首尾是不满的残段 */
const plan = ([start, end]: [number, number], size: number): Array<[number, number]> => {
  const out: Array<[number, number]> = [];
  for (let a = start; a <= end; a = (Math.floor(a / size) + 1) * size) out.push([a, Math.min(end, (Math.floor(a / size) + 1) * size - 1)]);
  return out;
};

/** 拼好的成片：帧数、每帧时间间隔、声画时长 */
const verify = async (file: string, frames: number, fps: number, hasAudio: boolean) => {
  const {streams, packets} = await probe(file, ["-show_entries", "stream=codec_type,duration:packet=codec_type,pts_time"]);
  const times = packets.filter((p: any) => p.codec_type === "video").map((p: any) => Number(p.pts_time)).sort((a: number, b: number) => a - b);
  if (times.length !== frames) throw new Error(`拼接核对不过：画面 ${times.length} 帧，应为 ${frames} 帧`);
  const bad = times.findIndex((t: number, i: number) => i > 0 && Math.abs(t - times[i - 1] - 1 / fps) > 1e-4);
  if (bad > 0) throw new Error(`拼接核对不过：第 ${bad} 帧和前一帧相隔 ${(times[bad] - times[bad - 1]).toFixed(5)} 秒，应为 1/${fps} 秒`);
  const video = streams.find((s: any) => s.codec_type === "video");
  const audio = streams.find((s: any) => s.codec_type === "audio");
  if (Boolean(audio) !== hasAudio) throw new Error(`拼接核对不过：成片${audio ? "多" : "少"}了音轨`);
  if (audio && Math.abs(Number(audio.duration) - Number(video.duration)) > 1024 / 48000 + 1e-6) {
    throw new Error(`拼接核对不过：声音 ${audio.duration} 秒，画面 ${video.duration} 秒，相差超过一个音频帧`);
  }
};

export const renderSegments = async (job: SegmentJob): Promise<void> => {
  const {composition, serveUrl, inputProps, browserOptions, concurrency, log} = job;
  const root = requireDisk(process.env.RAYCHUI_RENDER_SEGMENTS_DIR || DEFAULT_ROOT);
  mkdirSync(root, {recursive: true});

  const tf = Date.now();
  const from = await sources(job);
  const fingerprint = sha(stable(from));
  const name = fingerprint.slice(0, 16);
  const dir = path.join(root, name);
  sweep(root, name, job.out, log);
  mkdirSync(dir, {recursive: true});
  const touch = () => writeJson(path.join(dir, "info.json"), {fingerprint, out: job.out, frames: job.frames, lastUsed: Date.now(), sources: from});
  touch();
  log(`分段目录 ${dir}（算指纹 ${since(tf)} 秒）`);
  for (const f of readdirSync(dir)) if (f.startsWith("tmp-") || f.endsWith(".tmp")) rmSync(path.join(dir, f), {force: true});

  const segments = plan(job.frames, segmentFrames()).map(([a, b]) => ({a, b, n: b - a + 1, file: path.join(dir, `seg-${a}-${b}.mp4`), done: false}));
  const total = job.frames[1] - job.frames[0] + 1;
  for (const [i, s] of segments.entries()) {
    if (!existsSync(s.file) && !existsSync(recordOf(s.file))) continue;
    const bad = await checkSegment(s.file, s.n);
    if (!bad) s.done = true;
    else {
      log(`第 ${i + 1}/${segments.length} 段（帧 ${s.a}-${s.b}）不完整：${bad}，删掉重渲`);
      rmSync(s.file, {force: true});
      rmSync(recordOf(s.file), {force: true});
    }
  }
  const have = segments.filter((s) => s.done).length;
  log(`已有 ${have}/${segments.length} 段，补渲 ${segments.length - have} 段`);
  let doneFrames = segments.reduce((n, s) => n + (s.done ? s.n : 0), 0);
  if (doneFrames) job.onProgress(doneFrames / total);

  // 各段和音轨共用一个浏览器。进程被叫停时先关掉它：留下的浏览器 3 分钟后会被队列当成队列外渲染挡住后面的。
  let browser: Awaited<ReturnType<typeof openBrowser>> | undefined;
  const close = async () => {
    const b = browser;
    browser = undefined;
    await b?.close({silent: true});
  };
  const signals = ["SIGINT", "SIGTERM", "SIGHUP"] as const;
  let stopping = false;
  const onSignal = (signal: NodeJS.Signals) => {
    stopping = true;
    for (const s of signals) process.off(s, onSignal);
    const again = () => process.kill(process.pid, signal);
    setTimeout(again, 10_000).unref();
    void close().finally(again);
  };
  for (const s of signals) process.on(s, onSignal);
  const open = async () => (browser ??= await openBrowser("chrome", browserOptions));

  try {
    const common = {composition, serveUrl, inputProps, ...browserOptions, concurrency};
    for (const [i, s] of segments.entries()) {
      if (s.done) continue;
      const t = Date.now();
      const tmp = path.join(dir, `tmp-${process.pid}-${path.basename(s.file)}`);
      await renderMedia({
        ...common,
        puppeteerInstance: await open(),
        codec: "h264",
        imageFormat: "jpeg",
        muted: true,
        frameRange: [s.a, s.b],
        outputLocation: tmp,
        onProgress: ({progress}) => job.onProgress((doneFrames + progress * s.n) / total),
      });
      renameSync(tmp, s.file);
      await record(s.file, {frames: s.n});
      doneFrames += s.n;
      touch();
      log(`第 ${i + 1}/${segments.length} 段完成（帧 ${s.a}-${s.b}，${since(t)} 秒）`);
    }

    // 整片音轨是一个整体：没渲完就重做
    const wav = path.join(dir, "audio.wav");
    let audio: {hasAudio: boolean} | undefined = readJson(recordOf(wav));
    if (!audio || (audio.hasAudio && (await mismatch(wav)))) {
      const t = Date.now();
      const {assetsInfo} = await renderFrames({
        ...common,
        puppeteerInstance: await open(),
        imageFormat: "none",
        outputDir: null,
        frameRange: job.frames,
        onStart: () => {},
        onFrameUpdate: () => {},
      });
      // 和 Remotion 一口气渲时判断有没有音轨的规则一样
      const hasAudio = assetsInfo.assets.some((f) => f.audioAndVideoAssets.length > 0 || f.inlineAudioAssets.length > 0);
      if (hasAudio) {
        const tmp = path.join(dir, `tmp-${process.pid}-audio.wav`);
        await stitchFramesToVideo({assetsInfo, codec: "wav", fps: composition.fps, width: composition.width, height: composition.height, outputLocation: tmp, force: true});
        renameSync(tmp, wav);
        await record(wav, {hasAudio});
      } else writeJson(recordOf(wav), {hasAudio});
      audio = {hasAudio};
      log(hasAudio ? `整片音轨完成（${since(t)} 秒）` : "这条片子没有声音");
    }
    await close();

    const t = Date.now();
    const list = path.join(dir, `tmp-${process.pid}-list.txt`);
    writeFileSync(list, segments.map((s) => `file '${s.file.replaceAll("'", "'\\''")}'\n`).join(""));
    const aac = path.join(dir, `tmp-${process.pid}-audio.aac`);
    if (audio.hasAudio) {
      await ff("ffmpeg", ["-v", "error", "-i", wav, "-c:a", "libfdk_aac", "-f", "adts", "-b:a", "320k", "-cutoff", "18000", "-y", aac]);
    }
    await ff("ffmpeg", [
      "-v", "error", "-f", "concat", "-safe", "0", "-i", list,
      ...(audio.hasAudio ? ["-itsoffset", `-${Math.round((AAC_PRIMING / 48000) * 1e6)}us`, "-i", aac, "-map", "0:v:0", "-map", "1:a:0"] : ["-map", "0:v:0"]),
      "-c", "copy", "-r", String(composition.fps), "-video_track_timescale", "90000",
      "-map_metadata", "-1", "-metadata", `comment=Made with Remotion ${REMOTION_VERSION}`,
      "-movflags", "faststart", "-f", "mp4", "-y", job.tmpOut,
    ]);
    await verify(job.tmpOut, total, composition.fps, audio.hasAudio);
    rmSync(list, {force: true});
    rmSync(aac, {force: true});
    log(`拼接 ${segments.length} 段并核对通过（${since(t)} 秒）`);
  } finally {
    for (const s of signals) process.off(s, onSignal);
    await close();
    // 被叫停时浏览器一关，渲染会抛错：不能当成「失败」回报给队列，停在这里等进程按原信号结束（队列记「中断」）
    if (stopping) await new Promise<never>(() => {});
  }
};

/** 成片改名成功后，段就没用了 */
export const dropSegments = (out: string): void => {
  const root = process.env.RAYCHUI_RENDER_SEGMENTS_DIR || DEFAULT_ROOT;
  if (!existsSync(root)) return;
  for (const name of readdirSync(root)) {
    if (/^[0-9a-f]{16}$/.test(name) && readJson(path.join(root, name, "info.json"))?.out === out) {
      rmSync(path.join(root, name), {recursive: true, force: true});
    }
  }
};
