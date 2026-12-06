import { existsSync, statSync } from "node:fs";
import { inspectVideo, MediaError, sha256File, type VideoInfo } from "./media.ts";

export interface OpenVideo {
  path: string;
  info: VideoInfo;
}

interface Snapshot {
  sha256: string;
  size: number;
  mtimeMs: number;
}

/**
 * 本次服务运行期间打开过的版本：校验值 → 文件与探查结果（重启即失效），以及每个打开过的路径的文件快照。
 *
 * 视频文件可能在审片期间被覆盖（重新渲染到同一路径）。打开时记下文件大小和修改时间；每次取流和提交前用
 * verify() 比对，变了就重新算校验值，和打开时不一致就拒绝（video_changed），绝不以旧校验值记录新内容。
 */
export class VideoRegistry {
  private videos = new Map<string, OpenVideo>();
  private snapshots = new Map<string, Snapshot>();

  async open(path: string): Promise<VideoInfo> {
    if (!existsSync(path) || !statSync(path).isFile()) throw new MediaError("file_not_found", `找不到文件：${path}`, 404);
    const before = statSync(path);
    const info = await inspectVideo(path);
    const after = statSync(path);
    // 探查期间文件又被改了：快照取探查之前的，下一次 verify 会发现不一致并重新核对
    const settled = before.size === after.size && before.mtimeMs === after.mtimeMs;
    this.videos.set(info.sha256, { path, info });
    this.snapshots.set(path, { sha256: info.sha256, size: settled ? after.size : -1, mtimeMs: settled ? after.mtimeMs : -1 });
    return info;
  }

  get(sha: string): OpenVideo | undefined {
    return this.videos.get(sha);
  }

  /**
   * 确认 path 现在的内容仍是校验值 sha 的那个版本。大小和修改时间都没变：直接放行（每次取流都走这里，要便宜）；
   * 变了：重新算校验值，仍相同（如只是 touch）就更新快照放行，否则抛 409 video_changed。
   */
  async verify(path: string, sha: string): Promise<void> {
    const changed = () =>
      new MediaError("video_changed", `视频文件已变化（${path} 的内容和打开时不一样了），为避免把意见记到错误的版本上，已停止播放和提交。请重新打开这个视频`, 409);
    if (!existsSync(path)) throw new MediaError("file_not_found", `找不到视频文件：${path}。请重新打开`, 404);
    const st = statSync(path);
    const snap = this.snapshots.get(path);
    if (snap && snap.sha256 === sha && snap.size === st.size && snap.mtimeMs === st.mtimeMs) return;
    if ((await sha256File(path)) !== sha) throw changed();
    this.snapshots.set(path, { sha256: sha, size: st.size, mtimeMs: st.mtimeMs });
  }
}
