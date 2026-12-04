import { readJson, sendJson } from "../http.ts";
import type { Route } from "./context.ts";

/** 逐词时间表：读取当前状态（句子列表或问题说明），或改指/清除这个版本的时间表。 */
export const transcriptRoutes: Route = async (ctx, req, res, url) => {
  const m = /^\/api\/videos\/([0-9a-f]{64})\/transcript$/.exec(url.pathname);
  if (!m) return false;
  if (req.method === "GET") {
    sendJson(res, 200, ctx.transcripts.view(m[1]));
    return true;
  }
  if (req.method === "PUT") {
    const body = await readJson(req);
    ctx.transcripts.set(m[1], body.path ?? null);
    sendJson(res, 200, ctx.transcripts.view(m[1]));
    return true;
  }
  return false;
};
