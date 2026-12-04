import { readJson, sendJson } from "../http.ts";
import type { Route } from "./context.ts";

export const draftRoutes: Route = async (ctx, req, res, url) => {
  const path = url.pathname;
  const d = /^\/api\/videos\/([0-9a-f]{64})\/draft(?:\/annotations(?:\/([\w-]+))?)?$/.exec(path);
  if (!d) return false;
  const [, sha, id] = d;
  const info = (await ctx.resolveVideo(sha))?.info;
  const isCollection = path.endsWith("/annotations");
  // 带入标注的锁定只在有效的复审上下文里生效（?context=）：手动选片、或复审已不是返修版本时不锁
  const contextId = url.searchParams.get("context");
  const reg = contextId ? ctx.resolveContext(contextId, sha).registration : null;
  const isLocked = (oldId: string) => !!reg && reg.previousReviewId !== null && reg.recheckItems.some((i) => i.annotationId === oldId);
  if (req.method === "GET" && path.endsWith("/draft")) {
    sendJson(res, 200, ctx.drafts.get(sha, info));
    return true;
  }
  if (req.method === "POST" && isCollection) {
    sendJson(res, 201, ctx.drafts.create(sha, info, await readJson(req)));
    return true;
  }
  if (req.method === "PATCH" && id) {
    sendJson(res, 200, ctx.drafts.update(sha, id, await readJson(req), isLocked));
    return true;
  }
  if (req.method === "DELETE" && id) {
    ctx.drafts.remove(sha, id, isLocked);
    res.writeHead(204);
    res.end();
    return true;
  }
  return false;
};
