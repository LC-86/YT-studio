import { spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { copyFileSync, cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { isAbsolute, join, relative, resolve, sep } from "node:path";
import { applyChanges, mismatches } from "./captions.ts";
import { preimageMismatch, readWords, type PendingEdit } from "./edits.ts";
import { MediaError } from "./media.ts";

/**
 * 改后预览：把数据目录拷一份、套上待写改动，只渲改过的那一句，出一个小 MP4。
 * 渲染命令写在登记检出根的 .review-desk.json（进 Git，按 argv 执行、不过 shell），不接受网页或登记请求给的命令。
 * 预览不动待审版本的视频，也不写仓库。
 */

/**
 * 预览出口：运行渲染命令。可替换：测试和默认启动用假的（FakePreviewOutlet），只有 `npm start` 才用真实的
 * （execPreviewOutlet）。
 */
export interface PreviewOutlet {
  /** 成功返回；启动不了、非零退出都抛错。signal 触发时必须终止整个渲染（含子进程）并抛错。 */
  run(args: { argv: string[]; cwd: string; out: string; signal: AbortSignal; onOutput: (line: string) => void }): Promise<void>;
}

/** 真实出口：按 argv 起子进程（不过 shell）。单独一个进程组，超时或关服务时连渲染器子进程一起结束。 */
export function execPreviewOutlet(): PreviewOutlet {
  return {
    run({ argv, cwd, signal, onOutput }) {
      return new Promise<void>((ok, fail) => {
        const child = spawn(argv[0], argv.slice(1), { cwd, detached: true, stdio: ["ignore", "pipe", "pipe"] });
        let tail = "";
        const read = (chunk: Buffer) => {
          const text = chunk.toString("utf8");
          tail = (tail + text).slice(-2000);
          const line = text.split(/[\r\n]+/).filter((l) => l.trim()).at(-1);
          if (line) onOutput(line.trim().slice(0, 200));
        };
        child.stdout.on("data", read);
        child.stderr.on("data", read);
        const kill = () => {
          try {
            if (child.pid) process.kill(-child.pid, "SIGKILL");
          } catch {
            // 已经退出
          }
        };
        signal.addEventListener("abort", kill, { once: true });
        if (signal.aborted) kill();
        child.on("error", (e) => fail(new Error(`渲染命令启动不了（${argv[0]}）：${e.message}`)));
        // 命令退出后它起的后台进程可能还占着输出管道：不为它们一直等下去
        child.on("exit", () => setTimeout(() => (child.stdout.destroy(), child.stderr.destroy()), 500).unref());
        child.on("close", (code, sig) => {
          signal.removeEventListener("abort", kill);
          if (code === 0) ok();
          else fail(new Error(`渲染命令失败（${sig ?? `退出码 ${code}`}）：${tail.trim().slice(-800)}`));
        });
      });
    },
  };
}

/** 假出口：记下要跑的命令；把现成的小视频拷到输出位置。可模拟失败和卡住。 */
export class FakePreviewOutlet implements PreviewOutlet {
  runs: { argv: string[]; cwd: string; out: string }[] = [];
  /** 接下来的 N 次失败。 */
  failNext = 0;
  /** 不返回，直到 release() 或 signal 触发。 */
  hang = false;
  private waiting: (() => void)[] = [];
  constructor(private sample: string | null = null) {}

  release() {
    this.waiting.splice(0).forEach((f) => f());
  }

  async run({ argv, cwd, out, signal, onOutput }: Parameters<PreviewOutlet["run"]>[0]) {
    this.runs.push({ argv, cwd, out });
    onOutput("假出口正在渲染");
    if (this.hang)
      await new Promise<void>((ok, fail) => {
        this.waiting.push(ok);
        signal.addEventListener("abort", () => fail(new Error("被终止")), { once: true });
      });
    if (this.failNext > 0) {
      this.failNext--;
      throw new Error("模拟的渲染失败");
    }
    if (!this.sample) throw new Error("没有配置真实的预览出口（假出口）");
    copyFileSync(this.sample, out);
  }
}

export const DEFAULT_PREVIEW_DIR = "/Volumes/MySSD/80-Runtime/tmp/review-desk-preview";
export const PREVIEW_TIMEOUT_MS = 15 * 60_000;
const KEEP = 5;
const NOT_CONFIGURED = "这个仓库没有配置预览命令";

interface Config {
  cwd: string;
  argv: string[];
  padFrames: number;
}

const unavailable = (why: string) => new MediaError("preview_unavailable", why, 409);

/** 读登记检出根的 .review-desk.json。 */
function readConfig(repoPath: string): Config {
  const file = join(repoPath, ".review-desk.json");
  if (!existsSync(file)) throw unavailable(NOT_CONFIGURED);
  let preview: unknown;
  try {
    preview = (JSON.parse(readFileSync(file, "utf8")) as { preview?: unknown }).preview;
  } catch {
    throw unavailable(`.review-desk.json 不是有效的 JSON：${file}`);
  }
  if (!preview) throw unavailable(NOT_CONFIGURED);
  const { cwd = ".", argv, padFrames = 30 } = preview as Record<string, unknown>;
  if (!Array.isArray(argv) || argv.length === 0 || !argv.every((a) => typeof a === "string")) throw unavailable(".review-desk.json 的 preview.argv 必须是非空的字符串数组");
  if (typeof padFrames !== "number" || !Number.isInteger(padFrames) || padFrames < 0) throw unavailable(".review-desk.json 的 preview.padFrames 必须是非负整数");
  const rel = typeof cwd === "string" ? relative(repoPath, resolve(repoPath, cwd)) : "..";
  if (isAbsolute(rel) || rel.split(sep)[0] === "..") throw unavailable(".review-desk.json 的 preview.cwd 必须是仓库里的目录");
  return { cwd: resolve(repoPath, cwd as string), argv: argv as string[], padFrames };
}

/** 占位符只做字面替换：{dataDir} {fromFrame} {toFrame} {out} {env:名字}。 */
function substitute(argv: string[], values: Record<string, string>): string[] {
  return argv.map((a) =>
    a.replace(/\{(dataDir|fromFrame|toFrame|out|env:([^{}]+))\}/g, (_, key: string, env?: string) => {
      if (!env) return values[key];
      const v = process.env[env];
      if (!v) throw new Error(`缺环境变量 ${env}：启动审片工作台前先设置它（.review-desk.json 的预览命令要用）`);
      return v;
    }),
  );
}

/** 在 /Volumes 下的目录，那块盘必须真的挂载着：没挂载就报错，不写到内置盘上。 */
function checkMounted(dir: string) {
  const volume = /^\/Volumes\/[^/]+/.exec(dir)?.[0];
  if (!volume) return;
  const st = statSync(volume, { throwIfNoEntry: false });
  if (!st || st.dev === statSync("/Volumes").dev) throw new MediaError("preview_dir_unavailable", `外置盘 ${volume} 没有挂载，预览没有运行（不写内置盘）`, 503);
}

export interface PreviewStatus {
  state: "running" | "done" | "failed";
  message?: string;
  elapsedSeconds: number;
}

interface Job {
  id: string;
  sha: string;
  dir: string;
  out: string;
  state: PreviewStatus["state"];
  message?: string;
  startedAt: number;
  endedAt?: number;
  command?: { argv: string[]; cwd: string };
}

export interface PreviewRequest {
  sha: string;
  repoPath: string;
  dataDir: string;
  edits: readonly PendingEdit[];
  sentenceIndex: unknown;
  /** 待审版本的帧率和总帧数：帧范围按它算、夹在片子范围内。 */
  fps: number;
  frameCount: number;
}

const alive = (pid: number) => {
  try {
    process.kill(pid, 0);
    return true;
  } catch (e) {
    return (e as NodeJS.ErrnoException).code === "EPERM";
  }
};

/** 预览队列：同一时刻只跑一个；等着的只留最新的一个；文件保留最近 5 个。 */
export class Previews {
  private jobs = new Map<string, Job>();
  private running: { job: Job; abort: AbortController; done: Promise<void> } | null = null;
  private waiting: Job | null = null;
  private closed = false;
  private dir: string;

  constructor(
    private outlet: PreviewOutlet,
    dir: string,
    private timeoutMs = PREVIEW_TIMEOUT_MS,
  ) {
    this.dir = resolve(dir);
  }

  /** 服务启动时清空预览目录：只删本工具建的子目录，别的工作台进程正在用的不动。 */
  clear() {
    if (!existsSync(this.dir)) return;
    for (const name of readdirSync(this.dir)) {
      const pid = Number(/^pv-(\d+)-/.exec(name)?.[1]);
      if (pid && (pid === process.pid || !alive(pid))) rmSync(join(this.dir, name), { recursive: true, force: true });
    }
  }

  available(repoPath: string): { available: boolean; reason: string | null } {
    try {
      readConfig(repoPath);
      return { available: true, reason: null };
    } catch (e) {
      if (e instanceof MediaError) return { available: false, reason: e.message };
      throw e;
    }
  }

  request(r: PreviewRequest): string {
    const config = readConfig(r.repoPath);
    const { text, sentences } = readWords(r.dataDir);
    const index = r.sentenceIndex;
    if (typeof index !== "number" || !Number.isInteger(index) || !sentences[index]) throw new MediaError("bad_request", "sentenceIndex 必须是字幕里某一句的下标", 400);
    const wrong = mismatches(sentences, r.edits);
    if (wrong.length > 0) throw preimageMismatch(wrong, `有 ${wrong.length} 处直接改动的改前值和文件对不上（文件在别处被改过），没有预览`);
    const patched = applyChanges(text, r.edits);
    const from = Math.max(0, Math.floor(sentences[index].start * r.fps) - config.padFrames);
    const to = Math.min(r.frameCount - 1, Math.ceil(sentences[index].end * r.fps) + config.padFrames);
    if (from > to) throw new MediaError("bad_request", "这一句不在待审视频的时间范围里", 400);

    checkMounted(this.dir);
    const id = `pv-${process.pid}-${randomUUID()}`;
    const dir = join(this.dir, id);
    const dataDir = join(dir, "data");
    mkdirSync(dir, { recursive: true });
    cpSync(r.dataDir, dataDir, { recursive: true, dereference: true });
    rmSync(join(dataDir, "words.json"), { force: true }); // 拷来的万一是链接，也不能顺着链接写到原件上
    writeFileSync(join(dataDir, "words.json"), patched);

    const job: Job = { id, sha: r.sha, dir, out: join(dir, "preview.mp4"), state: "running", startedAt: Date.now() };
    this.jobs.set(id, job);
    try {
      job.command = { cwd: config.cwd, argv: substitute(config.argv, { dataDir, fromFrame: String(from), toFrame: String(to), out: job.out }) };
    } catch (e) {
      this.finish(job, "failed", (e as Error).message);
      return id;
    }
    if (this.waiting) this.finish(this.waiting, "failed", "换成了后点的预览，这一个没有渲染");
    this.waiting = job;
    job.message = "排队中：等前一个预览渲完";
    this.next();
    return id;
  }

  private get(sha: string, id: string): Job {
    const job = this.jobs.get(id);
    if (!job || job.sha !== sha) throw new MediaError("preview_not_found", "没有这个预览（服务重启过，或已被清理）。请再点一次预览", 404);
    return job;
  }

  status(sha: string, id: string): PreviewStatus {
    const j = this.get(sha, id);
    return { state: j.state, ...(j.message ? { message: j.message } : {}), elapsedSeconds: Math.floor(((j.endedAt ?? Date.now()) - j.startedAt) / 1000) };
  }

  file(sha: string, id: string): string {
    const j = this.get(sha, id);
    if (j.state !== "done") throw new MediaError("preview_not_ready", "这个预览还没有渲好", 409);
    return j.out;
  }

  async close() {
    this.closed = true;
    this.waiting = null;
    this.running?.abort.abort();
    await this.running?.done;
  }

  private next() {
    if (this.running || !this.waiting || this.closed) return;
    const job = this.waiting;
    this.waiting = null;
    const abort = new AbortController();
    job.message = undefined;
    const done = this.render(job, abort).then(() => {
      this.running = null;
      this.next();
    });
    this.running = { job, abort, done };
  }

  private async render(job: Job, abort: AbortController) {
    let timedOut = false;
    const timer = setTimeout(() => {
      timedOut = true;
      abort.abort();
    }, this.timeoutMs);
    try {
      await this.outlet.run({ ...job.command!, out: job.out, signal: abort.signal, onOutput: (line) => (job.message = line) });
      if (!existsSync(job.out)) throw new Error("渲染命令结束了，但没有生成视频文件");
      this.finish(job, "done");
    } catch (e) {
      this.finish(job, "failed", timedOut ? `渲染超时（超过 ${Math.round(this.timeoutMs / 60_000)} 分钟），已终止` : (e as Error).message);
    } finally {
      clearTimeout(timer);
    }
  }

  private finish(job: Job, state: "done" | "failed", message?: string) {
    job.state = state;
    job.message = message;
    job.endedAt = Date.now();
    rmSync(join(job.dir, "data"), { recursive: true, force: true });
    // Map 按建立顺序：删掉最早的已结束预览，只留最近 5 个
    const finished = [...this.jobs.values()].filter((j) => j.state !== "running");
    for (const old of finished.slice(0, Math.max(0, finished.length - KEEP))) {
      rmSync(old.dir, { recursive: true, force: true });
      this.jobs.delete(old.id);
    }
  }
}
