import { existsSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import type { Delivery } from "./delivery.ts";
import type { DraftStore } from "./drafts.ts";
import { appendEditLog, episodePaths, writeWords, type EditSummary, type RecordEdit } from "./edits.ts";
import { leasePath, releaseLease } from "./lease.ts";
import type { RegistrationStore } from "./registrations.ts";
import { captureScreenshots, type ReviewRecord } from "./reviews.ts";

/**
 * 记录落盘之后的后续步骤：（有直接改动时先写数据文件、）清草稿、移出待审、记下待送达、截图。
 *
 * 先持久化一条“预备提交”日志（submissions/<意见 id>.json：预先定好的意见标识、记录路径、审片上下文、每一步是否做完），
 * 再落盘记录，然后才逐步做后续步骤。日志写不出来则整个提交失败、什么都没落盘；因此“记录在而日志不在”不可能出现。
 * 每一步都是幂等的，失败只记下原因、不影响别的步骤；进程在任何一步退出，服务启动时扫描日志：
 * 日志在、记录也在 → 续做没做完的步骤；日志在、记录不在 → 这次提交没有发生，清掉日志，草稿不动。没做完的在首页“待补做”列表里，可以重试。
 * 直接改动没写成（文件在别处被改过）时不覆盖，留在“待补做”里，并且不记待送达。
 * 截图失败只影响截图（记在 screenshotErrors 里，不算没做完），不影响送达。
 */
export const STEPS = ["draft", "registration", "delivery", "screenshots"] as const;
export type Step = (typeof STEPS)[number] | "edits";
/** 这份意见要做的步骤；“写直接改动”只在带改动时有，排最前。 */
const stepsOf = (e: Entry): Step[] => (e.edits ? ["edits", ...STEPS] : [...STEPS]);
const done = (e: Entry) => stepsOf(e).every((s) => e.steps[s]);

export interface Entry {
  reviewId: string;
  sha256: string;
  contextId: string;
  kind: "manual" | "registered";
  registrationId: string | null;
  ticket: number | null;
  recordPath: string;
  recordDir: string;
  screenshotDir: string;
  videoPath: string;
  verdict: ReviewRecord["verdict"];
  submittedAt: string;
  annotationCount: number;
  fps: number;
  annotations: { id: string; startFrame: number; screenshot: string }[];
  /** 提交时草稿的修订号：只有草稿还是这一版才清（之后又有新改动就不动它）。 */
  draftRevision: number;
  /** 直接改动：要写的文件和每条改动。没有改动时没有这一项。 */
  edits?: { dataDir: string; repoPath: string; files: string[]; list: RecordEdit[]; summaries: EditSummary[] };
  steps: Record<Step, boolean>;
  errors: Partial<Record<Step, string>>;
  screenshotErrors: { annotationId: string; message: string }[];
  createdAt: string;
  updatedAt: string;
}

export interface FollowUpView {
  reviewId: string;
  kind: Entry["kind"];
  ticket: number | null;
  recordPath: string;
  steps: Record<Step, boolean>;
  errors: Partial<Record<Step, string>>;
  screenshotErrors: Entry["screenshotErrors"];
  /** 全部做完。 */
  complete: boolean;
}

export const STEP_LABEL: Record<Step, string> = {
  edits: "写入直接改动",
  draft: "清空草稿",
  registration: "移出待审列表",
  delivery: "记下待送达",
  screenshots: "截图",
};

/** 步骤内部的故障注入点抛出时用：穿过“步骤失败只记原因”的处理。 */
class Crash extends Error {}

export interface SubmissionDeps {
  stateDir: string;
  drafts: DraftStore;
  registrations: RegistrationStore;
  delivery: Delivery;
  /** 截图前确认视频文件还是提交时的那个版本（变了就抛错）。 */
  verifyVideo: (path: string, sha256: string) => Promise<void>;
  /** 故障注入（只给测试）：每一步开始前调用，抛错就中断整个流程，相当于进程在这一步退出。 */
  crashPoint?: (step: string) => void | Promise<void>;
}

const view = (e: Entry): FollowUpView => ({
  reviewId: e.reviewId,
  kind: e.kind,
  ticket: e.ticket,
  recordPath: e.recordPath,
  steps: e.steps,
  errors: e.errors,
  screenshotErrors: e.screenshotErrors,
  complete: done(e),
});

export class Submissions {
  private dir: string;
  private running = new Map<string, Promise<FollowUpView>>();
  constructor(private d: SubmissionDeps) {
    this.dir = join(d.stateDir, "submissions");
  }

  private file(id: string) {
    return join(this.dir, `${id}.json`);
  }
  private load(id: string): Entry | null {
    return /^[\w-]+$/.test(id) && existsSync(this.file(id)) ? (JSON.parse(readFileSync(this.file(id), "utf8")) as Entry) : null;
  }
  private save(e: Entry) {
    e.updatedAt = new Date().toISOString();
    mkdirSync(this.dir, { recursive: true });
    const tmp = `${this.file(e.reviewId)}.${process.pid}.tmp`;
    writeFileSync(tmp, JSON.stringify(e, null, 2) + "\n");
    renameSync(tmp, this.file(e.reviewId));
  }

  /** 记录落盘之前：持久记下“预备提交”日志。写不出来就抛错，调用方不得落盘记录。 */
  begin(input: Omit<Entry, "steps" | "errors" | "screenshotErrors" | "createdAt" | "updatedAt">): void {
    const now = new Date().toISOString();
    this.save({
      ...input,
      steps: { ...(input.edits ? { edits: false } : {}), draft: false, registration: false, delivery: false, screenshots: false } as Entry["steps"],
      errors: {},
      screenshotErrors: [],
      createdAt: now,
      updatedAt: now,
    });
  }

  /** 撤销日志（记录没能落盘时）。 */
  abort(reviewId: string): void {
    try {
      rmSync(this.file(reviewId), { force: true });
    } catch {
      // 撤销不了也没关系：记录不在的日志启动时会被清掉，列表里也不显示
    }
  }

  /** 记录落盘之前的崩溃测试点（只给测试）：日志已写、记录未写。 */
  async beforeRecord(): Promise<void> {
    await this.d.crashPoint?.("record");
  }

  private entries(): Entry[] {
    if (!existsSync(this.dir)) return [];
    return readdirSync(this.dir)
      .filter((f) => f.endsWith(".json"))
      .map((f) => JSON.parse(readFileSync(join(this.dir, f), "utf8")) as Entry);
  }

  get(reviewId: string): FollowUpView | null {
    const e = this.load(reviewId);
    return e && existsSync(e.recordPath) ? view(e) : null;
  }

  /** 没做完的（首页“待补做”列表），按提交时间从新到旧。 */
  hasRegistration(id: string): boolean {
    return this.entries().some((entry) => entry.registrationId === id);
  }

  incomplete(): FollowUpView[] {
    return this.entries()
      .filter((e) => existsSync(e.recordPath)) // 记录不在的日志是还没落盘（或没发生）的提交，不算待补做
      .filter((e) => !done(e))
      .sort((a, b) => b.submittedAt.localeCompare(a.submittedAt))
      .map(view);
  }

  /** 做没做完的步骤（同一份意见同时只跑一次）；步骤失败不抛错，只记下原因。 */
  run(reviewId: string): Promise<FollowUpView> {
    const running = this.running.get(reviewId);
    if (running) return running;
    const p = this.exec(reviewId).finally(() => this.running.delete(reviewId));
    this.running.set(reviewId, p);
    return p;
  }

  /**
   * 服务启动时扫描日志：记录在的，补做没做完的本地步骤（不做网络送达，送达在首页列表里由主编重试）；
   * 记录不在的，这次提交没有发生，清掉日志（草稿不动）。
   */
  async recoverAll(): Promise<void> {
    for (const e of this.entries()) {
      if (!existsSync(e.recordPath)) this.abort(e.reviewId);
      else if (!done(e)) await this.run(e.reviewId);
    }
  }

  private async exec(reviewId: string): Promise<FollowUpView> {
    const e = this.load(reviewId);
    if (!e) throw new Error(`没有这份意见的后续步骤记录：${reviewId}`);
    for (const step of stepsOf(e)) {
      if (e.steps[step]) continue;
      await this.d.crashPoint?.(step); // 测试里抛错 = 进程在这一步退出；不会被下面的 catch 吞掉
      try {
        await this.doStep(step, e);
        e.steps[step] = true;
        delete e.errors[step];
      } catch (err) {
        if (err instanceof Crash) throw err.cause;
        e.errors[step] = (err as Error).message;
      }
      this.save(e);
    }
    return view(e);
  }

  private async doStep(step: Step, e: Entry): Promise<void> {
    switch (step) {
      case "edits": {
        const { dataDir, repoPath, list } = e.edits!;
        writeWords(dataDir, repoPath, list);
        try {
          await this.d.crashPoint?.("edits-log"); // 测试用崩溃点：words.json 已写、改动日志未写
        } catch (cause) {
          throw new Crash("", { cause }); // 和别的崩溃点一样中断整个流程，不当成这一步失败
        }
        appendEditLog(dataDir, repoPath, list, e.submittedAt);
        return;
      }
      case "draft": {
        // 提交的那一版草稿清掉；提交之后草稿又有新改动（修订号变了）就不动它
        if (this.d.drafts.revisionOf(e.sha256) === e.draftRevision) {
          this.d.drafts.clear(e.sha256, { edits: !!e.edits });
          if (e.edits) releaseLease(leasePath(e.edits.repoPath, episodePaths(e.edits.dataDir).episodeDir), e.registrationId!); // 提交成功：释放租约
        }
        return;
      }
      case "registration": {
        if (e.registrationId) this.d.registrations.markSubmitted(e.registrationId, e.reviewId, e.submittedAt);
        return;
      }
      case "delivery": {
        if (e.kind !== "registered" || !e.registrationId) return;
        if (e.edits && !e.steps.edits) throw new Error(`直接改动还没有写进文件，先不送达：${e.errors.edits ?? "请重试"}`);
        const registration = this.d.registrations.get(e.registrationId);
        if (!registration) throw new Error(`登记 ${e.registrationId} 已经没有了，无法记下待送达`);
        this.d.delivery.create({
          reviewId: e.reviewId,
          registration: e.edits ? { ...registration, repoPath: e.edits.repoPath } : registration,
          recordPath: e.recordPath,
          verdict: e.verdict,
          annotationCount: e.annotationCount,
          submittedAt: e.submittedAt,
          ...(e.edits ? { edits: { files: e.edits.files, summaries: e.edits.summaries } } : {}),
        });
        return;
      }
      case "screenshots": {
        try {
          await this.d.verifyVideo(e.videoPath, e.sha256);
        } catch (err) {
          // 视频在落盘后变了：不拿新画面冒充这个版本的截图
          e.screenshotErrors = e.annotations.map((a) => ({ annotationId: a.id, message: `截图没有生成：${(err as Error).message}` }));
          return;
        }
        e.screenshotErrors = await captureScreenshots({ videoPath: e.videoPath, fps: e.fps, dir: e.screenshotDir, annotations: e.annotations });
        return;
      }
    }
  }
}
