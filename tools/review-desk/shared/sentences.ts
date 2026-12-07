/**
 * 逐词时间表归并出的一句话，以及“某一时刻正在说哪一句”的判断。
 * 不依赖文件系统和浏览器：服务端（标注记下口播句子）和网页（视频旁显示当前句子）共用这一份，
 * 边界规则只在这里定义，改规则不用两边各改一次。
 */
export interface Sentence {
  /** 句子原文：词按顺序用空格连接。 */
  text: string;
  /** 第一个词的起始秒。 */
  start: number;
  /** 最后一个词的结束秒。 */
  end: number;
}

/** 某一时刻正在说的句子：起 ≤ t < 止（句中词间停顿仍属于该句）；没有口播时为 null。 */
export function sentenceAt<T extends Pick<Sentence, "start" | "end">>(sentences: readonly T[], seconds: number): T | null {
  return sentences.find((s) => s.start <= seconds && seconds < s.end) ?? null;
}
