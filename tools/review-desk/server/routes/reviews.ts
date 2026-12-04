import { dirname, join } from "node:path";
import { readJson, sendJson } from "../http.ts";
import { MediaError } from "../media.ts";
import { submitReview } from "../reviews.ts";
import type { Route } from "./context.ts";

/**
 * 验收意见：只有“提交”这一个写入口，落盘后的记录没有任何修改或删除入口。
 * 记录目录：从待审列表进入的版本放登记指定的记录目录（截图放状态目录 screenshots/<意见 id>）；
 * 手动选片（粘贴路径，或经本机文件选择对话框拿到路径）的放视频旁边。
 */
export const reviewRoutes: Route = async (ctx, req, res, url) => {
  const m = /^\/api\/videos\/([0-9a-f]{64})\/reviews(?:\/([\w-]+))?$/.exec(url.pathname);
  if (!m) return false;
  const [, sha, id] = m;
  if (req.method === "POST" && !id) {
    const body = await readJson(req);
    // 提交去哪里只由审片上下文决定：手动 → 视频旁边、不送达；登记 → 登记的记录目录并送达
    const { context, registration: reg } = ctx.resolveContext(body.contextId, sha);
    const video = await ctx.resolveVideo(sha);
    if (!video) throw new MediaError("unknown_video", "这个版本的视频文件找不到了，请重新打开", 404);
    const videoPath = context.videoPath;
    const recordDir = reg ? reg.recordDir : dirname(videoPath);
    const result = await submitReview({
      draft: ctx.drafts.get(sha, video.info),
      video: video.info,
      videoPath,
      recordDir,
      screenshotDirFor: reg ? (reviewId) => join(ctx.stateDir, "screenshots", reviewId) : undefined,
      registration: reg ? { id: reg.id, ticket: reg.ticket } : undefined,
      recheck: reg?.previousReviewId ? { previousReviewId: reg.previousReviewId, items: reg.recheckItems } : undefined,
      verdict: body.verdict,
      afterRecordWritten: (record) => {
        ctx.drafts.clear(sha);
        // “已提交”存状态目录，不写回记录；记录落盘即视为已提交。
        if (reg) ctx.registrations.markSubmitted(reg.id, record.id, record.submittedAt);
      },
    });
    const delivery = await ctx.delivery.afterRecordPersisted({ result, registration: reg });
    sendJson(res, 201, { ...result, delivery, ...(reg ? { ticket: reg.ticket, registrationId: reg.id } : {}) });
    return true;
  }
  if (id) throw new MediaError("method_not_allowed", "已提交的验收意见不能修改或删除；要补充请对同一版本再提交一份", 405);
  return false;
};
