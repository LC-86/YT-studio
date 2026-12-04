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
