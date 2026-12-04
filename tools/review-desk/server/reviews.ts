import { randomUUID } from "node:crypto";
import { chmodSync, closeSync, linkSync, mkdirSync, openSync, rmSync, writeSync, fsyncSync } from "node:fs";
import { join } from "node:path";
import type { Destination, Draft, Rect } from "./drafts.ts";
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
  annotations: RecordAnnotation[];
  /** 复审：上一份验收意见的标识；不是复审时为 null。 */
  previousReviewId: string | null;
  /** 复审：对上一份意见里每条本期修改的核对条目（旧标注 id、旧文字、旧帧号、Agent 的回应、核对结果）；不是复审时为空列表。 */
  recheck: RecheckEntry[];
  /** 从待审列表进入时才有：验收票号和登记标识。手动选片的记录没有这两项。 */
  ticket?: number;
  registrationId?: string;
}

export interface SubmitResult {
  id: string;
  verdict: Verdict;
  submittedAt: string;
  recordPath: string;
  recordDir: string;
  /** 截图所在目录：手动选片与记录同目录；登记版本在状态目录，不进仓库检出。 */
  screenshotDir: string;
  record: ReviewRecord;
  screenshotErrors: { annotationId: string; message: string }[];
}

export interface SubmitInput {
  draft: Draft;
  video: VideoInfo;
  /** 视频文件路径，用来截图。 */
  videoPath: string;
  /** 记录和截图存放的目录（由调用方决定）。 */
  recordDir: string;
  /** 截图存放目录（按意见 id），缺省与记录同目录。 */
  screenshotDirFor?: (reviewId: string) => string;
  /** 写进记录的登记信息。 */
  registration?: { id: string; ticket: number };
  /** 复审：返修登记带来的上一份意见标识和要核对的旧标注。 */
  recheck?: { previousReviewId: string; items: RecheckItem[] };
  verdict: unknown;
  now?: Date;
  /** 落盘之后、截图之前调用（例如清空草稿）。 */
  afterRecordWritten?: (record: ReviewRecord) => void;
}

const round = (n: number) => Math.round(n * 1e6) / 1e6;
const brief = (a: { id: string; startFrame: number; startSeconds: number }) => ({ id: a.id, startFrame: a.startFrame, startSeconds: a.startSeconds });

/** 提交前的规则检查，不通过就抛错，什么都不写。 */
export function checkSubmittable(draft: Draft, verdict: unknown, recheck?: SubmitInput["recheck"]): { verdict: Verdict; recheck: RecheckEntry[] } {
  if (!VERDICTS.includes(verdict as Verdict)) {
    throw new MediaError("invalid_verdict", "必须选结论：approved（通过）或 needs-revision（需返修）", 400);
  }
  const entries = recheck ? checkRecheckComplete(recheck.items, draft.checks) : [];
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

/**
 * 提交一份验收意见：校验 → 记录原子落盘（落盘即已提交）→ 回调 → 逐条截图。
 * 截图失败不回滚记录，只在结果里报告。
 */
export async function submitReview(input: SubmitInput): Promise<SubmitResult> {
  const { draft, video, videoPath, recordDir } = input;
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
    annotations,
    previousReviewId: input.recheck?.previousReviewId ?? null,
    recheck,
    ...(input.registration ? { ticket: input.registration.ticket, registrationId: input.registration.id } : {}),
  };

  mkdirSync(recordDir, { recursive: true });
  const recordPath = join(recordDir, `${base}.json`);
  writeNewFileAtomic(recordPath, JSON.stringify(record, null, 2) + "\n");
  chmodSync(recordPath, 0o444); // 落盘即已提交：文件也设为只读
  input.afterRecordWritten?.(record);

  const screenshotDir = input.screenshotDirFor?.(id) ?? recordDir;
  if (annotations.length > 0) mkdirSync(screenshotDir, { recursive: true });
  const screenshotErrors: SubmitResult["screenshotErrors"] = [];
  for (const a of annotations) {
    try {
      await captureFrame(videoPath, a.startFrame, video.fps, join(screenshotDir, a.screenshot));
    } catch (e) {
      screenshotErrors.push({ annotationId: a.id, message: (e as Error).message });
    }
  }
  return { id, verdict, submittedAt, recordPath, recordDir, screenshotDir, record, screenshotErrors };
}
