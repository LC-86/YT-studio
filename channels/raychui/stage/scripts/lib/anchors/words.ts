// 配音稿分段切词、与 words.json 按位置配对、词引用求值。
// 段号 = 配音稿按空行分段的顺序 P01、P02…；words.json 里超出配音稿的尾部词属于段 OUTRO。
import {type WordTarget, normalizeWord} from "./expr";

export type TimedWord = {text: string; start: number; end: number};
export type WordsJson = {version: number; sentences: Array<{start: number; end: number; lines: TimedWord[][]}>};

export type AnchorWord = {
  segment: string;
  /** 段内序号，1 起 */
  index: number;
  /** 配音稿的词归一后（OUTRO 段取 words.json 的词）；可能为空 */
  norm: string;
  /** 段内同一个归一词的第几次，1 起；以及一共几次 */
  nth: number;
  count: number;
  start: number;
  end: number;
};

export type WordTable = {words: AnchorWord[]; segments: Map<string, AnchorWord[]>; warnings: string[]};

export class WordCountError extends Error {}

export const parseScript = (text: string): Array<{id: string; words: string[]}> =>
  text
    .replace(/\r\n?/g, "\n")
    .split(/\n[ \t]*\n/)
    .map((p) => p.split(/\s+/).filter(Boolean))
    .filter((p) => p.length > 0)
    .map((tokens, i) => {
      // 不含字母数字的独立记号（如单独的 —）并进前一个词；段首的并进后一个
      const words: string[] = [];
      let lead = "";
      for (const t of tokens) {
        if (/[\p{L}\p{N}]/u.test(t)) {
          words.push(lead ? `${lead} ${t}` : t);
          lead = "";
        } else if (words.length) words[words.length - 1] += ` ${t}`;
        else lead = lead ? `${lead} ${t}` : t;
      }
      return {id: `P${String(i + 1).padStart(2, "0")}`, words};
    });

const flatten = (w: WordsJson): TimedWord[] => w.sentences.flatMap((s) => s.lines.flat());

/**
 * 按位置配对本身看不出“稿子和录音差了几个词”（尾部本来就多出结束语）。判据：从某个对不上的位置起，
 * 把时间表错开几个词反而大多对得上，就是词数不等；只改了个别显示文字不会这样。
 */
const findCountMismatch = (script: string[], spoken: string[]): {at: number; delta: number} | null => {
  const matches = (from: number, delta: number, n: number) => {
    let m = 0;
    for (let k = 0; k < n; k++) if (script[from + k] === spoken[from + k + delta]) m++;
    return m;
  };
  for (let i = 0; i < script.length; i++) {
    if (script[i] === spoken[i]) continue;
    const n = Math.min(8, script.length - i);
    if (n < 3) continue;
    const here = matches(i, 0, n);
    for (const delta of [1, -1, 2, -2, 3, -3, 4, -4]) {
      const there = matches(i, delta, n);
      if (there >= Math.ceil(n * 0.75) && there - here >= 3) return {at: i, delta};
    }
  }
  return null;
};

export const pairWords = (scriptText: string, wordsJson: WordsJson): WordTable => {
  const paragraphs = parseScript(scriptText);
  const script = paragraphs.flatMap((p) => p.words.map((text, i) => ({segment: p.id, index: i + 1, text})));
  const timed = flatten(wordsJson);
  if (script.length === 0) throw new WordCountError("配音稿里没有词");

  const where = (i: number) => {
    const s = script[Math.min(i, script.length - 1)];
    const t = timed[i];
    return `第一处对不上：配音稿 ${s.segment} 第 ${s.index} 个词 "${s.text}"（正文第 ${i + 1} 个），words.json ${t ? `同一位置是 "${t.text}"（${t.start} 秒）` : "到这里已经没有词"}`;
  };
  const a = script.map((w) => normalizeWord(w.text));
  const b = timed.map((w) => normalizeWord(w.text));
  const shift = findCountMismatch(a, b);
  if (shift) {
    throw new WordCountError(
      `正文词数和配音稿不等（words.json 在这里${shift.delta > 0 ? "多了" : "少了"}约 ${Math.abs(shift.delta)} 个词）。${where(shift.at)}`,
    );
  }
  if (timed.length < script.length) {
    const first = a.findIndex((w, i) => w !== b[i]);
    throw new WordCountError(`words.json 只有 ${timed.length} 个词，配音稿有 ${script.length} 个。${where(first < 0 ? timed.length : first)}`);
  }

  const warnings: string[] = [];
  const segments = new Map<string, AnchorWord[]>();
  const words: AnchorWord[] = timed.map((t, i) => {
    const s = script[i];
    const segment = s?.segment ?? "OUTRO";
    const norm = s ? a[i] : b[i];
    if (s && a[i] !== b[i]) warnings.push(`字幕显示文字与配音稿不同：${segment} 第 ${s.index} 个词，配音稿 "${s.text}"，words.json "${t.text}"`);
    let list = segments.get(segment);
    if (!list) segments.set(segment, (list = []));
    const word: AnchorWord = {segment, index: list.length + 1, norm, nth: 1, count: 1, start: t.start, end: t.end};
    list.push(word);
    return word;
  });
  for (const list of segments.values()) {
    const seen = new Map<string, AnchorWord[]>();
    for (const w of list) {
      let same = seen.get(w.norm);
      if (!same) seen.set(w.norm, (same = []));
      same.push(w);
      w.nth = same.length;
    }
    for (const w of list) w.count = seen.get(w.norm)!.length;
  }
  return {words, segments, warnings};
};

/** 词引用 → 秒（tail 取词尾） */
export const wordTime = (table: WordTable, segment: string, target: WordTarget, tail: boolean): number => {
  const list = table.segments.get(segment);
  if (!list) throw new Error(`没有段 ${segment}`);
  let word: AnchorWord | undefined;
  if (target.kind === "first") word = list[0];
  else if (target.kind === "last") word = list[list.length - 1];
  else if (target.kind === "index") {
    word = list[target.index - 1];
    if (!word) throw new Error(`段 ${segment} 只有 ${list.length} 个词，没有第 ${target.index} 个`);
  } else {
    const same = list.filter((w) => w.norm === target.token);
    word = same[target.nth - 1];
    if (!word) {
      throw new Error(
        same.length ? `段 ${segment} 里 "${target.token}" 只出现 ${same.length} 次，没有第 ${target.nth} 次` : `段 ${segment} 里没有词 "${target.token}"`,
      );
    }
  }
  return tail ? word.end : word.start;
};
