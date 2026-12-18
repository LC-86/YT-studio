// 整片分段渲染：渲完一段存一段，每段是只有画面的视频加一份无损声音。全部齐了画面不重编码直接拼；
// 声音按每段帧数裁齐采样数后接起来，只压一次 AAC。
// 中途停掉后重跑同一条命令，只补没渲完的段。段文件按数据指纹分目录，数据、素材、代码或渲染设置一变就是新目录。
import {createHash} from "node:crypto";
import {existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync} from "node:fs";
import path from "node:path";
import {hostname} from "node:os";
import {bj} from "../remote-agent";
import {RenderInternals, makeCancelSignal, openBrowser, renderMedia} from "@remotion/renderer";
import type {ChromeMode, ChromiumOptions} from "@remotion/renderer";
import type {VideoConfig} from "remotion/no-react";
import {VERSION as REMOTION_VERSION} from "remotion/version";
import {requireDisk, workRoot} from "../../../../../tools/workdir/work-root";
import {assetFile} from "./episode";
import {PARTS_MANIFEST, SFX_MANIFEST, STAGE_MANIFEST, sha256File} from "./media";
import type {QueueSlot} from "./render-queue";

/** 一段的帧数（60 帧/秒下 1 分钟）。只在这里定义；环境变量只给测试调小。 */
const SEGMENT_FRAMES = 3600;
export const segmentFrames = (): number => Number(process.env.RAYCHUI_RENDER_SEGMENT_FRAMES) || SEGMENT_FRAMES;
export const segmentsEnabled = (): boolean => process.env.RAYCHUI_RENDER_SEGMENTS !== "off";

const segmentRoot = () => requireDisk(process.env.RAYCHUI_RENDER_SEGMENTS_DIR ||
  (process.platform === "win32" ? path.join(workRoot(), "render-segments") : "/Volumes/MySSD/80-Runtime/render-segments"));

export const localIdentity = (browser: BrowserOptions) => ({
  platform: process.platform, machine_name: hostname(),
  browser_version: browser.browserExecutable?.split(path.sep).find((s) => /^\d+\.\d+\.\d+\.\d+/.test(s)) ?? `${browser.chromeMode}@${REMOTION_VERSION}`,
});
/** 段文件格式或拼接做法变了就加一，旧段整体作废 */
const FORMAT = 2;
const KEEP_MS = 7 * 24 * 3600 * 1000;
const SAMPLE_RATE = 48000;
const BYTES_PER_SAMPLE = 4; // 16 位立体声
/** libfdk_aac 在开头多出的采样数；和 Remotion 一口气渲时一样往回拨（见 @remotion/renderer aac-priming） */
const AAC_PRIMING = 2048;

export type BrowserOptions = {chromeMode: ChromeMode; browserExecutable?: string; chromiumOptions?: ChromiumOptions};

export type SegmentJob = {
  composition: VideoConfig;
  serveUrl: string;
  inputProps: Record<string, unknown>;
  browserOptions: BrowserOptions;
  frames: [number, number];
  concurrency: number;
  /** 队列给的整片位置：报段数、听暂停请求 */
  slot: QueueSlot;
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

/** 目录下全部文件（符号链接跟进去，断掉的链接不算文件）；dir 本身可以是一个文件 */
const walk = (dir: string): string[] => {
  const stat = statSync(dir, {throwIfNoEntry: false});
  if (!stat) return [];
  return stat.isDirectory() ? readdirSync(dir).flatMap((name) => walk(path.join(dir, name))) : [dir];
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
  // public/ 是素材链接，不能走进去（素材根可能是整个大文件库）；index.html 里是素材清单和本机路径，.map 不参与画面
  const code = readdirSync(bundleDir)
    .filter((name) => name !== "public" && name !== "index.html")
    .flatMap((name) => walk(path.join(bundleDir, name)))
    .map((f) => [path.relative(bundleDir, f), f] as [string, string])
    .filter(([rel]) => !rel.endsWith(".map"));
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
      ...localIdentity(job.browserOptions),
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

const soundOf = (file: string) => file.replace(/\.mp4$/, ".wav");

/** 段的两个文件和完成记录对得上、视频帧数对时返回 undefined，否则返回哪条不符 */
const checkSegment = async (file: string, frames: number): Promise<string | undefined> => {
  if (!existsSync(file)) return "段文件不在";
  const rec = readJson(recordOf(file));
  if (!rec) return "没有完成记录";
  for (const [f, want, label] of [[file, rec, "画面"], [soundOf(file), rec.audio, "声音"]] as const) {
    if (!existsSync(f)) return `${label}文件不在`;
    if (statSync(f).size !== want?.bytes) return `${label}字节数与记录不符（记录 ${want?.bytes}，实际 ${statSync(f).size}）`;
    if ((await sha256File(f)) !== want.sha256) return `${label} sha256 与记录不符`;
  }
  const n = await videoPackets(file).catch(() => Number.NaN);
  return n === frames ? undefined : `视频包数 ${n}，应为 ${frames}`;
};

const stamp = async (file: string) => ({bytes: statSync(file).size, sha256: await sha256File(file)});

/** wav 里的采样数据；只认 Remotion 出的 48000Hz 16 位立体声 */
const pcmOf = (file: string): Buffer => {
  const wav = readFileSync(file);
  let format: Buffer | undefined;
  for (let at = 12; at + 8 <= wav.length; at += 8 + wav.readUInt32LE(at + 4) + (wav.readUInt32LE(at + 4) % 2)) {
    const id = wav.toString("ascii", at, at + 4);
    const body = wav.subarray(at + 8, at + 8 + wav.readUInt32LE(at + 4));
    if (id === "fmt ") format = body;
    if (id !== "data") continue;
    if (format?.readUInt16LE(2) !== 2 || format.readUInt32LE(4) !== SAMPLE_RATE || format.readUInt16LE(14) !== 16) {
      throw new Error(`段声音格式不是 48000Hz 16 位立体声：${file}`);
    }
    return body;
  }
  throw new Error(`段声音里没有采样数据：${file}`);
};

/** 每段声音裁（或用静音补）到正好 帧数÷帧率 那么长，接成一个 wav */
const joinSound = (parts: Array<{file: string; frames: number}>, fps: number, out: string) => {
  const data = parts.map(({file, frames}) => {
    const exact = Buffer.alloc(Math.round((frames * SAMPLE_RATE) / fps) * BYTES_PER_SAMPLE);
    const pcm = pcmOf(file);
    // 差得多说明这段声音本身不对，裁齐会掩盖问题
    if (Math.abs(pcm.length - exact.length) > exact.length / frames) {
      throw new Error(`拼接核对不过：${file} 有 ${pcm.length / BYTES_PER_SAMPLE} 个采样，应约为 ${exact.length / BYTES_PER_SAMPLE}`);
    }
    pcm.copy(exact);
    return exact;
  });
  const size = data.reduce((n, d) => n + d.length, 0);
  const header = Buffer.alloc(44);
  header.write("RIFF", 0);
  header.writeUInt32LE(36 + size, 4);
  header.write("WAVEfmt ", 8);
  header.writeUInt32LE(16, 16);
  header.writeUInt16LE(1, 20);
  header.writeUInt16LE(2, 22);
  header.writeUInt32LE(SAMPLE_RATE, 24);
  header.writeUInt32LE(SAMPLE_RATE * BYTES_PER_SAMPLE, 28);
  header.writeUInt16LE(BYTES_PER_SAMPLE, 32);
  header.writeUInt16LE(16, 34);
  header.write("data", 36);
  header.writeUInt32LE(size, 40);
  writeFileSync(out, Buffer.concat([header, ...data]));
};

/** 切点对齐到从第 0 帧起的整数倍；指定帧范围时首尾是不满的残段 */
export const plan = ([start, end]: [number, number], size: number): Array<[number, number]> => {
  if (!Number.isSafeInteger(size) || size < 1) throw Error("段长必须是正整数");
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
  const {composition, serveUrl, inputProps, browserOptions, concurrency, slot, log} = job;
  const root = segmentRoot();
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
      for (const f of [s.file, soundOf(s.file), recordOf(s.file)]) rmSync(f, {force: true});
    }
  }
  const count = () => segments.filter((s) => s.done).length;
  const have = count();
  log(`已有 ${have}/${segments.length} 段，补渲 ${segments.length - have} 段`);
  let doneFrames = segments.reduce((n, s) => n + (s.done ? s.n : 0), 0);
  if (doneFrames) job.onProgress(doneFrames / total);

  // 浏览器由这里开关（每段各开一个：复用同一个时高负载下出过段与段之间连不上渲染服务）。进程被叫停时先关掉它：留下的浏览器 3 分钟后会被队列当成队列外渲染挡住后面的。
  // 收到信号时可能正在启动下一段的 Chrome，或上一段还没关完。两种情况都要等到关完再退出。
  let browser: ReturnType<typeof openBrowser> | undefined;
  let closing = Promise.resolve();
  const close = () => {
    if (browser) {
      closing = browser.then((b) => b.close({silent: true}), () => {});
      browser = undefined;
    }
    return closing;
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
  const open = async () => {
    await close();
    if (stopping) throw new Error("渲染已叫停");
    browser = openBrowser("chrome", browserOptions);
    const opened = await browser;
    if (stopping) throw new Error("渲染已叫停");
    return opened;
  };

  /** 让出位置等续渲。回来后核对一遍：暂停期间段文件可能被别的任务清掉，素材也可能改了 */
  const stepAside = async () => {
    await close();
    log(`暂停：已完成 ${count()}/${segments.length} 段，让出渲染位置，原地等着续渲`);
    await slot.yieldSlot();
    if (sha(stable(await sources(job))) !== fingerprint) {
      throw new Error("暂停期间数据、素材或代码变了，旧段不能接着用：重新提交这条渲染");
    }
    mkdirSync(dir, {recursive: true});
    touch();
    for (const s of segments) {
      if (s.done && (await checkSegment(s.file, s.n))) {
        s.done = false;
        doneFrames -= s.n;
      }
    }
    log(`接着渲：已有 ${count()}/${segments.length} 段`);
  };

  try {
    const common = {composition, serveUrl, inputProps, ...browserOptions, concurrency};
    slot.pausable();
    slot.segments(count(), segments.length);
    for (let s = segments.find((x) => !x.done); s; s = segments.find((x) => !x.done)) {
      if (slot.pauseRequested()) {
        await stepAside();
        continue;
      }
      const i = segments.indexOf(s);
      const t = Date.now();
      const tmp = path.join(dir, `tmp-${process.pid}-${path.basename(s.file)}`);
      const sound = soundOf(tmp);
      // 和一口气渲时判断有没有音轨的规则一样：画面里挂了声音素材，Remotion 才会去取
      let hasAudio = false;
      const puppeteerInstance = await open();
      if (slot.pauseRequested() === "now") continue;
      const {cancelSignal, cancel} = makeCancelSignal();
      let cancelled = false;
      slot.onPauseNow(() => {
        cancelled = true;
        cancel();
      });
      const rendering = renderMedia({
        ...common,
        puppeteerInstance,
        cancelSignal,
        codec: "h264",
        imageFormat: "jpeg",
        // 声音单独存成无损文件（编码由 .wav 扩展名定），视频里不带音轨；没声音的段存的是静音。
        // 别另传 audioCodec: "pcm-16"：中间文件会变成 mkv，画面时间戳只剩毫秒精度
        separateAudioTo: sound,
        sampleRate: SAMPLE_RATE,
        frameRange: [s.a, s.b],
        outputLocation: tmp,
        onDownload: () => {
          hasAudio = true;
          return undefined;
        },
        onProgress: ({progress}) => job.onProgress((doneFrames + progress * s.n) / total),
      });
      try {
        await rendering;
      } catch (err) {
        if (!cancelled || stopping) throw err;
        log(`第 ${i + 1}/${segments.length} 段放弃（立刻暂停）`);
        for (const f of [tmp, sound]) rmSync(f, {force: true});
        continue;
      } finally {
        slot.onPauseNow(() => {});
      }
      s.done = true;
      renameSync(sound, soundOf(s.file));
      renameSync(tmp, s.file);
      writeJson(recordOf(s.file), {frames: s.n, hasAudio, ...(await stamp(s.file)), audio: await stamp(soundOf(s.file)), finishedAt: bj()});
      doneFrames += s.n;
      touch();
      slot.segments(count(), segments.length);
      log(`第 ${i + 1}/${segments.length} 段完成（帧 ${s.a}-${s.b}，${since(t)} 秒）`);
    }
    await close();

    const t = Date.now();
    const hasAudio = segments.some((x) => readJson(recordOf(x.file)).hasAudio);
    if (!hasAudio) log("这条片子没有声音");
    const wav = path.join(dir, `tmp-${process.pid}-audio.wav`);
    if (hasAudio) joinSound(segments.map((x) => ({file: soundOf(x.file), frames: x.n})), composition.fps, wav);
    const list = path.join(dir, `tmp-${process.pid}-list.txt`);
    writeFileSync(list, segments.map((s) => `file '${s.file.replaceAll("'", "'\\''")}'\n`).join(""));
    const aac = path.join(dir, `tmp-${process.pid}-audio.aac`);
    if (hasAudio) {
      await ff("ffmpeg", ["-v", "error", "-i", wav, "-c:a", "libfdk_aac", "-f", "adts", "-b:a", "320k", "-cutoff", "18000", "-y", aac]);
    }
    await ff("ffmpeg", [
      "-v", "error", "-f", "concat", "-safe", "0", "-i", list,
      ...(hasAudio ? ["-itsoffset", `-${Math.round((AAC_PRIMING / 48000) * 1e6)}us`, "-i", aac, "-map", "0:v:0", "-map", "1:a:0"] : ["-map", "0:v:0"]),
      "-c", "copy", "-r", String(composition.fps), "-video_track_timescale", "90000",
      "-map_metadata", "-1", "-metadata", `comment=Made with Remotion ${REMOTION_VERSION}`,
      "-movflags", "faststart", "-f", "mp4", "-y", job.tmpOut,
    ]);
    await verify(job.tmpOut, total, composition.fps, hasAudio);
    rmSync(list, {force: true});
    rmSync(aac, {force: true});
    rmSync(wav, {force: true});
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
  const root = segmentRoot();
  if (!existsSync(root)) return;
  for (const name of readdirSync(root)) {
    if (/^[0-9a-f]{16}$/.test(name) && readJson(path.join(root, name, "info.json"))?.out === out) {
      rmSync(path.join(root, name), {recursive: true, force: true});
    }
  }
};
