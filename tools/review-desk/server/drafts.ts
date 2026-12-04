import { randomUUID } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { MediaError } from "./media.ts";
import type { CheckResult } from "./recheck.ts";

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

/**
 * 带入标注（复审“仍有问题”）是否锁定：参数是它带入自哪条旧标注。锁定只在有效的复审上下文里生效
 * （从待审列表进入的返修版本，且那条旧标注仍在复审对照里），手动选片或复审已失效时带入的标注和普通标注一样。
 */
export type CarriedLock = (oldAnnotationId: string) => boolean;

/** 一个版本（按校验值）唯一的一份草稿。 */
export interface Draft {
  sha256: string;
  fps: number;
  frameCount: number;
  annotations: Annotation[];
  /** 复审：主编对每条旧标注（按旧标注 id）的核对结果。也是草稿，自动保存。 */
  checks?: Record<string, CheckResult>;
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

/** 草稿存储：状态目录下 drafts/<校验值>.json，每次改动立即落盘。 */
export class DraftStore {
  private dir: string;
  constructor(
    stateDir: string,
    private sentenceAt: SentenceLookup = () => null,
  ) {
    this.dir = join(stateDir, "drafts");
  }

  private file(sha: string) {
    return join(this.dir, `${sha}.json`);
  }

  private read(sha: string): Draft | null {
    const f = this.file(sha);
    if (!existsSync(f)) return null;
    const d = JSON.parse(readFileSync(f, "utf8")) as Draft;
    for (const a of d.annotations) a.carriedFrom ??= null; // 复审之前存的草稿没有这个字段
    return d;
  }

  private write(draft: Draft) {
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
    return { sha256: sha, fps: video.fps, frameCount: video.frameCount, annotations: [] };
  }

  get(sha: string, video?: DraftVideo): Draft {
    return this.load(sha, video);
  }

  /** carriedFrom 只给服务端内部（复审带入）用，HTTP 请求里的同名字段会被忽略。 */
  create(sha: string, video: DraftVideo | undefined, input: unknown, carriedFrom: string | null = null): Annotation {
    const draft = this.load(sha, video);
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
    this.write(draft);
    return a;
  }

  update(sha: string, id: string, input: unknown, isLocked: CarriedLock = () => false): Annotation {
    const draft = this.load(sha, undefined);
    const a = draft.annotations.find((x) => x.id === id);
    if (!a) throw new MediaError("annotation_not_found", "没有这条标注", 404);
    if (!isObj(input)) throw bad("请求体必须是对象");
    if (a.carriedFrom && isLocked(a.carriedFrom) && "destination" in input && input.destination !== "this-episode")
      throw new MediaError("carried_annotation_locked", "这条是从上一份意见带入的“仍有问题”标注，去向只能是本期修改；要改成已解决，请在复审列表里改标", 409);
    const next = { ...a };
    this.apply(next, input, draft, false);
    next.updatedAt = new Date().toISOString();
    draft.annotations[draft.annotations.indexOf(a)] = next;
    this.write(draft);
    return next;
  }

  /** 提交后清空：删除这个版本的草稿文件。 */
  clear(sha: string): void {
    rmSync(this.file(sha), { force: true });
  }

  remove(sha: string, id: string, isLocked: CarriedLock = () => false): void {
    const draft = this.load(sha, undefined);
    const i = draft.annotations.findIndex((x) => x.id === id);
    if (i < 0) throw new MediaError("annotation_not_found", "没有这条标注", 404);
    const carriedFrom = draft.annotations[i].carriedFrom;
    if (carriedFrom && isLocked(carriedFrom))
      throw new MediaError("carried_annotation_cannot_delete", "这条是从上一份意见带入的“仍有问题”标注，不能单独删除；要去掉它，请在复审列表里把那条旧标注改标为已解决", 409);
    draft.annotations.splice(i, 1);
    this.write(draft);
  }

  /**
   * 复审核对：记下对一条旧标注的结果。仍有问题 → 带入一条本期修改标注（已带入则不重复，保留主编改写的内容）；
   * 已解决或清除（null）→ 移除带入的那条。carry 给出带入标注的初始内容。
   */
  setCheck(sha: string, video: DraftVideo | undefined, oldId: string, result: CheckResult | null, carry: { text: string; startFrame: number; endFrame: number | null }) {
    let draft = this.load(sha, video);
    const had = draft.annotations.find((a) => a.carriedFrom === oldId);
    if (result === "unresolved" && !had) {
      this.create(sha, video, { startFrame: carry.startFrame, endFrame: carry.endFrame, text: carry.text }, oldId);
      draft = this.load(sha, video);
    } else if (result !== "unresolved" && had) {
      draft.annotations = draft.annotations.filter((a) => a !== had);
    }
    const checks = { ...(draft.checks ?? {}) };
    if (result === null) delete checks[oldId];
    else checks[oldId] = result;
    draft.checks = checks;
    this.write(draft);
  }
  /** 把请求里出现的字段校验后写入标注；没出现的字段不变。 */
  private apply(a: Annotation, input: Record<string, unknown>, draft: Draft, creating: boolean) {
    const { fps, frameCount } = draft;
    if (creating || "startFrame" in input) a.startFrame = parseFrame(input.startFrame, "startFrame", frameCount);
    if ("endFrame" in input) a.endFrame = input.endFrame === null ? null : parseFrame(input.endFrame, "endFrame", frameCount);
    if (a.endFrame !== null && a.endFrame <= a.startFrame) throw bad("endFrame 必须晚于 startFrame；时间点标注不要填 endFrame");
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
