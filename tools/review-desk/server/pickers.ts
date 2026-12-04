import { execFile } from "node:child_process";
import { MediaError } from "./media.ts";

/**
 * 文件选择出口：让主编在本机选一个 MP4，返回它的绝对路径；取消返回 null。
 * 可替换：测试和默认启动用没有对话框的（FakeFilePicker / 默认不可用），
 * 只有 `npm start`（server/main.ts）才传真实的 macOS 原生对话框（osascriptFilePicker）。
 */
export interface FilePicker {
  pick(): Promise<string | null>;
}

/** 假出口：返回事先给定的路径（或 null 表示取消，或抛错）。绝不弹窗。 */
export class FakeFilePicker implements FilePicker {
  next: string | null | Error = null;
  calls = 0;
  /** 非 0：pick 等这么多毫秒再返回（模拟主编还没选完）。 */
  delayMs = 0;
  async pick(): Promise<string | null> {
    this.calls++;
    if (this.delayMs) await new Promise((r) => setTimeout(r, this.delayMs));
    if (this.next instanceof Error) throw this.next;
    return this.next;
  }
}

/** startServer 没有传文件选择出口时用：明确说明不可用，不会去弹窗。 */
export const unavailablePicker: FilePicker = {
  async pick() {
    throw new MediaError("picker_unavailable", "这次启动没有文件选择对话框，请粘贴 MP4 的绝对路径", 501);
  },
};

type Runner = (file: string, args: string[], opts: { timeout: number }) => Promise<{ stdout: string }>;
const defaultRun: Runner = (file, args, opts) =>
  new Promise((ok, fail) => execFile(file, args, { ...opts, encoding: "utf8" }, (err, stdout, stderr) => (err ? fail(Object.assign(err, { stderr })) : ok({ stdout }))));

const SCRIPT = [
  "tell current application to activate",
  'POSIX path of (choose file with prompt "选择要审的成片（MP4）" of type {"public.mpeg-4"})',
];

/** 真实出口：由本机服务调起 macOS 原生文件选择对话框（osascript）。只在 macOS 上可用。 */
export function osascriptFilePicker(opts: { run?: Runner; platform?: string; timeoutMs?: number } = {}): FilePicker {
  const run = opts.run ?? defaultRun;
  const platform = opts.platform ?? process.platform;
  return {
    async pick() {
      if (platform !== "darwin") throw new MediaError("picker_unavailable", "只有 macOS 能弹出文件选择对话框，请粘贴 MP4 的绝对路径", 501);
      try {
        const { stdout } = await run("osascript", SCRIPT.flatMap((l) => ["-e", l]), { timeout: opts.timeoutMs ?? 10 * 60_000 });
        const path = stdout.trim();
        return path || null;
      } catch (e) {
        const err = e as Error & { stderr?: string; code?: string | number };
        if (/-128|User canceled/i.test(err.stderr ?? "")) return null; // 主编点了取消
        if (err.code === "ENOENT") throw new MediaError("picker_unavailable", "找不到 osascript，请粘贴 MP4 的绝对路径", 501);
        throw new MediaError("picker_failed", `文件选择对话框出错：${(err.stderr ?? "").trim() || err.message}`, 500);
      }
    },
  };
}
