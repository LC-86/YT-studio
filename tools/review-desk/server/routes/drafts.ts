import { readJson, sendJson } from "../http.ts";
import type { Route } from "./context.ts";

export const draftRoutes: Route = async (ctx, req, res, url) => {
  const path = url.pathname;
  const d = /^\/api\/videos\/([0-9a-f]{64})\/draft(?:\/annotations(?:\/([\w-]+))?)?$/.exec(path);
  if (!d) return false;
  const [, sha, id] = d;
  const info = (await ctx.resolveVideo(sha))?.info;
  const isCollection = path.endsWith("/annotations");
  if (req.method === "GET" && path.endsWith("/draft")) {
    sendJson(res, 200, ctx.drafts.get(sha, info));
    return true;
  }
  if (req.method === "POST" && isCollection) {
    sendJson(res, 201, ctx.drafts.create(sha, info, await readJson(req)));
    return true;
  }
  if (req.method === "PATCH" && id) {
    sendJson(res, 200, ctx.drafts.update(sha, id, await readJson(req)));
    return true;
  }
  if (req.method === "DELETE" && id) {
    ctx.drafts.remove(sha, id);
    res.writeHead(204);
    res.end();
    return true;
  }
  return false;
};
