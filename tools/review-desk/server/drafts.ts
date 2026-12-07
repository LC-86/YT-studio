import { randomUUID } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import type { ReviewContext } from "./contexts.ts";
import type { PendingEdit } from "./edits.ts";
import { MediaError } from "./media.ts";
import { carriedFrom as carriedContent, type CheckResult, type RecheckItem } from "./recheck.ts";
import type { Registration } from "./registrations.ts";

/** 去向：本期修改 / 频道规则建议。 */
export const DESTINATIONS = ["this-episode", "channel-rule"] as const;
export type Destination = (typeof DESTINATIONS)[number];

/** 矩形，按画面宽高的比例（0–1）保存，不存像素。 */
export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}

/**
 * 一条标注。帧号为准，秒由帧号和帧率换算。
 * endFrame 为 null 表示时间点，否则是时间段的终点（晚于 startFrame）。
 */
export interface Annotation {
  id: string;
  startFrame: number;
  startSeconds: number;
  endFrame: number | null;
  endSeconds: number | null;
  rect: Rect | null;
  text: string;
  destination: Destination;
  /** 起始帧所在时刻的口播句子原文；由服务端填入，没有时间表或该时刻没有口播时为 null。 */
  spokenSentence: string | null;
  /** 复审时从“仍有问题”的旧标注带入的：旧标注的 id。主编新写的标注为 null。带入的标注在有效的复审上下文里不能改去向、不能单独删除。 */
  carriedFrom: string | null;
  createdAt: string;
  updatedAt: string;
}

/** 操作签名：方法、目标、载荷（键排序后的 JSON）；不含基于的修订号和操作标识本身。 */
const canon = (v: unknown): string =>
  v !== null && typeof v === "object" && !Array.isArray(v)
    ? `{${Object.keys(v as object).sort().map((k) => `${JSON.stringify(k)}:${canon((v as Record<string, unknown>)[k])}`).join(",")}}`
    : JSON.stringify(v) ?? "null";
const signature = (kind: string, target: string, payload: unknown) => `${kind}|${target}|${canon(payload)}`;

interface WriteCtx {
  baseRevision: unknown;
  opId: unknown;
}

/** 一次写请求交给草稿模块的三样东西：审片上下文、基于的草稿修订号、操作标识。 */
export interface WriteRequest {
  contextId: unknown;
  baseRevision?: unknown;
  opId?: unknown;
}

/** 从网址参数取：?context= &baseRevision= &opId=（opId：客户端生成的操作标识，重放不重复应用）。这里只解析，合不合格在写入时判。 */
export function writeRequest(query: URLSearchParams) {
  const rawBase = query.get("baseRevision");
  return {
    contextId: query.get("context"),
    baseRevision: rawBase === null ? undefined : /^\d+$/.test(rawBase) ? Number(rawBase) : Number.NaN,
    opId: query.get("opId") ?? undefined,
  };
}

export interface ResolvedContext {
  context: ReviewContext;
  registration: Registration | null;
}

/** 准入要问外面的两件事。 */
export interface DraftGate {
  /** 按上下文标识取回上下文（及它绑定的登记）；找不到、或不是这个版本的，抛错。 */
  resolveContext(contextId: unknown, sha: string): ResolvedContext;
  /** 不是当前编辑上下文就抛 409 not_editor。 */
  checkEditor(sha: string, contextId: string): void;
}

/**
 * 带入标注（复审“仍有问题”）是否锁定：参数是它带入自哪条旧标注。锁定只在有效的复审上下文里生效
 * （从待审列表进入的返修版本，且那条旧标注仍在复审对照里），手动选片或复审已失效时带入的标注和普通标注一样。
 */
type CarriedLock = (oldAnnotationId: string) => boolean;

/** 一个版本（按校验值）唯一的一份草稿。 */
export interface Draft {
  sha256: string;
  /**
   * 修订号：这个版本的草稿每写入一次加 1，单调递增（提交清空草稿后也不回到 0）。写请求必须带上它所基于的修订号，
   * 修订号对不上就是陈旧的写入，服务端拒绝（409 stale_draft_revision）；提交也要带网页所见的修订号。
   */
  revision: number;
  /** 最近应用过的写操作（客户端生成的操作标识 → 当时的结果）：同一操作重放不重复应用，直接返回当时的结果。 */
  ops?: { id: string; sig: string; result: unknown }[];
  fps: number;
  frameCount: number;
  annotations: Annotation[];
  /** 复审：主编对每条旧标注（按旧标注 id）的核对结果。也是草稿，自动保存。 */
  checks?: Record<string, CheckResult>;
  /** 待写改动（主编直接改的值，提交时才写进文件）。没有就没有这两项。 */
  edits?: PendingEdit[];
  /** 这些改动是对哪个本期数据目录做的：只有带同一个目录的登记提交时才写入。 */
  editsDataDir?: string;
}

export interface DraftVideo {
  fps: number;
  frameCount: number;
}

const bad = (message: string) => new MediaError("invalid_annotation", message, 400);
const isObj = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null && !Array.isArray(v);

function parseFrame(v: unknown, name: string, frameCount: number): number {
  if (typeof v !== "number" || !Number.isInteger(v) || v < 0 || v >= frameCount)
    throw bad(`${name} 必须是 0 到 ${frameCount - 1} 之间的整数帧号`);
  return v;
}

function parseRect(v: unknown): Rect {
  if (!isObj(v)) throw bad("rect 必须是 {x,y,w,h}，按画面宽高的比例（0–1）");
  const { x, y, w, h } = v;
  for (const n of [x, y, w, h]) if (typeof n !== "number" || !Number.isFinite(n)) throw bad("rect 的 x、y、w、h 必须是数字");
  const [rx, ry, rw, rh] = [x, y, w, h] as number[];
  const eps = 1e-9;
  if (rx < 0 || ry < 0 || rw <= 0 || rh <= 0 || rx + rw > 1 + eps || ry + rh > 1 + eps)
    throw bad("rect 必须落在画面内，坐标和宽高都是 0–1 的比例，宽高大于 0");
  return { x: rx, y: ry, w: rw, h: rh };
}

const round = (n: number) => Math.round(n * 1e6) / 1e6;

/** 取某版本某一时刻（秒）的口播句子原文。 */
export type SentenceLookup = (sha256: string, seconds: number) => string | null;

/**
 * 草稿存储：状态目录下 drafts/<校验值>.json，每次改动立即落盘。
 * 页面发起的写入和提交只能经 admit()：谁能写草稿的规则只在这里。
 */
export class DraftStore {
  private dir: string;
  constructor(
    stateDir: string,
    private sentenceAt: SentenceLookup,
    private gate: DraftGate,
  ) {
    this.dir = join(stateDir, "drafts");
  }

  /** 请求必须带有效的审片上下文。missing 是没带时的提示；不给则由取上下文那一步报错（提交走这条）。 */
  requireContext(sha: string, contextId: unknown, missing?: string): ResolvedContext {
    if (missing !== undefined && !contextId) throw new MediaError("context_required", missing, 400);
    return this.gate.resolveContext(contextId, sha);
  }

  /**
   * 写草稿（含提交）的唯一入口。按固定顺序：带审片上下文 → 上下文有效且属于这个版本 → 是当前编辑上下文
   * （别的页面接管后，旧页面的写一律 409 not_editor，什么都不改）；通过后拿到的写操作再依次做
   * 操作标识（重放）→ 修订号 → 带入标注的锁定。
   */
  admit(sha: string, request: WriteRequest, missing?: string) {
    const { context, registration } = this.requireContext(sha, request.contextId, missing);
    this.gate.checkEditor(sha, context.id);
    const w: WriteCtx = { baseRevision: request.baseRevision, opId: request.opId };
    const isLocked: CarriedLock = (oldId) =>
      !!registration && registration.previousReviewId !== null && registration.recheckItems.some((i) => i.annotationId === oldId);
    return {
      context,
      registration,
      create: (video: DraftVideo | undefined, input: unknown) => this.create(sha, video, input, w),
      update: (id: string, input: unknown) => this.update(sha, id, input, w, isLocked),
      remove: (id: string) => this.remove(sha, id, w, isLocked),
      changeEdits: <T>(video: DraftVideo | undefined, op: { kind: string; target: string; payload: unknown }, change: (draft: Draft) => T) =>
        this.changeEdits(sha, video, w, op, change),
      setCheck: (video: DraftVideo | undefined, oldId: string, result: CheckResult | null, carry: { text: string; startFrame: number; endFrame: number | null }) =>
        this.setCheck(sha, video, oldId, result, carry, w),
      /** 提交用：网页看到的草稿修订号必须就是当前的。不一致说明草稿在别处被改过，提交的不是主编看到的内容。 */
      draftAsSeen: (video: DraftVideo, seenRevision: unknown) => this.draftAsSeen(sha, video, seenRevision),
    };
  }

  private draftAsSeen(sha: string, video: DraftVideo, seenRevision: unknown): Draft {
    const draft = this.load(sha, video);
    if (typeof seenRevision !== "number" || !Number.isInteger(seenRevision))
      throw new MediaError("bad_request", "请求里缺少 draftRevision（网页所见的草稿修订号）", 400);
    if (seenRevision !== draft.revision)
      throw new MediaError("draft_revision_mismatch", `草稿已经变了（现在是修订 ${draft.revision}，你看到的是修订 ${seenRevision}），没有提交；请重新载入后确认内容再提交`, 409, {
        currentRevision: draft.revision,
      });
    return draft;
  }

  private file(sha: string) {
    return join(this.dir, `${sha}.json`);
  }

  private read(sha: string): Draft | null {
    const f = this.file(sha);
    if (!existsSync(f)) return null;
    const d = JSON.parse(readFileSync(f, "utf8")) as Draft;
    for (const a of d.annotations) a.carriedFrom ??= null; // 复审之前存的草稿没有这个字段
    d.revision ??= 0; // 加修订号之前存的草稿
    return d;
  }

  /** 写入一次：修订号加 1 并原子落盘。 */
  private write(draft: Draft) {
    draft.revision += 1;
    mkdirSync(this.dir, { recursive: true });
    const tmp = `${this.file(draft.sha256)}.${process.pid}.tmp`;
    writeFileSync(tmp, JSON.stringify(draft, null, 2));
    renameSync(tmp, this.file(draft.sha256)); // 原子替换，不会留下写了一半的草稿
  }

  /** 草稿已有则用草稿里记的帧率；否则要求这个版本在本次运行里打开过。 */
  private load(sha: string, video: DraftVideo | undefined): Draft {
    const existing = this.read(sha);
    if (existing) return existing;
    if (!video) throw new MediaError("unknown_video", "这个版本还没有打开过，也没有草稿", 404);
    return { sha256: sha, revision: 0, fps: video.fps, frameCount: video.frameCount, annotations: [] };
  }

  /**
   * 写请求的前置检查。先看操作标识：这个操作已经应用过（回执丢了、客户端重试），就不再检查修订号、不重复应用，
   * 返回当时的结果（{replayed}）；否则检查基于的修订号必须是当前的：缺少 400，对不上 409（陈旧写入）。
   */
  private begin(draft: Draft, w: WriteCtx, sig: string): { replayed: true; result: unknown } | { replayed: false } {
    if (typeof w.opId !== "string" || !/^[\w-]{8,64}$/.test(w.opId))
      throw new MediaError("op_id_required", "写草稿的请求必须带 opId（客户端生成的操作标识，8–64 位字母数字或连字符）", 400);
    const done = draft.ops?.find((o) => o.id === w.opId);
    if (done && done.sig !== sig)
      throw new MediaError("op_id_reused", "这个操作标识已经用于另一个操作（方法、目标或内容不同）；每个操作要用新的标识，只有重试同一个操作才用原来的标识", 409);
    if (done) return { replayed: true, result: done.result };
    this.checkBase(draft, w.baseRevision);
    return { replayed: false };
  }

  /** 记下这次操作的结果（和草稿一起原子落盘），只留最近 100 个。 */
  private remember(draft: Draft, w: WriteCtx, sig: string, result: unknown) {
    draft.ops = [...(draft.ops ?? []), { id: w.opId as string, sig, result }].slice(-100);
  }

  /** 写请求基于的修订号必须是当前修订号：缺少是 400，对不上是 409（陈旧写入）。 */
  private checkBase(draft: Draft, baseRevision: unknown): void {
    if (typeof baseRevision !== "number" || !Number.isInteger(baseRevision) || baseRevision < 0)
      throw new MediaError("base_revision_required", "写草稿的请求必须带 baseRevision（它所基于的草稿修订号，非负整数）", 400);
    if (baseRevision !== draft.revision)
      throw new MediaError(
        "stale_draft_revision",
        `草稿已经不是你看到的那一版（现在是修订 ${draft.revision}，你基于修订 ${baseRevision}），这次写入被拒绝；请重新载入草稿再改`,
        409,
        { currentRevision: draft.revision },
      );
  }

  /** 当前草稿修订号（没有草稿文件为 0）。 */
  revisionOf(sha: string): number {
    return this.read(sha)?.revision ?? 0;
  }

  get(sha: string, video?: DraftVideo): Draft {
    return this.load(sha, video);
  }

  /** 手工新建的标注不带 carriedFrom（只有复审带入有），HTTP 请求里的同名字段会被忽略。 */
  private create(sha: string, video: DraftVideo | undefined, input: unknown, w: WriteCtx): Annotation {
    const draft = this.load(sha, video);
    const sig = signature("create", "", input);
    const b = this.begin(draft, w, sig);
    if (b.replayed) return b.result as Annotation;
    const a = this.build(draft, input, null);
    this.remember(draft, w, sig, a);
    this.write(draft);
    return a;
  }

  /** 按请求内容生成一条标注并放进（内存里的）草稿，不落盘。 */
  private build(draft: Draft, input: unknown, carriedFrom: string | null): Annotation {
    if (!isObj(input)) throw bad("请求体必须是对象");
    const now = new Date().toISOString();
    const a: Annotation = {
      id: randomUUID(),
      startFrame: 0,
      startSeconds: 0,
      endFrame: null,
      endSeconds: null,
      rect: null,
      text: "",
      destination: "this-episode",
      spokenSentence: null,
      carriedFrom,
      createdAt: now,
      updatedAt: now,
    };
    this.apply(a, input, draft, true);
    draft.annotations.push(a);
    return a;
  }

  private update(sha: string, id: string, input: unknown, w: WriteCtx, isLocked: CarriedLock): Annotation {
    const draft = this.load(sha, undefined);
    const sig = signature("update", id, input);
    const b = this.begin(draft, w, sig);
    if (b.replayed) return b.result as Annotation;
    const a = draft.annotations.find((x) => x.id === id);
    if (!a) throw new MediaError("annotation_not_found", "没有这条标注", 404);
    if (!isObj(input)) throw bad("请求体必须是对象");
    if (a.carriedFrom && isLocked(a.carriedFrom) && "destination" in input && input.destination !== "this-episode")
      throw new MediaError("carried_annotation_locked", "这条是从上一份意见带入的“仍有问题”标注，去向只能是本期修改；要改成已解决，请在复审列表里改标", 409);
    const next = { ...a };
    this.apply(next, input, draft, false);
    next.updatedAt = new Date().toISOString();
    draft.annotations[draft.annotations.indexOf(a)] = next;
    this.remember(draft, w, sig, next);
    this.write(draft);
    return next;
  }

  /**
   * 提交后清空：标注和核对结果清掉，但保留文件和修订号（修订号继续增加，旧页面的陈旧写入不会碰巧对上）。
   * 待写改动只有这次提交带走了（edits 为 true）才清；没带走的留着。
   */
  clear(sha: string, opts: { edits?: boolean } = {}): void {
    const old = this.read(sha);
    if (!old) return;
    this.write({ ...old, annotations: [], checks: undefined, ops: [], ...(opts.edits ? { edits: undefined, editsDataDir: undefined } : {}) });
  }

  /**
   * 改待写改动：和标注一样校验修订号和操作标识。change 在内存里的草稿上改，抛错则什么都不落盘；
   * 重放同一个操作返回当时的结果，不再调用 change。
   */
  private changeEdits<T>(sha: string, video: DraftVideo | undefined, w: WriteCtx, op: { kind: string; target: string; payload: unknown }, change: (draft: Draft) => T): T {
    const draft = this.load(sha, video);
    const sig = signature(op.kind, op.target, op.payload);
    const b = this.begin(draft, w, sig);
    if (b.replayed) return b.result as T;
    const result = change(draft);
    if (!draft.edits?.length) {
      delete draft.edits;
      delete draft.editsDataDir;
    }
    this.remember(draft, w, sig, result);
    this.write(draft);
    return result;
  }

  private remove(sha: string, id: string, w: WriteCtx, isLocked: CarriedLock): void {
    const draft = this.load(sha, undefined);
    const sig = signature("delete", id, null);
    if (this.begin(draft, w, sig).replayed) return;
    const i = draft.annotations.findIndex((x) => x.id === id);
    if (i < 0) throw new MediaError("annotation_not_found", "没有这条标注", 404);
    const carriedFrom = draft.annotations[i].carriedFrom;
    if (carriedFrom && isLocked(carriedFrom))
      throw new MediaError("carried_annotation_cannot_delete", "这条是从上一份意见带入的“仍有问题”标注，不能单独删除；要去掉它，请在复审列表里把那条旧标注改标为已解决", 409);
    draft.annotations.splice(i, 1);
    this.remember(draft, w, sig, null);
    this.write(draft);
  }

  /**
   * 复审不变量：每条结果为“仍有问题”的旧标注，草稿里必须有一条对应的、去向为本期修改的带入标注。
   * 手动选片下可以自由删除和修改带入标注（C13），所以进入有效的复审时由服务端核对并补回：缺了就按原带入规则补（旧文字、
   * 旧位置、不带框选），去向被改掉的改回本期修改；主编改写过的文字和位置保留。没有要补的不写草稿。返回是否改动了草稿。
   */
  restoreCarried(sha: string, items: RecheckItem[]): boolean {
    const draft = this.read(sha);
    if (!draft) return false; // 没有草稿也就没有核对结果
    let changed = false;
    for (const item of items) {
      if (draft.checks?.[item.annotationId] !== "unresolved") continue;
      const a = draft.annotations.find((x) => x.carriedFrom === item.annotationId);
      if (!a) {
        const c = carriedContent(item, draft.frameCount);
        this.build(draft, { startFrame: c.startFrame, endFrame: c.endFrame, text: c.text }, item.annotationId);
        changed = true;
      } else if (a.destination !== "this-episode") {
        a.destination = "this-episode";
        a.updatedAt = new Date().toISOString();
        changed = true;
      }
    }
    if (changed) this.write(draft);
    return changed;
  }

  /**
   * 复审核对：记下对一条旧标注的结果。仍有问题 → 带入一条本期修改标注（已带入则不重复，保留主编改写的内容）；
   * 已解决或清除（null）→ 移除带入的那条。carry 给出带入标注的初始内容。
   */
  private setCheck(sha: string, video: DraftVideo | undefined, oldId: string, result: CheckResult | null, carry: { text: string; startFrame: number; endFrame: number | null }, w: WriteCtx) {
    const draft = this.load(sha, video);
    const sig = signature("check", oldId, result);
    if (this.begin(draft, w, sig).replayed) return;
    const had = draft.annotations.find((a) => a.carriedFrom === oldId);
    if (result === "unresolved" && !had) {
      this.build(draft, { startFrame: carry.startFrame, endFrame: carry.endFrame, text: carry.text }, oldId);
    } else if (result !== "unresolved" && had) {
      draft.annotations = draft.annotations.filter((a) => a !== had);
    }
    const checks = { ...(draft.checks ?? {}) };
    if (result === null) delete checks[oldId];
    else checks[oldId] = result;
    draft.checks = checks;
    this.remember(draft, w, sig, { annotationId: oldId, result });
    this.write(draft);
  }
  /** 把请求里出现的字段校验后写入标注；没出现的字段不变。 */
  private apply(a: Annotation, input: Record<string, unknown>, draft: Draft, creating: boolean) {
    const { fps, frameCount } = draft;
    if (creating || "startFrame" in input) a.startFrame = parseFrame(input.startFrame, "startFrame", frameCount);
    if ("endFrame" in input) a.endFrame = input.endFrame === null ? null : parseFrame(input.endFrame, "endFrame", frameCount);
    if (a.endFrame !== null && a.endFrame <= a.startFrame) {
      if ("startFrame" in input && !("endFrame" in input))
        throw bad(`起点必须早于终点（这条标注的终点在第 ${a.endFrame} 帧）；要把起点挪到终点之后，请先把终点改回时间点`);
      throw bad("endFrame 必须晚于 startFrame；时间点标注不要填 endFrame");
    }
    a.startSeconds = round(a.startFrame / fps);
    a.endSeconds = a.endFrame === null ? null : round(a.endFrame / fps);
    // 口播句子随起始帧：取这一帧画面中点的时刻（与网页跳帧落点一致）所在的句子
    if (creating || "startFrame" in input) a.spokenSentence = this.sentenceAt(draft.sha256, (a.startFrame + 0.5) / fps);
    if ("rect" in input) a.rect = input.rect === null ? null : parseRect(input.rect);
    if ("text" in input) {
      if (typeof input.text !== "string") throw bad("text 必须是字符串");
      a.text = input.text;
    }
    if ("destination" in input) {
      if (!DESTINATIONS.includes(input.destination as Destination)) throw bad("destination 只能是 this-episode 或 channel-rule");
      a.destination = input.destination as Destination;
    }
  }
}
