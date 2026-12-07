import { writeRequest, type Annotation } from "../drafts.ts";
import { readJson, sendJson } from "../http.ts";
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
  const request = writeRequest(url.searchParams);
  // 响应头 x-draft-revision 给出写入后的修订号
  const revisionHeader = () => ({ "x-draft-revision": ctx.drafts.revisionOf(sha) });
  // 画面上下文是只读字段，不存进草稿：返回时按当前编辑上下文绑定的登记现算（起点帧或框选改了自然跟着变）
  const withContext = () => {
    const contextOf = ctx.frameContextOf(ctx.editingRegistrationId(sha), ctx.drafts.get(sha, info).fps);
    return (a: Annotation) => ({ ...a, context: contextOf(a) });
  };
  if (req.method === "GET") {
    if (request.contextId) ctx.resolveContext(request.contextId, sha); // 读不要求上下文，带了就得有效
    if (!path.endsWith("/draft")) return false;
    const draft = ctx.drafts.get(sha, info);
    sendJson(res, 200, { ...draft, annotations: draft.annotations.map(withContext()) }, { "x-draft-revision": draft.revision });
    return true;
  }
  ctx.drafts.get(sha, info); // 没打开过、也没有草稿的版本：先 404
  const writer = ctx.drafts.admit(sha, request, "写草稿的请求必须带 context（打开视频时返回的审片上下文标识）");
  if (req.method === "POST" && isCollection) {
    const created = writer.create(info, await readJson(req));
    sendJson(res, 201, withContext()(created), revisionHeader());
    return true;
  }
  if (req.method === "PATCH" && id) {
    const updated = writer.update(id, await readJson(req));
    sendJson(res, 200, withContext()(updated), revisionHeader());
    return true;
  }
  if (req.method === "DELETE" && id) {
    writer.remove(id);
    res.writeHead(204, revisionHeader());
    res.end();
    return true;
  }
  return false;
};
