// 把一句话分成字幕块：每行不超过 limit 个字符（贪心断行），每块不超过 3 行。
// 一块放得下就一块；放不下时分成最少的几块，各块行数相差不超过 1，尽量断在逗号、分号、冒号、破折号后面，
// 不留单个词成块。旧做法是先排满 3 行、剩下的另起一块，会出现 3 行 + 1 行（最后一行单独闪一下，像被截掉）。
// 只改分块和分行，不改词和时间。
import type {TimedWord, WordsJson} from "./words";

export const MAX_LINES = 3;
/** 每行最多字符数的默认值（align 没有旧 words.json 可参照时用） */
export const DEFAULT_LINE_CHARS = 42;
type Sentence = WordsJson["sentences"][number];

export const lineLength = (line: TimedWord[]) => line.map((w) => w.text).join(" ").length;

/** 贪心断行：一行放到再加一个词就超过 limit 为止 */
const greedyLines = (words: TimedWord[], limit: number): TimedWord[][] => {
  const lines: TimedWord[][] = [[]];
  for (const word of words) {
    const line = lines.at(-1)!;
    if (line.length && lineLength([...line, word]) > limit) lines.push([]);
    lines.at(-1)!.push(word);
  }
  return lines;
};

const clauseEnd = (w: TimedWord) => /[,;:—–]["'”’)]*$/.test(w.text);
const chars = (words: TimedWord[]) => lineLength(words);

/** 把一块的词均匀分成 n 行（每行不超过 limit）：各行长短尽量接近，同分时断在标点后；分不出时退回贪心断行 */
const balancedLines = (words: TimedWord[], n: number, limit: number): TimedWord[][] => {
  const memo = new Map<string, {cost: number; cut: number} | null>();
  const solve = (i: number, m: number): {cost: number; cut: number} | null => {
    const key = `${i}:${m}`;
    if (memo.has(key)) return memo.get(key)!;
    let best: {cost: number; cut: number} | null = null;
    if (m === 1) {
      best = chars(words.slice(i)) <= limit ? {cost: 0, cut: words.length} : null;
    } else {
      const avg = chars(words.slice(i)) / m;
      for (let j = i + 1; j <= words.length - (m - 1); j++) {
        const len = chars(words.slice(i, j));
        if (len > limit) break;
        const rest = solve(j, m - 1);
        if (!rest) continue;
        const cost = (len - avg) ** 2 + rest.cost - (clauseEnd(words[j - 1]) ? 20 : 0);
        if (!best || cost < best.cost) best = {cost, cut: j};
      }
    }
    memo.set(key, best);
    return best;
  };
  if (!solve(0, n)) return greedyLines(words, limit);
  const lines: TimedWord[][] = [];
  for (let i = 0, m = n; m > 0; m--) {
    const cut = solve(i, m)!.cut;
    lines.push(words.slice(i, cut));
    i = cut;
  }
  return lines;
};

/** 一句话的词 → 字幕块（每块是若干行） */
export const splitSentence = (words: TimedWord[], limit: number): TimedWord[][][] => {
  const whole = greedyLines(words, limit);
  if (whole.length <= MAX_LINES) return [whole];
  const n = words.length;
  const linesOf = (i: number, j: number) => greedyLines(words.slice(i, j), limit).length;
  for (let k = Math.ceil(whole.length / MAX_LINES); k <= n; k++) {
    const target = chars(words) / k;
    // best[b][j]：前 j 个词分成 b 块的最小代价；只收各块行数相差不超过 1 的分法（按每块行数的上下界 lo..lo+1 枚举）
    let found: {cost: number; cuts: number[]} | null = null;
    for (let lo = 1; lo <= MAX_LINES; lo++) {
      const hi = Math.min(MAX_LINES, lo + 1);
      const best: Array<Array<{cost: number; from: number} | null>> = Array.from({length: k + 1}, () => Array(n + 1).fill(null));
      best[0][0] = {cost: 0, from: -1};
      for (let b = 1; b <= k; b++) {
        for (let j = 1; j <= n; j++) {
          for (let i = j - 1; i >= 0; i--) {
            const prev = best[b - 1][i];
            if (!prev) continue;
            const ls = linesOf(i, j);
            if (ls > hi) break;
            if (ls < lo) continue;
            // 各块行数已由 lo..hi 管住，字数均衡只占一半分量；断在逗号等处优先
            const cost =
              prev.cost +
              0.5 * Math.abs(chars(words.slice(i, j)) - target) +
              (j - i === 1 ? 40 : 0) +
              (j < n && clauseEnd(words[j - 1]) ? -25 : 0);
            if (!best[b][j] || cost < best[b][j]!.cost) best[b][j] = {cost, from: i};
          }
        }
      }
      const end = best[k][n];
      if (end && (!found || end.cost < found.cost)) {
        const cuts: number[] = [];
        for (let b = k, j = n; b > 0; j = best[b][j]!.from, b--) cuts.unshift(j);
        found = {cost: end.cost, cuts};
      }
    }
    if (found) {
      let from = 0;
      return found.cuts.map((to) => {
        const ws = words.slice(from, to);
        from = to;
        return balancedLines(ws, greedyLines(ws, limit).length, limit);
      });
    }
  }
  return [whole];
};

export const sentenceOf = (lines: TimedWord[][]): Sentence => ({lines, start: lines[0][0].start, end: lines.at(-1)!.at(-1)!.end});

const endsSentence = (s: Sentence) => /[.!?…]["'”’)]*$/.test(s.lines.at(-1)?.at(-1)?.text ?? "");

/** 已有的 words.json 重新分块：连续几块直到句末标点算一句，凡是拆成了几块或超过 3 行的句子按 splitSentence 重分。
 *  limit 是每行最多字符数，默认 DEFAULT_LINE_CHARS（和 align 首次对齐时一样）。只能放进一块的句子原样不动。词和时间不变。 */
export const recaption = (
  words: WordsJson,
  limit = DEFAULT_LINE_CHARS,
): {words: WordsJson; changed: Array<{before: string[]; after: string[]}>} => {
  const blocks = words.sentences;
  const max = limit;
  const out: Sentence[] = [];
  const changed: Array<{before: string[]; after: string[]}> = [];
  const show = (ss: Sentence[]) => ss.map((s) => s.lines.map((l) => l.map((w) => w.text).join(" ")).join(" / "));
  for (let i = 0; i < blocks.length; ) {
    let j = i;
    while (j < blocks.length - 1 && !endsSentence(blocks[j])) j++;
    const group = blocks.slice(i, j + 1);
    if (group.length > 1 || group[0].lines.length > MAX_LINES) {
      const resplit = splitSentence(group.flatMap((s) => s.lines.flat()), max).map(sentenceOf);
      const before = show(group);
      const after = show(resplit);
      if (before.join("|") !== after.join("|")) changed.push({before, after});
      out.push(...resplit);
    } else {
      out.push(...group);
    }
    i = j + 1;
  }
  return {words: {...words, sentences: out}, changed};
};
