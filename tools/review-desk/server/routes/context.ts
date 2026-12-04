import type { IncomingMessage, ServerResponse } from "node:http";
import type { Delivery, GithubStatus } from "../delivery.ts";
import type { DraftStore } from "../drafts.ts";
import type { FilePicker } from "../pickers.ts";
import type { OpenVideo, VideoRegistry } from "../registry.ts";
import type { Registration, RegistrationStore } from "../registrations.ts";
import type { VideoInfo } from "../media.ts";
import type { Transcripts } from "../transcripts.ts";

export interface Ctx {
  stateDir: string;
  filePicker: FilePicker;
  videos: VideoRegistry;
  drafts: DraftStore;
  registrations: RegistrationStore;
  /** 本次运行里打开过的版本；服务重启后，按登记找回（从列表进入过的版本不用重新打开）。 */
  resolveVideo(sha: string): Promise<OpenVideo | undefined>;
  /** 从待审列表进入：打开登记的视频并绑定登记；视频内容变了（校验值对不上）则拒绝。 */
  openRegistered(reg: Registration): Promise<VideoInfo>;
  transcripts: Transcripts;
  delivery: Delivery;
  github: GithubStatus;
}

/** 路由模块：认领了这个请求就处理并返回 true，否则返回 false。 */
export type Route = (ctx: Ctx, req: IncomingMessage, res: ServerResponse, url: URL) => Promise<boolean>;
