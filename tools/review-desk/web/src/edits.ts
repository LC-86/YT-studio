/** 直接改动和改后预览的接口客户端。规则都在服务端，这里只发请求。 */
import { call } from "./drafts.ts";

export type EditKind = "caption-text" | "caption-lines";
export type EditValue = string | number[];

export interface EditInput {
  kind: EditKind;
  pointer: string;
  before: EditValue;
  after: EditValue;
}
export interface PendingEdit extends EditInput {
  id: string;
}

export interface CaptionWord {
  text: string;
  pointer: string;
  changed: boolean;
}
export interface CaptionSentence {
  index: number;
  start: number;
  end: number;
  pointer: string;
  lines: CaptionWord[][];
  linesChanged: boolean;
  changed: boolean;
}
export interface Captions {
  sentences: CaptionSentence[];
  /** 这个数据目录的待写改动。 */
  edits: PendingEdit[];
  /** 草稿里属于别的数据目录的改动条数。 */
  otherEdits: number;
}

const ctx = (contextId: string) => `?context=${encodeURIComponent(contextId)}`;
const q = (contextId: string, baseRevision: number, opId: string) => `${ctx(contextId)}&baseRevision=${baseRevision}&opId=${encodeURIComponent(opId)}`;
const base = (sha: string) => `/api/videos/${sha}`;

export const loadCaptions = async (sha: string, contextId: string): Promise<Captions> => (await call<Captions>("GET", `${base(sha)}/captions${ctx(contextId)}`)).data;
export const putEdit = (sha: string, contextId: string, baseRevision: number, opId: string, edit: EditInput) =>
  call<{ edit: PendingEdit | null }>("PUT", `${base(sha)}/draft/edits${q(contextId, baseRevision, opId)}`, edit);
export const deleteEdit = (sha: string, contextId: string, baseRevision: number, opId: string, id: string) =>
  call<void>("DELETE", `${base(sha)}/draft/edits/${id}${q(contextId, baseRevision, opId)}`);
export const discardEdits = (sha: string, contextId: string, baseRevision: number, opId: string) =>
  call<void>("POST", `${base(sha)}/draft/edits/discard${q(contextId, baseRevision, opId)}`);
export const heartbeat = (sha: string, contextId: string) => call<{ held: boolean }>("POST", `${base(sha)}/lease/heartbeat${ctx(contextId)}`);

export interface PreviewStatus {
  state: "running" | "done" | "failed";
  message?: string;
  elapsedSeconds: number;
}
export const previewAvailability = async (sha: string, contextId: string) =>
  (await call<{ available: boolean; reason: string | null }>("GET", `${base(sha)}/previews${ctx(contextId)}`)).data;
export const startPreview = async (sha: string, contextId: string, sentenceIndex: number) =>
  (await call<{ previewId: string }>("POST", `${base(sha)}/previews${ctx(contextId)}`, { sentenceIndex })).data.previewId;
export const previewStatus = async (sha: string, id: string) => (await call<PreviewStatus>("GET", `${base(sha)}/previews/${id}`)).data;
export const previewStream = (sha: string, id: string) => `${base(sha)}/previews/${id}/stream`;

/* ---------- 给界面用的换算 ---------- */

export const countsOf = (s: CaptionSentence) => s.lines.map((l) => l.length);
export const sentenceOf = (pointer: string) => Number(/^\/sentences\/(\d+)\//.exec(pointer)?.[1] ?? -1);

/** 页面上这个指针现在显示的值；指不到任何东西为 null。 */
export function shownValue(sentences: CaptionSentence[], kind: EditKind, pointer: string): EditValue | null {
  const s = sentences[sentenceOf(pointer)];
  if (!s) return null;
  if (kind === "caption-lines") return countsOf(s);
  return s.lines.flat().find((w) => w.pointer === pointer)?.text ?? null;
}

/** 改前值对不上的一处：文件里现在是 current，主编要改成 after。 */
export interface Conflict extends Omit<EditInput, "before"> {
  current: EditValue | null;
  /** 服务端草稿里的那条（取消时删掉它）；新建时就被拒绝的没有。 */
  editId: string | null;
}

/**
 * 当前所有冲突：草稿里没能套到页面上的改动（文件在别处被改过），加上刚被服务端拒绝的新改动。
 * 前者由服务端状态推出来，刷新页面后仍在。
 */
export function conflictsOf(c: Captions, rejected: Conflict[]): Conflict[] {
  const stale = c.edits.flatMap((e): Conflict[] => {
    const s = c.sentences[sentenceOf(e.pointer)];
    const applied = !!s && (e.kind === "caption-lines" ? s.linesChanged : s.lines.flat().some((w) => w.pointer === e.pointer && w.changed));
    return applied ? [] : [{ kind: e.kind, pointer: e.pointer, after: e.after, current: shownValue(c.sentences, e.kind, e.pointer), editId: e.id }];
  });
  return [...rejected.filter((r) => !stale.some((s) => s.pointer === r.pointer)), ...stale];
}

/** 分行值的写法：“3+2 个词”。 */
export const formatValue = (v: EditValue | null) => (v === null ? "（已经没有这个位置）" : typeof v === "string" ? v : `${v.join("+")} 个词分行`);
