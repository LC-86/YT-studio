import { describe, expect, it } from "vitest";
import { sentenceAt, type Sentence } from "../shared/sentences.ts";

// 服务端（标注记下口播句子）和网页（视频旁显示当前句子）共用这一个判断，边界规则只在这里定义和测试。
const sentences: Sentence[] = [
  { text: "第一句。", start: 0.4, end: 1.2 },
  { text: "第二句。", start: 2.0, end: 3.2 },
];

describe("某一时刻所在的句子：起 ≤ t < 止", () => {
  it("起点含、终点不含；句子之间的静音、开头之前、结尾之后都没有句子", () => {
    expect(sentenceAt(sentences, 0.4)?.text).toBe("第一句。"); // 起点含
    expect(sentenceAt(sentences, 1.1999)?.text).toBe("第一句。");
    expect(sentenceAt(sentences, 1.2)).toBeNull(); // 终点不含
    expect(sentenceAt(sentences, 1.6)).toBeNull(); // 句间静音
    expect(sentenceAt(sentences, 2.0)?.text).toBe("第二句。");
    expect(sentenceAt(sentences, 0.39)).toBeNull();
    expect(sentenceAt(sentences, 3.2)).toBeNull();
    expect(sentenceAt([], 1)).toBeNull();
  });
});
