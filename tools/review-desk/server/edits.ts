import { randomUUID } from "node:crypto";
import { chmodSync, existsSync, readFileSync, realpathSync, renameSync, statSync, writeFileSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import {
  applyChanges,
  CaptionError,
  currentValue,
  EDIT_KINDS,
  mismatches,
  parsePointer,
  readCaptions,
  sameValue,
  sentenceText,
  writeState,
  type CaptionChange,
  type CaptionSentence,
  type EditKind,
  type EditValue,
} from "./captions.ts";
import { MediaError } from "./media.ts";
import { checkInsideRepo } from "./repo-bounds.ts";

/** 待写改动：存在草稿里，提交时才写进文件。 */
export interface PendingEdit extends CaptionChange {
  id: string;
  /** 数据目录里的文件名。 */
  file: "words.json";
}

/** 写进记录和 edits.jsonl 的一条改动（edits.jsonl 另有 at）。 */
export interface RecordEdit extends CaptionChange {
  id: string;
  by: "editor";
  reviewId: string;
  registrationId: string;
  /** 相对期目录。 */
  file: string;
}

/** 评论里给人看的一条：句子原文片段和改前改后。 */
export interface EditSummary {
  kind: EditKind;
  sentence: string;
  before: EditValue;
  after: EditValue;
}

/** 期目录 = 数据目录的上一级。 */
export const episodePaths = (dataDir: string) => ({
  dataDir,
  episodeDir: dirname(dataDir),
  words: join(dataDir, "words.json"),
  log: join(dirname(dataDir), "edits.jsonl"),
});

/** 数据目录、words.json 和改动日志的真实位置都必须在仓库检出之内（登记时查，写入前再查）。 */
export function checkEpisodeData(dataDir: string, repoPath: string): void {
  const p = episodePaths(dataDir);
  const outside = () => new MediaError("episode_data_outside_repo", `本期数据目录必须在仓库检出之内，且不能是仓库根（改动日志要写在它的上一级）、路径里不能有 .git、不能经符号链接指到别处：${dataDir}`, 400);
  checkInsideRepo([p.episodeDir, p.dataDir, p.words, p.log], repoPath, outside);
}

export function readWords(dataDir: string): { text: string; sentences: CaptionSentence[] } {
  const { words } = episodePaths(dataDir);
  const invalid = (why: string) => new MediaError("episode_data_invalid", `本期数据目录里的 words.json 不能用（${why}）：${words}`, 422);
  if (!existsSync(words) || !statSync(words).isFile()) throw invalid("找不到文件");
  const text = readFileSync(words, "utf8");
  try {
    return { text, sentences: readCaptions(text) };
  } catch (e) {
    if (e instanceof CaptionError) throw invalid(e.message);
    throw e;
  }
}

const bad = (message: string) => new MediaError("invalid_edit", message, 400);
const isCounts = (v: unknown): v is number[] => Array.isArray(v) && v.length > 0 && v.every((n) => Number.isInteger(n) && (n as number) >= 1);
const sum = (v: number[]) => v.reduce((n, x) => n + x, 0);

export const preimageMismatch = (details: unknown[], message = "文件里的值和你改之前看到的不一样了，没有写入任何东西") =>
  new MediaError("edit_preimage_mismatch", message, 409, { edits: details });

/**
 * 按指针新建或合并一条待写改动，返回新的列表和这条改动（改回原值时为 null）。
 * 合并：before 保留最初的，after 取最新的。请求里的 before 可以是文件当前值，也可以是页面上正显示的待写值；
 * 改前值最终必须等于文件当前值。
 */
export function upsertEdit(edits: readonly PendingEdit[], sentences: CaptionSentence[], input: unknown): { edits: PendingEdit[]; edit: PendingEdit | null } {
  const { kind, pointer, before, after } = (input ?? {}) as Record<string, unknown>;
  if (!EDIT_KINDS.includes(kind as EditKind)) throw bad("kind 只能是 caption-text 或 caption-lines");
  if (typeof pointer !== "string" || !parsePointer(kind as EditKind, pointer))
    throw bad("pointer 不对：caption-text 用 /sentences/句/lines/行/词/text，caption-lines 用 /sentences/句/lines");
  if (kind === "caption-text") {
    if (typeof before !== "string") throw bad("before 必须是字符串");
    if (typeof after !== "string" || !after || after !== after.trim() || /[\r\n\u2028\u2029]/.test(after)) throw bad("after 必须非空、不含换行、首尾没有空白");
  } else {
    if (!isCounts(before) || !isCounts(after)) throw bad("before、after 必须是每行词数（正整数数组）");
    if (after.length > 3) throw bad("一句最多 3 行");
    if (sum(before) !== sum(after)) throw bad("新分行的总词数必须和原来相等");
  }
  const change = { kind: kind as EditKind, pointer, before: before as EditValue, after: after as EditValue };
  const old = edits.find((e) => e.pointer === pointer);
  const current = currentValue(sentences, change.kind, pointer);
  let original: EditValue;
  if (sameValue(change.before, current)) original = change.before;
  else if (old && sameValue(change.before, old.after) && sameValue(old.before, current)) original = old.before;
  else throw preimageMismatch([{ pointer, expected: change.before, current }]);
  if (change.kind === "caption-lines" && sum(change.after as number[]) !== sum(current as number[])) throw bad("新分行的总词数必须等于这一句的词数");
  if (sameValue(original, change.after)) return { edits: edits.filter((e) => e !== old), edit: null };
  const edit: PendingEdit = { id: old?.id ?? randomUUID(), kind: change.kind, file: "words.json", pointer, before: original, after: change.after };
  return { edits: old ? edits.map((e) => (e === old ? edit : e)) : [...edits, edit], edit };
}

/** 提交前：每条改动的改前值必须还等于文件当前值，否则整个提交被拒。返回评论要用的摘要。 */
export function checkBeforeSubmit(dataDir: string, edits: readonly PendingEdit[]): EditSummary[] {
  const { text, sentences } = readWords(dataDir);
  const wrong = mismatches(sentences, edits);
  if (wrong.length > 0) throw preimageMismatch(wrong, `有 ${wrong.length} 处直接改动的改前值和文件对不上（文件在别处被改过），没有提交，什么都没写`);
  applyChanges(text, edits); // 能完整套上才往下走
  return edits.map((e) => ({ kind: e.kind, sentence: sentenceText(sentences[parsePointer(e.kind, e.pointer)!.sentence]), before: e.before, after: e.after }));
}

export function recordEdits(edits: readonly PendingEdit[], dataDir: string, reviewId: string, registrationId: string): RecordEdit[] {
  return edits.map((e) => ({
    id: e.id,
    by: "editor",
    reviewId,
    registrationId,
    file: `${basename(dataDir)}/${e.file}`,
    kind: e.kind,
    pointer: e.pointer,
    before: e.before,
    after: e.after,
  }));
}

/** 同目录写临时文件再改名；保留原文件的权限。 */
function replaceFile(path: string, data: string) {
  const target = existsSync(path) ? realpathSync(path) : path;
  const mode = existsSync(target) ? statSync(target).mode & 0o777 : 0o644;
  const tmp = `${target}.${process.pid}.tmp`;
  writeFileSync(tmp, data);
  chmodSync(tmp, mode);
  renameSync(tmp, target);
}

/** 写 words.json。可重做：已经是改后值就跳过；既不是改前也不是改后就不覆盖、抛错。 */
export function writeWords(dataDir: string, repoPath: string, edits: readonly RecordEdit[]): void {
  checkEpisodeData(dataDir, repoPath);
  const { text, sentences } = readWords(dataDir);
  const state = writeState(sentences, edits);
  if (state === "after") return;
  if (state === "conflict")
    throw new Error(`直接改动没有写进 ${episodePaths(dataDir).words}：文件里的值既不是改前值也不是改后值（在别处被改过），没有覆盖；改动内容见这份意见记录的 edits`);
  replaceFile(episodePaths(dataDir).words, applyChanges(text, edits));
}

/** 向 edits.jsonl 追加（只追加，原有内容不动）。可重做：这份意见已经记过的改动不重复记。 */
export function appendEditLog(dataDir: string, repoPath: string, edits: readonly RecordEdit[], at: string): void {
  checkEpisodeData(dataDir, repoPath);
  const { log } = episodePaths(dataDir);
  let text = existsSync(log) ? readFileSync(log, "utf8") : "";
  const seen = new Set(
    text.split("\n").flatMap((line) => {
      try {
        const e = JSON.parse(line) as RecordEdit;
        return [`${e.reviewId}/${e.id}`];
      } catch {
        return [];
      }
    }),
  );
  const missing = edits.filter((e) => !seen.has(`${e.reviewId}/${e.id}`));
  if (missing.length === 0) return;
  if (text && !text.endsWith("\n")) text += "\n";
  const lines = missing.map(({ id, by, reviewId, registrationId, file, kind, pointer, before, after }) =>
    JSON.stringify({ id, at, by, reviewId, registrationId, file, kind, pointer, before, after }),
  );
  replaceFile(log, text + lines.join("\n") + "\n");
}
