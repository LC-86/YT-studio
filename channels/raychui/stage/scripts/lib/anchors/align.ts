import {normalizeWord} from "./expr";
import {parseScript, type TimedWord, type WordsJson} from "./words";

type Kind = "match" | "merge" | "split" | "replace" | "missing" | "extra";
export type Pair = {kind: Kind; script: number; spoken: number; scriptCount: number; spokenCount: number};

const MAX_GROUP = 4;
const groupForms = (tokens: string[]) => tokens.map((_, i) =>
  Array.from({length: Math.min(MAX_GROUP, tokens.length - i)}, (_, j) => tokens.slice(i, i + j + 1).join("")),
);

function pair(script: string[], spoken: string[]): Pair[] {
  if (script.length === spoken.length && script.every((word, i) => word === spoken[i])) {
    return script.map((_, i) => ({kind: "match", script: i, spoken: i, scriptCount: 1, spokenCount: 1}));
  }
  const a = groupForms(script);
  const b = groupForms(spoken);
  const width = b.length + 1;
  const size = (a.length + 1) * width;
  // 代价用整数百分位，避免浮点误差改变同分时的选择。
  const costs = new Int32Array(size).fill(0x7fffffff);
  const steps = new Uint8Array(size);
  costs[0] = 0;
  for (let i = 0; i <= a.length; i++) {
    for (let j = 0; j <= b.length; j++) {
      const cost = costs[i * width + j];
      const update = (n: number, m: number, price: number) => {
        const next = (i + n) * width + j + m;
        if (cost + price < costs[next]) {
          costs[next] = cost + price;
          steps[next] = n * (MAX_GROUP + 1) + m;
        }
      };
      if (i < a.length && j < b.length) {
        update(1, 1, script[i] === spoken[j] ? 0 : 75);
        for (let n = 2; n <= a[i].length; n++) {
          if (spoken[j] && a[i][n - 1] === spoken[j]) update(n, 1, n - 1);
        }
        for (let m = 2; m <= b[j].length; m++) {
          if (script[i] && b[j][m - 1] === script[i]) update(1, m, m - 1);
        }
      }
      if (i < a.length) update(1, 0, 50);
      if (j < b.length) update(0, 1, 35);
    }
  }
  const result: Pair[] = [];
  let i = a.length;
  let j = b.length;
  while (i || j) {
    const step = steps[i * width + j];
    const n = Math.floor(step / (MAX_GROUP + 1));
    const m = step % (MAX_GROUP + 1);
    i -= n;
    j -= m;
    const kind = n === 0 ? "extra" : m === 0 ? "missing" : n > 1 ? "merge" : m > 1 ? "split"
      : script[i] === spoken[j] ? "match" : "replace";
    result.push({kind, script: i, spoken: j, scriptCount: n, spokenCount: m});
  }
  return result.reverse();
}

const distribute = (texts: string[], start: number, end: number): TimedWord[] => {
  const sizes = texts.map((text) => Math.max(1, normalizeWord(text).length));
  const total = sizes.reduce((sum, size) => sum + size, 0);
  let used = 0;
  const time = () => used === total ? end : start + (end - start) * used / total;
  return texts.map((text, i) => {
    const from = time();
    used += sizes[i];
    return {text, start: from, end: time()};
  });
};

type Sentence = WordsJson["sentences"][number];
const lineLength = (line: TimedWord[]) => line.map((w) => w.text).join(" ").length;
const sentence = (lines: TimedWord[][]): Sentence => ({
  lines, start: lines[0][0].start, end: lines.at(-1)!.at(-1)!.end,
});

function previousSentences(norms: string[], prev?: WordsJson): Map<number, TimedWord[][]> {
  const saved = new Map<number, TimedWord[][]>();
  if (!prev) return saved;
  const old = prev.sentences.flatMap((s) => s.lines.flat()).map((w) => normalizeWord(w.text));
  // 正文词序完全相同的情况下，旧表尾部是结束语，直接忽略。
  const body = norms.every((word, i) => word === old[i]) ? old.slice(0, norms.length) : old;
  const matching = new Map(pair(norms, body).filter((p) => p.kind === "match").map((p) => [p.spoken, p.script]));
  let offset = 0;
  for (const {lines} of prev.sentences) {
    const words = lines.flat();
    const start = matching.get(offset);
    if (start !== undefined && words.every((_, i) => matching.get(offset + i) === start + i)) saved.set(start, lines);
    offset += words.length;
  }
  return saved;
}

function captions(timed: TimedWord[], saved: Map<number, TimedWord[][]>, limit: number, breaks: Set<number>) {
  const sentences: Sentence[] = [];
  const reflowed: string[] = [];
  for (let i = 0; i < timed.length;) {
    const old = saved.get(i);
    if (old) {
      sentences.push(sentence(old.map((line) => line.map(({text}) => ({...timed[i++], text})))));
      continue;
    }
    const lines: TimedWord[][] = [[]];
    const start = i;
    do {
      const word = timed[i];
      const line = lines.at(-1)!;
      if (line.length && lineLength([...line, word]) > limit) {
        if (lines.length === 3) break;
        lines.push([]);
      }
      lines.at(-1)!.push(word);
      i++;
    } while (i < timed.length && !saved.has(i) && !breaks.has(i) && !/[.!?]["'”’]*$/.test(timed[i - 1].text));
    sentences.push(sentence(lines));
    reflowed.push(timed.slice(start, i).map((word) => word.text).join(" "));
  }
  return {sentences, reflowed};
}

export function align(script: string, transcript: TimedWord[], prev?: WordsJson) {
  const paragraphs = parseScript(script).filter((p) => p.words.length);
  const tokens = paragraphs.flatMap(({id, words}) => words.map((text) => ({text, segment: id})));
  const texts = tokens.map(({text}) => text);
  const norms = texts.map(normalizeWord);
  const pairs = pair(norms, transcript.map((w) => normalizeWord(w.text)));
  const timed = new Array<TimedWord>(tokens.length);
  for (const p of pairs) {
    if (!p.scriptCount || !p.spokenCount) continue;
    const start = transcript[p.spoken].start;
    const end = transcript[p.spoken + p.spokenCount - 1].end;
    const words = p.scriptCount === 1 ? [{text: texts[p.script], start, end}]
      : distribute(texts.slice(p.script, p.script + p.scriptCount), start, end);
    words.forEach((word, i) => { timed[p.script + i] = word; });
  }
  const interpolations: Array<{startIndex: number; count: number; start: number; end: number}> = [];
  for (let i = 0; i < timed.length;) {
    if (timed[i]) {
      i++;
      continue;
    }
    const first = i;
    while (i < timed.length && !timed[i]) i++;
    const before = timed[first - 1]?.end ?? 0;
    const after = timed[i]?.start;
    const start = Math.min(before, after ?? before);
    const end = after ?? Math.max(start, transcript.at(-1)?.end ?? start);
    distribute(texts.slice(first, i), start, end).forEach((word, j) => { timed[first + j] = word; });
    interpolations.push({startIndex: first, count: i - first, start, end});
  }

  // Whisper 的相邻词可能重叠。保留词头，收短前一词尾，保证句子首尾不重叠。
  for (let i = 0; i + 1 < timed.length; i++) {
    timed[i].end = Math.min(timed[i].end, timed[i + 1].start);
  }
  const oldLines = prev?.sentences.flatMap((s) => s.lines) ?? [];
  const limit = oldLines.length ? Math.max(...oldLines.map(lineLength)) : 42;
  const breaks = new Set<number>();
  let offset = 0;
  for (const {words} of paragraphs) {
    offset += words.length;
    breaks.add(offset);
  }
  const {sentences, reflowed} = captions(timed, previousSentences(norms, prev), limit, breaks);
  return {words: {version: 1, sentences}, tokens, pairs, interpolations, reflowed};
}
