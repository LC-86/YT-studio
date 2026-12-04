import { resolve } from "node:path";
import { readJson, sendJson, streamVideo } from "../http.ts";
import { MediaError } from "../media.ts";
import type { Route } from "./context.ts";

let picking = false; // 同一时刻只允许一个选择对话框

export const videoRoutes: Route = async (ctx, req, res, url) => {
  const path = url.pathname;
  if (req.method === "POST" && path === "/api/videos/open") {
    const body = await readJson(req);
    if (typeof body.path !== "string" || !body.path) throw new MediaError("bad_request", "缺少 path", 400);
    const transcriptPath = body.transcriptPath === undefined || body.transcriptPath === null || body.transcriptPath === "" ? null : resolve(String(body.transcriptPath));
    sendJson(res, 200, await ctx.openManual(resolve(body.path), transcriptPath));
    return true;
  }
  if (req.method === "POST" && path === "/api/videos/pick") {
    // 由本机服务调起文件选择对话框，只返回绝对路径；之后网页按路径打开（记录因此落在视频旁边）
    if (picking) throw new MediaError("picker_busy", "文件选择对话框已经打开了，请先在对话框里选完或取消", 409);
    picking = true;
    try {
      sendJson(res, 200, { path: await ctx.filePicker.pick() });
    } finally {
      picking = false;
    }
    return true;
  }
  const m = /^\/api\/videos\/([0-9a-f]{64})\/stream$/.exec(path);
  if (m && (req.method === "GET" || req.method === "HEAD")) {
    const video = await ctx.resolveVideo(m[1]);
    if (!video) throw new MediaError("unknown_video", "这个版本还没有打开过", 404);
    await ctx.videos.verify(video.path, m[1]); // 文件被覆盖了就不再返回新内容
    streamVideo(req, res, video.path);
    return true;
  }
  return false;
};
