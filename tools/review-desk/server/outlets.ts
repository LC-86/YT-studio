import { execFile } from "node:child_process";

/**
 * 评论出口：到验收票下发评论，并查询本机 GitHub 登录状态。可替换：
 * 测试和默认启动用假的（FakeCommentOutlet），只有 `npm start` 才用真实的 gh（ghCommentOutlet）。
 * 出口没有“关票”能力：工作台不关闭验收票。
 */
export interface CommentOutlet {
  /** 在 repoPath 这个仓库检出所对应的 GitHub 仓库里，给 #ticket 发一条评论。失败就抛错。 */
  post(args: { repoPath: string; ticket: number; body: string }): Promise<void>;
  /** 只读：这张票下有没有正文里带这个标记的评论（重试前用它判断上次的评论是不是其实已经发出了）。 */
  findComment(args: { repoPath: string; ticket: number; marker: string }): Promise<boolean>;
  loginStatus(): Promise<{ loggedIn: boolean; message: string }>;
}

/** 真实出口：调用 `gh`。仓库由登记的检出目录决定（在该目录里运行 gh），不写死仓库名。 */
export function ghCommentOutlet(opts: { bin?: string; timeoutMs?: number } = {}): CommentOutlet {
  const bin = opts.bin ?? "gh";
  const timeout = opts.timeoutMs ?? 30_000;
  const env = { ...process.env, GH_PROMPT_DISABLED: "1", GH_NO_UPDATE_NOTIFIER: "1", NO_COLOR: "1" };
  const run = (args: string[], cwd: string, input?: string) =>
    new Promise<{ stdout: string; stderr: string }>((ok, fail) => {
      const child = execFile(bin, args, { cwd, env, timeout, encoding: "utf8" }, (err, stdout, stderr) => {
        if (err) fail(Object.assign(err, { stderr }));
        else ok({ stdout, stderr });
      });
      child.stdin?.on("error", () => {});
      child.stdin?.end(input ?? "");
    });
  return {
    async post({ repoPath, ticket, body }) {
      try {
        await run(["issue", "comment", String(ticket), "--body-file", "-"], repoPath, body);
      } catch (e) {
        const err = e as Error & { stderr?: string; killed?: boolean; code?: string };
        if (err.killed) throw new Error("gh 发评论超时");
        if (err.code === "ENOENT") throw new Error("找不到 gh 命令（没有安装 GitHub CLI）");
        throw new Error(`gh 发评论失败：${(err.stderr ?? "").trim() || err.message}`);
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
    async loginStatus() {
      try {
        await run(["auth", "status"], process.cwd());
        return { loggedIn: true, message: "已登录 GitHub" };
      } catch (e) {
        const err = e as Error & { stderr?: string; code?: string };
        if (err.code === "ENOENT") return { loggedIn: false, message: "本机没有安装 gh（GitHub CLI），评论不会送达；标注、落盘和 Git 推送不受影响" };
        return { loggedIn: false, message: "本机没有登录 GitHub（运行 gh auth login）。评论不会送达，标注、落盘和 Git 推送不受影响" };
      }
    },
  };
}

/** 假出口：记录要发的内容，可模拟失败、卡住和未登录。服务默认用它，不会碰真实 GitHub。 */
export class FakeCommentOutlet implements CommentOutlet {
  posts: { repoPath: string; ticket: number; body: string }[] = [];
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

  async post(args: { repoPath: string; ticket: number; body: string }): Promise<void> {
    if (this.hang) return new Promise<void>(() => {});
    if (!this.loggedIn) throw new Error("未登录 GitHub，无法发评论");
    if (this.failNext > 0) {
      this.failNext--;
      throw new Error("模拟的评论失败");
    }
    this.calls.push("post");
    this.posts.push(args);
    if (this.loseReceiptNext > 0) {
      this.loseReceiptNext--;
      throw new Error("连接中断：评论已经发出，但没有收到回执（模拟）");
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
