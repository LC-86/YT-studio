import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { execTaskHook, ghCommentOutlet } from "./outlets.ts";
import { osascriptFilePicker } from "./pickers.ts";
import { DEFAULT_PREVIEW_DIR, execPreviewOutlet } from "./preview.ts";
import { defaultStateDir, startServer } from "./app.ts";

const root = fileURLToPath(new URL("..", import.meta.url));
const args = process.argv.slice(2);
const noOpen = args.includes("--no-open") || process.env.REVIEW_DESK_NO_OPEN === "1";
const portArg = args.find((a) => a.startsWith("--port="))?.slice(7) ?? process.env.REVIEW_DESK_PORT;

// 第一次启动、或网页源码比构建产物新时，先构建网页
if (!existsSync(`${root}dist/index.html`)) {
  console.log("首次启动，正在构建网页…");
  await new Promise<void>((ok, fail) =>
    spawn("npx", ["vite", "build"], { cwd: root, stdio: "inherit" }).on("exit", (c) => (c === 0 ? ok() : fail(new Error("网页构建失败")))),
  );
}

const hookPath = process.env.REVIEW_DESK_TASK_HOOK;
let server;
try {
  server = await startServer({ port: Number(portArg ?? 5174), stateDir: defaultStateDir(), commentOutlet: ghCommentOutlet(), filePicker: osascriptFilePicker(), taskHook: hookPath ? execTaskHook(hookPath) : null, previewOutlet: execPreviewOutlet(), previewDir: process.env.REVIEW_DESK_PREVIEW_DIR ?? DEFAULT_PREVIEW_DIR });
} catch (e) {
  // 状态目录已被另一个工作台占用、端口被占等：打印原因，非零退出（没有改动任何状态）
  console.error((e as Error).message);
  process.exit(1);
}
// Ctrl-C / 被终止时正常关闭，释放状态目录锁（崩溃留下的陈旧锁下次启动会自动接管）
for (const sig of ["SIGINT", "SIGTERM"] as const) process.on(sig, () => void server.close().then(() => process.exit(0)));
console.log(`审片工作台已启动：${server.url}`);
if (hookPath) console.log(`任务钩子：${hookPath}`);
if (!noOpen) spawn(process.platform === "darwin" ? "open" : "xdg-open", [server.url], { stdio: "ignore", detached: true }).unref();
