import { execFile } from "node:child_process";
import { createHash } from "node:crypto";
import { createReadStream, existsSync, renameSync, rmSync, statSync } from "node:fs";
import { promisify } from "node:util";

const run = promisify(execFile);

export class MediaError extends Error {
  constructor(
    public code: string,
    message: string,
    public status = 422,
    public details?: unknown,
  ) {
    super(message);
  }
}

export interface VideoInfo {
  sha256: string;
  fps: number;
  fpsRational: string;
  duration: number;
  frameCount: number;
  width: number;
  height: number;
  vcodec: string;
  acodec: string;
  size: number;
}

export function sha256File(path: string): Promise<string> {
  return new Promise((resolve, reject) => {
    const hash = createHash("sha256");
    createReadStream(path)
      .on("data", (c) => hash.update(c))
      .on("error", reject)
      .on("end", () => resolve(hash.digest("hex")));
  });
}

interface ProbeStream {
  codec_type?: string;
  codec_name?: string;
  avg_frame_rate?: string;
  r_frame_rate?: string;
  time_base?: string;
  width?: number;
  height?: number;
  nb_frames?: string;
  duration?: string;
}

async function ffprobe(path: string) {
  try {
    const { stdout } = await run("ffprobe", ["-v", "error", "-print_format", "json", "-show_format", "-show_streams", path], {
      maxBuffer: 16 * 1024 * 1024,
    });
    return JSON.parse(stdout) as { streams?: ProbeStream[]; format?: { format_name?: string; duration?: string; size?: string } };
  } catch (e) {
    if ((e as NodeJS.ErrnoException).code === "ENOENT") throw new MediaError("ffprobe_missing", "找不到 ffprobe，请先安装 ffmpeg", 500);
    throw new MediaError("not_a_video", "ffprobe 无法识别这个文件，它不是有效的视频");
  }
}

/**
 * 视频轨每一帧的显示时间戳（整数，单位是流的时间基，升序）。取不到（容器里没有时间戳）返回 null。
 * 只读包头，不解码，长视频也很快。
 */
async function framePts(path: string): Promise<number[] | null> {
  try {
    const { stdout } = await run("ffprobe", ["-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts", "-of", "csv=p=0", path], {
      maxBuffer: 64 * 1024 * 1024,
    });
    const pts = stdout.split("\n").map((l) => l.trim()).filter(Boolean).map(Number);
    return pts.length > 0 && pts.every(Number.isInteger) ? pts.sort((a, b) => a - b) : null;
  } catch {
    return null;
  }
}

const ratio = (r: string | undefined): [number, number] | null => {
  const [n, d] = (r ?? "").split("/").map(Number);
  return n > 0 && d > 0 ? [n, d] : null;
};

/**
 * 固定帧率检查：工作台按“帧号 / 帧率”定位（跳帧、截图、记录里的秒），只对固定帧率成立。
 * Remotion 导出是固定帧率；可变帧率视频的平均帧率和逐帧时间对不上，定位会错位，所以打开和登记时就拒绝。
 * 判据：用整数时间戳和时间基换算出每帧的实际时刻 t_i，与按有理帧率（num/den）算出的期望时刻 i·den/num 比较
 * （以第一帧为起点），每一帧的偏差都不能超过十分之一帧——明显小于半帧，也不随时间基放大。期望值是直接乘出来的，
 * 不累计任何舍入后的帧间隔，所以视频再长也不会产生不存在的漂移；真正的可变帧率、丢帧、中途换帧率偏差会很快超过十分之一帧。
 * 时间基粗到无法在这个容差内证明固定帧率时（例如 24 fps 用 1/25 的时间基，舍入误差可达一帧），拒绝而不是放行；
 * 刻度恰好等于帧间隔的固定帧率（25 fps、时间基 1/25）偏差为 0，照常通过。另核对：包数与流声明的帧数一致。
 */
function isConstantFrameRate(pts: number[] | null, timeBase: string | undefined, fps: [number, number], rFrame: string | undefined, nbFrames: number): boolean {
  const tb = ratio(timeBase);
  if (!pts || pts.length < 3 || !tb) {
    // 没有逐帧时间戳可查：退而比较容器声明的两个帧率
    const r = ratio(rFrame);
    return !r || Math.abs(r[0] / r[1] - fps[0] / fps[1]) / (fps[0] / fps[1]) < 0.01;
  }
  const tick = tb[0] / tb[1];
  const frameDuration = fps[1] / fps[0];
  if (nbFrames > 0 && nbFrames !== pts.length) return false; // 帧数与时间戳个数对不上，帧时间不可信
  const tolerance = 0.1 * frameDuration;
  return pts.every((p, i) => Math.abs((p - pts[0]) * tick - (i * fps[1]) / fps[0]) <= tolerance);
}

/** 探查并校验：只接受 H.264 + AAC 的 MP4。 */
export async function inspectVideo(path: string): Promise<VideoInfo> {
  const probe = await ffprobe(path);
  const streams = probe.streams ?? [];
  const video = streams.find((s) => s.codec_type === "video");
  const audio = streams.find((s) => s.codec_type === "audio");
  if (!video) throw new MediaError("not_a_video", "文件里没有视频画面轨");
  const formats = (probe.format?.format_name ?? "").split(",");
  if (!formats.includes("mp4")) {
    throw new MediaError("unsupported_container", `容器格式是 ${probe.format?.format_name}，工作台只接受 MP4`);
  }
  if (video.codec_name !== "h264") {
    throw new MediaError("unsupported_video_codec", `视频编码是 ${video.codec_name}，工作台只接受 H.264（浏览器才能播放）`);
  }
  if (!audio) throw new MediaError("missing_audio", "视频没有音频轨，工作台只接受 H.264 + AAC 的 MP4");
  if (audio.codec_name !== "aac") {
    throw new MediaError("unsupported_audio_codec", `音频编码是 ${audio.codec_name}，工作台只接受 AAC`);
  }
  const fpsRational = video.avg_frame_rate ?? "0/0";
  const [num, den] = fpsRational.split("/").map(Number);
  if (!num || !den) throw new MediaError("unknown_frame_rate", "无法读出视频的帧率（可能是可变帧率）");
  const fps = num / den;
  if (!isConstantFrameRate(await framePts(path), video.time_base, [num, den], video.r_frame_rate, Number(video.nb_frames) || 0))
    throw new MediaError(
      "variable_frame_rate",
      "这个视频是可变帧率（逐帧时间不均匀，平均帧率和实际帧时间对不上）。工作台按“帧号 / 帧率”定位，只支持固定帧率；Remotion 导出是固定帧率，请重新导出（或用 ffmpeg 转成固定帧率）后再审",
    );
  const duration = Number(probe.format?.duration);
  return {
    sha256: await sha256File(path),
    fps,
    fpsRational,
    duration,
    // 帧数以视频轨为准（音频轨可能比画面略长）
    frameCount: Number(video.nb_frames) || Math.round(Number(video.duration ?? duration) * fps),
    width: video.width ?? 0,
    height: video.height ?? 0,
    vcodec: video.codec_name,
    acodec: audio.codec_name,
    size: Number(probe.format?.size ?? 0),
  };
}

/**
 * 按帧号截一帧存成 PNG。ffmpeg 的 -ss 取“时间不早于它的第一帧”，所以定位到第 n 帧显示时刻 n/fps 稍前（四分之一帧），
 * 取到的就是第 n 帧（帧号从 0 起，恒定帧率）。注意不能取 (n+0.5)/fps，那样会取到第 n+1 帧。
 * 先写临时文件再改名，不会留下半张图；已存在则不覆盖。
 */
export async function captureFrame(videoPath: string, frame: number, fps: number, outPath: string): Promise<void> {
  const tmp = `${outPath}.${process.pid}.tmp.png`;
  try {
    await run("ffmpeg", ["-v", "error", "-y", "-ss", String(Math.max(0, frame - 0.25) / fps), "-i", videoPath, "-frames:v", "1", tmp]);
    if (!existsSync(tmp) || statSync(tmp).size === 0) throw new Error("ffmpeg 没有输出画面（帧号可能超出视频）");
    renameSync(tmp, outPath);
  } catch (e) {
    rmSync(tmp, { force: true });
    if ((e as NodeJS.ErrnoException).code === "ENOENT") throw new MediaError("ffmpeg_missing", "找不到 ffmpeg，请先安装", 500);
    const stderr = (e as { stderr?: string }).stderr?.trim();
    throw new MediaError("screenshot_failed", stderr || (e as Error).message, 500);
  }
}
