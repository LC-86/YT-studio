import { createWriteStream, mkdirSync, renameSync } from "node:fs";
import { basename, join, resolve } from "node:path";
import { pipeline } from "node:stream/promises";
import { readJson, sendJson, streamVideo } from "../http.ts";
import { MediaError } from "../media.ts";
import type { Route } from "./context.ts";

export const videoRoutes: Route = async (ctx, req, res, url) => {
  const path = url.pathname;
  if (req.method === "POST" && path === "/api/videos/open") {
    const body = await readJson(req);
    if (typeof body.path !== "string" || !body.path) throw new MediaError("bad_request", "缺少 path", 400);
    const info = await ctx.videos.open(resolve(body.path), "path");
    if (body.transcriptPath !== undefined && body.transcriptPath !== null && body.transcriptPath !== "")
      ctx.transcripts.set(info.sha256, resolve(String(body.transcriptPath)));
    sendJson(res, 200, info);
    return true;
  }
  if (req.method === "POST" && path === "/api/videos/upload") {
    const dir = join(ctx.stateDir, "uploads");
    mkdirSync(dir, { recursive: true });
    const name = basename(url.searchParams.get("name") ?? "video.mp4").replace(/[^\w.\-\u4e00-\u9fff]/g, "_");
    const tmp = join(dir, `${Date.now()}-${Math.random().toString(36).slice(2)}.part`);
    await pipeline(req, createWriteStream(tmp));
    const final = tmp.replace(/\.part$/, `-${name}`);
    renameSync(tmp, final);
    const info = await ctx.videos.open(final, "upload");
    const transcript = url.searchParams.get("transcript");
    if (transcript) ctx.transcripts.set(info.sha256, resolve(transcript));
    sendJson(res, 200, info);
    return true;
  }
  const m = /^\/api\/videos\/([0-9a-f]{64})\/stream$/.exec(path);
  if (m && (req.method === "GET" || req.method === "HEAD")) {
    const video = await ctx.resolveVideo(m[1]);
    if (!video) throw new MediaError("unknown_video", "这个版本还没有打开过", 404);
    streamVideo(req, res, video.path);
    return true;
  }
  return false;
};
