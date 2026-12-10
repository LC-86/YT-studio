// 向本机整片渲染排队工具（仓库 tools/render-queue）要位置：启动一个持锁子进程，只经标准输入输出对话。
// 本进程结束或崩溃时管道断开，子进程退出，锁随之释放。什么算整片（帧数门槛）只在工具里定义。
import {spawn, spawnSync} from "node:child_process";
import {accessSync, constants} from "node:fs";
import path from "node:path";
import {createInterface} from "node:readline";

const ROOT = path.resolve(import.meta.dirname, "../..");

const tool = () => process.env.RENDER_QUEUE_BIN || path.resolve(ROOT, "../../../tools/render-queue/render-queue");

/** 排队工具不可执行时返回原因 */
export const queueToolProblem = (): string | undefined => {
  try {
    accessSync(tool(), constants.X_OK);
    return undefined;
  } catch {
    return `排队工具不可用，未渲染：${tool()}`;
  }
};

export type QueueSlot = {
  /** 整片轮到后队列给的并发数；短段不排队，为 null */
  concurrency: number | null;
  progress: (percent: number) => void;
  /** 回报这次渲染的退出码（0 完成，非 0 失败）并放开位置；等持锁进程退出后返回 */
  release: (code: number) => Promise<void>;
};

const quote = (arg: string) => `'${arg.replaceAll("'", `'\\''`)}'`;

/** 登记在队列里的原命令：重启后 render-queue rerun 照它重跑，所以写成不经 npm 也能执行的形式 */
const originalCommand = () => [path.join(ROOT, "node_modules/.bin/tsx"), ...process.argv.slice(1)].map(quote).join(" ");

/** 进程一开始渲染工作就登记「准备中」：取小炸、打包可能十几分钟，这段时间不该被当成队列外渲染挡住队首。不占位置。 */
export const announcePreparing = (out: string, log: (line: string) => void): void => {
  const r = spawnSync(tool(), ["prepare", `--label=${path.basename(out)}`, `--cwd=${process.cwd()}`], {encoding: "utf8"});
  if (r.status !== 0) log(`「准备中」没登记上（不影响出片）：${r.error?.message ?? r.stderr}`);
};

/** 停帧探针没通过：记进队列日志 */
export const recordStall = (r: {out: string; verdict: string; frames: number}, log: (line: string) => void): void => {
  const res = spawnSync(tool(), ["stalled", `--out=${r.out}`, `--verdict=${r.verdict}`, `--frames=${r.frames}`, `--cwd=${process.cwd()}`], {encoding: "utf8"});
  if (res.status !== 0) log(`停帧没记进队列日志：${res.error?.message ?? res.stderr}`);
};

export const requestSlot = async (
  req: {frames: number; out: string},
  log: (line: string) => void,
): Promise<{ok: true; slot: QueueSlot} | {ok: false; message: string}> => {
  const child = spawn(
    tool(),
    [
      "hold",
      `--label=${path.basename(req.out)}`,
      `--out=${req.out}`,
      `--frames=${req.frames}`,
      `--cwd=${process.cwd()}`,
      `--cmd=${originalCommand()}`,
    ],
    {stdio: ["pipe", "pipe", "pipe"]},
  );
  const errors: string[] = [];
  createInterface({input: child.stderr}).on("line", (line) => {
    errors.push(line);
    log(line);
  });
  child.stdin.on("error", () => {}); // 持锁进程先退出时写进度会 EPIPE
  const closed = new Promise<string>((resolve) => {
    child.once("error", (err) => resolve(err.message));
    child.once("close", (code) => resolve(`退出码 ${code}`));
  });
  const reply = new Promise<string>((resolve) => createInterface({input: child.stdout}).once("line", resolve));
  const first = await Promise.race([reply, closed.then(() => "")]);

  const granted = /^GRANTED \S+ (\d+)$/.exec(first);
  if (!granted && first !== "LIGHT") {
    child.stdin.end();
    const why = await closed;
    return {ok: false, message: `排队工具不可用或拒绝排队，未渲染（${why}）：\n${errors.join("\n")}`};
  }
  return {
    ok: true,
    slot: {
      concurrency: granted ? Number(granted[1]) : null,
      progress: (percent) => {
        if (granted) child.stdin.write(`progress ${percent}\n`);
      },
      release: async (code) => {
        child.stdin.end(granted ? (code === 0 ? "done\n" : `failed ${code}\n`) : "");
        await closed;
      },
    },
  };
};
