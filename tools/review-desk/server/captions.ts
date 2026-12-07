/**
 * 底座字幕格式（words.json）的读、套改动、写回。全工具只有这里和 transcript.ts 认这个格式。
 *
 * {"version":1,"sentences":[{"start","end","lines":[[{"text","start","end"}, …], …]}]}：一句一条字幕，lines 是分行。
 *
 * 两种改动：caption-text（改一个词的 text，指针 /sentences/S/lines/L/W/text）和
 * caption-lines（同一句的词重新分行，指针 /sentences/S/lines，值是每行词数）。
 * **词指针按文件当前的分行定位**（不是套上分行改动之后的）：同一句两种改动并存时，先换字、再重新分行。
 */
export interface CaptionWord {
  text: string;
  start: number;
  end: number;
}
export interface CaptionSentence {
  start: number;
  end: number;
  lines: CaptionWord[][];
}

export const EDIT_KINDS = ["caption-text", "caption-lines"] as const;
export type EditKind = (typeof EDIT_KINDS)[number];
export type EditValue = string | number[];

export interface CaptionChange {
  kind: EditKind;
  pointer: string;
  before: EditValue;
  after: EditValue;
}

export class CaptionError extends Error {}

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null && !Array.isArray(v);
const isTime = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v) && v >= 0;

/** 看起来是底座格式（顶层有 sentences）。 */
export const isCaptionFile = (json: unknown): boolean => isObj(json) && "sentences" in json;

export function parseCaptions(json: unknown): CaptionSentence[] {
  const fail = (why: string): never => {
    throw new CaptionError(`时间表格式不对：${why}`);
  };
  const list = isObj(json) ? json.sentences : undefined;
  if (!Array.isArray(list) || list.length === 0) return fail("需要 {\"sentences\":[{start,end,lines},…]}，且至少有一句");
  list.forEach((s, i) => {
    const at = `第 ${i + 1} 句`;
    if (!isObj(s) || !isTime(s.start) || !isTime(s.end) || s.end < s.start) return fail(`${at}需要合理的 start、end（秒，数字）`);
    if (!Array.isArray(s.lines) || s.lines.length === 0) return fail(`${at}需要非空的 lines`);
    for (const line of s.lines) {
      if (!Array.isArray(line) || line.length === 0) return fail(`${at}的每一行都要是非空的词数组`);
      for (const w of line) if (!isObj(w) || typeof w.text !== "string" || !isTime(w.start) || !isTime(w.end)) return fail(`${at}里每个词需要 text、start、end`);
    }
  });
  return list as CaptionSentence[];
}

export function readCaptions(text: string): CaptionSentence[] {
  let json: unknown;
  try {
    json = JSON.parse(text);
  } catch {
    throw new CaptionError("时间表无法解析：不是有效的 JSON");
  }
  return parseCaptions(json);
}

export const sentenceText = (s: CaptionSentence) => s.lines.flat().map((w) => w.text).join(" ");
export const lineCounts = (s: CaptionSentence) => s.lines.map((l) => l.length);

const NUM = "(0|[1-9]\\d{0,8})";
const TEXT_POINTER = new RegExp(`^/sentences/${NUM}/lines/${NUM}/${NUM}/text$`);
const LINES_POINTER = new RegExp(`^/sentences/${NUM}/lines$`);

export type Target = { kind: "caption-text"; sentence: number; line: number; word: number } | { kind: "caption-lines"; sentence: number };

export function parsePointer(kind: EditKind, pointer: string): Target | null {
  if (kind === "caption-text") {
    const m = TEXT_POINTER.exec(pointer);
    return m ? { kind, sentence: Number(m[1]), line: Number(m[2]), word: Number(m[3]) } : null;
  }
  const m = LINES_POINTER.exec(pointer);
  return m ? { kind, sentence: Number(m[1]) } : null;
}

export const sameValue = (a: EditValue | null, b: EditValue | null) => JSON.stringify(a) === JSON.stringify(b);

/** 指针现在指着的值；指不到任何东西为 null。 */
export function currentValue(sentences: CaptionSentence[], kind: EditKind, pointer: string): EditValue | null {
  const t = parsePointer(kind, pointer);
  const s = t ? sentences[t.sentence] : undefined;
  if (!t || !s) return null;
  if (t.kind === "caption-lines") return lineCounts(s);
  return s.lines[t.line]?.[t.word]?.text ?? null;
}

export interface Mismatch {
  pointer: string;
  expected: EditValue;
  current: EditValue | null;
}

/** 改前值对不上的改动。分行改动还要求新分行的总词数等于这一句现在的词数。 */
export function mismatches(sentences: CaptionSentence[], changes: readonly CaptionChange[]): Mismatch[] {
  return changes.flatMap((c) => {
    const current = currentValue(sentences, c.kind, c.pointer);
    return sameValue(current, c.before) ? [] : [{ pointer: c.pointer, expected: c.before, current }];
  });
}

/**
 * 文件相对这批改动处在哪一步：before = 一处都还没写；after = 已经全部写好；conflict = 两者都不是。
 * （写 words.json 是一次原子替换，正常中断只会停在 before 或 after。）
 */
export function writeState(sentences: CaptionSentence[], changes: readonly CaptionChange[]): "before" | "after" | "conflict" {
  if (mismatches(sentences, changes).length === 0) return "before";
  const applied = changes.every((c) => {
    const t = parsePointer(c.kind, c.pointer);
    const s = t ? sentences[t.sentence] : undefined;
    if (!t || !s) return false;
    if (t.kind === "caption-lines") return sameValue(lineCounts(s), c.after);
    // 词指针按改之前的分行定位：换算成句内第几个词，再看那个词现在的文字
    const regroup = changes.find((x) => x.kind === "caption-lines" && x.pointer === `/sentences/${t.sentence}/lines`);
    const before = (regroup?.before as number[] | undefined) ?? lineCounts(s);
    const index = before.slice(0, t.line).reduce((n, x) => n + x, 0) + t.word;
    return s.lines.flat()[index]?.text === c.after;
  });
  return applied ? "after" : "conflict";
}

/* ---------- 写回：只替换被改的那几段原文，其余字节不动（缩进、数字写法、转义都保持原样） ---------- */

interface Node {
  start: number;
  end: number;
  items?: Node[];
  fields?: Map<string, Node>;
}

/** 给一段已经通过 JSON.parse 的文本标出每个值的起止位置。 */
function locate(text: string): Node {
  let i = 0;
  const ws = () => {
    while (i < text.length && " \t\r\n".includes(text[i])) i++;
  };
  const string = (): string => {
    const start = i++;
    while (text[i] !== '"') i += text[i] === "\\" ? 2 : 1;
    i++;
    return JSON.parse(text.slice(start, i)) as string;
  };
  const value = (): Node => {
    ws();
    const start = i;
    const open = text[i];
    if (open === "{" || open === "[") {
      const node: Node = open === "{" ? { start, end: 0, fields: new Map() } : { start, end: 0, items: [] };
      i++;
      ws();
      while (text[i] !== "}" && text[i] !== "]") {
        if (open === "{") {
          ws();
          const key = string();
          ws();
          i++; // :
          node.fields!.set(key, value());
        } else node.items!.push(value());
        ws();
        if (text[i] === ",") i++;
        ws();
      }
      node.end = ++i;
      return node;
    }
    if (open === '"') string();
    else while (i < text.length && !",]} \t\r\n".includes(text[i])) i++;
    return { start, end: i };
  };
  return value();
}

interface Splice {
  start: number;
  end: number;
  with: string;
}
const splice = (text: string, from: number, to: number, list: Splice[]) => {
  let out = "";
  let at = from;
  for (const s of [...list].sort((a, b) => a.start - b.start)) {
    out += text.slice(at, s.start) + s.with;
    at = s.end;
  }
  return out + text.slice(at, to);
};

/** 按原来的排版把一批词（原文）重新分行。 */
function regroupLines(text: string, lines: Node, words: string[], counts: number[]): string {
  const [first, second] = lines.items!;
  const slice = (a: number, b: number) => text.slice(a, b);
  const head = slice(lines.start, first.start);
  const lineHead = slice(first.start, first.items![0].start);
  const lineTail = slice(first.items!.at(-1)!.end, first.end);
  const wide = lines.items!.find((l) => l.items!.length > 1);
  const wordSep = wide ? slice(wide.items![0].end, wide.items![1].start) : `,${lineHead.slice(1)}`;
  const lineSep = second ? slice(first.end, second.start) : `,${head.slice(1)}`;
  const tail = slice(lines.items!.at(-1)!.end, lines.end);
  let used = 0;
  const grouped = counts.map((n) => lineHead + words.slice(used, (used += n)).join(wordSep) + lineTail);
  return head + grouped.join(lineSep) + tail;
}

/** 套上改动后的文件全文。改前值必须都对得上（调用方先用 mismatches 核对）。 */
export function applyChanges(text: string, changes: readonly CaptionChange[]): string {
  const sentences = readCaptions(text);
  const bad = mismatches(sentences, changes);
  if (bad.length > 0) throw new CaptionError(`改前值和文件对不上：${bad.map((b) => b.pointer).join("、")}`);
  const nodes = locate(text).fields!.get("sentences")!.items!;
  const targets = changes.map((c) => ({ c, t: parsePointer(c.kind, c.pointer)! }));
  const splices: Splice[] = [];
  for (const index of new Set(targets.map((x) => x.t.sentence))) {
    const lines = nodes[index].fields!.get("lines")!;
    const mine = targets.filter((x) => x.t.sentence === index);
    const textSplices = mine.flatMap(({ c, t }) => {
      if (t.kind !== "caption-text") return [];
      const node = lines.items![t.line].items![t.word].fields!.get("text")!;
      return [{ start: node.start, end: node.end, with: JSON.stringify(c.after) }];
    });
    const regroup = mine.find((x) => x.t.kind === "caption-lines");
    if (!regroup) {
      splices.push(...textSplices);
      continue;
    }
    const counts = regroup.c.after as number[];
    const words = lines.items!.flatMap((l) => l.items!).map((w) => splice(text, w.start, w.end, textSplices.filter((s) => s.start >= w.start && s.end <= w.end)));
    if (counts.reduce((n, x) => n + x, 0) !== words.length) throw new CaptionError(`分行的总词数和第 ${index + 1} 句对不上`);
    splices.push({ start: lines.start, end: lines.end, with: regroupLines(text, lines, words, counts) });
  }
  return splice(text, 0, text.length, splices);
}

export interface CaptionViewWord extends CaptionWord {
  /** 改这个词的字要用的指针（按文件当前的分行）。 */
  pointer: string;
  changed: boolean;
}
export interface CaptionViewSentence {
  index: number;
  start: number;
  end: number;
  /** 改分行要用的指针。 */
  pointer: string;
  lines: CaptionViewWord[][];
  textChanged: boolean;
  linesChanged: boolean;
  changed: boolean;
}

/** 套上待写改动后的句子列表（给页面看）。改前值已经对不上的改动不套，显示文件里现在的值。 */
export function captionView(sentences: CaptionSentence[], changes: readonly CaptionChange[]): CaptionViewSentence[] {
  const live = new Map(changes.filter((c) => mismatches(sentences, [c]).length === 0).map((c) => [c.pointer, c]));
  return sentences.map((s, index) => {
    const pointer = `/sentences/${index}/lines`;
    const words: CaptionViewWord[] = s.lines.flatMap((line, l) =>
      line.map((w, i) => {
        const p = `${pointer}/${l}/${i}/text`;
        const change = live.get(p);
        return { text: (change?.after as string | undefined) ?? w.text, start: w.start, end: w.end, pointer: p, changed: !!change };
      }),
    );
    const regroup = live.get(pointer);
    let used = 0;
    const lines = ((regroup?.after as number[] | undefined) ?? lineCounts(s)).map((n) => words.slice(used, (used += n)));
    const textChanged = words.some((w) => w.changed);
    return { index, start: s.start, end: s.end, pointer, lines, textChanged, linesChanged: !!regroup, changed: textChanged || !!regroup };
  });
}
