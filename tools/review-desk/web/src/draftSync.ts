import { ApiError, createAnnotation, deleteAnnotation, loadDraft, patchAnnotation, type Annotation } from "./drafts.ts";
import { putCheck, type CheckResult } from "./recheck.ts";

/**
 * 草稿同步：页面和服务端草稿之间的所有读写都经这一个队列，一次只发一个请求，按顺序，每个请求带上它基于的修订号。
 * 因此不会有两次保存乱序到达（#15 R3：先发的旧文字晚到，盖掉新文字）；保存失败时改动留在队列里、界面显示未保存，
 * 提交前 flush() 必须确认队列清空、全部成功落盘才返回当前修订号（R4）。
 *
 * 失败分两种：没连上、服务内部错误（retryable）——改动保留，等重试；服务按规则拒绝（4xx，含陈旧修订号）——这次改动作废，
 * 通知界面，并自动重新读一次草稿让页面回到服务端的样子。
 */
export type SaveStatus = "saved" | "saving" | "failed";
export interface SyncState {
  status: SaveStatus;
  /** failed 时的原因。 */
  error: string | null;
}

export interface SyncHandlers {
  onState(state: SyncState): void;
  /** 读到服务端的草稿（已叠上还没落盘的本地改动）。 */
  onReload(annotations: Annotation[]): void;
  /** 一次修改落盘，返回服务端的这条标注（已叠上更新的、还没落盘的本地改动）。 */
  onSaved(id: string, annotation: Annotation): void;
  /** 服务端按规则拒绝了一次改动（这次改动作废，页面随后会重新读草稿）。 */
  onRejected(message: string): void;
}

type Op =
  | { kind: "patch"; id: string; fields: Partial<Annotation> }
  | { kind: "delete"; id: string }
  | { kind: "create"; fields: Partial<Annotation>; resolve: (a: Annotation) => void; reject: (e: unknown) => void }
  | { kind: "check"; annotationId: string; result: CheckResult | null; resolve: () => void; reject: (e: unknown) => void }
  | { kind: "reload"; resolve: () => void; reject: (e: unknown) => void };

export class DraftSync {
  /** 最近一次确认的服务端草稿修订号。 */
  revision = 0;
  private queue: Op[] = [];
  private held = new Map<string, { fields: Partial<Annotation>; timer: ReturnType<typeof setTimeout> }>();
  private busy = false;
  private failed: string | null = null;
  private waiters: (() => void)[] = [];
  private disposed = false;

  constructor(
    private sha: string,
    private contextId: string,
    private h: SyncHandlers,
  ) {}

  get state(): SyncState {
    if (this.failed) return { status: "failed", error: this.failed };
    return { status: this.busy || this.queue.length > 0 || this.held.size > 0 ? "saving" : "saved", error: null };
  }

  // ---- 界面调用的操作 ----

  /** 改一条标注。delayMs > 0：文字边打边存，停顿这么久再发；否则马上进队列。 */
  patch(id: string, fields: Partial<Annotation>, delayMs = 0) {
    const held = this.held.get(id);
    if (held) clearTimeout(held.timer);
    const merged = { ...held?.fields, ...fields };
    if (delayMs > 0) {
      this.held.set(id, { fields: merged, timer: setTimeout(() => this.release(id), delayMs) });
      this.emit();
      return;
    }
    this.held.delete(id);
    this.enqueuePatch(id, merged);
    void this.pump();
  }

  remove(id: string) {
    const held = this.held.get(id);
    if (held) clearTimeout(held.timer);
    this.held.delete(id);
    this.queue = this.queue.filter((op) => !(op.kind === "patch" && op.id === id));
    this.queue.push({ kind: "delete", id });
    void this.pump();
  }

  create(fields: Partial<Annotation>): Promise<Annotation> {
    return new Promise((resolve, reject) => {
      this.queue.push({ kind: "create", fields, resolve, reject });
      void this.pump();
    });
  }

  check(annotationId: string, result: CheckResult | null): Promise<void> {
    return new Promise((resolve, reject) => {
      this.queue.push({ kind: "check", annotationId, result, resolve, reject });
      void this.pump();
    });
  }

  /** 排在已有操作之后重新读草稿（也用来采纳服务端当前的修订号）。 */
  reload(): Promise<void> {
    return new Promise((resolve, reject) => {
      this.queue.push({ kind: "reload", resolve, reject });
      void this.pump();
    });
  }

  /** 还没落盘的本地改动（停顿等待中的、排着队的），按标注。 */
  pendingFor(id: string): Partial<Annotation> {
    const queued = this.queue.find((op): op is Extract<Op, { kind: "patch" }> => op.kind === "patch" && op.id === id);
    return { ...queued?.fields, ...this.held.get(id)?.fields };
  }

  /** 失败之后再试一次（继续编辑也会自动重试）。 */
  retry() {
    void this.pump();
  }

  /** 把停顿等待中的文字立刻放进队列并开始发送（失焦、关页面前）。 */
  releaseAll() {
    for (const id of [...this.held.keys()]) this.release(id, false);
    void this.pump();
  }

  /**
   * 提交前：发出全部还没发的改动，等队列清空。全部成功才返回当前草稿修订号；
   * 有保存失败（重试一次后仍失败）就抛错——此时不能提交。
   */
  async flush(): Promise<number> {
    this.releaseAll();
    void this.pump(); // 失败状态下也重试一次
    await new Promise<void>((resolve) => {
      this.waiters.push(resolve);
      this.notify();
    });
    if (this.failed) throw new Error(`草稿没有保存成功，没有提交：${this.failed}。输入的内容还留在页面上，点“重试保存”或稍后再提交`);
    return this.revision;
  }

  dispose() {
    this.disposed = true;
    for (const h of this.held.values()) clearTimeout(h.timer);
  }

  // ---- 内部 ----

  private release(id: string, start = true) {
    const held = this.held.get(id);
    if (!held) return;
    clearTimeout(held.timer);
    this.held.delete(id);
    this.enqueuePatch(id, held.fields);
    if (start) void this.pump();
  }

  private enqueuePatch(id: string, fields: Partial<Annotation>) {
    const queued = this.queue.find((op): op is Extract<Op, { kind: "patch" }> => op.kind === "patch" && op.id === id);
    if (queued) queued.fields = { ...queued.fields, ...fields };
    else this.queue.push({ kind: "patch", id, fields });
  }

  private emit() {
    if (!this.disposed) this.h.onState(this.state);
    this.notify();
  }

  private notify() {
    const idle = this.failed !== null || (!this.busy && this.queue.length === 0 && this.held.size === 0);
    if (idle) this.waiters.splice(0).forEach((w) => w());
  }

  private async pump() {
    if (this.busy) return;
    this.busy = true;
    this.failed = null;
    this.emit();
    try {
      while (this.queue.length > 0) {
        const op = this.queue.shift()!;
        try {
          await this.run(op);
        } catch (e) {
          const err = e instanceof ApiError ? e : new ApiError((e as Error).message, 0, "error");
          if (err.retryable && (op.kind === "patch" || op.kind === "delete")) {
            // 保存失败：改动留在队列里（比后来的同一标注的改动更早），界面显示未保存，不丢内容
            if (op.kind === "patch") {
              const later = this.queue.find((o): o is Extract<Op, { kind: "patch" }> => o.kind === "patch" && o.id === op.id);
              if (later) later.fields = { ...op.fields, ...later.fields };
              else this.queue.unshift(op);
            } else this.queue.unshift(op);
            this.failed = err.message;
            break;
          }
          if (op.kind === "patch" || op.kind === "delete") {
            if (!this.disposed) this.h.onRejected(err.message); // 服务端按规则拒绝：这次改动作废
          } else op.reject(err); // 新建、核对、读取失败：调用方自己提示，不保留
          // 服务端拒绝（含陈旧修订号）后，重新读一次草稿，页面回到服务端的样子，并采纳它的修订号
          if (op.kind !== "reload" && !err.retryable) this.queue.unshift({ kind: "reload", resolve: () => {}, reject: () => {} });
        }
        this.emit();
      }
    } finally {
      this.busy = false;
      this.emit();
    }
  }

  private async run(op: Op) {
    const { sha, contextId } = this;
    switch (op.kind) {
      case "patch": {
        const r = await patchAnnotation(sha, contextId, this.revision, op.id, op.fields);
        this.adopt(r.revision);
        if (!this.disposed) this.h.onSaved(op.id, { ...r.data, ...this.pendingFor(op.id) });
        return;
      }
      case "delete": {
        const r = await deleteAnnotation(sha, contextId, this.revision, op.id);
        this.adopt(r.revision);
        return;
      }
      case "create": {
        const r = await createAnnotation(sha, contextId, this.revision, op.fields);
        this.adopt(r.revision);
        op.resolve(r.data);
        return;
      }
      case "check": {
        this.adopt(await putCheck(sha, contextId, this.revision, op.annotationId, op.result));
        op.resolve();
        return;
      }
      case "reload": {
        const draft = await loadDraft(sha);
        this.revision = draft.revision;
        if (!this.disposed) this.h.onReload(draft.annotations.map((a) => ({ ...a, ...this.pendingFor(a.id) })));
        op.resolve();
        return;
      }
    }
  }

  private adopt(revision: number | null) {
    if (revision !== null) this.revision = revision;
  }
}
