import { createReadStream, existsSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { extname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { ReviewContexts } from "./contexts.ts";
import { Delivery, GithubStatus } from "./delivery.ts";
import { FakeCommentOutlet, type CommentOutlet, type TaskHook } from "./outlets.ts";
import { unavailablePicker, type FilePicker } from "./pickers.ts";
import { FakePreviewOutlet, Previews, type PreviewOutlet } from "./preview.ts";
import { DraftStore } from "./drafts.ts";
import { Editors } from "./editors.ts";
import { frameContext } from "./frame-context.ts";
import { guardRequest } from "./guard.ts";
import { acquireStateLock, type StateLock } from "./lock.ts";
import { sendError, sendJson } from "./http.ts";
import { MediaError } from "./media.ts";
import { Transcripts } from "./transcripts.ts";
import { VideoRegistry } from "./registry.ts";
import { RegistrationStore, type Registration } from "./registrations.ts";
import { Submissions } from "./submissions.ts";
import type { Ctx, Route } from "./routes/context.ts";
import { deliveryRoutes } from "./routes/deliveries.ts";
import { draftRoutes } from "./routes/drafts.ts";
import { editRoutes } from "./routes/edits.ts";
import { previewRoutes } from "./routes/previews.ts";
import { recheckRoutes } from "./routes/recheck.ts";
import { registrationRoutes } from "./routes/registrations.ts";
import { reviewRoutes } from "./routes/reviews.ts";
import { transcriptRoutes } from "./routes/transcripts.ts";
import { videoRoutes } from "./routes/videos.ts";

export interface ServerOptions {
  /** 本机状态的固定位置：草稿、登记、送达状态、截图等。 */
  stateDir?: string;
  port?: number;
  host?: string;
  /** 已构建网页的目录。 */
  webDir?: string;
  /** 评论出口。缺省是假的（不碰真实 GitHub）；只有 `npm start` 传真实的 gh 出口。 */
  commentOutlet?: CommentOutlet;
  /** 文件选择出口。缺省没有对话框（不会弹窗）；只有 `npm start` 传真实的 macOS 原生对话框。 */
  filePicker?: FilePicker;
  /** 任务钩子出口：送达两步都成功后运行。缺省没有钩子（记为已跳过）；只有 `npm start` 按 REVIEW_DESK_TASK_HOOK 传真实的。 */
  taskHook?: TaskHook | null;
  /** 预览出口：运行改后预览的渲染命令。缺省是假的（不起渲染）；只有 `npm start` 传真实的。 */
  previewOutlet?: PreviewOutlet;
  /** 预览文件放哪。缺省在状态目录里；`npm start` 传外置盘上的目录。 */
  previewDir?: string;
  /** 一次预览的时限（毫秒）。 */
  previewTimeoutMs?: number;
  /** 送达每一步的时限（毫秒）。 */
  deliveryTimeoutMs?: number;
  /** 故障注入（只给测试）：记录落盘后的每个后续步骤开始前调用，抛错就中断，相当于进程在这一步退出。 */
  crashPoint?: (step: string) => void | Promise<void>;
}

export interface RunningServer {
  url: string;
  close(): Promise<void>;
}

export function defaultStateDir(): string {
  if (process.env.REVIEW_DESK_STATE_DIR) return process.env.REVIEW_DESK_STATE_DIR;
  const volume = "/Volumes/MySSD";
  const mount = statSync(volume, { throwIfNoEntry: false });
  if (!mount?.isDirectory() || mount.dev === statSync("/Volumes").dev)
    throw new Error("MySSD 未挂载，无法打开审片工作台状态目录");
  return join(volume, "80-Runtime/review-desk");
}

const MIME: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml",
  ".json": "application/json",
};

export async function startServer(opts: ServerOptions = {}): Promise<RunningServer> {
  const stateDir = resolve(opts.stateDir ?? defaultStateDir());
  const lock = await acquireStateLock(stateDir); // 第一件事：独占状态目录（在任何恢复、清理、监听之前）；被占用就在这里抛错
  try {
    return await start(opts, stateDir, lock);
  } catch (e) {
    lock.release(); // 启动中途失败（如端口被占）也要释放
    throw e;
  }
}

async function start(opts: ServerOptions, stateDir: string, lock: StateLock): Promise<RunningServer> {
  const webDir = opts.webDir ?? fileURLToPath(new URL("../dist", import.meta.url));
  const videos = new VideoRegistry();
  const registrations = new RegistrationStore(stateDir);
  const contexts = new ReviewContexts(stateDir);
  const editors = new Editors(stateDir);
  const transcripts = new Transcripts(stateDir);
  const drafts = new DraftStore(stateDir, (sha, seconds) => transcripts.sentenceTextAt(sha, seconds), {
    resolveContext: (contextId, sha) => ctx.resolveContext(contextId, sha), // ctx 在下面；只在处理请求时调用
    checkEditor: (sha, contextId) => editors.check(sha, contextId),
  });
  const commentOutlet = opts.commentOutlet ?? new FakeCommentOutlet();
  const github = new GithubStatus(commentOutlet);
  void github.check(); // 启动时检查一次本机 GitHub 登录状态
  const delivery = new Delivery({ stateDir, outlet: commentOutlet, timeoutMs: opts.deliveryTimeoutMs, hook: opts.taskHook });
  const submissions = new Submissions({ stateDir, drafts, registrations, delivery, verifyVideo: (p, sha) => videos.verify(p, sha), crashPoint: opts.crashPoint });
  await submissions.recoverAll(); // 上次进程在记录落盘后、后续步骤做完前退出的，启动时补做
  const previews = new Previews(opts.previewOutlet ?? new FakePreviewOutlet(), opts.previewDir ?? join(stateDir, "previews"), opts.previewTimeoutMs);
  const ctx: Ctx = {
    stateDir,
    submissions,
    editors,
    previews,
    filePicker: opts.filePicker ?? unavailablePicker,
    delivery,
    github,
    videos,
    drafts,
    transcripts,
    registrations,
    editingRegistrationId(sha) {
      return contexts.get(editors.holder(sha))?.registrationId ?? null;
    },
    frameContextOf(registrationId, fps) {
      const index = registrationId ? registrations.contextIndex(registrationId) : null;
      // 取起点帧画面中点的时刻，和口播句子同一个口径
      return (a) => (index ? frameContext(index, (a.startFrame + 0.5) / fps, a.rect) : null);
    },
    firstOpenedAt(registrationId, sha) {
      return contexts.firstOpenedAt(registrationId, sha, registrations.lastSubmittedAt(registrationId));
    },
    async openManual(path, transcriptPath) {
      const info = await videos.open(path);
      transcripts.set(info.sha256, transcriptPath); // 以这次打开的选择为准：没指定就没有时间表，不沿用旧路径
      const context = contexts.create({ sha256: info.sha256, kind: "manual", registrationId: null, videoPath: path });
      ctx.takeEdit(context.id, info.sha256);
      return { ...info, contextId: context.id };
    },
    async openRegistered(reg) {
      if (!existsSync(reg.videoPath)) throw new MediaError("file_not_found", `找不到视频文件：${reg.videoPath}`, 404);
      const info = await videos.open(reg.videoPath);
      if (info.sha256 !== reg.sha256) {
        throw new MediaError("video_changed", `视频文件的内容和登记时不一样（校验值对不上）：${reg.videoPath}。请让 Agent 重新登记`, 409);
      }
      // 以登记为准：登记带了逐词时间表路径就用它（格式由 transcripts 负责），没带就没有时间表
      transcripts.set(info.sha256, reg.wordTimingPath);
      const context = contexts.create({ sha256: info.sha256, kind: "registered", registrationId: reg.id, videoPath: reg.videoPath });
      ctx.takeEdit(context.id, info.sha256);
      return { ...info, contextId: context.id };
    },
    async resolveVideo(sha) {
      const open = videos.get(sha);
      if (open) return open;
      const last = contexts.latestForSha(sha);
      if (!last || !existsSync(last.videoPath)) return undefined;
      try {
        if ((await videos.open(last.videoPath)).sha256 !== sha) return undefined;
      } catch {
        return undefined;
      }
      return videos.get(sha);
    },
    takeEdit(contextId, sha) {
      const { context, registration } = ctx.resolveContext(contextId, sha);
      editors.acquire(sha, context.id);
      // 进入有效的复审：核对不变量（每条“仍有问题”的旧标注必有对应的本期修改带入标注）。手动选片下带入标注可以删改，
      // 所以回到复审（打开或重新取得编辑权）时，被删掉或改了去向的由服务端补回来。
      if (registration?.previousReviewId) drafts.restoreCarried(sha, registration.recheckItems);
    },
    resolveContext(contextId, sha) {
      const reopen = "请重新打开这个视频（手动选片或从待审列表进入）后再提交";
      if (typeof contextId !== "string" || !contextId) throw new MediaError("bad_request", `请求里缺少 contextId（打开视频时返回的审片上下文标识）。${reopen}`, 400);
      const context = contexts.get(contextId);
      if (!context) throw new MediaError("review_context_not_found", `找不到这个审片上下文（可能是服务的状态目录换了）。${reopen}`, 409);
      if (context.sha256 !== sha) throw new MediaError("review_context_mismatch", `这个审片上下文属于另一个版本的视频。${reopen}`, 409);
      let registration: Registration | null = null;
      if (context.kind === "registered") {
        registration = registrations.get(context.registrationId ?? "");
        if (!registration) throw new MediaError("registration_not_found", `这个审片上下文绑定的登记已经没有了。${reopen}`, 409);
      }
      return { context, registration };
    },
  };
  const routes: Route[] = [videoRoutes, registrationRoutes, transcriptRoutes, draftRoutes, editRoutes, previewRoutes, recheckRoutes, reviewRoutes, deliveryRoutes];

  let listenPort = 0; // 监听成功后才知道（端口可以是 0，由系统分配）
  const server = createServer(async (req, res) => {
    try {
      guardRequest(req, listenPort);
      // URL 会折叠 ../ 和 %2e%2e，先拒绝静态试听路径中的转义和点段。
      const raw = (req.url ?? "/").split("?")[0];
      if (raw.includes("/audio-compare/") && /%|\\|\/\.\.?($|\/)/.test(raw))
        throw new MediaError("invalid_audio_path", "非法试听路径", 403);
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
      req.resume(); // 没读完请求体就回错误时，丢掉剩余部分，连接才能继续用
      if (e instanceof MediaError) return sendError(res, e);
      console.error(e);
      sendJson(res, 500, { error: { code: "internal", message: String(e) } });
    }
  });

  await new Promise<void>((ok, fail) => {
    server.once("error", fail); // 端口被占等：抛给调用方（启动失败会释放状态目录锁）
    server.listen(opts.port ?? 0, opts.host ?? "127.0.0.1", ok);
  });
  previews.clear(); // 监听成功（本进程确定在服务了）才清空上次的预览
  const addr = server.address() as { port: number };
  listenPort = addr.port;
  const url = `http://${opts.host ?? "127.0.0.1"}:${addr.port}`;
  lock.setUrl(url);
  return {
    url,
    close: async () => {
      await previews.close(); // 正在渲的预览连子进程一起结束
      await new Promise<void>((ok) => {
        server.closeAllConnections();
        server.close(() => {
          lock.release();
          ok();
        });
      });
    },
  };
}
