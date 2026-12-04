import { existsSync, mkdirSync, readFileSync, readdirSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { buildCommentBody, commitSubject, reviewMarker } from "./comment.ts";
import { MediaError } from "./media.ts";
import type { CommentOutlet } from "./outlets.ts";
import type { Registration } from "./registrations.ts";
import { commitOnly, currentBranch, GitStepError, isAncestor, pushBranch, resolveTarget, verifyRemoteContains } from "./repo-outlet.ts";
import type { ReviewRecord } from "./reviews.ts";

/** 一份已落盘的记录要送达：登记版本才有；手动选片没有。 */
export interface DeliveryInput {
  reviewId: string;
  registration: Registration;
  recordPath: string;
  verdict: ReviewRecord["verdict"];
  annotationCount: number;
  submittedAt: string;
}

/**
 * 送达状态（状态目录 delivery/<意见 id>.json，不写回记录）。分两步，各自记状态：
 * ① Git 提交并推送（commit 记下提交号，pushedAt 记下推送成功）；② 发评论（commentPostedAt）。
 * 第①步没成功时不做第②步：评论指向的记录必须已在远端。重试只补做没成功的步骤。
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
  commit: string | null;
  branch: string | null;
  remote: string | null;
  pushedAt: string | null;
  gitError: { code: string; message: string } | null;
  /** 开始发评论的时刻：发过但没确认（回执丢失、超时）的，重试前要先查这条评论是不是已经在票下了。 */
  commentPostStartedAt?: string | null;
  commentPostedAt: string | null;
  commentError: string | null;
  attempts: number;
  createdAt: string;
  updatedAt: string;
}

export interface StepView {
  state: "done" | "failed" | "pending" | "waiting";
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
  comment: StepView;
  attempts: number;
}

export interface DeliveryOptions {
  stateDir: string;
  outlet: CommentOutlet;
  /** 每一步（Git 提交推送、发评论）的时限。超时算这一步失败，不使提交失败。 */
  timeoutMs?: number;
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
  private timeoutMs: number;
  private running = new Map<string, Promise<DeliveryView>>();

  constructor(o: DeliveryOptions) {
    this.dir = join(o.stateDir, "delivery");
    this.outlet = o.outlet;
    this.timeoutMs = o.timeoutMs ?? 45_000;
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
      commit: null,
      branch: null,
      remote: null,
      pushedAt: null,
      gitError: null,
      commentPostStartedAt: null,
      commentPostedAt: null,
      commentError: null,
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
      .filter((v) => all || !v.delivered);
  }

  /** 重试：只补做没成功的步骤。两步都成功时什么都不做。 */
  async retry(reviewId: string): Promise<DeliveryView> {
    if (!this.load(reviewId)) throw new MediaError("delivery_not_found", "没有这份验收意见的送达记录", 404);
    return this.attempt(reviewId);
  }

  private attempt(reviewId: string): Promise<DeliveryView> {
    const running = this.running.get(reviewId);
    if (running) return running; // 同一份意见同时只跑一次
    const p = this.run(reviewId).finally(() => this.running.delete(reviewId));
    this.running.set(reviewId, p);
    return p;
  }

  private async run(reviewId: string): Promise<DeliveryView> {
    const s = this.load(reviewId)!;
    if (s.pushedAt && s.commentPostedAt) return this.view(s);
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
        await this.commentStep(s); // 查询和发送各自有时限
        s.commentError = null;
      } catch (e) {
        s.commentError = (e as Error).message;
      }
      this.save(s);
    }
    return this.view(s);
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
      const message = `${commitSubject(s.ticket, s.verdict, s.annotationCount)}\n\n记录文件：${s.recordPath}`;
      const c = await commitOnly(s.repoPath, s.recordPath, message, target.branch);
      s.commit = c.sha;
      s.relPath = c.relPath;
      this.save(s); // 提交一产生就记下，重试时不会再做第二次提交
    }
    await pushBranch(s.repoPath, target, this.timeoutMs);
    await verifyRemoteContains(s.repoPath, target.remote, target.branch, s.commit, this.timeoutMs);
    s.pushedAt = new Date().toISOString();
  }

  /**
   * 第②步：发评论，幂等。评论正文末尾带含意见标识的隐藏标记；发过但没确认的（回执丢失、超时），
   * 重试前先查这张票下有没有带标记的评论，有就直接记为已发出，查不了就不冒险重发。
   */
  private async commentStep(s: State): Promise<void> {
    const record = JSON.parse(readFileSync(s.recordPath, "utf8")) as ReviewRecord;
    if (s.commentPostStartedAt) {
      let found: boolean;
      try {
        found = await withTimeout(this.outlet.findComment({ repoPath: s.repoPath, ticket: s.ticket, marker: reviewMarker(s.reviewId) }), this.timeoutMs, "查询评论");
      } catch (e) {
        throw new Error(`上次发评论没有确认成功，这次先查票下有没有这条评论，但查询失败（${(e as Error).message}）；为避免重复发评论，没有再发，请稍后重试`);
      }
      if (found) {
        s.commentPostedAt = new Date().toISOString();
        return;
      }
    }
    s.commentPostStartedAt = new Date().toISOString();
    this.save(s);
    const body = buildCommentBody({ record, relPath: s.relPath!, commit: s.commit! });
    await withTimeout(this.outlet.post({ repoPath: s.repoPath, ticket: s.ticket, body }), this.timeoutMs, "发评论");
    s.commentPostedAt = new Date().toISOString();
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
        state: commentDone ? "done" : !gitDone ? "waiting" : s.commentError ? "failed" : "pending",
        error: commentDone ? null : s.commentError,
      },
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
