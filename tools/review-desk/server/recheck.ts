import { existsSync, readFileSync, statSync } from "node:fs";
import { MediaError } from "./media.ts";

/**
 * 复审：Agent 登记返修版本时，对上一份验收意见里每条“本期修改”写一句回应。
 * 本文件是“读上一份意见的记录”和“核对返修回应”的规则；登记存储、草稿、提交各自调用它。
 */

/** 复审要核对的一条：上一份意见里的一条本期修改，连同旧内容和 Agent 的回应（登记时快照，不再依赖记录文件）。 */
export interface RecheckItem {
  annotationId: string;
  text: string;
  startFrame: number;
  startSeconds: number | null;
  endFrame: number | null;
  response: string;
}

/** 主编对一条旧标注的核对结果。 */
export const CHECK_RESULTS = ["resolved", "unresolved"] as const;
export type CheckResult = (typeof CHECK_RESULTS)[number];

interface PreviousAnnotation {
  id: string;
  text: string;
  destination: string;
  startFrame: number;
  startSeconds: number | null;
  endFrame: number | null;
}
export interface PreviousRecord {
  id: string;
  sha256: string;
  /** 提交时间（ISO）；用来把多份意见按提交先后排序。记录里没有则为 null。 */
  submittedAt: string | null;
  /** 记录所属的登记标识（从待审列表进入提交的才有）；服务端用它核对是否漏了同一登记的其他已提交意见。 */
  registrationId: string | null;
  annotations: PreviousAnnotation[];
}

const invalid = (why: string, path: string) =>
  new MediaError("previous_record_invalid", `上一份验收意见的记录文件不能用（${why}）：${path}`, 422);
const isObj = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null && !Array.isArray(v);

/** 读上一份验收意见的记录，取意见标识、版本校验值和标注；读不到或不像记录就拒绝。 */
export function readPreviousRecord(path: string): PreviousRecord {
  if (!existsSync(path) || !statSync(path).isFile()) throw invalid("找不到文件", path);
  let raw: unknown;
  try {
    raw = JSON.parse(readFileSync(path, "utf8"));
  } catch {
    throw invalid("不是合法的 JSON", path);
  }
  if (!isObj(raw) || typeof raw.id !== "string" || !raw.id || typeof raw.sha256 !== "string" || !/^[0-9a-f]{64}$/.test(raw.sha256) || !Array.isArray(raw.annotations))
    throw invalid("缺少意见标识 id、版本校验值 sha256 或标注列表 annotations，不像验收意见记录", path);
  const annotations = raw.annotations.map((a, i): PreviousAnnotation => {
    if (!isObj(a) || typeof a.id !== "string" || !a.id || typeof a.text !== "string" || typeof a.startFrame !== "number" || !Number.isInteger(a.startFrame) || a.startFrame < 0 ||
      (a.destination !== "this-episode" && a.destination !== "channel-rule"))
      throw invalid(`第 ${i + 1} 条标注缺少 id、text、startFrame 或 destination`, path);
    return {
      id: a.id,
      text: a.text,
      destination: a.destination,
      startFrame: a.startFrame,
      startSeconds: typeof a.startSeconds === "number" ? a.startSeconds : null,
      endFrame: typeof a.endFrame === "number" ? a.endFrame : null,
    };
  });
  return {
    id: raw.id,
    sha256: raw.sha256,
    submittedAt: typeof raw.submittedAt === "string" ? raw.submittedAt : null,
    registrationId: typeof raw.registrationId === "string" ? raw.registrationId : null,
    annotations,
  };
}

/**
 * 同一版本可以有多份验收意见（主编补充提交过）。返修登记可以一次给多份：它们必须是同一版本（同校验值），
 * 重复给的同一份只算一份；返回去重后按提交先后（没有提交时间的保持给定顺序排在后面）排好的记录。
 */
export function mergePrevious(records: PreviousRecord[]): { records: PreviousRecord[]; sha256: string } {
  const seen = new Set<string>();
  const unique = records.filter((r) => !seen.has(r.id) && !!seen.add(r.id));
  const shas = [...new Set(unique.map((r) => r.sha256))];
  if (shas.length > 1)
    throw new MediaError(
      "previous_records_mixed_versions",
      `给出的上一份意见不是同一个版本（校验值不同：${shas.map((s) => s.slice(0, 12)).join("、")}）；一次返修登记只能对应同一版本的意见`,
      422,
      { sha256s: shas },
    );
  const order = new Map(unique.map((r, i) => [r.id, i]));
  unique.sort((a, b) => (a.submittedAt && b.submittedAt ? a.submittedAt.localeCompare(b.submittedAt) : 0) || order.get(a.id)! - order.get(b.id)!);
  return { records: unique, sha256: shas[0] };
}

/**
 * 核对回应：不新增限制之外的东西。返回按旧标注顺序排好的复审条目，并给出要存的全部回应。
 * 拒绝：回应里有不存在的标注 id；回应文字为空或不是字符串；缺任何一条本期修改的回应。
 * 频道规则建议不要求回应，写了也照存（只是不进复审条目）。
 */
export function buildRecheck(previous: PreviousRecord[], responsesInput: unknown): { items: RecheckItem[]; responses: { annotationId: string; text: string }[] } {
  if (responsesInput !== undefined && !isObj(responsesInput)) throw new MediaError("bad_request", "responses 必须是对象：{ 标注 id: 回应文字 }", 400);
  const given = (responsesInput ?? {}) as Record<string, unknown>;
  const annotations = previous.flatMap((p) => p.annotations);
  const known = new Set(annotations.map((a) => a.id));
  const unknown = Object.keys(given).filter((id) => !known.has(id));
  if (unknown.length > 0)
    throw new MediaError("response_unknown_annotation", `回应里有上一份意见中不存在的标注 id：${unknown.join("、")}`, 422, { annotationIds: unknown });
  const empty = Object.keys(given).filter((id) => typeof given[id] !== "string" || (given[id] as string).trim() === "");
  if (empty.length > 0) throw new MediaError("response_empty", `这些标注的回应文字为空：${empty.join("、")}`, 422, { annotationIds: empty });

  const fixes = annotations.filter((a) => a.destination === "this-episode"); // 全部记录里的本期修改，按记录先后排
  const missing = fixes.filter((a) => !(a.id in given));
  if (missing.length > 0)
    throw new MediaError(
      "responses_missing",
      `上一份意见里有 ${missing.length} 条本期修改没有回应：${missing.map((m) => `${m.id}「${m.text}」`).join("；")}`,
      422,
      { missing: missing.map((m) => ({ annotationId: m.id, text: m.text })) },
    );
  return {
    items: fixes.map((a) => ({
      annotationId: a.id,
      text: a.text,
      startFrame: a.startFrame,
      startSeconds: a.startSeconds,
      endFrame: a.endFrame,
      response: (given[a.id] as string).trim(),
    })),
    responses: Object.keys(given).map((id) => ({ annotationId: id, text: (given[id] as string).trim() })),
  };
}

/** 带入新版本的标注的初始内容：旧文字、旧帧号（超出新版本长度取最后一帧）、不带框选；旧终点仍在新版本内才保留。 */
export function carriedFrom(item: RecheckItem, frameCount: number): { text: string; startFrame: number; endFrame: number | null } {
  const startFrame = Math.min(item.startFrame, frameCount - 1);
  const endFrame = item.endFrame !== null && item.endFrame < frameCount && item.endFrame > startFrame ? item.endFrame : null;
  return { text: item.text, startFrame, endFrame };
}

/** 点击旧标注要跳到的新版本帧：同一帧号；新版本更短时跳到最后一帧。 */
export const jumpFrame = (item: RecheckItem, frameCount: number) => Math.min(item.startFrame, frameCount - 1);

/** 记录里每条旧标注的核对条目。 */
export interface RecheckEntry {
  annotationId: string;
  text: string;
  startFrame: number;
  response: string;
  result: CheckResult;
}

/** 提交前的复审规则：每条旧标注都必须标完；标了仍有问题的必须已有带入的标注。 */
export function checkRecheckComplete(items: RecheckItem[], checks: Record<string, CheckResult> | undefined): RecheckEntry[] {
  const missing = items.filter((i) => !CHECK_RESULTS.includes(checks?.[i.annotationId] as CheckResult));
  if (missing.length > 0)
    throw new MediaError("recheck_incomplete", `上一份意见里还有 ${missing.length} 条标注没有核对（标已解决或仍有问题），全部标完才能提交`, 409, {
      items: missing.map((m) => ({ annotationId: m.annotationId, text: m.text, startFrame: m.startFrame })),
    });
  return items.map((i) => ({ annotationId: i.annotationId, text: i.text, startFrame: i.startFrame, response: i.response, result: checks![i.annotationId] }));
}
