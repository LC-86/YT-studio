import { execFile } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, readdirSync, realpathSync, renameSync, statSync, writeFileSync } from "node:fs";
import { dirname, isAbsolute, join, relative, resolve, sep } from "node:path";
import { promisify } from "node:util";
import { inspectVideo, MediaError } from "./media.ts";
import { buildRecheck, readPreviousRecord, type RecheckItem } from "./recheck.ts";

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
  previousReviewId: string | null;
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
  lastSubmittedAt: string;
}

export interface RegistrationView extends Registration {
  status: "pending" | "submitted";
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

/** 路径里已存在的最深一层先取真实路径（防符号链接绕出去），再接上还不存在的部分。 */
function realpathLoose(p: string): string {
  const rest: string[] = [];
  let cur = p;
  while (!existsSync(cur)) {
    rest.unshift(cur.slice(dirname(cur).length + 1));
    cur = dirname(cur);
  }
  return join(realpathSync(cur), ...rest);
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
 * 记录目录必须在仓库检出之内，且路径任意一段都不能是 .git（任意层级的 .git、大小写不论）。
 * 字面路径和真实路径（解开符号链接）各查一次；登记时查，提交写入前、建目录后还会再查（登记之后目录可能被换成符号链接）。
 */
export function checkRecordDir(recordDir: string, repoPath: string): void {
  const fail = () => bad("record_dir_outside_repo", `记录目录必须在仓库检出之内（且路径里不能有 .git）：${recordDir} 不在 ${repoPath} 里，或经符号链接指到了别处`);
  const ok = (root: string, target: string) => {
    const rel = relative(root, target);
    return (rel === "" || (!rel.startsWith("..") && !isAbsolute(rel))) && !rel.split(sep).some((seg) => seg.toLowerCase() === ".git");
  };
  if (!ok(resolve(repoPath), resolve(recordDir))) throw fail();
  if (!ok(realpathSync(repoPath), realpathLoose(recordDir))) throw fail();
}

/** 旧登记（#19 时存的）没有返修字段：补默认值。 */
const withDefaults = (r: Registration): Registration => ({ ...r, previousReviewId: r.previousReviewId ?? null, responses: r.responses ?? [], recheckItems: r.recheckItems ?? [] });

export class RegistrationStore {
  private dir: string;
  private statusDir: string;
  constructor(stateDir: string) {
    this.dir = join(stateDir, "registrations");
    this.statusDir = join(stateDir, "registration-status");
  }

  /** 登记（或更新）一个待审版本。校验不通过就抛错，什么都不写。 */
  async register(input: unknown): Promise<{ registration: Registration; created: boolean }> {
    if (!isObj(input)) throw bad("bad_request", "请求体必须是对象");
    if ("previousReviewId" in input) throw bad("bad_request", "不要直接传 previousReviewId：传 previousRecordPath（上一份验收意见的记录文件路径），上一份意见的标识由记录确定");
    if (input.previousRecordPath === undefined && input.responses !== undefined) throw bad("bad_request", "给了 responses 就必须同时给 previousRecordPath（上一份验收意见的记录文件路径）");
    const ticket = parseTicket(input.ticket);
    const videoPath = parseAbsolute(input.videoPath, "videoPath", "视频的绝对路径");
    const recordDir = parseAbsolute(input.recordDir, "recordDir", "记录目录");
    const repoPath = parseAbsolute(input.repoPath, "repoPath", "要提交到的仓库检出路径");
    const wordTimingPath =
      input.wordTimingPath === undefined || input.wordTimingPath === null ? null : parseAbsolute(input.wordTimingPath, "wordTimingPath", "逐词时间表位置");

    if (!existsSync(videoPath) || !statSync(videoPath).isFile()) throw bad("file_not_found", `找不到视频文件：${videoPath}`, 422);
    const info = await inspectVideo(videoPath); // 不是 H.264 + AAC 的 MP4 在这里被拒
    await checkRepo(repoPath);
    checkRecordDir(recordDir, repoPath);
    let previousReviewId: string | null = null;
    let responses: Registration["responses"] = [];
    let recheckItems: RecheckItem[] = [];
    if (input.previousRecordPath !== undefined && input.previousRecordPath !== null) {
      const previous = readPreviousRecord(parseAbsolute(input.previousRecordPath, "previousRecordPath", "上一份验收意见的记录文件"));
      if (previous.sha256 === info.sha256)
        throw bad("same_version_as_previous", "这个视频和上一份验收意见审的是同一个版本（校验值相同），没有新版本可审；请先重新渲染再登记", 409);
      const built = buildRecheck(previous, input.responses);
      previousReviewId = previous.id;
      responses = built.responses;
      recheckItems = built.items;
    }

    const id = `reg-${ticket}-${info.sha256.slice(0, 12)}`;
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
      previousReviewId,
      responses,
      recheckItems,
      registeredAt: old?.registeredAt ?? now,
      updatedAt: now,
    };
    mkdirSync(this.dir, { recursive: true });
    const file = join(this.dir, `${id}.json`);
    writeFileSync(`${file}.${process.pid}.tmp`, JSON.stringify(registration, null, 2) + "\n");
    renameSync(`${file}.${process.pid}.tmp`, file);
    return { registration, created: !old };
  }

  get(id: string): Registration | null {
    const f = join(this.dir, `${id}.json`);
    return /^[\w-]+$/.test(id) && existsSync(f) ? withDefaults(JSON.parse(readFileSync(f, "utf8"))) : null;
  }

  private status(id: string): Status | null {
    const f = join(this.statusDir, `${id}.json`);
    return existsSync(f) ? (JSON.parse(readFileSync(f, "utf8")) as Status) : null;
  }

  view(r: Registration): RegistrationView {
    const st = this.status(r.id);
    return {
      ...r,
      status: st ? "submitted" : "pending",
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

  markSubmitted(id: string, reviewId: string, at: string): void {
    const old = this.status(id);
    if (old?.submittedReviewIds.includes(reviewId)) return; // 幂等：补做时已经记过就不重复
    mkdirSync(this.statusDir, { recursive: true });
    const file = join(this.statusDir, `${id}.json`);
    const next: Status = { submittedReviewIds: [...(old?.submittedReviewIds ?? []), reviewId], lastSubmittedAt: at };
    writeFileSync(`${file}.${process.pid}.tmp`, JSON.stringify(next, null, 2) + "\n");
    renameSync(`${file}.${process.pid}.tmp`, file);
  }
}
