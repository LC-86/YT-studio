import { checkEpisodeData } from "../edits.ts";
import { readJson, sendJson, streamVideo } from "../http.ts";
import { MediaError } from "../media.ts";
import type { Route } from "./context.ts";

/**
 * 改后预览：只有登记带了本期数据目录的审片上下文能发起。命令来自登记检出根的 .review-desk.json，
 * 请求里只有句子下标。
 */
export const previewRoutes: Route = async (ctx, req, res, url) => {
  const m = /^\/api\/videos\/([0-9a-f]{64})\/previews(?:\/([\w-]+)(\/stream)?)?$/.exec(url.pathname);
  if (!m) return false;
  const [, sha, id, stream] = m;
  if (id) {
    if (req.method !== "GET" && req.method !== "HEAD") return false;
    if (stream) streamVideo(req, res, ctx.previews.file(sha, id));
    else sendJson(res, 200, ctx.previews.status(sha, id));
    return true;
  }
  if (req.method !== "GET" && req.method !== "POST") return false;

  const video = await ctx.resolveVideo(sha);
  const contextId = url.searchParams.get("context");
  if (!contextId) throw new MediaError("context_required", "这个请求必须带 context（打开视频时返回的审片上下文标识）", 400);
  const { registration: reg } = ctx.resolveContext(contextId, sha);
  if (req.method === "POST") ctx.editors.check(sha, contextId);
  if (!reg?.episodeDataDir) throw new MediaError("edits_unavailable", "这个版本不能直接改：只有登记时带了本期数据目录（--episode-data）、从待审列表进入的版本可以", 409);
  if (req.method === "GET") {
    sendJson(res, 200, ctx.previews.available(reg.repoPath));
    return true;
  }
  if (!video) throw new MediaError("unknown_video", "这个版本还没有打开过", 404);
  checkEpisodeData(reg.episodeDataDir, reg.repoPath);
  const { sentenceIndex } = await readJson(req);
  const draft = ctx.drafts.get(sha, video.info);
  const previewId = ctx.previews.request({
    sha,
    repoPath: reg.repoPath,
    dataDir: reg.episodeDataDir,
    edits: draft.editsDataDir === reg.episodeDataDir ? (draft.edits ?? []) : [],
    sentenceIndex,
    fps: video.info.fps,
    frameCount: video.info.frameCount,
  });
  sendJson(res, 202, { previewId });
  return true;
};
