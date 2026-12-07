import { existsSync, mkdirSync, readFileSync, readdirSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { buildCommentBody, commitSubject, reviewMarker } from "./comment.ts";
import type { EditSummary } from "./edits.ts";
import { MediaError } from "./media.ts";
import { CommentOutcomeUnknown, type CommentOutlet, type TaskHook } from "./outlets.ts";
import type { Registration } from "./registrations.ts";
import { commitPaths, currentBranch, GitStepError, isAncestor, pushBranch, resolveTarget, verifyRemoteContains } from "./repo-outlet.ts";
import type { ReviewRecord } from "./reviews.ts";

/** 一份已落盘的记录要送达：登记版本才有；手动选片没有。 */
export interface DeliveryInput {
  reviewId: string;
  registration: Registration;
  recordPath: string;
  verdict: ReviewRecord["verdict"];
  annotationCount: number;
  submittedAt: string;
  /** 直接改动：和记录同一次提交的数据文件，以及评论里列的摘要。 */
  edits?: { files: string[]; summaries: EditSummary[] };
}

/**
 * 送达状态（状态目录 delivery/<意见 id>.json，不写回记录）。分两步，各自记状态：
 * ① Git 提交并推送（commit 记下提交号，pushedAt 记下推送成功）；② 发评论（commentPostedAt）。
 * 第①步没成功时不做第②步：评论指向的记录必须已在远端。重试只补做没成功的步骤。
 * 两步都成功后运行任务钩子（没配置就记为已跳过）；钩子的成败不改变“已送达”的含义。
 */
interface State {
  reviewId: string;
  registrationId: string;
  ticket: number;
  repoPath: string;
  recordPath: string;
  relPath: string | null;
  verdict: ReviewRecord["verdict"];
  annotationCount: number;
  submittedAt: string;
  edits?: DeliveryInput["edits"];
  commit: string | null;
  branch: string | null;
  remote: string | null;
  pushedAt: string | null;
  gitError: { code: string; message: string } | null;
  /** 开始发评论的时刻：发过但没确认（回执丢失、超时）的，重试前要先查这条评论是不是已经在票下了。 */
  commentPostStartedAt?: string | null;
  /** 最近一次发评论的结局：unknown = 结果不明（评论可能已发出）；failed = 确定没发出。 */
  commentOutcome?: "unknown" | "failed" | null;
  commentPostedAt: string | null;
  commentError: string | null;
  /** 任务钩子的结果；null = 还没运行。没有这个字段的是加钩子之前的送达记录，不补跑。 */
  hook?: HookState | null;
  attempts: number;
  createdAt: string;
  updatedAt: string;
}

interface HookState {
  state: "done" | "failed" | "skipped";
  error: string | null;
}

export interface StepView {
  /** unknown：发评论的结果不明（超时、被终止、连接中断），评论可能已经发出。 */
  state: "done" | "failed" | "pending" | "waiting" | "unknown";
  error: string | null;
  code?: string;
}
export interface DeliveryView {
  reviewId: string;
  registrationId: string;
  ticket: number;
  verdict: ReviewRecord["verdict"];
  annotationCount: number;
  submittedAt: string;
  recordPath: string;
  relPath: string | null;
  repoPath: string;
  /** 两步都成功才算已送达。 */
  delivered: boolean;
  git: StepView & { commit: string | null; branch: string | null; remote: string | null };
  comment: StepView & {
    /** 结果不明且查不到：要主编确认才会再发一次（retry 带 confirmResend）。 */
    needsConfirm: boolean;
  };
  /** 任务钩子：waiting 表示还没运行（等前两步成功，或正在运行、上次没跑完）。 */
  hook: { state: HookState["state"] | "waiting"; error: string | null };
  attempts: number;
}

export interface DeliveryOptions {
  stateDir: string;
  outlet: CommentOutlet;
  /** 任务钩子；没有配置为 null。 */
  hook?: TaskHook | null;
  /** 每一步（Git 提交推送、发评论）的时限。超时算这一步失败，不使提交失败。 */
  timeoutMs?: number;
  /** 超时后终止发送，最多再等这么久让它结束；还没结束就不再等，但仍记着它在途（不会并发发第二次）。 */
  abortGraceMs?: number;
}

const withTimeout = <T>(p: Promise<T>, ms: number, what: string): Promise<T> =>
  new Promise((ok, fail) => {
    const t = setTimeout(() => fail(new Error(`${what}超时（超过 ${Math.round(ms / 1000) || ms / 1000} 秒）`)), ms);
    p.then(
      (v) => (clearTimeout(t), ok(v)),
      (e) => (clearTimeout(t), fail(e)),
    );
  });

export class Delivery {
  private dir: string;
  private outlet: CommentOutlet;
  private hook: TaskHook | null;
  private timeoutMs: number;
  private running = new Map<string, Promise<DeliveryView>>();
  /** 每份意见至多一个在途的发评论操作：没结束（成功、失败或被终止）之前不发起下一个。 */
  private posting = new Map<string, Promise<unknown>>();
  private abortGraceMs: number;

  constructor(o: DeliveryOptions) {
    this.dir = join(o.stateDir, "delivery");
    this.outlet = o.outlet;
    this.hook = o.hook ?? null;
    this.timeoutMs = o.timeoutMs ?? 45_000;
    this.abortGraceMs = o.abortGraceMs ?? Math.min(5000, Math.max(100, this.timeoutMs / 4));
  }

  /**
   * 记下待送达（持久）。首次尝试时送达目标（分支、远端）才固定下来；这里只建状态。已有则不覆盖（幂等）。
   * 手动选片永远不送达，不调用这里。
   */
  create(i: DeliveryInput): void {
    if (this.load(i.reviewId)) return;
    const now = new Date().toISOString();
    this.save({
      reviewId: i.reviewId,
      registrationId: i.registration.id,
      ticket: i.registration.ticket,
      repoPath: i.registration.repoPath,
      recordPath: i.recordPath,
      relPath: null,
      verdict: i.verdict,
      annotationCount: i.annotationCount,
      submittedAt: i.submittedAt,
      ...(i.edits ? { edits: i.edits } : {}),
      commit: null,
      branch: null,
      remote: null,
      pushedAt: null,
      gitError: null,
      commentPostStartedAt: null,
      commentPostedAt: null,
      commentError: null,
      hook: null,
      attempts: 0,
      createdAt: now,
      updatedAt: now,
    });
  }

  /** 做一次送达（带时限），返回两步各自的状态；失败不抛错。 */
  deliver(reviewId: string): Promise<DeliveryView> {
    return this.attempt(reviewId);
  }

  get(reviewId: string): DeliveryView | null {
    const s = this.load(reviewId);
    return s ? this.view(s) : null;
  }

  list(all = false): DeliveryView[] {
    if (!existsSync(this.dir)) return [];
    return readdirSync(this.dir)
      .filter((f) => f.endsWith(".json"))
      .map((f) => JSON.parse(readFileSync(join(this.dir, f), "utf8")) as State)
      .sort((a, b) => b.createdAt.localeCompare(a.createdAt))
      .map((s) => this.view(s))
      // 已送达但钩子没成功（或没跑完）的也留在列表里，可以重试
      .filter((v) => all || !v.delivered || v.hook.state === "failed" || v.hook.state === "waiting");
  }

  /** 重试：只补做没成功的步骤。都成功（钩子或已跳过）时什么都不做。 */
  async retry(reviewId: string, opts: { confirmResend?: boolean } = {}): Promise<DeliveryView> {
    if (!this.load(reviewId)) throw new MediaError("delivery_not_found", "没有这份验收意见的送达记录", 404);
    return this.attempt(reviewId, opts);
  }

  private attempt(reviewId: string, opts: { confirmResend?: boolean } = {}): Promise<DeliveryView> {
    const running = this.running.get(reviewId);
    if (running) return running; // 同一份意见同时只跑一次
    const p = this.run(reviewId, opts).finally(() => this.running.delete(reviewId));
    this.running.set(reviewId, p);
    return p;
  }

  private async run(reviewId: string, opts: { confirmResend?: boolean } = {}): Promise<DeliveryView> {
    const s = this.load(reviewId)!;
    const hookSettled = () => s.hook === undefined || s.hook?.state === "done" || s.hook?.state === "skipped";
    if (s.pushedAt && s.commentPostedAt && hookSettled()) return this.view(s);
    s.attempts++;
    if (!s.pushedAt) {
      try {
        await withTimeout(this.gitStep(s), this.timeoutMs, "Git 提交与推送");
        s.gitError = null;
      } catch (e) {
        s.gitError = { code: e instanceof GitStepError ? e.code : "git_failed", message: (e as Error).message };
      }
      this.save(s);
    }
    if (s.pushedAt && !s.commentPostedAt) {
      try {
        s.commentError = await this.commentStep(s, !!opts.confirmResend); // 查询和发送各自有时限
      } catch (e) {
        s.commentError = (e as Error).message;
      }
      this.save(s);
    }
    if (s.pushedAt && s.commentPostedAt && !hookSettled()) {
      s.hook = await this.hookStep(s);
      this.save(s);
    }
    return this.view(s);
  }

  /** 第③步：任务钩子。进程恰好在钩子跑完、结果还没记下时退出的，重试会再跑一次。 */
  private async hookStep(s: State): Promise<HookState> {
    if (!this.hook) return { state: "skipped", error: null };
    try {
      await this.hook.run({ repoPath: s.repoPath, recordPath: s.recordPath, ticket: s.ticket, verdict: s.verdict });
      return { state: "done", error: null };
    } catch (e) {
      return { state: "failed", error: (e as Error).message };
    }
  }

  /**
   * 第①步：提交（已提交过就不再提交）并推送，推送后验证远端确实有这份记录。
   * 送达目标（分支、远端）在第一次解析成功时记进状态，之后只推这个目标：当前检出不在该分支上就按未送达处理，
   * 不会把别的分支的推送当成这份意见送达了。
   */
  private async gitStep(s: State): Promise<void> {
    const firstAttempt = !s.branch || !s.remote;
    if (firstAttempt) {
      const target = await resolveTarget(s.repoPath);
      s.branch = target.branch;
      s.remote = target.remote;
      this.save(s);
    }
    const target = { branch: s.branch!, remote: s.remote! };
    const now = firstAttempt ? target.branch : await currentBranch(s.repoPath); // 第一次刚按当前分支解析出目标，不必再查
    if (now !== target.branch)
      throw new GitStepError(
        "branch_changed",
        `这份意见要送达的是 ${target.remote}/${target.branch}，但这个检出现在${now ? `在 ${now} 分支上` : "处于分离头指针状态"}；请切回 ${target.branch} 分支后重试（不会把别的分支当成送达）`,
      );
    if (!s.commit || !(await isAncestor(s.repoPath, s.commit, `refs/heads/${target.branch}`))) {
      // 还没提交，或分支被变基/改写过、原提交已不在分支上：（重新）确认记录在分支里；记录已在 HEAD 里就不产生新提交
      const message = `${commitSubject(s.ticket, s.verdict, s.annotationCount, s.edits?.summaries.length)}\n\n记录文件：${s.recordPath}`;
      const c = await commitPaths(s.repoPath, [s.recordPath, ...(s.edits?.files ?? [])], message, target.branch);
      s.commit = c.sha;
      s.relPath = c.relPath;
      this.save(s); // 提交一产生就记下，重试时不会再做第二次提交
    }
    await pushBranch(s.repoPath, target, this.timeoutMs);
    await verifyRemoteContains(s.repoPath, target.remote, target.branch, s.commit, this.timeoutMs);
    s.pushedAt = new Date().toISOString();
  }

  /**
   * 第②步：发评论。评论正文末尾带含意见标识的隐藏标记。
   * 结局分两类：确定没发出（未登录、命令报错退出）→ 可以直接重试；结果不明（超时、被终止、连接中断）→
   * 评论可能已经发出，重试前必须先查票下有没有带标记的评论：查到就记为已发出；查不到也不自动再发
   * （超时的发送可能迟到完成），要主编确认（confirmResend）才再发一次，确认时仍会先查一遍。
   * 同一份意见任何时候至多一个在途的发送：上一个没结束就不发起下一个。
   * 返回要显示的说明（没有则 null）；抛错表示这一步失败。
   */
  private async commentStep(s: State, confirmResend: boolean): Promise<string | null> {
    if (this.posting.has(s.reviewId))
      throw new Error("上一次发评论还没有结束（超时后对方可能还在处理），为避免重复发评论，这次没有再发；过一会儿再试");
    const record = JSON.parse(readFileSync(s.recordPath, "utf8")) as ReviewRecord;
    const wasUnknown = s.commentOutcome === "unknown" || (!!s.commentPostStartedAt && s.commentOutcome == null && !s.commentPostedAt); // 旧状态没有结局字段：按结果不明处理
    if (wasUnknown) {
      let found: boolean;
      try {
        found = await withTimeout(this.outlet.findComment({ repoPath: s.repoPath, ticket: s.ticket, marker: reviewMarker(s.reviewId) }), this.timeoutMs, "查询评论");
      } catch (e) {
        throw new Error(`上次发评论的结果不明，这次先查票下有没有这条评论，但查询失败（${(e as Error).message}）；为避免重复发评论，没有再发，请稍后重试`);
      }
      if (found) {
        s.commentPostedAt = new Date().toISOString();
        s.commentOutcome = null;
        return null;
      }
      if (!confirmResend) {
        s.commentOutcome = "unknown";
        return "上次发评论结果不明，验收票下暂未查到。评论可能还在路上，不会自动再发；如果确认它没有发出，点“确认再发一次”";
      }
    }
    s.commentPostStartedAt = new Date().toISOString();
    s.commentOutcome = null;
    this.save(s);
    const body = buildCommentBody({ record, relPath: s.relPath!, commit: s.commit!, edits: s.edits?.summaries });
    await this.sendComment(s, body);
    return null;
  }

  /** 发一次评论（带时限，超时就终止）。成功则记为已发出；失败则按结局分类后抛错。 */
  private async sendComment(s: State, body: string): Promise<void> {
    const ac = new AbortController();
    const settled: Promise<Error | null> = Promise.resolve()
      .then(() => this.outlet.post({ repoPath: s.repoPath, ticket: s.ticket, body, signal: ac.signal }))
      .then(
        () => null,
        (e) => (e instanceof Error ? e : new Error(String(e))),
      );
    this.posting.set(s.reviewId, settled);
    void settled.then(() => this.posting.get(s.reviewId) === settled && this.posting.delete(s.reviewId));
    const timedOut = Symbol("timeout");
    let timer: ReturnType<typeof setTimeout> | undefined;
    let result = await Promise.race([settled, new Promise<typeof timedOut>((ok) => (timer = setTimeout(() => ok(timedOut), this.timeoutMs)))]);
    clearTimeout(timer);
    if (result === timedOut) {
      ac.abort(); // 超时必须终止底层发送，而不是只停止等待
      let grace: ReturnType<typeof setTimeout> | undefined;
      const late = await Promise.race([settled, new Promise<typeof timedOut>((ok) => (grace = setTimeout(() => ok(timedOut), this.abortGraceMs)))]);
      clearTimeout(grace);
      if (late === null) result = null; // 终止之前其实已经发出去了
      else {
        s.commentOutcome = "unknown";
        throw new CommentOutcomeUnknown(
          late === timedOut ? "发评论超时，发送还没结束，评论有没有发出不确定" : "发评论超时并已终止发送，评论有没有发出不确定",
        );
      }
    }
    if (result === null) {
      s.commentPostedAt = new Date().toISOString();
      s.commentOutcome = null;
      return;
    }
    s.commentOutcome = result instanceof CommentOutcomeUnknown ? "unknown" : "failed";
    throw result;
  }

  private view(s: State): DeliveryView {
    const gitDone = s.pushedAt !== null;
    const commentDone = s.commentPostedAt !== null;
    return {
      reviewId: s.reviewId,
      registrationId: s.registrationId,
      ticket: s.ticket,
      verdict: s.verdict,
      annotationCount: s.annotationCount,
      submittedAt: s.submittedAt,
      recordPath: s.recordPath,
      relPath: s.relPath,
      repoPath: s.repoPath,
      delivered: gitDone && commentDone,
      git: {
        state: gitDone ? "done" : s.gitError ? "failed" : "pending",
        error: gitDone ? null : (s.gitError?.message ?? null),
        ...(s.gitError && !gitDone ? { code: s.gitError.code } : {}),
        commit: s.commit,
        branch: s.branch,
        remote: s.remote,
      },
      comment: {
        state: commentDone ? "done" : !gitDone ? "waiting" : s.commentOutcome === "unknown" ? "unknown" : s.commentError ? "failed" : "pending",
        error: commentDone ? null : s.commentError,
        needsConfirm: !commentDone && gitDone && s.commentOutcome === "unknown",
      },
      hook: s.hook === undefined ? { state: "skipped", error: null } : (s.hook ?? { state: "waiting", error: null }),
      attempts: s.attempts,
    };
  }

  private file(id: string) {
    return join(this.dir, `${id}.json`);
  }
  private load(id: string): State | null {
    return /^[\w-]+$/.test(id) && existsSync(this.file(id)) ? (JSON.parse(readFileSync(this.file(id), "utf8")) as State) : null;
  }
  private save(s: State) {
    s.updatedAt = new Date().toISOString();
    mkdirSync(this.dir, { recursive: true });
    const tmp = `${this.file(s.reviewId)}.${process.pid}.tmp`;
    writeFileSync(tmp, JSON.stringify(s, null, 2) + "\n");
    renameSync(tmp, this.file(s.reviewId));
  }
}

/** 本机 GitHub 登录状态：启动时检查一次，之后每次查询（打开首页）都重新检查，登录或退出后提醒随之变化。 */
export class GithubStatus {
  private inflight: Promise<{ loggedIn: boolean; message: string }> | null = null;
  constructor(private outlet: CommentOutlet) {}
  check(): Promise<{ loggedIn: boolean; message: string }> {
    this.inflight ??= withTimeout(this.outlet.loginStatus(), 15_000, "检查 GitHub 登录状态")
      .catch((e) => ({ loggedIn: false, message: `检查 GitHub 登录状态失败：${(e as Error).message}` }))
      .finally(() => (this.inflight = null));
    return this.inflight;
  }
}
