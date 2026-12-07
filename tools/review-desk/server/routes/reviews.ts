import { dirname, join } from "node:path";
import { checkBeforeSubmit, checkEpisodeData, episodePaths } from "../edits.ts";
import { readJson, sendJson } from "../http.ts";
import { MediaError } from "../media.ts";
import { checkRecordDir } from "../registrations.ts";
import { commitReview, prepareReview } from "../reviews.ts";
import type { ServerResponse } from "node:http";
import type { Ctx, Route } from "./context.ts";

/** 正在提交的版本：同一个版本同一时刻只处理一次提交（两个同时到达的提交不会各写一份记录）。 */
const submitting = new Set<string>();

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
    if (submitting.has(sha)) throw new MediaError("submit_in_progress", "这个版本正在提交，请等上一次提交完成", 409);
    submitting.add(sha);
    try {
      return await submit(ctx, res, sha, body);
    } finally {
      submitting.delete(sha);
    }
  }
  if (id) throw new MediaError("method_not_allowed", "已提交的验收意见不能修改或删除；要补充请对同一版本再提交一份", 405);
  return false;
};

async function submit(ctx: Ctx, res: ServerResponse, sha: string, body: Record<string, unknown>): Promise<true> {
  // 提交去哪里只由审片上下文决定：手动 → 视频旁边、不送达；登记 → 登记的记录目录并送达
  const { context, registration: reg } = ctx.resolveContext(body.contextId, sha);
  ctx.editors.check(sha, context.id); // 只有当前编辑上下文能提交：别的页面接管后，旧页面不能把它没显示的内容定稿
  const video = await ctx.resolveVideo(sha);
  if (!video) throw new MediaError("unknown_video", "这个版本的视频文件找不到了，请重新打开", 404);
  const videoPath = context.videoPath;
  await ctx.videos.verify(videoPath, sha); // 视频文件变了就拒绝，绝不以旧校验值记录新内容
  const recordDir = reg ? reg.recordDir : dirname(videoPath);
  // 网页提交时看到的草稿修订号必须就是服务端当前的：不一致说明草稿在别处被改过，提交的不是主编看到的内容
  const draft = ctx.drafts.get(sha, video.info);
  if (typeof body.draftRevision !== "number" || !Number.isInteger(body.draftRevision))
    throw new MediaError("bad_request", "请求里缺少 draftRevision（网页所见的草稿修订号）", 400);
  if (body.draftRevision !== draft.revision)
    throw new MediaError("draft_revision_mismatch", `草稿已经变了（现在是修订 ${draft.revision}，你看到的是修订 ${body.draftRevision}），没有提交；请重新载入后确认内容再提交`, 409, {
      currentRevision: draft.revision,
    });
  const guardDir = reg ? () => checkRecordDir(reg.recordDir, reg.repoPath) : undefined;
  // 直接改动只随“带同一个本期数据目录”的登记提交；改前值任何一条对不上，整个提交被拒，什么都不写
  const dataDir = reg?.episodeDataDir;
  const edits = dataDir && draft.editsDataDir === dataDir && draft.edits?.length ? { dataDir, list: draft.edits } : undefined;
  let summaries: ReturnType<typeof checkBeforeSubmit> = [];
  if (edits) {
    checkEpisodeData(edits.dataDir, reg!.repoPath);
    summaries = checkBeforeSubmit(edits.dataDir, edits.list);
  }
  const written = prepareReview({
    draft,
    video: video.info,
    recordDir,
    registration: reg ? { id: reg.id, ticket: reg.ticket } : undefined,
    recheck: reg?.previousReviewId ? { previousReviewIds: reg.previousReviewIds, items: reg.recheckItems } : undefined,
    verdict: body.verdict,
    edits,
    contextOf: ctx.frameContextOf(reg?.id ?? null, video.info.fps),
  });
  guardDir?.(); // 先确认记录目录的边界：不通过就什么都不写（落盘时还会再查）
  // 先持久化“预备提交”日志（意见标识、记录路径、上下文都已定好），再落盘记录，然后才清草稿、移出待审、记下待送达、截图。
  // 日志写不出来则整个提交失败、什么都没落盘；记录没能落盘就撤销日志。之后任何一步失败或进程退出，
  // 这份意见都能在首页找回并补做，启动时也会扫描：日志在记录也在则续做，日志在记录不在则这次提交没有发生。
  const screenshotDir = reg ? join(ctx.stateDir, "screenshots", written.id) : recordDir;
  ctx.submissions.begin({
    reviewId: written.id,
    sha256: sha,
    contextId: context.id,
    kind: context.kind,
    registrationId: reg?.id ?? null,
    ticket: reg?.ticket ?? null,
    recordPath: written.recordPath,
    recordDir,
    screenshotDir,
    videoPath,
    verdict: written.verdict,
    submittedAt: written.submittedAt,
    annotationCount: written.record.annotations.length,
    fps: video.info.fps,
    annotations: written.record.annotations.map((a) => ({ id: a.id, startFrame: a.startFrame, screenshot: a.screenshot })),
    draftRevision: draft.revision,
    // 预备提交日志里记下要写的文件和每条改动：落盘后进程退出，启动时照它补写
    ...(edits
      ? { edits: { dataDir: edits.dataDir, repoPath: reg!.repoPath, files: [episodePaths(edits.dataDir).words, episodePaths(edits.dataDir).log], list: written.record.edits!, summaries } }
      : {}),
  });
  await ctx.submissions.beforeRecord(); // 测试用崩溃点：日志已写、记录未写（抛错相当于进程退出，日志留着）
  try {
    commitReview(written, guardDir);
  } catch (e) {
    ctx.submissions.abort(written.id); // 记录没能落盘：这次提交没有发生，撤销日志
    throw e;
  }
  const followUps = await ctx.submissions.run(written.id);
  // 登记版本：记下待送达之后马上做一次送达（带时限）；截图失败不影响送达
  const delivery = reg && followUps.steps.delivery ? await ctx.delivery.deliver(written.id) : null;
  sendJson(res, 201, {
    id: written.id,
    verdict: written.verdict,
    submittedAt: written.submittedAt,
    recordPath: written.recordPath,
    recordDir,
    screenshotDir,
    record: written.record,
    screenshotErrors: followUps.screenshotErrors,
    delivery,
    followUps,
    ...(reg ? { ticket: reg.ticket, registrationId: reg.id } : {}),
  });
  return true;
}
