/** 逐词时间表的接口客户端。归并成句在服务端完成，这里只拿句子列表，并在显示时找出当前句。 */
export interface Sentence {
  text: string;
  start: number;
  end: number;
}

export type TranscriptView =
  | { status: "none"; path: null; sentences: [] }
  | { status: "ok"; path: string; sentences: Sentence[] }
  | { status: "error"; path: string; sentences: []; message: string };

export async function loadTranscript(sha256: string): Promise<TranscriptView> {
  const res = await fetch(`/api/videos/${sha256}/transcript`);
  if (!res.ok) throw new Error(`读取时间表失败（${res.status}）`);
  return res.json();
}

export async function setTranscript(sha256: string, path: string | null): Promise<TranscriptView> {
  const res = await fetch(`/api/videos/${sha256}/transcript`, {
    method: "PUT",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ path }),
  });
  const body = await res.json();
  if (!res.ok) throw new Error(body?.error?.message ?? `请求失败（${res.status}）`);
  return body;
}

/** 当前画面所在时刻正在说的句子（只用于显示）。 */
export const currentSentence = (sentences: Sentence[], seconds: number): Sentence | null =>
  sentences.find((s) => s.start <= seconds && seconds < s.end) ?? null;
