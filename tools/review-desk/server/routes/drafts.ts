import { readJson, sendJson } from "../http.ts";
import type { Route } from "./context.ts";

export const draftRoutes: Route = async (ctx, req, res, url) => {
  const path = url.pathname;
  const d = /^\/api\/videos\/([0-9a-f]{64})\/draft(?:\/annotations(?:\/([\w-]+))?)?$/.exec(path);
  if (!d) return false;
  const [, sha, id] = d;
  const info = (await ctx.resolveVideo(sha))?.info;
  const isCollection = path.endsWith("/annotations");
  // 写请求基于的草稿修订号（?baseRevision=）；响应头 x-draft-revision 给出写入后的修订号
  const rawBase = url.searchParams.get("baseRevision");
  const baseRevision = rawBase === null ? undefined : /^\d+$/.test(rawBase) ? Number(rawBase) : Number.NaN;
  const w = { baseRevision, opId: url.searchParams.get("opId") ?? undefined }; // opId：客户端生成的操作标识，重放不重复应用
  const revisionHeader = () => ({ "x-draft-revision": ctx.drafts.revisionOf(sha) });
  // 带入标注的锁定只在有效的复审上下文里生效（?context=）：手动选片、或复审已不是返修版本时不锁
  const contextId = url.searchParams.get("context");
  const reg = contextId ? ctx.resolveContext(contextId, sha).registration : null;
  const isLocked = (oldId: string) => !!reg && reg.previousReviewId !== null && reg.recheckItems.some((i) => i.annotationId === oldId);
  if (req.method === "GET" && path.endsWith("/draft")) {
    const draft = ctx.drafts.get(sha, info);
    sendJson(res, 200, draft, { "x-draft-revision": draft.revision });
    return true;
  }
  if (req.method === "POST" && isCollection) {
    const created = ctx.drafts.create(sha, info, await readJson(req), w);
    sendJson(res, 201, created, revisionHeader());
    return true;
  }
  if (req.method === "PATCH" && id) {
    const updated = ctx.drafts.update(sha, id, await readJson(req), w, isLocked);
    sendJson(res, 200, updated, revisionHeader());
    return true;
  }
  if (req.method === "DELETE" && id) {
    ctx.drafts.remove(sha, id, w, isLocked);
    res.writeHead(204, revisionHeader());
    res.end();
    return true;
  }
  return false;
};
