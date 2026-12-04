import { existsSync, statSync } from "node:fs";
import { inspectVideo, MediaError, type VideoInfo } from "./media.ts";
import type { Registration } from "./registrations.ts";

/** 视频怎么打开的：按绝对路径原地打开，或经浏览器上传到状态目录（没有原路径）。 */
export type VideoOrigin = "path" | "upload";

export interface OpenVideo {
  path: string;
  origin: VideoOrigin;
  info: VideoInfo;
  /** 从待审列表进入时绑定的登记：提交写进登记的记录目录并带验收票号。手动打开则没有。 */
  registration?: Registration;
}

/** 本次服务运行期间打开过的版本：校验值 → 文件与探查结果（重启即失效）。 */
export class VideoRegistry {
  private videos = new Map<string, OpenVideo>();

  async open(path: string, origin: VideoOrigin, registration?: Registration): Promise<VideoInfo> {
    if (!existsSync(path) || !statSync(path).isFile()) throw new MediaError("file_not_found", `找不到文件：${path}`, 404);
    const info = await inspectVideo(path);
    this.videos.set(info.sha256, { path, origin, info, registration });
    return info;
  }

  get(sha: string): OpenVideo | undefined {
    return this.videos.get(sha);
  }
}
