import { existsSync, mkdirSync, readFileSync, readdirSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { buildCommentBody, commitSubject } from "./comment.ts";
import { MediaError } from "./media.ts";
import type { CommentOutlet } from "./outlets.ts";
import type { Registration } from "./registrations.ts";
import { commitOnly, GitStepError, lastCommitFor, pushBranch, resolveTarget } from "./repo-outlet.ts";
import type { ReviewRecord, SubmitResult } from "./reviews.ts";

/** 一份记录已经落盘（并且截图已处理）。登记版本才有 registration；手动选片没有。 */
export interface RecordPersisted {
  result: SubmitResult;
  registration: Registration | null;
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
   * 记录落盘之后的接入点：登记版本先记下待送达，再同步做一次送达（带时限），返回两步各自的状态。
   * 手动选片永远不做 Git 提交和评论，返回 null。送达失败不抛错。
   */
  async afterRecordPersisted({ result, registration }: RecordPersisted): Promise<DeliveryView | null> {
    if (!registration) return null;
    const now = new Date().toISOString();
    this.save({
      reviewId: result.id,
      registrationId: registration.id,
      ticket: registration.ticket,
      repoPath: registration.repoPath,
      recordPath: result.recordPath,
      relPath: null,
      verdict: result.verdict,
      annotationCount: result.record.annotations.length,
      submittedAt: result.submittedAt,
      commit: null,
      branch: null,
      remote: null,
      pushedAt: null,
      gitError: null,
      commentPostedAt: null,
      commentError: null,
      attempts: 0,
      createdAt: now,
      updatedAt: now,
    });
    return this.attempt(result.id);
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
        const record = JSON.parse(readFileSync(s.recordPath, "utf8")) as ReviewRecord;
        const body = buildCommentBody({ record, relPath: s.relPath!, commit: s.commit! });
        await withTimeout(this.outlet.post({ repoPath: s.repoPath, ticket: s.ticket, body }), this.timeoutMs, "发评论");
        s.commentPostedAt = new Date().toISOString();
        s.commentError = null;
      } catch (e) {
        s.commentError = (e as Error).message;
      }
      this.save(s);
    }
    return this.view(s);
  }

  /** 第①步：提交（已提交过就不再提交）并推送；成功后把推送时的提交号记下（变基后提交号会变）。 */
  private async gitStep(s: State): Promise<void> {
    const target = await resolveTarget(s.repoPath);
    s.branch = target.branch;
    s.remote = target.remote;
    if (!s.commit) {
      const message = `${commitSubject(s.ticket, s.verdict, s.annotationCount)}\n\n记录文件：${s.recordPath}`;
      const c = await commitOnly(s.repoPath, s.recordPath, message, target.branch);
      s.commit = c.sha;
      s.relPath = c.relPath;
      this.save(s); // 提交一产生就记下，重试时不会再做第二次提交
    }
    await pushBranch(s.repoPath, target, this.timeoutMs);
    s.commit = (await lastCommitFor(s.repoPath, s.relPath!)) ?? s.commit;
    s.pushedAt = new Date().toISOString();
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
