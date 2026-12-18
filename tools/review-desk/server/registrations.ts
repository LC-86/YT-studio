import { execFile } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs";
import { isAbsolute, join, resolve } from "node:path";
import { promisify } from "node:util";
import { checkAudioPage } from "./audio-compare.ts";
import { checkEpisodeData, episodePaths, readWords } from "./edits.ts";
import { contextIndexProblem, type ContextIndex } from "./frame-context.ts";
import { inspectVideo, MediaError } from "./media.ts";
import { buildRecheck, mergePrevious, readPreviousRecord, type RecheckItem } from "./recheck.ts";
import { checkInsideRepo } from "./repo-bounds.ts";

const run = promisify(execFile);

/**
 * 一条待审版本登记。存放在状态目录 registrations/<id>.json，不放进任何仓库检出。
 * 返修版本另带：上一份验收意见的标识、Agent 的逐条回应，以及复审要核对的旧标注内容（登记时快照，
 * 复审不再依赖上一份记录文件还在不在）。非返修登记这三项为 null / [] / []。
 */
export interface Registration {
  /** 稳定标识：`reg-<票号>-<校验值前 12 位>`。同一版本、同一张验收票重复登记，标识不变。 */
  id: string;
  sha256: string;
  videoPath: string;
  ticket: number;
  recordDir: string;
  repoPath: string;
  wordTimingPath: string | null;
  audioCompareHtmlPath?: string;
  /** 本期数据目录（里面有 words.json）；带了才开放直接改动。 */
  episodeDataDir: string | null;
  /** 登记时带的上下文索引文件；内容已拷进状态目录 context-index/<登记标识>.json，原文件删了不影响。 */
  contextIndexPath: string | null;
  /** 上一份验收意见的标识（多份时是其中最新一份，兼容旧字段）。 */
  previousReviewId: string | null;
  /** 全部上一份验收意见的标识，按提交先后；同一版本可以有多份。非返修登记为 []。 */
  previousReviewIds: string[];
  /** 全部回应（含对频道规则建议写的回应）。 */
  responses: { annotationId: string; text: string }[];
  /** 复审要核对的条目：上一份意见里去向为本期修改的标注，连同回应。 */
  recheckItems: RecheckItem[];
  registeredAt: string;
  updatedAt: string;
}

/** “已提交”状态另存（状态目录 registration-status/<id>.json），不写回记录。 */
interface Status {
  submittedReviewIds: string[];
  lastSubmittedAt: string | null;
  withdrawnAt?: string;
}

export interface RegistrationView extends Registration {
  status: "pending" | "submitted" | "withdrawn";
  submittedReviewIds: string[];
  videoMissing: boolean;
}

const bad = (code: string, message: string, status = 400) => new MediaError(code, message, status);
const isObj = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null && !Array.isArray(v);

function parseTicket(v: unknown): number {
  const n = typeof v === "string" ? Number(/^#?(\d+)$/.exec(v.trim())?.[1]) : v;
  if (typeof n !== "number" || !Number.isInteger(n) || n <= 0) throw bad("invalid_ticket", "验收票号必须是正整数（如 19 或 #19）");
  return n;
}

function parseAbsolute(v: unknown, field: string, label: string): string {
  if (typeof v !== "string" || !v) throw bad("bad_request", `缺少 ${field}（${label}）`);
  if (!isAbsolute(v)) throw bad("path_not_absolute", `${field} 必须是绝对路径：${v}`);
  return resolve(v);
}

async function checkRepo(repoPath: string): Promise<void> {
  try {
    if (!statSync(repoPath).isDirectory()) throw new Error();
    const { stdout } = await run("git", ["-C", repoPath, "rev-parse", "--is-inside-work-tree"]);
    if (stdout.trim() !== "true") throw new Error();
  } catch {
    throw bad("not_a_git_repo", `仓库检出路径不是 Git 仓库的工作区：${repoPath}`, 422);
  }
}

/**
 * 记录目录必须在仓库检出之内（见 repo-bounds.ts）。登记时查，提交写入前、建目录后还会再查（登记之后目录可能被换成符号链接）。
 */
export function checkRecordDir(recordDir: string, repoPath: string): void {
  checkInsideRepo([recordDir], repoPath, () => bad("record_dir_outside_repo", `记录目录必须在仓库检出之内（且路径里不能有 .git）：${recordDir} 不在 ${repoPath} 里，或经符号链接指到了别处`));
}

/** 读并检查上下文索引文件；返回原文（拷进状态目录用）。 */
function readContextIndex(path: string): string {
  const fail = (why: string) => bad("context_index_invalid", `上下文索引不合格：${why}（${path}）`, 422);
  let text: string;
  let json: unknown;
  try {
    text = readFileSync(path, "utf8");
    json = JSON.parse(text);
  } catch (e) {
    throw fail(`读不到或不是合法 JSON：${(e as Error).message}`);
  }
  const problem = contextIndexProblem(json);
  if (problem) throw fail(problem);
  return text;
}

/** 旧登记（#19 时存的）没有返修字段、更早的没有数据目录和上下文索引字段：补默认值。 */
const withDefaults = (r: Registration): Registration => ({ ...r, episodeDataDir: r.episodeDataDir ?? null, contextIndexPath: r.contextIndexPath ?? null, previousReviewId: r.previousReviewId ?? null, previousReviewIds: r.previousReviewIds ?? (r.previousReviewId ? [r.previousReviewId] : []), responses: r.responses ?? [], recheckItems: r.recheckItems ?? [] });

export class RegistrationStore {
  private dir: string;
  private statusDir: string;
  private indexDir: string;
  /** 解析过的上下文索引（按文件的修改时间和大小失效）：每次读草稿都要用。 */
  private indexCache = new Map<string, { key: string; index: ContextIndex }>();
  constructor(stateDir: string) {
    this.indexDir = join(stateDir, "context-index");
    this.dir = join(stateDir, "registrations");
    this.statusDir = join(stateDir, "registration-status");
  }

  /** 登记（或更新）一个待审版本。校验不通过就抛错，什么都不写。 */
  async register(input: unknown): Promise<{ registration: Registration; created: boolean }> {
    if (!isObj(input)) throw bad("bad_request", "请求体必须是对象");
    if ("previousReviewId" in input || "previousReviewIds" in input)
      throw bad("bad_request", "不要直接传 previousReviewId(s)：传 previousRecordPaths（上一份验收意见的记录文件路径数组），上一份意见的标识由记录确定");
    if ("previousRecordPath" in input)
      throw bad("bad_request", "previousRecordPath 已改为 previousRecordPaths（数组）：同一版本有多份意见时一次给全；只有一份就给只含它的数组");
    if (input.previousRecordPaths === undefined && input.responses !== undefined)
      throw bad("bad_request", "给了 responses 就必须同时给 previousRecordPaths（上一份验收意见的记录文件路径数组）");
    if (input.previousRecordPaths !== undefined && (!Array.isArray(input.previousRecordPaths) || input.previousRecordPaths.length === 0))
      throw bad("bad_request", "previousRecordPaths 必须是非空数组，元素是上一份验收意见的记录文件路径");
    const ticket = parseTicket(input.ticket);
    const videoPath = parseAbsolute(input.videoPath, "videoPath", "视频的绝对路径");
    const recordDir = parseAbsolute(input.recordDir, "recordDir", "记录目录");
    const repoPath = parseAbsolute(input.repoPath, "repoPath", "要提交到的仓库检出路径");
    const episodeDataDir =
      input.episodeDataDir === undefined || input.episodeDataDir === null ? null : parseAbsolute(input.episodeDataDir, "episodeDataDir", "本期数据目录");
    // 带了数据目录、没单独给时间表：时间表就用它里面的 words.json
    const wordTimingPath =
      input.wordTimingPath === undefined || input.wordTimingPath === null
        ? episodeDataDir && episodePaths(episodeDataDir).words
        : parseAbsolute(input.wordTimingPath, "wordTimingPath", "逐词时间表位置");

    const audioCompareHtmlPath = input.audioCompareHtmlPath == null ? undefined : checkAudioPage(input.audioCompareHtmlPath);
    const contextIndexPath =
      input.contextIndexPath === undefined || input.contextIndexPath === null ? null : parseAbsolute(input.contextIndexPath, "contextIndexPath", "上下文索引文件");

    if (!existsSync(videoPath) || !statSync(videoPath).isFile()) throw bad("file_not_found", `找不到视频文件：${videoPath}`, 422);
    const info = await inspectVideo(videoPath); // 不是 H.264 + AAC 的 MP4 在这里被拒
    await checkRepo(repoPath);
    checkRecordDir(recordDir, repoPath);
    if (episodeDataDir) {
      checkEpisodeData(episodeDataDir, repoPath);
      readWords(episodeDataDir); // 里面要有能用的 words.json
    }
    const contextIndex = contextIndexPath === null ? null : readContextIndex(contextIndexPath);
    let previousReviewId: string | null = null;
    let previousReviewIds: string[] = [];
    let responses: Registration["responses"] = [];
    let recheckItems: RecheckItem[] = [];
    if (input.previousRecordPaths !== undefined) {
      const paths = (input.previousRecordPaths as unknown[]).map((p) => parseAbsolute(p, "previousRecordPaths", "上一份验收意见的记录文件"));
      const previous = mergePrevious(paths.map(readPreviousRecord)); // 必须同一版本；重复给的同一份只算一份；按提交先后排
      if (previous.sha256 === info.sha256)
        throw bad("same_version_as_previous", "这个视频和上一份验收意见审的是同一个版本（校验值相同），没有新版本可审；请先重新渲染再登记", 409);
      this.checkNoneMissed(previous.records);
      const built = buildRecheck(previous.records, input.responses);
      previousReviewIds = previous.records.map((r) => r.id);
      previousReviewId = previousReviewIds[previousReviewIds.length - 1];
      responses = built.responses;
      recheckItems = built.items;
    }

    const id = `reg-${ticket}-${info.sha256.slice(0, 12)}`;
    this.assertActive(id);
    const old = this.get(id);
    const now = new Date().toISOString();
    const registration: Registration = {
      id,
      sha256: info.sha256,
      videoPath,
      ticket,
      recordDir,
      repoPath,
      wordTimingPath,
      ...(audioCompareHtmlPath && { audioCompareHtmlPath }),
      episodeDataDir,
      contextIndexPath,
      previousReviewId,
      previousReviewIds,
      responses,
      recheckItems,
      registeredAt: old?.registeredAt ?? now,
      updatedAt: now,
    };
    // 索引拷贝以最后一次登记为准：这次没带就删掉旧的
    if (contextIndex === null) rmSync(this.indexFile(id), { force: true });
    else {
      mkdirSync(this.indexDir, { recursive: true });
      writeFileSync(`${this.indexFile(id)}.${process.pid}.tmp`, contextIndex);
      renameSync(`${this.indexFile(id)}.${process.pid}.tmp`, this.indexFile(id));
    }
    mkdirSync(this.dir, { recursive: true });
    const file = join(this.dir, `${id}.json`);
    writeFileSync(`${file}.${process.pid}.tmp`, JSON.stringify(registration, null, 2) + "\n");
    renameSync(`${file}.${process.pid}.tmp`, file);
    return { registration, created: !old };
  }

  /**
   * 服务端状态里知道的该登记的已提交意见，必须都在给出的记录里：漏了就拒绝并列出缺的记录
   * （只对记录里带登记标识的有效；手动选片提交的意见不属于任何登记，服务端不知道）。
   */
  private checkNoneMissed(given: { id: string; sha256: string; registrationId: string | null }[]): void {
    const ids = new Set(given.map((r) => r.id));
    const missing: { reviewId: string; recordPath: string | null }[] = [];
    for (const regId of new Set(given.flatMap((r) => (r.registrationId ? [r.registrationId] : [])))) {
      const reg = this.get(regId);
      for (const reviewId of this.status(regId)?.submittedReviewIds ?? []) {
        if (ids.has(reviewId)) continue;
        const path = reg ? join(reg.recordDir, `review-${reg.sha256.slice(0, 12)}-${reviewId}.json`) : null;
        missing.push({ reviewId, recordPath: path && existsSync(path) ? path : null });
      }
    }
    if (missing.length > 0)
      throw new MediaError(
        "previous_records_incomplete",
        `这个版本还有 ${missing.length} 份已提交的验收意见没有包含进来：${missing.map((m) => (m.recordPath ? `${m.reviewId}（${m.recordPath}）` : m.reviewId)).join("；")}。同一版本的多份意见要用 --previous-record 全部给出（可重复），并对其中每条本期修改写回应`,
        409,
        { missing },
      );
  }

  get(id: string): Registration | null {
    const f = join(this.dir, `${id}.json`);
    return /^[\w-]+$/.test(id) && existsSync(f) ? withDefaults(JSON.parse(readFileSync(f, "utf8"))) : null;
  }

  private indexFile(id: string) {
    return join(this.indexDir, `${id}.json`);
  }

  /** 这个登记的上下文索引（状态目录里的拷贝）；没带过为 null。 */
  contextIndex(id: string): ContextIndex | null {
    const st = statSync(this.indexFile(id), { throwIfNoEntry: false });
    if (!st) return null;
    const key = `${st.mtimeMs}:${st.size}`;
    let hit = this.indexCache.get(id);
    if (!hit || hit.key !== key) {
      hit = { key, index: JSON.parse(readFileSync(this.indexFile(id), "utf8")) as ContextIndex };
      this.indexCache.set(id, hit);
    }
    return hit.index;
  }

  private status(id: string): Status | null {
    const f = join(this.statusDir, `${id}.json`);
    return existsSync(f) ? (JSON.parse(readFileSync(f, "utf8")) as Status) : null;
  }

  view(r: Registration): RegistrationView {
    const st = this.status(r.id);
    return {
      ...r,
      status: st?.withdrawnAt ? "withdrawn" : st ? "submitted" : "pending",
      submittedReviewIds: st?.submittedReviewIds ?? [],
      videoMissing: !existsSync(r.videoPath),
    };
  }

  /** 待审列表（默认只含待审；all 时含已提交），按登记时间从新到旧。 */
  list(all = false): RegistrationView[] {
    if (!existsSync(this.dir)) return [];
    return readdirSync(this.dir)
      .filter((f) => f.endsWith(".json"))
      .map((f) => this.view(withDefaults(JSON.parse(readFileSync(join(this.dir, f), "utf8")))))
      .filter((v) => all || v.status === "pending")
      .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
  }

  /** 这个登记最近一次提交意见的时间；没提交过为 null。 */
  lastSubmittedAt(id: string): string | null {
    return this.status(id)?.lastSubmittedAt ?? null;
  }

  assertActive(id: string): void {
    if (this.status(id)?.withdrawnAt) throw bad("registration_withdrawn", "这条登记已撤销", 409);
  }

  withdraw(id: string): RegistrationView {
    const reg = this.get(id);
    if (!reg) throw bad("registration_not_found", "没有这条登记", 404);
    const view = this.view(reg);
    if (view.status === "submitted") throw bad("already_submitted", "已有审片意见，不能撤销", 409);
    if (view.status === "withdrawn") return view;
    this.writeStatus(id, { submittedReviewIds: [], lastSubmittedAt: null, withdrawnAt: new Date().toISOString() });
    return this.view(reg);
  }

  markSubmitted(id: string, reviewId: string, at: string): void {
    const old = this.status(id);
    if (old?.submittedReviewIds.includes(reviewId)) return; // 幂等：补做时已经记过就不重复
    this.writeStatus(id, { submittedReviewIds: [...(old?.submittedReviewIds ?? []), reviewId], lastSubmittedAt: at });
  }

  private writeStatus(id: string, next: Status): void {
    mkdirSync(this.statusDir, { recursive: true });
    const file = join(this.statusDir, `${id}.json`);
    writeFileSync(`${file}.${process.pid}.tmp`, JSON.stringify(next, null, 2) + "\n");
    renameSync(`${file}.${process.pid}.tmp`, file);
  }
}
