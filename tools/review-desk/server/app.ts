import { createReadStream, existsSync, mkdirSync, renameSync, statSync, createWriteStream } from "node:fs";
import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import { homedir } from "node:os";
import { basename, extname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { pipeline } from "node:stream/promises";
import { DraftStore } from "./drafts.ts";
import { inspectVideo, MediaError, type VideoInfo } from "./media.ts";

export interface ServerOptions {
  /** 本机状态（登记、草稿）的固定位置；本票只用来存浏览器选文件时的上传副本。 */
  stateDir?: string;
  port?: number;
  host?: string;
  /** 已构建网页的目录。 */
  webDir?: string;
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

function sendJson(res: ServerResponse, status: number, body: unknown) {
  res.writeHead(status, { "content-type": "application/json; charset=utf-8" });
  res.end(JSON.stringify(body));
}

async function readJson(req: IncomingMessage): Promise<Record<string, unknown>> {
  const chunks: Buffer[] = [];
  for await (const c of req) chunks.push(c as Buffer);
  try {
    return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}");
  } catch {
    throw new MediaError("bad_request", "请求体不是有效的 JSON", 400);
  }
}

function streamVideo(req: IncomingMessage, res: ServerResponse, path: string) {
  const size = statSync(path).size;
  const range = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range ?? "");
  let start = 0;
  let end = size - 1;
  if (range) {
    if (range[1] === "" && range[2] !== "") {
      start = Math.max(0, size - Number(range[2]));
    } else {
      start = range[1] === "" ? 0 : Number(range[1]);
      if (range[2] !== "") end = Math.min(end, Number(range[2]));
    }
    if (start > end || start >= size) {
      res.writeHead(416, { "content-range": `bytes */${size}` });
      return res.end();
    }
    res.writeHead(206, {
      "content-type": "video/mp4",
      "accept-ranges": "bytes",
      "content-range": `bytes ${start}-${end}/${size}`,
      "content-length": end - start + 1,
    });
  } else {
    res.writeHead(200, { "content-type": "video/mp4", "accept-ranges": "bytes", "content-length": size });
  }
  if (req.method === "HEAD") return res.end();
  createReadStream(path, { start, end }).pipe(res);
}

export async function startServer(opts: ServerOptions = {}): Promise<RunningServer> {
  const stateDir = resolve(opts.stateDir ?? defaultStateDir());
  const webDir = opts.webDir ?? fileURLToPath(new URL("../dist", import.meta.url));
  /** 校验值 → 本机文件路径（只在本次服务运行期间有效）。 */
  const videos = new Map<string, string>();
  const infos = new Map<string, VideoInfo>();
  const drafts = new DraftStore(stateDir);

  async function openPath(path: string): Promise<VideoInfo> {
    if (!existsSync(path) || !statSync(path).isFile()) throw new MediaError("file_not_found", `找不到文件：${path}`, 404);
    const info = await inspectVideo(path);
    videos.set(info.sha256, path);
    infos.set(info.sha256, info);
    return info;
  }

  const server = createServer(async (req, res) => {
    try {
      const url = new URL(req.url ?? "/", "http://localhost");
      const path = url.pathname;
      if (path === "/api/health") return sendJson(res, 200, { ok: true });
      if (req.method === "POST" && path === "/api/videos/open") {
        const body = await readJson(req);
        if (typeof body.path !== "string" || !body.path) throw new MediaError("bad_request", "缺少 path", 400);
        return sendJson(res, 200, await openPath(resolve(body.path)));
      }
      if (req.method === "POST" && path === "/api/videos/upload") {
        const dir = join(stateDir, "uploads");
        mkdirSync(dir, { recursive: true });
        const name = basename(url.searchParams.get("name") ?? "video.mp4").replace(/[^\w.\-\u4e00-\u9fff]/g, "_");
        const tmp = join(dir, `${Date.now()}-${Math.random().toString(36).slice(2)}.part`);
        await pipeline(req, createWriteStream(tmp));
        const final = tmp.replace(/\.part$/, `-${name}`);
        renameSync(tmp, final);
        return sendJson(res, 200, await openPath(final));
      }
      const m = /^\/api\/videos\/([0-9a-f]{64})\/stream$/.exec(path);
      if (m && (req.method === "GET" || req.method === "HEAD")) {
        const file = videos.get(m[1]);
        if (!file) throw new MediaError("unknown_video", "这个版本还没有打开过", 404);
        return streamVideo(req, res, file);
      }
      const d = /^\/api\/videos\/([0-9a-f]{64})\/draft(?:\/annotations(?:\/([\w-]+))?)?$/.exec(path);
      if (d) {
        const [, sha, id] = d;
        const isCollection = path.endsWith("/annotations");
        if (req.method === "GET" && path.endsWith("/draft")) return sendJson(res, 200, drafts.get(sha, infos.get(sha)));
        if (req.method === "POST" && isCollection) return sendJson(res, 201, drafts.create(sha, infos.get(sha), await readJson(req)));
        if (req.method === "PATCH" && id) return sendJson(res, 200, drafts.update(sha, id, await readJson(req)));
        if (req.method === "DELETE" && id) {
          drafts.remove(sha, id);
          res.writeHead(204);
          return res.end();
        }
      }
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
      if (e instanceof MediaError) return sendJson(res, e.status, { error: { code: e.code, message: e.message } });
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
