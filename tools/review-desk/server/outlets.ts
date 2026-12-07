import { execFile } from "node:child_process";
import { isAbsolute } from "node:path";

/**
 * 评论出口：到验收票下发评论，并查询本机 GitHub 登录状态。可替换：
 * 测试和默认启动用假的（FakeCommentOutlet），只有 `npm start` 才用真实的 gh（ghCommentOutlet）。
 * 出口没有“关票”能力：工作台不关闭验收票。
 */
/**
 * 发评论“结果不明”：超时、被终止、连接中断——评论可能已经发出，也可能没有。和“确定没发出”（未登录、命令报错退出）区分开：
 * 前者重试前必须先查，查不到也不能自动再发，要主编确认；后者可以直接重试。
 */
export class CommentOutcomeUnknown extends Error {}

export interface CommentOutlet {
  /**
   * 在 repoPath 这个仓库检出所对应的 GitHub 仓库里，给 #ticket 发一条评论。
   * 确定没发出就抛普通错误；结果不明（超时、被 signal 终止、连接中断）抛 CommentOutcomeUnknown。
   * signal 被触发时必须终止底层发送（真实出口杀掉 gh 子进程），不能让它在后台继续。
   */
  post(args: { repoPath: string; ticket: number; body: string; signal?: AbortSignal }): Promise<void>;
  /** 只读：这张票下有没有正文里带这个标记的评论（重试前用它判断上次的评论是不是其实已经发出了）。 */
  findComment(args: { repoPath: string; ticket: number; marker: string }): Promise<boolean>;
  loginStatus(): Promise<{ loggedIn: boolean; message: string }>;
}

/** 真实出口：调用 `gh`。仓库由登记的检出目录决定（在该目录里运行 gh），不写死仓库名。 */
export function ghCommentOutlet(opts: { bin?: string; timeoutMs?: number } = {}): CommentOutlet {
  const bin = opts.bin ?? "gh";
  const timeout = opts.timeoutMs ?? 30_000;
  const env = { ...process.env, GH_PROMPT_DISABLED: "1", GH_NO_UPDATE_NOTIFIER: "1", NO_COLOR: "1" };
  const run = (args: string[], cwd: string, input?: string, signal?: AbortSignal) =>
    new Promise<{ stdout: string; stderr: string }>((ok, fail) => {
      const child = execFile(bin, args, { cwd, env, timeout, encoding: "utf8", signal }, (err, stdout, stderr) => {
        if (err) fail(Object.assign(err, { stderr }));
        else ok({ stdout, stderr });
      });
      child.stdin?.on("error", () => {});
      child.stdin?.end(input ?? "");
    });
  const loginStatus = async () => {
    try {
      // 只看 github.com 上当前使用的账号：不加这两个参数，gh 会检查本机登记的所有账号和主机，
      // 任何一个失效（如旧账号的令牌过期）就退出 1，发评论用的账号明明正常也被误判为未登录。
      await run(["auth", "status", "--active", "--hostname", "github.com"], process.cwd());
      return { loggedIn: true, message: "已登录 GitHub" };
    } catch (e) {
      const err = e as Error & { stderr?: string; code?: string };
      if (err.code === "ENOENT") return { loggedIn: false, message: "本机没有安装 gh（GitHub CLI），评论不会送达；标注、落盘和 Git 推送不受影响" };
      return { loggedIn: false, message: "本机没有登录 GitHub（运行 gh auth login）。评论不会送达，标注、落盘和 Git 推送不受影响" };
    }
  };
  return {
    async post({ repoPath, ticket, body, signal }) {
      // 只有两种情况算“确定没发出”：gh 可执行文件不存在；发送前的登录检查不通过。都发生在发评论命令启动之前。
      const login = await loginStatus();
      if (!login.loggedIn) throw new Error(`没有发评论：${login.message}`);
      // 发评论命令一旦启动，任何非正常结束（非零退出、被终止、超时、EOF、连接重置）都不能证明远端没有收下，
      // 一律按“结果不明”：重试前先查带标记的评论，查不到也要主编确认才再发。
      try {
        await run(["issue", "comment", String(ticket), "--body-file", "-"], repoPath, body, signal);
      } catch (e) {
        const err = e as Error & { stderr?: string; killed?: boolean; code?: string };
        if (err.code === "ENOENT") throw new Error("找不到 gh 命令（没有安装 GitHub CLI）"); // 发评论命令没能启动
        const why = err.killed || err.name === "AbortError" || err.code === "ABORT_ERR" ? "被终止（超时或取消）" : `退出了：${(err.stderr ?? "").trim() || err.message}`;
        throw new CommentOutcomeUnknown(`gh 发评论${why}。评论有没有发出不确定`);
      }
    },
    async findComment({ repoPath, ticket, marker }) {
      try {
        // {owner}/{repo} 由 gh 按 repoPath 这个检出推断；只读
        const { stdout } = await run(["api", "--paginate", `repos/{owner}/{repo}/issues/${ticket}/comments`, "--jq", ".[].body"], repoPath);
        return stdout.includes(marker);
      } catch (e) {
        const err = e as Error & { stderr?: string; killed?: boolean; code?: string };
        if (err.killed) throw new Error("gh 查询评论超时");
        if (err.code === "ENOENT") throw new Error("找不到 gh 命令（没有安装 GitHub CLI）");
        throw new Error(`gh 查询评论失败：${(err.stderr ?? "").trim() || err.message}`);
      }
    },
    loginStatus,
  };
}

/** 假出口：记录要发的内容，可模拟失败、卡住和未登录。服务默认用它，不会碰真实 GitHub。 */
export class FakeCommentOutlet implements CommentOutlet {
  posts: { repoPath: string; ticket: number; body: string }[] = [];
  /** 发起过的 post 次数（含没成功的）。 */
  postStarts = 0;
  /** 此刻还没结束的 post 数，和历史最大值（断言“同一份意见不会并发发两次”）。 */
  inflight = 0;
  maxInflight = 0;
  /** post 不返回也不理 signal，直到 completeLate() 才完成并产生评论（模拟“超时后才完成”的不守规矩的出口）。 */
  lateComplete = false;
  private late: (() => void)[] = [];
  /** 让所有“迟到”的 post 现在完成（评论出现）。 */
  completeLate() {
    this.late.splice(0).forEach((f) => f());
  }
  /** 调用过的出口方法（用来断言没有做过发评论以外的事，如关票）。 */
  calls: string[] = [];
  /** 接下来的 N 次发评论失败。 */
  failNext = 0;
  /** 发评论永远不返回（模拟卡住）。 */
  hang = false;
  /** 接下来的 N 次发评论：评论其实发出去了，但回执丢失（连接报错）。 */
  loseReceiptNext = 0;
  /** 接下来的 N 次查询评论失败。 */
  findFails = 0;
  loggedIn = true;

  async post(args: { repoPath: string; ticket: number; body: string; signal?: AbortSignal }): Promise<void> {
    this.postStarts++;
    this.inflight++;
    this.maxInflight = Math.max(this.maxInflight, this.inflight);
    try {
      return await this.doPost(args);
    } finally {
      this.inflight--;
    }
  }

  private async doPost(args: { repoPath: string; ticket: number; body: string; signal?: AbortSignal }): Promise<void> {
    if (this.lateComplete) {
      await new Promise<void>((ok) => this.late.push(ok)); // 不理 signal
      this.calls.push("post");
      this.posts.push(args);
      return;
    }
    if (this.hang) {
      // 守规矩的卡住：signal 一触发就终止，没有产生评论
      return new Promise<void>((_, fail) => args.signal?.addEventListener("abort", () => fail(new CommentOutcomeUnknown("发评论被终止（模拟）"))));
    }
    if (!this.loggedIn) throw new Error("未登录 GitHub，无法发评论");
    if (this.failNext > 0) {
      this.failNext--;
      throw new Error("模拟的评论失败");
    }
    this.calls.push("post");
    this.posts.push(args);
    if (this.loseReceiptNext > 0) {
      this.loseReceiptNext--;
      throw new CommentOutcomeUnknown("连接中断：评论已经发出，但没有收到回执（模拟）");
    }
  }
  async findComment(args: { repoPath: string; ticket: number; marker: string }): Promise<boolean> {
    this.calls.push("find");
    if (this.findFails > 0) {
      this.findFails--;
      throw new Error("模拟的查询评论失败");
    }
    return this.posts.some((p) => p.ticket === args.ticket && p.body.includes(args.marker));
  }
  async loginStatus() {
    return this.loggedIn ? { loggedIn: true, message: "已登录 GitHub（假出口）" } : { loggedIn: false, message: "本机没有登录 GitHub（假出口）。评论不会送达，标注、落盘和 Git 推送不受影响" };
  }
}

/**
 * 任务钩子出口：意见送达（推送、评论都成功）后通知返修方。可替换：测试用假的，只有 `npm start` 才按环境变量
 * REVIEW_DESK_TASK_HOOK 运行本机可执行文件。钩子是谁只由启动服务的人决定，不从请求、登记或仓库文件里读。
 */
export interface TaskHook {
  /** 成功返回；启动不了、非零退出、超时都抛错。 */
  run(args: { repoPath: string; recordPath: string; ticket: number; verdict: string }): Promise<void>;
}

/** 真实出口：`<钩子> <记录文件绝对路径> <验收票号> <结论>`，不过 shell，限时 30 秒。 */
export function execTaskHook(bin: string, opts: { timeoutMs?: number } = {}): TaskHook {
  const timeout = opts.timeoutMs ?? 30_000;
  return {
    run({ repoPath, recordPath, ticket, verdict }) {
      if (!isAbsolute(bin)) return Promise.reject(new Error(`REVIEW_DESK_TASK_HOOK 必须是可执行文件的绝对路径：${bin}`));
      return new Promise<void>((ok, fail) => {
        const child = execFile(bin, [recordPath, String(ticket), verdict], { cwd: repoPath, timeout, killSignal: "SIGKILL" }, (err, _stdout, stderr) => {
          if (!err) return ok();
          const why = err.killed ? `超时（超过 ${timeout / 1000} 秒）` : stderr.trim().slice(-500) || err.message;
          fail(new Error(`任务钩子失败：${why}`));
        });
        child.stdin?.on("error", () => {});
        child.stdin?.end();
        // 钩子退出后它起的后台进程可能还占着输出管道：不为它们一直等下去
        child.on("exit", () => setTimeout(() => (child.stdout?.destroy(), child.stderr?.destroy()), 500).unref());
      });
    },
  };
}

/** 假钩子：记下被调用的参数，可模拟失败。 */
export class FakeTaskHook implements TaskHook {
  runs: { repoPath: string; recordPath: string; ticket: number; verdict: string }[] = [];
  /** 接下来的 N 次失败。 */
  failNext = 0;
  async run(args: { repoPath: string; recordPath: string; ticket: number; verdict: string }): Promise<void> {
    this.runs.push(args);
    if (this.failNext > 0) {
      this.failNext--;
      throw new Error("模拟的钩子失败");
    }
  }
}
