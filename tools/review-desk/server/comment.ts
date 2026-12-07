import type { EditSummary } from "./edits.ts";
import type { FrameContext } from "./frame-context.ts";
import type { ReviewRecord } from "./reviews.ts";

export const VERDICT_TEXT = { approved: "通过", "needs-revision": "需返修" } as const;

/** 秒 → mm:ss.mmm（按毫秒四舍五入，和记录里的秒一致）。 */
export function timecode(seconds: number): string {
  const ms = Math.round(seconds * 1000);
  const m = Math.floor(ms / 60000);
  const s = Math.floor((ms % 60000) / 1000);
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${String(ms % 1000).padStart(3, "0")}`;
}

/** 评论正文末尾的隐藏标记：含意见标识，重试前用它查这条评论是不是已经发出过（幂等）。 */
export const reviewMarker = (reviewId: string) => `<!-- review-desk:review=${reviewId} -->`;

export const commitSubject = (ticket: number, verdict: ReviewRecord["verdict"], count: number, edits = 0) =>
  `验收意见：#${ticket} ${VERDICT_TEXT[verdict]}（${count} 条）${edits ? `，直接改动 ${edits} 处` : ""}`;

/**
 * 评论正文：记录的可读版本。纯函数：同样的记录得到同样的文字。
 * 含结论、版本校验值前 12 位、按去向分组的条数、逐条（时间码、帧号、口播句子、文字）、
 * 记录文件在仓库里的相对路径和所在提交号。复审的记录另有「上次意见的核对」一节，有直接改动另有「主编直接改动」一节。
 */
export function buildCommentBody(args: { record: ReviewRecord; relPath: string; commit: string; edits?: EditSummary[] }): string {
  const { record, relPath, commit } = args;
  const edits = args.edits ?? [];
  const editSection = edits.length
    ? [
        `### 主编直接改动（${edits.length} 处）`,
        "",
        ...edits.flatMap((e, i) => [
          `${i + 1}. ${e.kind === "caption-text" ? "字幕文字" : "字幕分行"}：${clip(e.sentence)}`,
          `   - 改前：${editValue(e.before)}`,
          `   - 改后：${editValue(e.after)}`,
        ]),
        "",
      ]
    : [];
  const fixes = record.annotations.filter((a) => a.destination === "this-episode");
  const rules = record.annotations.filter((a) => a.destination === "channel-rule");
  const item = (a: ReviewRecord["annotations"][number], i: number) => {
    const range =
      a.endFrame === null
        ? `**${timecode(a.startSeconds)}**（帧 ${a.startFrame}）`
        : `**${timecode(a.startSeconds)}–${timecode(a.endSeconds ?? a.startSeconds)}**（帧 ${a.startFrame}–${a.endFrame}）`;
    const lines = [`${i + 1}. ${range}`];
    if (a.spokenSentence) lines.push(`   - 口播：${a.spokenSentence.replace(/\s*\n\s*/g, " ")}`);
    if (a.rect) lines.push(`   - 画面区域：x ${pct(a.rect.x)}、y ${pct(a.rect.y)}、宽 ${pct(a.rect.w)}、高 ${pct(a.rect.h)}`);
    lines.push(`   - 意见：${a.text.trim().replace(/\s*\n\s*/g, "  \n     ")}`);
    if (a.context) lines.push(`   - 画面：${contextLine(a.context)}`);
    return lines.join("\n");
  };
  const group = (title: string, list: typeof fixes) => (list.length ? [`### ${title}（${list.length} 条）`, "", ...list.map(item), ""] : []);
  const recheck = record.recheck ?? [];
  const resolved = recheck.filter((r) => r.result === "resolved").length;
  const recheckSection = recheck.length
    ? [
        "### 上次意见的核对",
        "",
        `共 ${recheck.length} 条：已解决 ${resolved} 条 · 仍有问题 ${recheck.length - resolved} 条`,
        "",
        ...recheck.flatMap((r, i) => [
          `${i + 1}. 帧 ${r.startFrame}`,
          `   - 旧意见：${r.text.trim().replace(/\s*\n\s*/g, " ")}`,
          `   - 回应：${r.response.trim().replace(/\s*\n\s*/g, " ")}`,
          `   - 核对：${r.result === "resolved" ? "已解决" : "仍有问题"}`,
        ]),
        "",
      ]
    : [];
  return [
    `## 验收意见：${VERDICT_TEXT[record.verdict]}（${record.annotations.length} 条）`,
    "",
    `- 结论：${VERDICT_TEXT[record.verdict]}`,
    `- 版本校验值（前 12 位）：\`${record.sha256.slice(0, 12)}\``,
    `- 条数：共 ${record.annotations.length} 条（本期修改 ${fixes.length} 条 · 频道规则建议 ${rules.length} 条）`,
    `- 记录文件：\`${relPath}\`（提交 \`${commit.slice(0, 12)}\`）`,
    "",
    ...editSection,
    ...recheckSection,
    ...group("本期修改", fixes),
    ...group("频道规则建议", rules),
    "_由审片工作台自动发出；结构化记录以仓库里的记录文件为准。_",
    "",
    reviewMarker(record.id),
  ].join("\n");
}

const editValue = (v: EditSummary["before"]) => (Array.isArray(v) ? `每行 ${v.join(" / ")} 个词` : v);
/** 句子原文片段：太长截断。 */
const clip = (s: string) => {
  const one = s.replace(/\s+/g, " ");
  return one.length > 80 ? `${one.slice(0, 80)}…` : one;
};

const pct = (n: number) => `${Math.round(n * 1000) / 10}%`;

/** 一行画面上下文：站点、镜头段种类、框选里（没有框选命中就列刚出现的）前 3 个元素。标识放代码样式里，不会被当成 @ 提及。 */
function contextLine(c: FrameContext): string {
  const [label, ids] = c.inRect.length > 0 ? ["框选里", c.inRect] : ["刚出现", c.recent.map((r) => r.id)];
  return [
    c.station === null ? "不在站点里" : `站点 ${code(c.station)}`,
    ...(c.camera ? [c.camera.kind === "hold" ? "停留镜头" : "运动镜头"] : []),
    ...(ids.length > 0 ? [`${label}：${ids.slice(0, 3).map(code).join("、")}`] : []),
  ].join(" · ");
}

const code = (s: string) => `\`${s.replace(/[`\r\n]/g, " ")}\``;
