import { ApiError, createAnnotation, deleteAnnotation, loadDraft, patchAnnotation, type Annotation } from "./drafts.ts";
import { putCheck, type CheckResult } from "./recheck.ts";

/**
 * 草稿同步：页面和服务端草稿之间的所有读写经这一个队列，一次只发一个请求，按顺序，每个请求带上它基于的修订号
 * 和一个客户端生成的操作标识（opId）。
 *
 * - 不会有两次保存乱序到达（#15 R3）。
 * - “已写成功但回执丢了”：保存请求保留原样（同一个 opId、同样内容）留在队列里重试，服务端认出已应用过的操作，
 *   直接返回当时的结果和当前修订号；已发出过的请求不再和后来的编辑合并（否则同一个 opId 会对应不同内容）。
 * - 真正的修订冲突（409，别处改了同一份草稿）绝不能靠丢弃本地改动变成“保存成功”：本地输入原样保留，
 *   队列暂停，状态是 conflict，必须选择“用我的覆盖”（基于最新修订重发）或“放弃我的改动”（载入服务端内容）之后才继续，
 *   不选择就不能提交。
 * - 服务端按规则拒绝的其他改动（4xx）作废并重新读草稿，同时记一笔：下一次 flush() 会抛错一次，
 *   让主编先看到提示、确认页面内容再提交。flush() 只有在本地内容确实已被服务端确认时才成功，队列因丢弃而清空不算。
 */
export type SaveStatus = "saved" | "saving" | "failed" | "conflict";
export interface SyncState {
  status: SaveStatus;
  /** failed / conflict 时的原因。 */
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

type Base = { opId: string; attempted: boolean };
type Op = Base &
  (
    | { kind: "patch"; id: string; fields: Partial<Annotation> }
    | { kind: "delete"; id: string }
    | { kind: "create"; fields: Partial<Annotation>; resolve: (a: Annotation) => void; reject: (e: unknown) => void }
    | { kind: "check"; annotationId: string; result: CheckResult | null; resolve: () => void; reject: (e: unknown) => void }
    | { kind: "reload"; resolve: () => void; reject: (e: unknown) => void }
    /** 只采纳服务端当前的修订号（“用我的覆盖”时用），不动页面内容。 */
    | { kind: "adopt" }
  );
type PatchOp = Extract<Op, { kind: "patch" }>;

const newOp = () => ({ opId: crypto.randomUUID(), attempted: false });
const STALE = "stale_draft_revision";

export class DraftSync {
  /** 最近一次确认的服务端草稿修订号。 */
  revision = 0;
  private queue: Op[] = [];
  private held = new Map<string, { fields: Partial<Annotation>; timer: ReturnType<typeof setTimeout> }>();
  private busy = false;
  private failed: string | null = null;
  private conflict: string | null = null;
  /** 自上次 flush 以来有改动被服务端拒绝作废。 */
  private dropped: string | null = null;
  private waiters: (() => void)[] = [];
  private disposed = false;

  constructor(
    private sha: string,
    private contextId: string,
    private h: SyncHandlers,
  ) {}

  get state(): SyncState {
    if (this.conflict) return { status: "conflict", error: this.conflict };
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
    this.queue = this.queue.filter((op) => !(op.kind === "patch" && op.id === id && !op.attempted));
    this.queue.push({ ...newOp(), kind: "delete", id });
    void this.pump();
  }

  create(fields: Partial<Annotation>): Promise<Annotation> {
    return new Promise((resolve, reject) => {
      this.queue.push({ ...newOp(), kind: "create", fields, resolve, reject });
      void this.pump();
    });
  }

  check(annotationId: string, result: CheckResult | null): Promise<void> {
    return new Promise((resolve, reject) => {
      this.queue.push({ ...newOp(), kind: "check", annotationId, result, resolve, reject });
      void this.pump();
    });
  }

  /** 排在已有操作之后重新读草稿（也用来采纳服务端当前的修订号）。 */
  reload(): Promise<void> {
    return new Promise((resolve, reject) => {
      this.queue.push({ ...newOp(), kind: "reload", resolve, reject });
      void this.pump();
    });
  }

  /** 还没落盘的本地改动（停顿等待中的、排着队的），按标注。 */
  pendingFor(id: string): Partial<Annotation> {
    const queued = this.queue.filter((op): op is PatchOp => op.kind === "patch" && op.id === id);
    return Object.assign({}, ...queued.map((op) => op.fields), this.held.get(id)?.fields);
  }

  /** 失败之后再试一次（继续编辑也会自动重试）。 */
  retry() {
    void this.pump();
  }

  /**
   * 冲突之后必须二选一：overwrite = 用我的内容覆盖（采纳服务端当前修订号后把我的改动重发）；
   * discard = 放弃我的改动（清掉还没确认的，载入服务端内容）。
   */
  resolveConflict(choice: "overwrite" | "discard"): void {
    if (!this.conflict) return;
    this.conflict = null;
    if (choice === "overwrite") {
      this.queue.unshift({ ...newOp(), kind: "adopt" });
    } else {
      for (const h of this.held.values()) clearTimeout(h.timer);
      this.held.clear();
      for (const op of this.queue) if (op.kind === "create" || op.kind === "check") op.reject(new Error("已放弃这次改动"));
      this.queue = [];
      this.queue.push({ ...newOp(), kind: "reload", resolve: () => {}, reject: () => {} });
    }
    this.dropped = null;
    void this.pump();
  }

  /** 把停顿等待中的文字立刻放进队列并开始发送（失焦、关页面前）。 */
  releaseAll() {
    for (const id of [...this.held.keys()]) this.release(id, false);
    void this.pump();
  }

  /**
   * 提交前：发出全部还没发的改动，等队列清空。只有当前本地内容确实已被服务端确认才返回修订号；
   * 保存失败、未解决的冲突、有改动被服务端拒绝作废都抛错——此时不能提交。
   */
  async flush(): Promise<number> {
    this.releaseAll();
    void this.pump(); // 失败状态下也重试一次
    await new Promise<void>((resolve) => {
      this.waiters.push(resolve);
      this.notify();
    });
    if (this.conflict) throw new Error(`草稿在别处被改过，你的改动还没保存，没有提交：${this.conflict}。请先选择“用我的内容覆盖”或“放弃我的改动”`);
    if (this.failed) throw new Error(`草稿没有保存成功，没有提交：${this.failed}。输入的内容还留在页面上，点“重试保存”或稍后再提交`);
    if (this.dropped) {
      const why = this.dropped;
      this.dropped = null;
      throw new Error(`有改动被服务端拒绝作废了（${why}），页面已恢复成服务端的内容，没有提交；请确认页面上的内容后再提交`);
    }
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

  /** 并入同一标注“还没发出过”的排队改动；发出过的（可能已经落盘）保持原样，同一个 opId 永远对应同样的内容。 */
  private enqueuePatch(id: string, fields: Partial<Annotation>) {
    const queued = this.queue.find((op): op is PatchOp => op.kind === "patch" && op.id === id && !op.attempted);
    if (queued) queued.fields = { ...queued.fields, ...fields };
    else this.queue.push({ ...newOp(), kind: "patch", id, fields });
  }

  private emit() {
    if (!this.disposed) this.h.onState(this.state);
    this.notify();
  }

  private notify() {
    const idle = this.failed !== null || this.conflict !== null || (!this.busy && this.queue.length === 0 && this.held.size === 0);
    if (idle) this.waiters.splice(0).forEach((w) => w());
  }

  private async pump() {
    if (this.busy || this.conflict) return;
    this.busy = true;
    this.failed = null;
    this.emit();
    try {
      while (this.queue.length > 0 && !this.conflict) {
        const op = this.queue.shift()!;
        op.attempted = true;
        try {
          await this.run(op);
        } catch (e) {
          const err = e instanceof ApiError ? e : new ApiError((e as Error).message, 0, "error");
          // 除了读取，所有写操作都保留：可能已经写成功只是回执丢了，丢掉它页面和服务端就对不上了
          const keepable = op.kind !== "reload" && op.kind !== "adopt";
          if (err.retryable && (keepable || op.kind === "adopt")) {
            // 保存失败（可能已经写成功只是回执丢了）：原样留在队列最前面，同一个 opId 重试；界面显示未保存，不丢内容
            this.queue.unshift(op);
            this.failed = err.message;
            break;
          }
          if (err.code === STALE) {
            // 真正的修订冲突：不丢弃本地改动，也不把它变成“保存成功”。暂停队列，等主编选择。
            if (keepable) this.queue.unshift(op);
            this.conflict = err.message;
            break;
          }
          if (op.kind === "patch" || op.kind === "delete") {
            this.dropped = err.message;
            if (!this.disposed) this.h.onRejected(err.message); // 服务端按规则拒绝：这次改动作废
          } else if (op.kind !== "adopt") op.reject(err); // 新建、核对、读取被拒：调用方自己提示
          // 服务端拒绝后，重新读一次草稿，页面回到服务端的样子，并采纳它的修订号
          if (op.kind !== "reload" && !err.retryable) this.queue.unshift({ ...newOp(), kind: "reload", resolve: () => {}, reject: () => {} });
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
        const r = await patchAnnotation(sha, contextId, this.revision, op.opId, op.id, op.fields);
        this.adopt(r.revision);
        if (!this.disposed) this.h.onSaved(op.id, { ...r.data, ...this.pendingFor(op.id) });
        return;
      }
      case "delete": {
        const r = await deleteAnnotation(sha, contextId, this.revision, op.opId, op.id);
        this.adopt(r.revision);
        return;
      }
      case "create": {
        const r = await createAnnotation(sha, contextId, this.revision, op.opId, op.fields);
        this.adopt(r.revision);
        op.resolve(r.data);
        return;
      }
      case "check": {
        this.adopt(await putCheck(sha, contextId, this.revision, op.opId, op.annotationId, op.result));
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
      case "adopt": {
        this.revision = (await loadDraft(sha)).revision;
        return;
      }
    }
  }

  private adopt(revision: number | null) {
    if (revision !== null) this.revision = revision;
  }
}
