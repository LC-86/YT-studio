import { readJson, sendJson } from "../http.ts";
import { MediaError } from "../media.ts";
import { CHECK_RESULTS, carriedFrom, jumpFrame, type CheckResult } from "../recheck.ts";
import type { Route } from "./context.ts";

/**
 * 复审对照：只对从待审列表进入的返修版本生效（打开时绑定了带上一份意见的登记）；手动选片没有复审。
 * GET 列出要核对的旧标注（旧文字、回应、要跳到的帧、当前核对结果）；PUT 记下对某条旧标注的核对结果。
 */
export const recheckRoutes: Route = async (ctx, req, res, url) => {
  const m = /^\/api\/videos\/([0-9a-f]{64})\/recheck(?:\/([\w-]+))?$/.exec(url.pathname);
  if (!m) return false;
  const [, sha, oldId] = m;
  const video = await ctx.resolveVideo(sha);
  // 复审只在从待审列表进入的返修版本里有：由审片上下文（?context=）决定，不按校验值猜
  const contextId = url.searchParams.get("context");
  const reg = contextId ? ctx.resolveContext(contextId, sha).registration : null;
  const active = !!reg && reg.previousReviewId !== null;

  if (req.method === "GET" && !oldId) {
    if (!video || !reg || !active) return sendJson(res, 200, { active: false, previousReviewId: null, previousReviewIds: [], items: [] }), true;
    const draft = ctx.drafts.get(sha, video.info);
    sendJson(res, 200, {
      active: true,
      previousReviewId: reg.previousReviewId,
      previousReviewIds: reg.previousReviewIds,
      items: reg.recheckItems.map((i) => ({
        ...i,
        jumpFrame: jumpFrame(i, video.info.frameCount),
        result: draft.checks?.[i.annotationId] ?? null,
        carriedAnnotationId: draft.annotations.find((a) => a.carriedFrom === i.annotationId)?.id ?? null,
      })),
    });
    return true;
  }
  if (req.method === "PUT" && oldId) {
    if (!contextId) throw new MediaError("context_required", "核对复审要带 context（打开视频时返回的审片上下文标识）", 400);
    ctx.editors.check(sha, contextId); // 复审核对是写草稿：必须是当前编辑上下文
    if (!video || !reg || !active) throw new MediaError("not_a_recheck", "这个版本不是从待审列表进入的返修版本，没有复审", 409);
    const item = reg.recheckItems.find((i) => i.annotationId === oldId);
    if (!item) throw new MediaError("recheck_item_not_found", "上一份意见里没有这条需要核对的本期修改标注", 404);
    const body = await readJson(req);
    if (body.result !== null && !CHECK_RESULTS.includes(body.result as CheckResult))
      throw new MediaError("invalid_result", "result 必须是 resolved（已解决）、unresolved（仍有问题）或 null（清除）", 400);
    const rawBase = url.searchParams.get("baseRevision");
    const baseRevision = rawBase === null ? undefined : /^\d+$/.test(rawBase) ? Number(rawBase) : Number.NaN;
    ctx.drafts.setCheck(sha, video.info, oldId, body.result as CheckResult | null, carriedFrom(item, video.info.frameCount), { baseRevision, opId: url.searchParams.get("opId") ?? undefined });
    sendJson(res, 200, { annotationId: oldId, result: body.result }, { "x-draft-revision": ctx.drafts.revisionOf(sha) });
    return true;
  }
  return false;
};
