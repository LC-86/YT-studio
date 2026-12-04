import type { IncomingMessage, ServerResponse } from "node:http";
import type { DraftStore } from "../drafts.ts";
import type { Transcripts } from "../transcripts.ts";
import type { VideoRegistry } from "../registry.ts";

export interface Ctx {
  stateDir: string;
  videos: VideoRegistry;
  drafts: DraftStore;
  transcripts: Transcripts;
}

/** 路由模块：认领了这个请求就处理并返回 true，否则返回 false。 */
export type Route = (ctx: Ctx, req: IncomingMessage, res: ServerResponse, url: URL) => Promise<boolean>;
