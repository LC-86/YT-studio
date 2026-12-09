import type { IncomingMessage, ServerResponse } from "node:http";
import type { Delivery, GithubStatus } from "../delivery.ts";
import type { FrameContext } from "../frame-context.ts";
import type { Annotation } from "../drafts.ts";
import type { DraftStore, ResolvedContext } from "../drafts.ts";
import type { Editors } from "../editors.ts";
import type { FilePicker } from "../pickers.ts";
import type { Previews } from "../preview.ts";
import type { OpenVideo, VideoRegistry } from "../registry.ts";
import type { Registration, RegistrationStore } from "../registrations.ts";
import type { Submissions } from "../submissions.ts";
import type { VideoInfo } from "../media.ts";
import type { Transcripts } from "../transcripts.ts";

/** 打开视频的结果：视频信息加这次审片上下文的标识。 */
export type OpenedVideo = VideoInfo & { contextId: string };

export interface Ctx {
  stateDir: string;
  submissions: Submissions;
  filePicker: FilePicker;
  /** 改后预览的队列。 */
  previews: Previews;
  videos: VideoRegistry;
  drafts: DraftStore;
  registrations: RegistrationStore;
  /** 本次运行里打开过的版本；服务重启后，按最近一次打开的上下文找回视频文件（只管播放和草稿，不决定提交去哪里）。 */
  resolveVideo(sha: string): Promise<OpenVideo | undefined>;
  /** 手动选片：打开视频，生成“手动”上下文。 */
  openManual(path: string, transcriptPath: string | null): Promise<OpenedVideo>;
  /** 从待审列表进入：打开登记的视频，生成绑定该登记的上下文；视频内容变了（校验值对不上）则拒绝。 */
  openRegistered(reg: Registration): Promise<OpenedVideo>;
  /** 编辑权：每个版本一个当前编辑上下文。 */
  editors: Editors;
  /** 让这个上下文取得它那个版本的编辑权（后开的接管）；复审上下文同时守住“仍有问题的旧标注必有带入标注”的不变量。 */
  takeEdit(contextId: string, sha: string): void;
  /** 按上下文标识取回上下文（及它绑定的登记）；找不到、或不是这个版本的，抛 409 要求重新打开。 */
  resolveContext(contextId: unknown, sha: string): ResolvedContext;
  transcripts: Transcripts;
  /** 当前编辑上下文绑定的登记；没人打开过或是手动选片为 null。只用来读，不决定任何写入。 */
  editingRegistrationId(sha: string): string | null;
  /** 按这个登记的上下文索引算标注的画面上下文；没有登记（手动选片）或登记没带索引时算出 null。 */
  frameContextOf(registrationId: string | null, fps: number): (a: Pick<Annotation, "startFrame" | "rect">) => FrameContext | null;
  /** 主编这一轮第一次打开这个登记版本的时间（晚于这个登记上次提交的最早一次打开）；写进验收意见记录。 */
  firstOpenedAt(registrationId: string, sha: string): string | null;
  delivery: Delivery;
  github: GithubStatus;
}

/** 路由模块：认领了这个请求就处理并返回 true，否则返回 false。 */
export type Route = (ctx: Ctx, req: IncomingMessage, res: ServerResponse, url: URL) => Promise<boolean>;
