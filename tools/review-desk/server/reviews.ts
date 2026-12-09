import { randomUUID } from "node:crypto";
import { chmodSync, closeSync, existsSync, linkSync, mkdirSync, openSync, rmSync, writeSync, fsyncSync } from "node:fs";
import { join } from "node:path";
import type { Annotation, Destination, Draft, Rect } from "./drafts.ts";
import { recordEdits, type PendingEdit, type RecordEdit } from "./edits.ts";
import type { FrameContext } from "./frame-context.ts";
import { captureFrame, MediaError, type VideoInfo } from "./media.ts";
import { checkRecheckComplete, type RecheckEntry, type RecheckItem } from "./recheck.ts";

/** 记录格式版本。字段只增不改；改了含义就升版本号。 */
export const RECORD_FORMAT_VERSION = 1;

/** 结论：通过 / 需返修（记录里用稳定的英文取值，界面显示中文）。 */
export const VERDICTS = ["approved", "needs-revision"] as const;
export type Verdict = (typeof VERDICTS)[number];

export interface RecordAnnotation {
  id: string;
  startFrame: number;
  startSeconds: number;
  endFrame: number | null;
  endSeconds: number | null;
  rect: Rect | null;
  text: string;
  destination: Destination;
  /** 起始帧所在的口播句子原文；没有时间表或该时刻没有口播时为 null。 */
  spokenSentence: string | null;
  /** 复审时从“仍有问题”的旧标注带入的：旧标注的 id；其余为 null。 */
  carriedFrom: string | null;
  /** 起点帧那一刻画面里有什么（按登记带的上下文索引算）；没有索引为 null。 */
  context: FrameContext | null;
  /** 截图文件名（与记录在同一目录）。 */
  screenshot: string;
}

/** 一份验收意见记录（落盘后不可改）。id 是它的稳定标识，#22 复审用它指向上一份意见。 */
export interface ReviewRecord {
  formatVersion: number;
  id: string;
  sha256: string;
  fps: number;
  duration: number;
  frameCount: number;
  verdict: Verdict;
  submittedAt: string;
  /** 从待审列表进入时才有：主编这一轮第一次打开这个版本的时间（同一版本补充提交时，从上次提交之后算）。旧记录没有。 */
  openedAt?: string;
  annotations: RecordAnnotation[];
  /** 复审：上一份验收意见的标识（多份时是其中最新一份）；不是复审时为 null。 */
  previousReviewId: string | null;
  /** 复审：全部上一份验收意见的标识，按提交先后（同一版本可以有多份）；不是复审时为 []。 */
  previousReviewIds: string[];
  /** 复审：对上一份意见里每条本期修改的核对条目（旧标注 id、旧文字、旧帧号、Agent 的回应、核对结果）；不是复审时为空列表。 */
  recheck: RecheckEntry[];
  /** 从待审列表进入时才有：验收票号和登记标识。手动选片的记录没有这两项。 */
  ticket?: number;
  registrationId?: string;
  /** 主编直接改动（随这份意见写进本期数据）。没有改动时没有这个字段。 */
  edits?: RecordEdit[];
}

/** 记录已落盘（第一步）。截图、清草稿、送达等后续步骤由 submissions.ts 另做。 */
export interface WrittenReview {
  id: string;
  verdict: Verdict;
  submittedAt: string;
  recordPath: string;
  recordDir: string;
  record: ReviewRecord;
}

export interface SubmitInput {
  draft: Draft;
  video: VideoInfo;
  /** 记录存放的目录（由调用方决定）。 */
  recordDir: string;
  /** 写进记录的登记信息。 */
  registration?: { id: string; ticket: number };
  /** 这一轮第一次打开的时间（只有登记版本才给）。 */
  openedAt?: string | null;
  /** 复审：返修登记带来的上一份意见标识和要核对的旧标注。 */
  recheck?: { previousReviewIds: string[]; items: RecheckItem[] };
  verdict: unknown;
  /** 这次提交带走的待写改动（只有带本期数据目录的登记才有）。 */
  edits?: { dataDir: string; list: PendingEdit[] };
  /** 算每条标注的画面上下文；不给就都是 null。 */
  contextOf?: (a: Annotation) => FrameContext | null;
  now?: Date;
}

const round = (n: number) => Math.round(n * 1e6) / 1e6;
const brief = (a: { id: string; startFrame: number; startSeconds: number }) => ({ id: a.id, startFrame: a.startFrame, startSeconds: a.startSeconds });

/** 提交前的规则检查，不通过就抛错，什么都不写。 */
export function checkSubmittable(draft: Draft, verdict: unknown, recheck?: SubmitInput["recheck"]): { verdict: Verdict; recheck: RecheckEntry[] } {
  if (!VERDICTS.includes(verdict as Verdict)) {
    throw new MediaError("invalid_verdict", "必须选结论：approved（通过）或 needs-revision（需返修）", 400);
  }
  const entries = recheck ? checkRecheckComplete(recheck.items, draft.checks) : [];
  // 同一页面还持有编辑权时，重新登记可能恢复复审而不触发自动补回。
  const missing = entries.filter(
    (e) => e.result === "unresolved" && !draft.annotations.some((a) => a.carriedFrom === e.annotationId && a.destination === "this-episode"),
  );
  if (missing.length > 0)
    throw new MediaError(
      "carried_annotation_missing",
      `上一份意见里有 ${missing.length} 条标为“仍有问题”的旧标注，草稿里没有对应的本期修改标注：${missing.map((e) => `「${e.text}」`).join("、")}。请重新从待审列表打开这个版本，工作台会把它们补回，再提交`,
      409,
      { items: missing.map((e) => ({ annotationId: e.annotationId, text: e.text, startFrame: e.startFrame })) },
    );
  const empty = draft.annotations.filter((a) => a.text.trim() === "").sort((a, b) => a.startFrame - b.startFrame);
  if (empty.length > 0) {
    throw new MediaError("annotation_text_empty", `有 ${empty.length} 条标注没有写文字，请补上或删除后再提交`, 400, {
      annotations: empty.map(brief),
    });
  }
  const fixes = draft.annotations.filter((a) => a.destination === "this-episode");
  // 仍有问题的旧标注一定带入了一条本期修改标注，上面的条件已经拦住；这里再按核对结果拦一次，不依赖带入的标注还在
  const stillBad = entries.filter((e) => e.result === "unresolved");
  if (verdict === "approved" && fixes.length === 0 && stillBad.length > 0) {
    throw new MediaError("cannot_approve_with_fixes", `还有 ${stillBad.length} 条旧标注标为仍有问题，不能选通过`, 409, { annotations: [] });
  }
  if (verdict === "approved" && fixes.length > 0) {
    throw new MediaError("cannot_approve_with_fixes", `还有 ${fixes.length} 条“本期修改”标注，不能选通过`, 409, {
      annotations: fixes.map(brief),
    });
  }
  return { verdict: verdict as Verdict, recheck: entries };
}

/** 以不覆盖的方式原子落盘：写完整的临时文件，再硬链接到目标名（目标已存在则失败），最后删临时文件。 */
function writeNewFileAtomic(path: string, data: string) {
  const tmp = `${path}.${process.pid}.tmp`;
  const fd = openSync(tmp, "wx", 0o644);
  try {
    writeSync(fd, data);
    fsyncSync(fd);
  } finally {
    closeSync(fd);
  }
  try {
    linkSync(tmp, path);
  } finally {
    rmSync(tmp, { force: true });
  }
}

/** 准备好的提交：意见标识、记录路径、记录内容都已定好，但还没有写任何文件。 */
export interface PreparedReview extends WrittenReview {
  /** 记录文件的内容（落盘时原样写入）。 */
  json: string;
}

/**
 * 提交的第一步：校验，并预先定好意见标识、记录路径和记录内容。不写任何文件。
 * 调用方先把“预备提交”日志持久化（含这里定好的标识和路径），再调用 commitReview 落盘记录；
 * 这样“记录在而日志不在”的状态不可能出现（见 submissions.ts）。
 */
export function prepareReview(input: SubmitInput): PreparedReview {
  const { draft, video, recordDir } = input;
  const { verdict, recheck } = checkSubmittable(draft, input.verdict, input.recheck);
  const submittedAt = (input.now ?? new Date()).toISOString();
  const id = randomUUID();
  const base = `review-${video.sha256.slice(0, 12)}-${id}`;
  const annotations: RecordAnnotation[] = [...draft.annotations]
    .sort((a, b) => a.startFrame - b.startFrame || a.createdAt.localeCompare(b.createdAt))
    .map((a, i) => ({
      id: a.id,
      startFrame: a.startFrame,
      startSeconds: round(a.startFrame / video.fps),
      endFrame: a.endFrame,
      endSeconds: a.endFrame === null ? null : round(a.endFrame / video.fps),
      rect: a.rect,
      text: a.text,
      destination: a.destination,
      spokenSentence: a.spokenSentence ?? null,
      carriedFrom: a.carriedFrom ?? null,
      context: input.contextOf?.(a) ?? null,
      screenshot: `${base}-${String(i + 1).padStart(2, "0")}.png`,
    }));
  const record: ReviewRecord = {
    formatVersion: RECORD_FORMAT_VERSION,
    id,
    sha256: video.sha256,
    fps: video.fps,
    duration: video.duration,
    frameCount: video.frameCount,
    verdict,
    submittedAt,
    ...(input.openedAt ? { openedAt: input.openedAt } : {}),
    annotations,
    previousReviewId: input.recheck?.previousReviewIds.at(-1) ?? null,
    previousReviewIds: input.recheck?.previousReviewIds ?? [],
    recheck,
    ...(input.registration ? { ticket: input.registration.ticket, registrationId: input.registration.id } : {}),
    ...(input.edits && input.registration ? { edits: recordEdits(input.edits.list, input.edits.dataDir, id, input.registration.id) } : {}),
  };
  return { id, verdict, submittedAt, recordPath: join(recordDir, `${base}.json`), recordDir, record, json: JSON.stringify(record, null, 2) + "\n" };
}

/** 提交的第二步：记录原子落盘（落盘即已提交）。 */
export function commitReview(p: PreparedReview, checkRecordDir?: () => void): void {
  checkRecordDir?.(); // 先查真实路径再建目录：不在仓库外创建目录
  mkdirSync(p.recordDir, { recursive: true });
  checkRecordDir?.(); // 建好后再查一次真实目标
  writeNewFileAtomic(p.recordPath, p.json);
  chmodSync(p.recordPath, 0o444); // 落盘即已提交：文件也设为只读
}

/** 逐条截图（起点帧）存进 dir；已经有的跳过（可重做）。失败只记下来，不抛错。 */
export async function captureScreenshots(args: {
  videoPath: string;
  fps: number;
  dir: string;
  annotations: { id: string; startFrame: number; screenshot: string }[];
}): Promise<{ annotationId: string; message: string }[]> {
  const errors: { annotationId: string; message: string }[] = [];
  let dirError: string | null = null;
  try {
    if (args.annotations.length > 0) mkdirSync(args.dir, { recursive: true });
  } catch (e) {
    dirError = `没法创建截图目录 ${args.dir}：${(e as Error).message}`;
  }
  for (const a of args.annotations) {
    if (dirError) {
      errors.push({ annotationId: a.id, message: dirError });
      continue;
    }
    const out = join(args.dir, a.screenshot);
    if (existsSync(out)) continue;
    try {
      await captureFrame(args.videoPath, a.startFrame, args.fps, out);
    } catch (e) {
      errors.push({ annotationId: a.id, message: (e as Error).message });
    }
  }
  return errors;
}
