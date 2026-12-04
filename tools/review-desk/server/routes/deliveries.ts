import { sendJson } from "../http.ts";
import { MediaError } from "../media.ts";
import type { Route } from "./context.ts";

/** 送达状态：查询、列出未送达的、重试；以及本机 GitHub 登录状态。 */
export const deliveryRoutes: Route = async (ctx, req, res, url) => {
  if (url.pathname === "/api/github/status" && req.method === "GET") {
    const { loggedIn, message } = await ctx.github.check();
    sendJson(res, 200, { loggedIn, message });
    return true;
  }
  if (url.pathname === "/api/deliveries" && req.method === "GET") {
    sendJson(res, 200, { deliveries: ctx.delivery.list(url.searchParams.get("status") === "all") });
    return true;
  }
  const m = /^\/api\/deliveries\/([\w-]+)(\/retry)?$/.exec(url.pathname);
  if (!m) return false;
  if (m[2] && req.method === "POST") {
    sendJson(res, 200, await ctx.delivery.retry(m[1]));
    return true;
  }
  if (!m[2] && req.method === "GET") {
    const v = ctx.delivery.get(m[1]);
    if (!v) throw new MediaError("delivery_not_found", "没有这份验收意见的送达记录", 404);
    sendJson(res, 200, v);
    return true;
  }
  return false;
};
