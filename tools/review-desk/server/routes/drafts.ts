import type { Annotation } from "../drafts.ts";
import { readJson, sendJson } from "../http.ts";
import { MediaError } from "../media.ts";
import type { Route } from "./context.ts";

export const draftRoutes: Route = async (ctx, req, res, url) => {
  const path = url.pathname;
  // “在这里继续编辑”：失去编辑权的页面点了才重新取得，之后由页面重新载入完整草稿
  const e = /^\/api\/videos\/([0-9a-f]{64})\/edit$/.exec(path);
  if (e && req.method === "POST") {
    ctx.takeEdit(String((await readJson(req)).contextId ?? ""), e[1]);
    sendJson(res, 200, { ok: true });
    return true;
  }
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
  const isWrite = req.method !== "GET";
  if (isWrite) ctx.drafts.get(sha, info); // 没打开过、也没有草稿的版本：先 404
  // 写草稿必须来自当前编辑上下文（?context=）：别的页面接管后，旧页面的写一律 409 not_editor，什么都不改。
  // 带入标注的锁定只在有效的复审上下文里生效：手动选片、或复审已不是返修版本时不锁。
  const contextId = url.searchParams.get("context");
  if (isWrite && !contextId) throw new MediaError("context_required", "写草稿的请求必须带 context（打开视频时返回的审片上下文标识）", 400);
  const reg = contextId ? ctx.resolveContext(contextId, sha).registration : null;
  if (isWrite && contextId) ctx.editors.check(sha, contextId);
  const isLocked = (oldId: string) => !!reg && reg.previousReviewId !== null && reg.recheckItems.some((i) => i.annotationId === oldId);
  // 画面上下文是只读字段，不存进草稿：返回时按当前编辑上下文绑定的登记现算（起点帧或框选改了自然跟着变）
  const withContext = () => {
    const contextOf = ctx.frameContextOf(ctx.editingRegistrationId(sha), ctx.drafts.get(sha, info).fps);
    return (a: Annotation) => ({ ...a, context: contextOf(a) });
  };
  if (req.method === "GET" && path.endsWith("/draft")) {
    const draft = ctx.drafts.get(sha, info);
    sendJson(res, 200, { ...draft, annotations: draft.annotations.map(withContext()) }, { "x-draft-revision": draft.revision });
    return true;
  }
  if (req.method === "POST" && isCollection) {
    const created = ctx.drafts.create(sha, info, await readJson(req), w);
    sendJson(res, 201, withContext()(created), revisionHeader());
    return true;
  }
  if (req.method === "PATCH" && id) {
    const updated = ctx.drafts.update(sha, id, await readJson(req), w, isLocked);
    sendJson(res, 200, withContext()(updated), revisionHeader());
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
