// 这个文件随任务包走，Node 24 直接执行。不要引入仓库模块或依赖 tsx。
import {spawn, spawnSync, type ChildProcess} from "node:child_process";
import {createHash} from "node:crypto";
import {createReadStream, existsSync, mkdirSync, readFileSync, realpathSync, renameSync, statSync, writeFileSync} from "node:fs";
import {createRequire} from "node:module";
import {hostname} from "node:os";
import path from "node:path";
import {setTimeout as delay} from "node:timers/promises";

const require = createRequire(import.meta.url);
export const bj = (ms = Date.now()) => new Date(ms + 28800000).toISOString().replace("Z", "+08:00");
export const read = (file: string) => JSON.parse(readFileSync(file, "utf8"));
export const atomic = (file: string, value: unknown) => {
  const tmp = `${file}.${process.pid}.tmp`;
  writeFileSync(tmp, JSON.stringify(value) + "\n");
  renameSync(tmp, file);
};
export const hash = async (file: string) => {
  const digest = createHash("sha256");
  for await (const chunk of createReadStream(file)) digest.update(chunk);
  return digest.digest("hex");
};
export type Job = {
  schema: "raychui.render_job.v1"; job_id: string; epoch: number; frames: number;
  width: number; height: number; fps: number; segments: [number, number][];
  platform: string; machine_name: string; browser_version: string; remotion_version: string;
  fingerprint: string;
};
export const checkPlan = (j: Job) => {
  let cursor = j.segments[0]?.[0];
  for (const [a, b] of j.segments) {
    if (!Number.isSafeInteger(a) || !Number.isSafeInteger(b) || a < 0 || a !== cursor || b < a) throw Error("分段不连续");
    cursor = b + 1;
  }
  if (j.schema !== "raychui.render_job.v1" || j.fps !== 60 || !j.segments.length || cursor - j.segments[0][0] !== j.frames) throw Error("任务格式或帧数不符");
};
export const segment = (dir: string, j: Job, i: number) => path.join(dir, `seg-${j.segments[i].join("-")}`);
const identity = (j: Job, i: number) => {
  const {job_id, epoch, fingerprint, platform, machine_name, browser_version, width, height, fps} = j;
  const [a, b] = j.segments[i];
  return {job_id, epoch, fingerprint, platform, machine_name, browser_version, width, height, fps, a, b, frames: b - a + 1};
};

// 编码有 B 帧，按显示时间排序而非按解码顺序。校验首帧起点以及全部时间戳，不能只看平均帧率。
export const verifyVideo = async (file: string, expected: Pick<Job, "width" | "height" | "fps" | "frames">, audio = false) => {
  const {RenderInternals} = require("@remotion/renderer") as typeof import("@remotion/renderer");
  const {stdout} = await RenderInternals.callFf({bin: "ffprobe", indent: false, logLevel: "error", binariesDirectory: null, cancelSignal: undefined,
    args: ["-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,duration:packet=codec_type,pts_time", "-of", "json", file]});
  const {streams, packets} = JSON.parse(String(stdout));
  const [v, a] = streams;
  const pts: number[] = packets.filter((p: {codec_type: string}) => p.codec_type === "video").map((p: {pts_time: string}) => Number(p.pts_time));
  pts.sort((x, y) => x - y);
  if (streams.length !== (audio ? 2 : 1) || v.codec_name !== "h264" || v.width !== expected.width || v.height !== expected.height ||
      v.r_frame_rate !== `${expected.fps}/1` || pts.length !== expected.frames || pts.some((t, i) => !Number.isFinite(t) || Math.abs(t - i / expected.fps) > 0.0001) ||
      (audio && (a?.codec_name !== "aac" || !(Math.abs(Number(a.duration) - expected.frames / expected.fps) <= 1024 / 48000 + 1e-6)))) {
    throw Error(`视频流、帧数或 PTS 不符：${file} (${pts.length} 帧, ${JSON.stringify(streams)})`);
  }
};
export const verifySegment = async (dir: string, j: Job, i: number) => {
  const base = segment(dir, j, i);
  const rec = read(base + ".json");
  const want = identity(j, i);
  for (const [k, v] of Object.entries(want)) if (rec[k] !== v) throw Error(`${base} ${k} 不符`);
  if (statSync(base + ".mp4").size !== rec.bytes || await hash(base + ".mp4") !== rec.sha256) throw Error(`${base} sha256/bytes 不符`);
  await verifyVideo(base + ".mp4", want);
  return rec;
};
export const renderOne = async (dir: string, j: Job, i: number, browserExecutable: string | undefined, concurrency: number) => {
  const {renderMedia, selectComposition} = require("@remotion/renderer") as typeof import("@remotion/renderer");
  const base = segment(dir, j, i);
  const tmp = `${base}.${process.pid}.part.mp4`;
  const inputProps = read(path.join(dir, "props.json"));
  if (inputProps.route.audio.length || inputProps.route.sfx.length) throw Error("任务含音轨");
  const common = {serveUrl: path.join(dir, "bundle"), inputProps, browserExecutable};
  const composition = await selectComposition({...common, id: "Stage"});
  await renderMedia({...common, composition, codec: "h264", muted: true, imageFormat: "jpeg", frameRange: j.segments[i], concurrency, outputLocation: tmp});
  const meta = identity(j, i);
  await verifyVideo(tmp, meta);
  renameSync(tmp, base + ".mp4");
  atomic(base + ".json", {...meta, bytes: statSync(base + ".mp4").size, sha256: await hash(base + ".mp4"), finished_at_bj: bj()});
};

const run = async () => {
  const [dir, token, childIndex] = process.argv.slice(2);
  if (process.platform === "win32" && !/^E:\\Runtime\\raychui-render\\jobs\\[a-z0-9_-]+$/i.test(realpathSync.native(dir))) throw Error("任务目录不在数据盘");
  const at = (file: string) => path.join(dir, file);
  const tmp = at("tmp");
  mkdirSync(tmp, {recursive: true});
  Object.assign(process.env, {TEMP: tmp, TMP: tmp, TMPDIR: tmp, RAYCHUI_TMP: tmp});
  const browser = process.env.REMOTION_BROWSER_EXECUTABLE;
  const j: Job = read(at("job.json"));
  checkPlan(j);
  if (!browser || !statSync(browser).isFile() || !browser.split(path.sep).includes(j.browser_version) ||
      j.platform !== process.platform || j.machine_name !== hostname() || require("remotion/version").VERSION !== j.remotion_version) throw Error("机器、浏览器或 Remotion 版本不符");
  let index = Number(childIndex ?? 0);
  const lease = () => {
    const r = read(at("READY"));
    const cancelled = existsSync(at("CANCEL")) && ["", JSON.stringify(token)].includes(readFileSync(at("CANCEL"), "utf8").trim());
    if (r.token !== token || r.job_id !== j.job_id || r.epoch !== j.epoch || cancelled ||
        !(Date.parse(r.lease_expires_at) > Date.now())) throw Error("租约过期、已取消或代次不符");
    return r.segment === index;
  };
  if (childIndex !== undefined) {
    if (!lease()) throw Error("未取得本段租约");
    return renderOne(dir, j, index, browser, 4);
  }
  let child: ChildProcess | undefined;
  let state = "waiting";
  const status = (s: string, error?: string) => atomic(at("status.json"), {job_id: j.job_id, epoch: j.epoch, token, state: s, segment: index, heartbeat_bj: bj(), error});
  const stop = (reason: unknown) => {
    if (child?.pid && child.exitCode === null && child.signalCode === null) {
      if (process.platform === "win32") {
        const killed = spawnSync("taskkill", ["/PID", String(child.pid), "/T", "/F"], {windowsHide: true, timeout: 5000});
        if (killed.status !== 0) return; // 未确认杀树，不得发送停机回执，watchdog 继续尝试。
      } else process.kill(-child.pid, "SIGKILL");
    }
    status("stopped", String(reason));
    process.exit(1);
  };
  for (const sig of ["SIGTERM", "SIGINT", "SIGHUP"] as const) process.on(sig, () => stop(sig));
  // 独立于 Remotion 的事件循环；即使 Chromium/ffmpeg 卡死也要能杀树。
  const watchdog = setInterval(() => { try { lease(); } catch (e) { stop(e); } }, 250);
  const beat = setInterval(() => status(state), 10000);
  try {
    lease();
    status(state);
    for (const line of readFileSync(at("manifest.sha256"), "utf8").trimEnd().split("\n")) {
      const rel = line.slice(66);
      if (!/^[a-f0-9]{64}  /.test(line) || /(^|\/)\.\.(\/|$)|[:\\]|^\//.test(rel) || await hash(at(rel)) !== line.slice(0, 64)) throw Error(`任务校验失败：${rel}`);
    }
    for (; index < j.segments.length; index++) {
      state = "waiting";
      status(state);
      while (!lease()) await delay(200);
      try { await verifySegment(dir, j, index); continue; } catch { /* 缺失、跨机或损坏的段必须重做 */ }
      if (!lease()) throw Error("本段租约被撤回");
      state = "rendering";
      status(state);
      child = spawn(process.execPath, [import.meta.filename, dir, token, String(index)], {stdio: "inherit", detached: process.platform !== "win32", windowsHide: true});
      const code = await new Promise((resolve, reject) => child!.on("error", reject).on("exit", resolve));
      child = undefined;
      if (code !== 0) throw Error(`段 ${index} 退出码 ${code}`);
    }
    status("done");
  } catch (e) {
    stop(e);
  } finally {
    clearInterval(beat);
    clearInterval(watchdog);
  }
};
if (process.argv[1] && path.resolve(process.argv[1]) === import.meta.filename) run().catch((e) => { console.error(e); process.exitCode = 1; });
