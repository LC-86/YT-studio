import {type align} from "./align";
import {parseExpr} from "./expr";
import {type AnchorWord, type TimedWord, pairWords} from "./words";

type Alignment = ReturnType<typeof align>;

const LIMIT = {missing: 0.02, paragraph: 0.10, replaced: 0.05, extra: 0.02, count: 4, seconds: 1.5};
const percent = (value: number) => (value * 100).toFixed(2) + "%";
const labels = {merge: "多稿词对一转写词", split: "一稿词对多转写词", replace: "替换", missing: "漏词", extra: "多词", match: "一致"};

function interpolatedAnchors(result: Alignment, script: string, sources: Record<string, unknown>) {
  if (!Object.keys(sources).length || !result.interpolations.length) return [];
  const table = pairWords(script, result.words);
  const missing = new Set<AnchorWord>();
  for (const {startIndex, count} of result.interpolations) {
    table.words.slice(startIndex, startIndex + count).forEach((word) => missing.add(word));
  }
  const anchors: Array<{path: string; expression: string; paragraph: string; word: number}> = [];
  const visit = (value: unknown, path: string) => {
    if (typeof value === "string" && /^P\d{2,3}:/.test(value)) {
      let expr;
      try { expr = parseExpr(value); } catch { return; }
      if (expr.kind !== "word") return;
      const words = table.segments.get(expr.segment) ?? [];
      const {target} = expr;
      let word;
      switch (target.kind) {
        case "first": word = words[0]; break;
        case "last": word = words.at(-1); break;
        case "index": word = words[target.index - 1]; break;
        case "token": word = words.find((w) => w.norm === target.token && w.nth === target.nth); break;
      }
      if (word && missing.has(word)) anchors.push({path, expression: value, paragraph: word.segment, word: word.index});
    } else if (Array.isArray(value)) {
      value.forEach((item, i) => visit(item, `${path}[${i}]`));
    } else if (value && typeof value === "object") {
      for (const [key, item] of Object.entries(value)) visit(item, `${path}.${key}`);
    }
  };
  for (const [file, source] of Object.entries(sources)) visit(source, file);
  return anchors;
}

export function alignmentReport(result: Alignment, script: string, transcript: TimedWord[], sources: Record<string, unknown>) {
  const {pairs, tokens, interpolations, reflowed} = result;
  const paragraphs = new Map<string, {id: string; words: number; missing: number; replaced: number; extra: number}>();
  for (const {segment} of tokens) {
    let paragraph = paragraphs.get(segment);
    if (!paragraph) {
      paragraph = {id: segment, words: 0, missing: 0, replaced: 0, extra: 0};
      paragraphs.set(segment, paragraph);
    }
    paragraph.words++;
  }
  let missing = 0;
  let replaced = 0;
  let extra = 0;
  const changes = pairs.filter((p) => p.kind !== "match").map((p) => {
    const id = tokens[Math.min(p.script, tokens.length - 1)].segment;
    const paragraph = paragraphs.get(id)!;
    if (p.kind === "missing") { missing++; paragraph.missing++; }
    if (p.kind === "replace") { replaced++; paragraph.replaced++; }
    if (p.kind === "extra") { extra++; paragraph.extra++; }
    return {
      ...p, paragraph: id, expected: tokens.slice(p.script, p.script + p.scriptCount).map((t) => t.text),
      heard: transcript.slice(p.spoken, p.spoken + p.spokenCount),
    };
  });
  const timed = result.words.sentences.flatMap((s) => s.lines.flat());
  let offset = 0;
  const byParagraph = [...paragraphs.values()].map((p) => {
    const runs = interpolations.flatMap(({startIndex, count}) => {
      const from = Math.max(offset, startIndex);
      const to = Math.min(offset + p.words, startIndex + count);
      return from < to ? [{words: to - from, seconds: timed[to - 1].end - timed[from].start}] : [];
    });
    offset += p.words;
    return {
      ...p, missingRate: p.missing / p.words, replacedRate: p.replaced / p.words, extraRate: p.extra / p.words,
      longestInterpolationWords: Math.max(0, ...runs.map((run) => run.words)),
      longestInterpolationSeconds: Math.max(0, ...runs.map((run) => run.seconds)),
    };
  });
  const metrics = {
    words: tokens.length, transcriptWords: transcript.length,
    missing, replaced, extra,
    missingRate: missing / tokens.length, replacedRate: replaced / tokens.length,
    extraRate: extra / Math.max(1, transcript.length),
    longestInterpolationWords: Math.max(0, ...interpolations.map((i) => i.count)),
    longestInterpolationSeconds: Math.max(0, ...interpolations.map((i) => i.end - i.start)),
  };
  const failures = [
    ...(metrics.missingRate > LIMIT.missing ? ["全片漏词率 > 2%"] : []),
    ...byParagraph.filter((p) => p.missingRate > LIMIT.paragraph).map((p) => `${p.id} 漏词率 > 10%`),
    ...(metrics.replacedRate > LIMIT.replaced ? ["全片替换率 > 5%"] : []),
    ...(metrics.extraRate > LIMIT.extra ? ["多词率 > 2%"] : []),
    ...(metrics.longestInterpolationWords > LIMIT.count || metrics.longestInterpolationSeconds > LIMIT.seconds ? ["最长连续插值 > 4 词或 > 1.5 秒"] : []),
  ];
  const anchors = interpolatedAnchors(result, script, sources);
  const json = {metrics, byParagraph, failures, interpolations, changes, reflowed, anchors};
  const markdown = [
    "# 对齐质量报告", "", failures.length ? `超阈值：${failures.join("；")}` : "各项指标在阈值内。",
    "", "| 指标 | 实测 |", "|---|---:|",
    `| 配音稿 / 转写词数 | ${metrics.words} / ${metrics.transcriptWords} |`,
    `| 漏词率 | ${percent(metrics.missingRate)} |`, `| 替换率 | ${percent(metrics.replacedRate)} |`,
    `| 多词率 | ${percent(metrics.extraRate)} |`,
    `| 最长连续插值 | ${metrics.longestInterpolationWords} 词 / ${metrics.longestInterpolationSeconds.toFixed(3)} 秒 |`,
    "", "## 各段指标", "", "| 段 | 词数 | 漏词 | 替换 | 多词 | 最长连续插值 |", "|---|---:|---:|---:|---:|---:|",
    ...byParagraph.map((p) =>
      `| ${p.id} | ${p.words} | ${p.missing}（${percent(p.missingRate)}）| ${p.replaced} | ${p.extra} | ${p.longestInterpolationWords} 词 / ${p.longestInterpolationSeconds.toFixed(3)} 秒 |`,
    ),
    "", "## 配对差异", "",
    ...changes.map((p) => `- ${p.paragraph} · ${labels[p.kind]} · 稿 ${p.expected.join(" ") || "—"} / 转写 ${p.heard.map((w) => w.text).join(" ") || "—"}`),
    "", "## 重新分行的句子", "", ...reflowed.map((text) => `- ${text}`),
    "", "## 落在插值词上的锚点", "", ...anchors.map((a) => `- ${a.path} · ${a.expression}`), "",
  ].join("\n");
  return {json, markdown, failures};
}
