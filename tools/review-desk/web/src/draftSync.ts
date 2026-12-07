import { acquireEdit, ApiError, createAnnotation, deleteAnnotation, loadDraft, patchAnnotation, type Annotation } from "./drafts.ts";
import { deleteEdit, discardEdits, loadCaptions, putEdit, type Captions, type EditInput } from "./edits.ts";
import { putCheck, type CheckResult } from "./recheck.ts";

/**
 * 草稿同步：页面和服务端草稿之间的所有读写经这一个队列，一次只发一个请求，按顺序，每个请求带上它基于的修订号、
 * 一个客户端生成的操作标识（opId）和审片上下文。
 *
 * 同一个版本同时只有一个页面能编辑（服务端的编辑权，见 server/editors.ts）。所以：
 * - 不会有两次保存乱序到达；“已写成功但回执丢了”的保存请求原样（同一个 opId、同样内容）留在队列里重试，
 *   服务端认出已应用过的操作，返回当时的结果。已发出过的请求不再和后来的编辑合并。
 * - 失去编辑权（别的页面打开了同一个版本，服务端回 not_editor；或草稿修订对不上）：本页整体变只读（lost），队列暂停，
 *   没确认的输入原样留着给主编看，**不自动写回**。主编点“在这里继续编辑”才重新取得编辑权，并重新载入完整草稿，之后才能编辑和提交。
 * - 服务端按规则拒绝的其他改动（4xx）作废并重新读草稿，同时记一笔：下一次 flush() 会抛错一次，让主编先看到提示。
 * - 读草稿失败也是失败：保留失败状态和重试入口，不显示“已保存”。
 * flush() 只有在本地内容确实已被服务端确认时才成功。
 *
 * 直接改动（字幕待写改动）也走这个队列：顺序、修订号、opId、失败重试和失去编辑权的处理和标注一样。
 * 被服务端按规则拒绝（改前值对不上、租约被占等）由调用方的 Promise 带回。
 */
export type SaveStatus = "saved" | "saving" | "failed" | "lost";
export interface SyncState {
  status: SaveStatus;
  /** failed / lost 时的原因。 */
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
  /** 读到套上待写改动后的字幕；这个版本不能直接改时为 null。error 是读不出来的原因。 */
  onCaptions(captions: Captions | null, error: string | null): void;
  /** 重新取得了编辑权并载入了完整草稿。 */
  onAcquired(): void;
}

export type EditChange = { put: EditInput } | { remove: string } | { discard: true };
type Base = { opId: string; attempted: boolean };
type Op = Base &
  (
    | { kind: "patch"; id: string; fields: Partial<Annotation> }
    | { kind: "delete"; id: string }
    | { kind: "create"; fields: Partial<Annotation>; resolve: (a: Annotation) => void; reject: (e: unknown) => void }
    | { kind: "check"; annotationId: string; result: CheckResult | null; resolve: () => void; reject: (e: unknown) => void }
    | { kind: "reload" }
    | { kind: "edit"; change: EditChange; resolve: () => void; reject: (e: unknown) => void }
    /** 重新取得编辑权（“在这里继续编辑”）。 */
    | { kind: "acquire" }
  );
type PatchOp = Extract<Op, { kind: "patch" }>;

const newOp = () => ({ opId: crypto.randomUUID(), attempted: false });
/** 失去编辑权：别的页面接管了（not_editor），或草稿修订已不是本页所见（stale）。 */
const LOST = new Set(["not_editor", "stale_draft_revision"]);

export class DraftSync {
  /** 最近一次确认的服务端草稿修订号。 */
  revision = 0;
  private queue: Op[] = [];
  private held = new Map<string, { fields: Partial<Annotation>; timer: ReturnType<typeof setTimeout> }>();
  private busy = false;
  /** 最近一次完整载入草稿的操作；未载入或正在读取时为 null。 */
  private loadedDraft: Extract<Op, { kind: "reload" }> | null = null;
  private failed: string | null = null;
  private lost: string | null = null;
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
    if (this.lost) return { status: "lost", error: this.lost };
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

  /** 写一次直接改动（新建或合并、撤销一条、全部放弃）；成功后字幕已按服务端结果刷新。 */
  edit(change: EditChange): Promise<void> {
    return new Promise((resolve, reject) => {
      this.queue.push({ ...newOp(), kind: "edit", change, resolve, reject });
      void this.pump();
    });
  }

  /** 失去编辑权时，还没被确认的字幕改字。 */
  unconfirmedEdits(): string[] {
    return this.queue.flatMap((op) => (op.kind === "edit" && "put" in op.change && typeof op.change.put.after === "string" ? [op.change.put.after] : []));
  }

  /** 排在已有操作之后重新读草稿（也用来采纳服务端当前的修订号）。失败会进入失败状态，可重试。 */
  reload(): void {
    this.queue.push({ ...newOp(), kind: "reload" });
    void this.pump();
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

  /** 服务端在别处（如提交）告诉本页已失去编辑权。 */
  markLost(message: string) {
    this.lost = message;
    this.emit();
  }

  /** 失去编辑权时，本页还没被服务端确认的文字改动（只读提示里原样显示给主编看，不自动写回）。 */
  unconfirmed(): { annotationId: string; fields: Partial<Annotation> }[] {
    const ids = new Set<string>([...this.held.keys(), ...this.queue.flatMap((op) => (op.kind === "patch" ? [op.id] : []))]);
    return [...ids].map((annotationId) => ({ annotationId, fields: this.pendingFor(annotationId) }));
  }

  /**
   * “在这里继续编辑”：丢掉本页没确认的改动（不写回），重新取得编辑权并重新载入完整草稿，之后才能编辑和提交。
   * 取得或载入失败则保留失败状态，可再点。
   */
  reacquire(): void {
    if (!this.lost) return;
    this.lost = null;
    for (const h of this.held.values()) clearTimeout(h.timer);
    this.held.clear();
    for (const op of this.queue) if (op.kind === "create" || op.kind === "check" || op.kind === "edit") op.reject(new Error("已放弃这次改动"));
    this.dropped = null;
    this.queue = [
      { ...newOp(), kind: "acquire" },
      { ...newOp(), kind: "reload" },
    ];
    void this.pump();
  }

  /** 把停顿等待中的文字立刻放进队列并开始发送（失焦、关页面前）。 */
  releaseAll() {
    for (const id of [...this.held.keys()]) this.release(id, false);
    void this.pump();
  }

  /**
   * 提交前必须已经载入完整草稿；只等待用户看得到的改动落盘，不在提交时取编辑权或重试读草稿。
   * 只有当前本地内容确实已被服务端确认才返回修订号。
   */
  async flush(): Promise<number> {
    const loading = () => !this.lost && (!this.loadedDraft || this.queue.some((op) => op.kind === "acquire" || op.kind === "reload"));
    // 草稿读取正在进行（排着队或在路上）：等它读完再判断，不让主编再点一次。读取失败、失去编辑权时队列会停下，不会一直等。
    if (loading() && !this.failed && (this.busy || this.queue.length > 0)) {
      await new Promise<void>((resolve) => {
        this.waiters.push(resolve);
        this.notify();
      });
    }
    const shownDraft = this.loadedDraft;
    if (loading()) {
      if (this.failed) throw new Error(`草稿没有保存成功，没有提交：${this.failed}。请点“重试保存”，确认草稿内容后再提交`);
      throw new Error("草稿还在载入，没有提交。请等完整草稿显示后再提交");
    }
    this.releaseAll();
    await new Promise<void>((resolve) => {
      this.waiters.push(resolve);
      this.notify();
    });
    if (this.lost) throw new Error(`这个版本已在另一个页面打开，本页的改动没有保存，没有提交：${this.lost}`);
    if (this.failed) throw new Error(`草稿没有保存成功，没有提交：${this.failed}。输入的内容还留在页面上，点“重试保存”或稍后再提交`);
    if (this.dropped) {
      const why = this.dropped;
      this.dropped = null;
      throw new Error(`有改动被服务端拒绝作废了（${why}），页面已恢复成服务端的内容，没有提交；请确认页面上的内容后再提交`);
    }
    if (shownDraft !== this.loadedDraft) throw new Error("页面刚重新载入了草稿，没有提交；请确认页面上的内容后再提交");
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
    const idle = this.failed !== null || this.lost !== null || (!this.busy && this.queue.length === 0 && this.held.size === 0);
    if (idle) this.waiters.splice(0).forEach((w) => w());
  }

  private async pump() {
    if (this.busy || this.lost) return;
    this.busy = true;
    this.failed = null;
    this.emit();
    try {
      while (this.queue.length > 0 && !this.lost) {
        const op = this.queue.shift()!;
        op.attempted = true;
        try {
          await this.run(op);
        } catch (e) {
          const err = e instanceof ApiError ? e : new ApiError((e as Error).message, 0, "error");
          if (LOST.has(err.code)) {
            // 失去编辑权：队列暂停，没确认的输入留着给主编看；等主编点“在这里继续编辑”
            if (op.kind === "acquire") this.queue = [];
            else this.queue.unshift(op);
            this.lost = err.message;
            break;
          }
          if (err.retryable || op.kind === "reload" || op.kind === "acquire") {
            // 可能已经写成功只是回执丢了（或读不到草稿）：原样留在队列最前面、同一个 opId 重试；界面显示未保存，不丢内容
            this.queue.unshift(op);
            this.failed = err.message;
            break;
          }
          if (op.kind === "patch" || op.kind === "delete") {
            this.dropped = err.message;
            if (!this.disposed) this.h.onRejected(err.message); // 服务端按规则拒绝：这次改动作废
          } else if (op.kind === "create" || op.kind === "check" || op.kind === "edit") op.reject(err); // 新建、核对、直接改动被拒：调用方自己提示
          // 服务端拒绝后，重新读一次草稿，页面回到服务端的样子，并采纳它的修订号
          this.queue.unshift({ ...newOp(), kind: "reload" });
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
        this.loadedDraft = null;
        const draft = await loadDraft(sha);
        this.revision = draft.revision;
        if (!this.disposed) this.h.onReload(draft.annotations.map((a) => ({ ...a, ...this.pendingFor(a.id) })));
        await this.readCaptions();
        this.loadedDraft = op;
        return;
      }
      case "edit": {
        const c = op.change;
        const r =
          "put" in c ? await putEdit(sha, contextId, this.revision, op.opId, c.put)
          : "remove" in c ? await deleteEdit(sha, contextId, this.revision, op.opId, c.remove)
          : await discardEdits(sha, contextId, this.revision, op.opId);
        this.adopt(r.revision);
        await this.readCaptions();
        op.resolve();
        return;
      }
      case "acquire": {
        await acquireEdit(sha, contextId);
        if (!this.disposed) this.h.onAcquired();
        return;
      }
    }
  }

  /** 字幕读不出来（words.json 坏了等）不挡标注；没连上、服务出错才算这次操作失败、留着重试。 */
  private async readCaptions() {
    try {
      const captions = await loadCaptions(this.sha, this.contextId);
      if (!this.disposed) this.h.onCaptions(captions, null);
    } catch (e) {
      if (!(e instanceof ApiError) || e.retryable) throw e;
      if (!this.disposed) this.h.onCaptions(null, e.code === "edits_unavailable" ? null : e.message);
    }
  }

  private adopt(revision: number | null) {
    if (revision !== null) this.revision = revision;
  }
}
