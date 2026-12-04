import { dirname, join } from "node:path";
import { afterRecordPersisted } from "../delivery.ts";
import { readJson, sendJson } from "../http.ts";
import { MediaError } from "../media.ts";
import { submitReview } from "../reviews.ts";
import type { Route } from "./context.ts";

/**
 * 验收意见：只有“提交”这一个写入口，落盘后的记录没有任何修改或删除入口。
 * 记录目录：从待审列表进入的版本放登记指定的记录目录（截图放状态目录 screenshots/<意见 id>）；
 * 手动选片按路径打开的放视频旁边；经上传打开的没有原路径，放状态目录的 records。
 */
export const reviewRoutes: Route = async (ctx, req, res, url) => {
  const m = /^\/api\/videos\/([0-9a-f]{64})\/reviews(?:\/([\w-]+))?$/.exec(url.pathname);
  if (!m) return false;
  const [, sha, id] = m;
  if (req.method === "POST" && !id) {
    const video = await ctx.resolveVideo(sha);
    if (!video) throw new MediaError("unknown_video", "这个版本还没有打开过", 404);
    const body = await readJson(req);
    const reg = video.registration ?? null;
    const recordDir = reg ? reg.recordDir : video.origin === "path" ? dirname(video.path) : join(ctx.stateDir, "records");
    const result = await submitReview({
      draft: ctx.drafts.get(sha, video.info),
      video: video.info,
      videoPath: video.path,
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
    await afterRecordPersisted({ result, registration: reg });
    sendJson(res, 201, { ...result, ...(reg ? { ticket: reg.ticket, registrationId: reg.id } : {}) });
    return true;
  }
  if (id) throw new MediaError("method_not_allowed", "已提交的验收意见不能修改或删除；要补充请对同一版本再提交一份", 405);
  return false;
};
