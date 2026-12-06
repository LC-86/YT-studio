import { existsSync, readFileSync, statSync } from "node:fs";
import type { Sentence } from "../shared/sentences.ts";

// 句子类型和“某一时刻在说哪一句”的判断在 shared/sentences.ts（服务端和网页共用），这里只负责读文件、归并成句。
export { sentenceAt, type Sentence } from "../shared/sentences.ts";

/**
 * 逐词时间表的读取：全工具里唯一认识时间表文件格式的地方。
 * 正式格式由 #8 决定；定稿后只改这里的 parseWords，其余代码只依赖 Sentence 列表。
 *
 * 临时格式（见 README）：{"words":[{"text":"Hello","start":0.4,"end":0.8}, …]}，单位秒，按时间排序。
 */
export class TranscriptError extends Error {}

interface Word {
  text: string;
  start: number;
  end: number;
}

const fail = (message: string): never => {
  throw new TranscriptError(message);
};

/** 临时格式 → 词列表；格式定稿后改这一个函数。 */
function parseWords(json: unknown): Word[] {
  const list = (json as { words?: unknown } | null)?.words;
  if (!Array.isArray(list) || list.length === 0) return fail("时间表格式不对：需要 {\"words\":[{text,start,end},…]}，且至少有一个词");
  let prev = 0;
  return list.map((w, i) => {
    const { text, start, end } = (w ?? {}) as Record<string, unknown>;
    if (typeof text !== "string" || typeof start !== "number" || typeof end !== "number" || !Number.isFinite(start) || !Number.isFinite(end))
      return fail(`时间表格式不对：第 ${i + 1} 个词需要 text（文字）、start、end（秒，数字）`);
    if (start < 0 || end < start) return fail(`时间表格式不对：第 ${i + 1} 个词的起止时刻不合理`);
    if (start < prev) return fail(`时间表格式不对：第 ${i + 1} 个词比前一个词早，词必须按时间排序`);
    prev = start;
    return { text, start, end };
  });
}

/** 句末：词以 . ? ! 。？！ 结尾，后面可以跟引号或右括号。破折号和逗号不断句。 */
const SENTENCE_END = /[.?!。？！…]["'”’)\]）」』]*$/;

function groupSentences(words: Word[]): Sentence[] {
  const sentences: Sentence[] = [];
  let cur: Word[] = [];
  const flush = () => {
    if (cur.length === 0) return;
    sentences.push({ text: cur.map((w) => w.text).join(" "), start: cur[0].start, end: cur[cur.length - 1].end });
    cur = [];
  };
  for (const w of words) {
    cur.push(w);
    if (SENTENCE_END.test(w.text.trim())) flush();
  }
  flush();
  return sentences;
}

/** 读文件并归并成句；文件不存在或无法解析时抛 TranscriptError（带可直接显示的原因）。 */
export function readSentences(path: string): Sentence[] {
  if (!existsSync(path) || !statSync(path).isFile()) return fail(`时间表文件不存在：${path}`);
  let json: unknown;
  try {
    json = JSON.parse(readFileSync(path, "utf8"));
  } catch {
    return fail(`时间表无法解析：${path} 不是有效的 JSON`);
  }
  return groupSentences(parseWords(json));
}
