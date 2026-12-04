import { createReadStream, existsSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { homedir } from "node:os";
import { extname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { Delivery, GithubStatus } from "./delivery.ts";
import { FakeCommentOutlet, type CommentOutlet } from "./outlets.ts";
import { DraftStore } from "./drafts.ts";
import { sendError, sendJson } from "./http.ts";
import { MediaError } from "./media.ts";
import { Transcripts } from "./transcripts.ts";
import { VideoRegistry } from "./registry.ts";
import { RegistrationStore } from "./registrations.ts";
import type { Ctx, Route } from "./routes/context.ts";
import { deliveryRoutes } from "./routes/deliveries.ts";
import { draftRoutes } from "./routes/drafts.ts";
import { recheckRoutes } from "./routes/recheck.ts";
import { registrationRoutes } from "./routes/registrations.ts";
import { reviewRoutes } from "./routes/reviews.ts";
import { transcriptRoutes } from "./routes/transcripts.ts";
import { videoRoutes } from "./routes/videos.ts";

export interface ServerOptions {
  /** 本机状态的固定位置：上传副本、草稿，以及经上传打开的视频的记录目录。 */
  stateDir?: string;
  port?: number;
  host?: string;
  /** 已构建网页的目录。 */
  webDir?: string;
  /** 评论出口。缺省是假的（不碰真实 GitHub）；只有 `npm start` 传真实的 gh 出口。 */
  commentOutlet?: CommentOutlet;
  /** 送达每一步的时限（毫秒）。 */
  deliveryTimeoutMs?: number;
}

export interface RunningServer {
  url: string;
  close(): Promise<void>;
}

export const defaultStateDir = () => process.env.REVIEW_DESK_STATE_DIR ?? join(homedir(), ".review-desk");

const MIME: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml",
  ".json": "application/json",
};

export async function startServer(opts: ServerOptions = {}): Promise<RunningServer> {
  const stateDir = resolve(opts.stateDir ?? defaultStateDir());
  const webDir = opts.webDir ?? fileURLToPath(new URL("../dist", import.meta.url));
  const videos = new VideoRegistry();
  const registrations = new RegistrationStore(stateDir);
  const transcripts = new Transcripts(stateDir);
  const drafts = new DraftStore(stateDir, (sha, seconds) => transcripts.sentenceTextAt(sha, seconds));
  const commentOutlet = opts.commentOutlet ?? new FakeCommentOutlet();
  const github = new GithubStatus(commentOutlet);
  void github.check(); // 启动时检查一次本机 GitHub 登录状态
  const delivery = new Delivery({ stateDir, outlet: commentOutlet, timeoutMs: opts.deliveryTimeoutMs });
  const ctx: Ctx = {
    stateDir,
    delivery,
    github,
    videos,
    drafts,
    transcripts,
    registrations,
    async openRegistered(reg) {
      if (!existsSync(reg.videoPath)) throw new MediaError("file_not_found", `找不到视频文件：${reg.videoPath}`, 404);
      const info = await videos.open(reg.videoPath, "path", reg);
      if (info.sha256 !== reg.sha256) {
        throw new MediaError("video_changed", `视频文件的内容和登记时不一样（校验值对不上）：${reg.videoPath}。请让 Agent 重新登记`, 409);
      }
      // 登记带了逐词时间表就交给时间表读取（本票只传路径，格式由 transcripts 负责）；没带则不改动
      if (reg.wordTimingPath) transcripts.set(info.sha256, reg.wordTimingPath);
      return info;
    },
    async resolveVideo(sha) {
      const open = videos.get(sha);
      if (open) return open;
      const reg = registrations.findBySha(sha);
      if (!reg || !existsSync(reg.videoPath)) return undefined;
      try {
        await ctx.openRegistered(reg);
      } catch {
        return undefined;
      }
      return videos.get(sha);
    },
  };
  const routes: Route[] = [videoRoutes, registrationRoutes, transcriptRoutes, draftRoutes, recheckRoutes, reviewRoutes, deliveryRoutes];

  const server = createServer(async (req, res) => {
    try {
      const url = new URL(req.url ?? "/", "http://localhost");
      const path = url.pathname;
      if (path === "/api/health") return sendJson(res, 200, { ok: true });
      for (const route of routes) if (await route(ctx, req, res, url)) return;
      if (path.startsWith("/api/")) throw new MediaError("not_found", "没有这个接口", 404);

      // 静态网页
      const rel = path === "/" ? "index.html" : path.slice(1);
      const file = resolve(webDir, rel);
      if (!file.startsWith(webDir) || !existsSync(file) || !statSync(file).isFile()) {
        if (!existsSync(join(webDir, "index.html"))) {
          res.writeHead(503, { "content-type": "text/plain; charset=utf-8" });
          return res.end("网页还没有构建，请先运行 npm run build");
        }
        res.writeHead(404);
        return res.end();
      }
      res.writeHead(200, { "content-type": MIME[extname(file)] ?? "application/octet-stream" });
      createReadStream(file).pipe(res);
    } catch (e) {
      if (e instanceof MediaError) return sendError(res, e);
      console.error(e);
      sendJson(res, 500, { error: { code: "internal", message: String(e) } });
    }
  });

  await new Promise<void>((ok) => server.listen(opts.port ?? 0, opts.host ?? "127.0.0.1", ok));
  const addr = server.address() as { port: number };
  return {
    url: `http://${opts.host ?? "127.0.0.1"}:${addr.port}`,
    close: () =>
      new Promise<void>((ok) => {
        server.closeAllConnections();
        server.close(() => ok());
      }),
  };
}
