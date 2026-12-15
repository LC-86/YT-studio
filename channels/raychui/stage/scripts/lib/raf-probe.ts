// 开渲前的停帧探针：用渲染要用的同一个浏览器开一页空白页，数 requestAnimationFrame 帧数。
// 2026-12-10 本机两次出现所有 headless-shell 一帧不发（定时器照走），渲染干等超时、反复拉浏览器；原因不明，重启才好。
// 只起一次、不重试；结束时只杀本次起的这一组进程。
import {spawn, spawnSync} from "node:child_process";
import {mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import type {Readable, Writable} from "node:stream";
import {setTimeout as sleep} from "node:timers/promises";
import type {ChromeMode} from "@remotion/renderer";
import {remotionBrowserOptions} from "./browser-options";

export const PROBE_COMMAND = "(cd channels/raychui/stage && npm run raf-probe)";

const MIN_FRAMES = 10;
const WINDOW_MS = 2000;
/** 重启后第一次启动很慢，短了会把冷启动当成故障 */
const CDP_TIMEOUT_MS = 30_000;

export type ProbeResult = {verdict: "PASS" | "STALLED" | "ERROR"; frames: number; seconds: number; error?: string};

/** RAYCHUI_RAF_BROWSER 换掉浏览器（测试用）；否则取 Remotion 渲染要用的那个 */
export const browserPath = async (chromeMode: ChromeMode): Promise<string> => {
  if (process.env.RAYCHUI_RAF_BROWSER) return process.env.RAYCHUI_RAF_BROWSER;
  const {ensureBrowser} = await import("@remotion/renderer");
  const got = await ensureBrowser(remotionBrowserOptions(chromeMode));
  if (!("path" in got)) throw new Error(`找不到渲染用的浏览器（${got.type}）`);
  return got.path;
};

export const probeRaf = async (chromeMode: ChromeMode = "headless-shell"): Promise<ProbeResult> => {
  const start = Date.now();
  const done = (verdict: ProbeResult["verdict"], frames: number, error?: string): ProbeResult => ({
    verdict, frames, seconds: (Date.now() - start) / 1000, ...(error ? {error} : {}),
  });
  let executable: string;
  try {
    executable = await browserPath(chromeMode);
  } catch (error) {
    return done("ERROR", 0, (error as Error).message);
  }

  const profile = mkdtempSync(path.join(tmpdir(), "raf-probe-"));
  // detached：浏览器和它的 GPU、渲染子进程自成一个进程组，收尾时整组杀掉，不留孤儿、不碰别人的浏览器
  const child = spawn(
    executable,
    [
      chromeMode === "headless-shell" ? "--headless=old" : "--headless=new",
      "--disable-features=UseCVDisplayLink,UseDisplayLinkBeginFrameSource",
      "--disable-gpu", "--disable-gpu-vsync", "--use-mock-keychain",
      "--no-first-run", "--no-default-browser-check", "--remote-debugging-pipe", `--user-data-dir=${profile}`,
    ],
    {detached: true, stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"]},
  );
  const input = child.stdio[3] as Writable;
  const output = child.stdio[4] as Readable;
  input.on("error", () => {});
  output.on("error", () => {});

  type Reply = {id?: number; result?: any; error?: {message: string}};
  const pending = new Map<number, {resolve: (r: Reply) => void; reject: (e: Error) => void}>();
  let broken: Error | undefined;
  const fail = (error: Error) => {
    broken = error;
    for (const p of pending.values()) p.reject(error);
  };
  const exited = new Promise<void>((resolve) => {
    child.once("exit", (code, signal) => {
      fail(new Error(`浏览器提前退出（${signal ?? code}）`));
      resolve();
    });
    child.once("error", (error) => {
      fail(error);
      resolve();
    });
  });

  let buffer = "";
  output.setEncoding("utf8");
  output.on("data", (chunk: string) => {
    buffer += chunk;
    for (let end = buffer.indexOf("\0"); end >= 0; end = buffer.indexOf("\0")) {
      const message = JSON.parse(buffer.slice(0, end)) as Reply;
      buffer = buffer.slice(end + 1);
      if (message.id !== undefined) pending.get(message.id)?.resolve(message);
    }
  });

  let seq = 0;
  const cdp = (method: string, params: object = {}, sessionId?: string): Promise<any> => {
    if (broken) return Promise.reject(broken);
    const id = ++seq;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error(`${method} 超过 ${CDP_TIMEOUT_MS / 1000} 秒没回应`)), CDP_TIMEOUT_MS);
      const settle = () => {
        clearTimeout(timer);
        pending.delete(id);
      };
      pending.set(id, {
        resolve: (reply) => {
          settle();
          if (reply.error) reject(new Error(`${method}: ${reply.error.message}`));
          else resolve(reply.result);
        },
        reject: (error) => {
          settle();
          reject(error);
        },
      });
      input.write(`${JSON.stringify({id, method, params, sessionId})}\0`);
    });
  };

  try {
    const {targetId} = await cdp("Target.createTarget", {url: "about:blank"});
    const {sessionId} = await cdp("Target.attachToTarget", {targetId, flatten: true});
    const evaluate = async (expression: string) =>
      (await cdp("Runtime.evaluate", {expression, returnByValue: true}, sessionId)).result.value;
    // 模拟停帧：页面里不挂帧回调，其余照走
    const loop = process.env.RAYCHUI_RAF_SIMULATE === "stalled" ? "" : "requestAnimationFrame(f)";
    await evaluate(`window.frames_ = 0; (function f() { ${loop}; window.frames_++; })(); window.frames_ = 0;`);
    const end = Date.now() + WINDOW_MS;
    let frames = 0;
    while (frames < MIN_FRAMES && Date.now() < end) {
      await sleep(100);
      frames = await evaluate("window.frames_");
    }
    return done(frames >= MIN_FRAMES ? "PASS" : "STALLED", frames);
  } catch (error) {
    return done("ERROR", 0, (error as Error).message);
  } finally {
    input.write(`${JSON.stringify({id: ++seq, method: "Browser.close"})}\0`);
    await Promise.race([exited, sleep(750)]);
    if (child.pid) {
      try {
        process.kill(-child.pid, "SIGKILL");
      } catch {} // 整组都已退出
    }
    await Promise.race([exited, sleep(2000)]);
    rmSync(profile, {recursive: true, force: true, maxRetries: 5, retryDelay: 100});
  }
};

/** 没通过时给人看的话；通过返回 undefined */
export const probeProblem = (r: ProbeResult): string | undefined => {
  if (r.verdict === "PASS") return undefined;
  if (process.platform === "darwin" && r.verdict === "STALLED" && r.frames === 0) {
    const query = spawnSync("/usr/bin/osascript", ["-l", "JavaScript", "-e",
      'ObjC.import("CoreGraphics"); $.CGDisplayIsAsleep($.CGMainDisplayID())'],
      {encoding: "utf8", timeout: 2000});
    const value = query.status === 0 ? query.stdout.trim() : "";
    const state = value === "1" ? "已息屏" : value === "0" ? "已亮屏" : "未知";
    return `本机渲染浏览器停帧（rAF 0 帧），主显示器状态：${state}。若本机处于息屏/锁屏，CVDisplayLink 会暂停导致 rAF 0 帧，请亮屏或配合 caffeinate 重试。探针：${PROBE_COMMAND}`;
  }
  const what = r.verdict === "STALLED" ? `停帧（rAF ${r.frames} 帧）` : `起不来（${r.error}）`;
  return `本机渲染浏览器${what}，需要重启电脑后再渲；探针：${PROBE_COMMAND}`;
};
