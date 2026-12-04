/** 逐词时间表的接口客户端。归并成句在服务端完成，这里只拿句子列表，并在显示时找出当前句。 */
import { sentenceAt, type Sentence } from "../../shared/sentences.ts";

export type { Sentence };

export type TranscriptView =
  | { status: "none"; path: null; sentences: [] }
  | { status: "ok"; path: string; sentences: Sentence[] }
  | { status: "error"; path: string; sentences: []; message: string };

export async function loadTranscript(sha256: string): Promise<TranscriptView> {
  const res = await fetch(`/api/videos/${sha256}/transcript`);
  if (!res.ok) throw new Error(`读取时间表失败（${res.status}）`);
  return res.json();
}

/** 当前画面所在时刻正在说的句子（只用于显示）；判断规则和服务端共用 shared/sentences.ts。 */
export const currentSentence = sentenceAt;
