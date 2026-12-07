// 锚点编译器：期目录 source/ 里的时间可以写成“某个词 ± 偏移”，编译成 layout.json、route.json。
//   npm run anchors -- check   --episode <期目录> [--shift <秒>] [--stretch <倍数> --paras <段范围>]
//   npm run anchors -- compile --episode <期目录> [--words <words.json>] --out <新数据目录> [--report <目录>] [--audio-src <路径>]
//   npm run anchors -- lift    --data <数据目录> --script <配音稿> --out <期目录>/source [--report <目录>]
//   npm run anchors -- recaption --words <words.json> --out <words.json> [--max-chars 42]（超过 3 行的句子重新分块，词和时间不变）
// 退出码：0 成功；1 有错误（引用解不出、成环、和 data/ 不一致等），不写产物；2 输入有误。
import {copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync} from "node:fs";
import path from "node:path";
import {parseArgs} from "node:util";
import {formatProblems, validateEpisode, validateWords} from "../src/contract/validate";
import {align} from "./lib/anchors/align";
import {recaption} from "./lib/anchors/caption-blocks";
import {alignmentReport} from "./lib/anchors/align-report";
import {layoutBases, routeBases} from "./lib/anchors/bases";
import {type Collision, type CameraKey, type MoveSegment, type Segment, collisionText} from "./lib/anchors/camera-segments";
import {type Compiled, LAYOUT_SRC, ROUTE_SRC, type Source, compile} from "./lib/anchors/compile";
import {diffValues} from "./lib/anchors/diff";
import {parseExpr, round6} from "./lib/anchors/expr";
import {liftLayout} from "./lib/anchors/lift-layout";
import {TRIGGERS, liftRoute} from "./lib/anchors/lift-route";
import {walkSegments} from "./lib/anchors/route-checks";
import {type Visit, layoutTimes, routeTimes} from "./lib/anchors/source-schema";
import {stretch, stretchAudio} from "./lib/anchors/stretch";
import {type TimedWord, WordCountError, type WordsJson, pairWords, parseScript} from "./lib/anchors/words";

const USAGE = `用法：
  npm run anchors -- check   --episode <期目录> [--shift <秒>] [--stretch <倍数> --paras <段范围>]
  npm run anchors -- compile --episode <期目录> [--words <words.json>] --out <新数据目录> [--report <目录>] [--audio-src <路径>]
  npm run anchors -- lift    --data <数据目录> --script <配音稿> --out <期目录>/source [--report <目录>]
  npm run anchors -- align   --script <配音稿> --transcript <转写.json> --out <words.json> --report <目录> [--prev <旧 words.json>] [--anchors <source目录>] [--accept]
  npm run anchors -- stretch --words <words.json> --script <配音稿> --paras P06-P10 --factor 1.1 --out <words.json> [--audio <整轨.wav> --audio-out <新整轨.wav>]
  npm run anchors -- recaption --words <words.json> --out <words.json> [--max-chars 42]`;

class InputError extends Error {}

const need = (v: string | undefined, name: string): string => {
  if (!v) throw new InputError(`缺少 --${name}\n${USAGE}`);
  return path.resolve(v);
};
const readText = (file: string) => {
  if (!existsSync(file)) throw new InputError(`缺少文件 ${file}`);
  return readFileSync(file, "utf8");
};
const readJson = (file: string): any => {
  const text = readText(file);
  try {
    return JSON.parse(text);
  } catch (err) {
    throw new InputError(`${file}：JSON 语法错误：${(err as Error).message}`);
  }
};
const readWords = (file: string): WordsJson => {
  const raw = readJson(file);
  const r = validateWords(raw);
  if (!r.ok) throw new InputError(`${file} 不合法：\n${formatProblems(r.problems)}`);
  return raw;
};
const writeJson = (dir: string, name: string, value: unknown) => {
  mkdirSync(dir, {recursive: true});
  // 镜头采样（只含数字和缓动名的数组）一项写一行
  const text = JSON.stringify(value, null, 1).replace(/\[\s+(-?\d[^\[\]{}:]*?)\s+\]/g, (_, body: string) => `[${body.replace(/,\s+/g, ", ")}]`);
  writeFileSync(path.join(dir, name), text + "\n");
};

const readTranscript = (file: string): TimedWord[] => {
  const raw = readJson(file);
  if (!Array.isArray(raw?.words)) throw new InputError(`${file}：需要 words 数组`);
  let previous = 0;
  for (const [i, word] of raw.words.entries()) {
    if (typeof word?.text !== "string" || !word.text.trim() || !Number.isFinite(word.start) ||
      !Number.isFinite(word.end) || word.start < previous || word.end < word.start) {
      throw new InputError(`${file}：words[${i}] 的文字或时间不合法`);
    }
    previous = word.start;
  }
  return raw.words;
};

const writeWords = (out: string, words: WordsJson) => writeJson(path.dirname(out), path.basename(out), words);

const assertValidWords = (words: WordsJson) => {
  const valid = validateWords(words);
  if (!valid.ok) throw new Error(formatProblems(valid.problems));
};

const readSource = (episode: string): Source => {
  const dir = path.join(episode, "source");
  return {layout: readJson(path.join(dir, LAYOUT_SRC)), route: readJson(path.join(dir, ROUTE_SRC)), script: readText(path.join(dir, "script.txt"))};
};

const SHOWN = 20;
const list = (items: string[]) => items.slice(0, SHOWN).map((s) => `  ${s}`).join("\n") + (items.length > SHOWN ? `\n  …另有 ${items.length - SHOWN} 处` : "");

const warn = (warnings: string[]) => {
  if (warnings.length) console.warn(`警告 ${warnings.length} 条：\n${list(warnings)}`);
};
const succeeded = (r: Compiled, {quiet = false} = {}): Extract<Compiled, {ok: true}> => {
  if (!quiet) warn(r.warnings);
  if (r.ok) return r;
  console.error(`编译不通过（${r.problems.length} 处）：\n${r.problems.map((p) => `  ${p.where}：${p.message}`).join("\n")}`);
  process.exit(1);
};

const routeSummary = ({counts: c}: ReturnType<typeof routeBases>) => `词 ${c.词} 个、事件 ${c.事件} 个、绝对秒 ${c["=0"] + c.非零绝对秒} 个（其中 "=0" ${c["=0"]} 个）`;

const shifted = (words: WordsJson, by: number): WordsJson => {
  const move = <T extends {start: number; end: number}>(x: T): T => ({...x, start: round6(x.start + by), end: round6(x.end + by)});
  return {...words, sentences: words.sentences.map((s) => ({...move(s), lines: s.lines.map((l) => l.map(move))}))};
};

const timesOf = (walk: (data: any, visit: Visit) => void, data: any) => {
  const out = new Map<string, number>();
  walk(data, (s) => out.set(s.path, s.holder[s.key]));
  return out;
};
/** 镜头按段单独自测 */
const withoutCamera = (route: any) => new Map([...timesOf(routeTimes, route)].filter(([p]) => !p.startsWith("camera")));

/** 源里的运动段和它在一次编译里的开始时刻 */
const moves = (source: Source, compiled: Extract<Compiled, {ok: true}>) =>
  ((source.route.camera.segments ?? []) as Segment[]).flatMap((s, i) =>
    s.kind === "move" ? [{segment: s as MoveSegment, i, start: compiled.camera!.segments[i].start}] : [],
  );

/** 编译产物里，从 start 起的每个采样是否都原样在（时刻 = start + 源里的相对秒） */
const sampleFinder = (keys: CameraKey[]) => {
  const slot = (t: number) => Math.round(t * 1000);
  const bySlot = new Map<number, CameraKey[]>();
  for (const k of keys) bySlot.set(slot(k.t), [...(bySlot.get(slot(k.t)) ?? []), k]);
  return (s: MoveSegment, start: number) =>
    s.samples.every(([rel, x, y, scale, ease]) => {
      const t = start + rel;
      return [-1, 0, 1].some((d) =>
        bySlot
          .get(slot(t) + d)
          ?.some((k) => Math.abs(k.t - t) <= 1e-5 && k.x === x && k.y === y && k.scale === scale && (k.ease ?? "linear") === (ease ?? "linear")),
      );
    });
};

/** 相撞的两段在原配音下是什么时刻 */
const originalTimes = (c: Collision, before: Extract<Compiled, {ok: true}>) => {
  const at = (name: string) => before.camera!.segments.find((s) => s.name === name)!;
  const first = at(c.first.name);
  return `原时刻：${first.name} ${first.start}–${first.end}${c.second ? `，${c.second.name} ${at(c.second.name).start} 起` : ""}`;
};

/** 自测：词整体后移，时间必须跟着走（写死成绝对秒的会在这里露出来） */
const checkShift = (source: Source, words: WordsJson, data: {layout: any; route: any}, shift: number) => {
  const out = succeeded(compile(source, shifted(words, shift), {validate: false}));
  const firstWord = Math.min(...words.sentences.flatMap((s) => s.lines.flat().map((w) => w.start)));
  const wrong: string[] = [];
  const compare = (file: string, before: Map<string, number>, after: Map<string, number>, still: (t: number) => boolean) => {
    const counts = {moved: 0, still: 0, movedZeros: 0, total: before.size};
    for (const [p, was] of before) {
      const now = after.get(p);
      if (now !== undefined && Math.abs(now - was - shift) <= 1e-6 + 1e-9) {
        counts.moved++;
        if (was === 0) counts.movedZeros++;
      } else if (now !== undefined && still(was) && Math.abs(now - was) <= 1e-6) counts.still++;
      else wrong.push(`${file} › ${p}：原 ${was}，应为 ${round6(was + shift)}，编译出 ${now ?? "没有"}`);
    }
    if (after.size !== before.size) wrong.push(`${file} 时间值个数不同：data/ ${before.size} 个，编译出 ${after.size} 个`);
    return counts;
  };
  // 布局只有 0 秒起点可以不动；路线里不晚于第一个词的都不动
  const layout = compare("layout.json", timesOf(layoutTimes, data.layout), timesOf(layoutTimes, out.layout), (t) => t === 0);
  const route = compare("route.json", withoutCamera(data.route), withoutCamera(out.route), (t) => t <= firstWord + 1e-6);
  if (wrong.length) {
    console.error(`平移自测不通过：${wrong.length} 个时间值没有 +${shift} 秒\n${list(wrong)}`);
    process.exit(1);
  }
  console.log(`布局：${layout.moved} 个时间值全部 +${shift} 秒，${layout.still} 个 0 秒起点不动（共 ${layout.total} 个）`);
  if (layout.movedZeros) console.log(`其中原值为 0、相对元素 at 而跟着移动的：${layout.movedZeros} 个`);
  console.log(`路线（不含镜头）：${route.moved} 个时间值全部 +${shift} 秒，${route.still} 个不晚于第一个词的起点不动（共 ${route.total} 个）`);
  if (out.camera) checkCameraShift(source, words, data.route, out, shift, firstWord);
};

/** 运动段整段后移：开始 +shift，data/ 里的每个采样原样出现在后移后的时刻；多出的时间由第一段停留吸收 */
const checkCameraShift = (source: Source, words: WordsJson, data: any, out: Extract<Compiled, {ok: true}>, shift: number, firstWord: number) => {
  const original = moves(source, succeeded(compile(source, words), {quiet: true}));
  const after = moves(source, out);
  const inData = sampleFinder(data.camera.keys);
  const inOutput = sampleFinder(out.route.camera.keys);
  const wrong: string[] = [];
  let still = 0;
  original.forEach(({segment, i, start}, n) => {
    const now = after[n].start;
    const expected = start <= firstWord + 1e-6 && Math.abs(now - start) <= 1e-6 ? start : start + shift;
    if (expected === start) still++;
    if (Math.abs(now - expected) > 1e-6 + 1e-9 || !inData(segment, start) || !inOutput(segment, now)) {
      wrong.push(`camera.segments[${i}]（${segment.id ?? "没有 id"}）：原 ${start} 秒开始，应为 ${round6(start + shift)}，编译出 ${now}`);
    }
  });
  if (wrong.length) {
    console.error(`平移自测不通过：${wrong.length} 个运动段没有整段 +${shift} 秒\n${list(wrong)}`);
    process.exit(1);
  }
  console.log(
    still
      ? `镜头：运动段 ${original.length} 个，${original.length - still} 个 +${shift} 秒，${still} 个不晚于第一个词的不动`
      : `镜头：运动段 ${original.length} 个，全部 +${shift} 秒`,
  );
};

/** 自测：一段拉长或缩短后，走路时长、“动作对显现”的偏移、镜头运动段是否不变，有没有撞车 */
const checkStretch = (source: Source, words: WordsJson, data: {route: any}, paras: string, factor: number) => {
  const before = succeeded(compile(source, words), {quiet: true});
  const result = stretch(words, source.script, paras, factor);
  if (!result) throw new InputError(`--paras 要写配音稿里有的段范围，如 P06-P10（现在是 ${paras}）`);
  const after = succeeded(compile(source, result.words, {validate: false}), {quiet: true});
  const same = (a: number, b: number) => Math.abs(a - b) <= 1e-5;

  const walks = walkSegments(data.route);
  const legTime = (route: any, i: number) => route.zig.path[i].t - route.zig.path[i - 1].t;
  const keptLegs = walks.filter((w) => same(legTime(after.route, w.point), legTime(before.route, w.point))).length;
  console.log(`走路段 ${walks.length} 个，时长不变 ${keptLegs} 个`);
  const walkActions = [...new Set(walks.map((w) => w.action))];
  const actionTime = (route: any, i: number) => route.zig.actions[i].end - route.zig.actions[i].start;
  const changed = walkActions.filter((i) => !same(actionTime(after.route, i), actionTime(before.route, i)));
  console.log(`走路动作 ${walkActions.length} 个，动作起止时长变了 ${changed.length} 个`);
  if (changed.length) {
    console.log(list(changed.map((i) => `zig.actions[${i}]：${round6(actionTime(before.route, i))} → ${round6(actionTime(after.route, i))} 秒`)));
  }

  const isEvent = (name: string) => {
    try {
      before.eventTime(name);
      return true;
    } catch {
      return false;
    }
  };
  let triggers = 0;
  let keptTriggers = 0;
  source.route.zig.actions.forEach((a: any, i: number) => {
    if (!TRIGGERS.has(a.action) || typeof a.start !== "string") return;
    const e = parseExpr(a.start);
    // 只数挂在布局元素上的
    if (e.kind !== "event" || /^([akhs]\d{3,}|outro)$/.test(e.name)) return;
    // 元素 id 可能自带 "-数字"：整串是事件名时按事件名算（同 resolve.ts）
    const element = e.exact !== undefined && isEvent(e.exact) ? e.exact : e.name;
    triggers++;
    if (same(after.eventTime(element) - after.route.zig.actions[i].start, before.eventTime(element) - before.route.zig.actions[i].start)) keptTriggers++;
  });
  console.log(`触发动作 ${triggers} 个，相对所触发元素的偏移不变 ${keptTriggers} 个`);

  const collisions = after.camera?.collisions ?? [];
  if (after.camera) {
    const was = moves(source, before);
    const now = moves(source, after);
    const kept = sampleFinder(after.route.camera.keys);
    const unchanged = now.filter(
      (m, n) => same(after.camera!.segments[m.i].end - m.start, before.camera!.segments[was[n].i].end - was[n].start) && kept(m.segment, m.start),
    ).length;
    console.log(`运动段 ${now.length} 个，时长与采样不变 ${unchanged} 个`);
    const length = (c: Extract<Compiled, {ok: true}>, i: number) => c.camera!.segments[i].end - c.camera!.segments[i].start;
    const changes = after.camera.segments.flatMap((s, i) => (s.kind === "hold" ? [round6(length(after, i) - length(before, i))] : []));
    if (changes.length) console.log(`停留段 ${changes.length} 个，时长变化最小 ${Math.min(...changes)} 秒、最大 ${Math.max(...changes)} 秒`);
    console.log(`镜头相撞 ${collisions.length} 条${collisions.length ? "：" : ""}`);
    for (const c of collisions) console.log(`  ${collisionText(c)}；${originalTimes(c, before)}`);
  }
  console.log(`警告 ${after.warnings.length} 条${after.warnings.length ? `：\n${after.warnings.map((w) => `  ${w}`).join("\n")}` : ""}`);
  if (after.camera) console.log(`规则 11 候选（只作提醒）${after.reminders.length} 处${after.reminders.length ? `：\n${list(after.reminders)}` : ""}`);

  let conflicts = after.conflicts;
  if (!conflicts.length && !collisions.length) {
    // 没有撞车时再过一遍底座校验
    const r = validateEpisode({layout: after.layout, route: after.route, words: result.words});
    if (!r.ok) conflicts = r.problems.map((p) => `${p.file} › ${p.path}：${p.message}`);
  }
  if (!conflicts.length && !collisions.length) return console.log("无冲突");
  if (conflicts.length) console.log(`冲突 ${conflicts.length} 条：\n${conflicts.map((c) => `  ${c}`).join("\n")}`);
  process.exit(1);
};

const check = (episode: string, test: {shift?: number; stretch?: {factor: number; paras: string}}) => {
  const source = readSource(episode);
  const words = readWords(path.join(episode, "data", "words.json"));
  const data = {layout: readJson(path.join(episode, "data", "layout.json")), route: readJson(path.join(episode, "data", "route.json"))};
  const total: string[] = [];
  layoutTimes(data.layout, (s) => total.push(s.path));

  if (test.shift !== undefined) return checkShift(source, words, data, test.shift);
  if (test.stretch) return checkStretch(source, words, data, test.stretch.paras, test.stretch.factor);

  const out = succeeded(compile(source, words));
  const results = (["layout", "route"] as const).map((name) => ({name, ...diffValues(data[name], out[name])}));
  // words.json 原样带过：编译器交出的和磁盘上的比
  const wordsDiff = diffValues(readJson(path.join(episode, "data", "words.json")), out.words);
  const all = [...results, {name: "words", ...wordsDiff}];
  const maxError = Math.max(...all.map((r) => r.maxError));
  const bases = layoutBases(source.layout);
  console.log(
    `${all.map((r) => `${r.name} ${r.differences.length ? "不一致" : "一致"}`).join("，")}；最大误差 ${maxError}；` +
      `布局时间值 ${total.length} 个，布局源 "=0" ${bases.zeros} 个、不为 0 的绝对秒 ${bases.absolute.length} 个`,
  );
  console.log(`路线源（不含镜头）时间：${routeSummary(routeBases(source.route))}`);
  if (out.camera) {
    const count = (kind: string) => out.camera!.segments.filter((s) => s.kind === kind).length;
    console.log(`镜头：运动段 ${count("move")} 个、停留段 ${count("hold")} 个`);
  }
  if (out.reminders.length) console.log(`规则 11 候选（只作提醒）${out.reminders.length} 处：\n${list(out.reminders)}`);
  const bad = all.flatMap((r) => r.differences.map((d) => `${r.name}.json › ${d}`));
  if (bad.length) {
    console.error(`和 data/ 不一致（${bad.length} 处）：\n${list(bad)}`);
    process.exit(1);
  }
};

const run = () => {
  const {values: a, positionals} = parseArgs({
    allowPositionals: true,
    options: {
      episode: {type: "string"},
      shift: {type: "string"},
      stretch: {type: "string"},
      paras: {type: "string"},
      words: {type: "string"},
      out: {type: "string"},
      report: {type: "string"},
      data: {type: "string"},
      script: {type: "string"},
      transcript: {type: "string"},
      prev: {type: "string"},
      anchors: {type: "string"},
      accept: {type: "boolean"},
      factor: {type: "string"},
      audio: {type: "string"},
      "audio-out": {type: "string"},
      "audio-src": {type: "string"},
      "max-chars": {type: "string"},
    },
  });
  const command = positionals[0];

  if (command === "check") {
    const shift = a.shift === undefined ? undefined : Number(a.shift);
    if (shift !== undefined && !(Number.isFinite(shift) && shift > 0)) throw new InputError("--shift 要写大于 0 的秒数");
    const factor = a.stretch === undefined ? undefined : Number(a.stretch);
    if (factor !== undefined && !(Number.isFinite(factor) && factor > 0)) throw new InputError("--stretch 要写大于 0 的倍数");
    if ((factor === undefined) !== (a.paras === undefined)) throw new InputError("--stretch 和 --paras 要一起写");
    check(need(a.episode, "episode"), {shift, stretch: factor === undefined ? undefined : {factor, paras: a.paras!}});
  } else if (command === "align") {
    const out = need(a.out, "out");
    const dir = need(a.report, "report");
    if (["align-report.json", "align-report.md"].some((name) => path.join(dir, name) === out)) {
      throw new InputError("--out 不能和对齐报告使用同一个文件");
    }
    const script = readText(need(a.script, "script"));
    if (!parseScript(script).some((p) => p.words.length)) throw new InputError("配音稿里没有词");
    const transcript = readTranscript(need(a.transcript, "transcript"));
    const prev = a.prev ? readWords(path.resolve(a.prev)) : undefined;
    const sources = a.anchors
      ? Object.fromEntries([LAYOUT_SRC, ROUTE_SRC].map((file) => [file, readJson(path.resolve(a.anchors!, file))]))
      : {};
    const start = performance.now();
    const result = align(script, transcript, prev);
    const elapsed = ((performance.now() - start) / 1000).toFixed(3);
    const report = alignmentReport(result, script, transcript, sources);
    writeJson(dir, "align-report.json", report.json);
    writeFileSync(path.join(dir, "align-report.md"), report.markdown);
    console.log(`对齐 ${result.tokens.length} 个词，用时 ${elapsed} 秒，报告 ${dir}`);
    if (report.failures.length) {
      console.error(`对齐超阈值：${report.failures.join("；")}`);
      if (!a.accept) process.exit(1);
    }
    assertValidWords(result.words);
    writeWords(out, result.words);
  } else if (command === "recaption") {
    const out = need(a.out, "out");
    const before = readWords(need(a.words, "words"));
    const maxChars = a["max-chars"] === undefined ? undefined : Number(a["max-chars"]);
    if (maxChars !== undefined && !(Number.isInteger(maxChars) && maxChars >= 8)) throw new InputError("--max-chars 要写不小于 8 的整数");
    const result = recaption(before, maxChars);
    const flat = (w: WordsJson) => JSON.stringify(w.sentences.flatMap((s) => s.lines.flat()));
    if (flat(result.words) !== flat(before)) throw new Error("重新分块改动了词或时间（不应发生）");
    assertValidWords(result.words);
    writeWords(out, result.words);
    for (const c of result.changed) console.log(`- ${c.before.join(" ‖ ")}\n  → ${c.after.join(" ‖ ")}`);
    console.log(`重新分块 ${result.changed.length} 句：${before.sentences.length} 块 → ${result.words.sentences.length} 块，${out}`);
  } else if (command === "stretch") {
    const out = need(a.out, "out");
    const script = readText(need(a.script, "script"));
    const words = readWords(need(a.words, "words"));
    const paras = a.paras ?? "";
    const factor = Number(a.factor);
    if (!(factor > 0 && Number.isFinite(factor) && Number.isFinite(1 / factor))) {
      throw new InputError("--factor 要写大于 0 的有限倍数");
    }
    if (Boolean(a.audio) !== Boolean(a["audio-out"])) throw new InputError("--audio 和 --audio-out 必须一起给");
    const result = stretch(words, script, paras, factor);
    if (!result || !Number.isFinite(result.duration) || result.duration <= 0) {
      throw new InputError("--paras 或 --factor 没有产生有效的伸缩范围");
    }
    assertValidWords(result.words);
    if (a.audio) {
      const audio = path.resolve(a.audio);
      const audioOut = need(a["audio-out"], "audio-out");
      if (audioOut === audio || audioOut === out || audio === out) throw new InputError("音频输入和两个输出必须使用不同文件");
      mkdirSync(path.dirname(audioOut), {recursive: true});
      stretchAudio(audio, audioOut, result.start, result.end, result.duration, factor);
    }
    writeWords(out, result.words);
    console.log(`已伸缩 ${a.paras} × ${factor}：${result.start}–${result.end} 秒 → ${round6(result.duration)} 秒长，${out}`);
  } else if (command === "compile") {
    const episode = need(a.episode, "episode");
    const out = need(a.out, "out");
    const wordsFile = a.words ? path.resolve(a.words) : path.join(episode, "data", "words.json");
    const words = readWords(wordsFile);
    const source = readSource(episode);
    // 换了整轨时改写旁白（audio[0]）的路径；写相对素材根的路径，和数据里其余素材一样
    const audioSrc = a["audio-src"];
    if (audioSrc !== undefined) {
      if (!audioSrc || path.isAbsolute(audioSrc) || audioSrc.split("/").includes("..")) throw new InputError("--audio-src 要写相对素材根的路径，不能以 / 开头、不能含 ..");
      if (!source.route.audio?.[0]) throw new InputError(`${ROUTE_SRC} 没有 audio[0]，--audio-src 没有可改的旁白`);
      source.route.audio[0].src = audioSrc;
    }
    const r = compile(source, words);
    if (a.report) {
      writeJson(path.resolve(a.report), "compile-report.json", {
        ok: r.ok,
        warnings: r.warnings,
        problems: r.ok ? [] : r.problems,
        规则11候选: r.ok ? r.reminders : [],
      });
    }
    // 镜头相撞时，附上 data/ 那版配音下两段原来的时刻
    if (!r.ok && r.collisions?.length) {
      const before = compile(source, readWords(path.join(episode, "data", "words.json")), {validate: false});
      if (before.ok) for (const c of r.collisions) console.error(`${c.first.name} / ${c.second?.name ?? "片尾"} ${originalTimes(c, before)}`);
    }
    const done = succeeded(r);
    if (done.reminders.length) console.log(`规则 11 候选（只作提醒）${done.reminders.length} 处：\n${list(done.reminders)}`);
    writeJson(out, "layout.json", done.layout);
    writeJson(out, "route.json", done.route);
    const target = path.join(out, "words.json");
    if (path.resolve(wordsFile) !== target) copyFileSync(wordsFile, target);
    console.log(`已编译到 ${out}（layout.json、route.json；words.json 原样带过）`);
    // align 出的时间表只有正文：路线里有结束语而字幕没有时说一声，免得悄悄丢掉
    const outroAt = done.route.front?.actions?.[0]?.start;
    if (outroAt !== undefined && !done.words.sentences.some((s) => s.end > outroAt)) {
      console.warn(`产物 words.json 没有结束语字幕，渲染前先补：npm run outro -- --data ${out} --outro ../outro/outro.json --out <新目录>`);
    }
  } else if (command === "lift") {
    const dataDir = need(a.data, "data");
    const scriptFile = need(a.script, "script");
    const out = need(a.out, "out");
    const raw = {layout: readJson(path.join(dataDir, "layout.json")), route: readJson(path.join(dataDir, "route.json"))};
    const words = readWords(path.join(dataDir, "words.json"));
    const valid = validateEpisode({...raw, words});
    if (!valid.ok) throw new InputError(`${dataDir} 的数据不合法：\n${formatProblems(valid.problems)}`);
    const script = readText(scriptFile);
    const table = pairWords(script, words);
    warn(table.warnings);
    const {layout, far, appearances} = liftLayout(raw.layout, table);
    const {route, far: routeFar, camera} = liftRoute(raw.route, table, appearances);
    writeJson(out, LAYOUT_SRC, layout);
    writeJson(out, ROUTE_SRC, route);
    const scriptOut = path.join(out, "script.txt");
    if (scriptFile !== scriptOut) copyFileSync(scriptFile, scriptOut);

    const bases = layoutBases(layout);
    const routeCounts = routeBases(route);
    const moveCount = route.camera.segments.filter((s: Segment) => s.kind === "move").length;
    const holdCount = route.camera.segments.length - moveCount;
    if (a.report) {
      writeJson(path.resolve(a.report), "lift-report.json", {
        layout: {
          at: bases.at,
          元素内时间: bases.times,
          '"=0" 个数': bases.zeros,
          不为0的绝对秒个数: bases.absolute.length,
          不为0的绝对秒位置: bases.absolute,
        },
        route: {不含镜头: routeCounts.counts, 不含镜头的绝对秒位置: routeCounts.absolute},
        镜头: {运动段: moveCount, 停留段: holdCount, 运动段开始的基准: camera.counts, 没挂到走路或动作的运动段: camera.unfollowed},
        路线写成词但离最近词边界超过0点6秒: routeFar.map((f) => ({位置: f.path, 原时刻: f.time, 距离: f.distance})),
        离最近词边界超过0点6秒的at: far.map((f) => ({id: f.id, 原时刻: f.time, 距离: f.distance, 位置: f.path})),
      });
    }
    console.log(
      `已生成源数据 ${out}：布局 at ${bases.at.总数} 个（词 ${bases.at.词}），元素内时间 ${bases.times.总数} 个；` +
        `"=0" ${bases.zeros} 个、不为 0 的绝对秒 ${bases.absolute.length} 个；离词边界超过 0.6 秒的 at ${far.length} 个；\n` +
        `路线（不含镜头）${routeSummary(routeCounts)}，写成词但离词边界超过 0.6 秒的 ${routeFar.length} 个；\n` +
        `镜头：运动段 ${moveCount} 个、停留段 ${holdCount} 个；运动段挂走路 ${camera.counts.走路}、挂动作 ${camera.counts.动作}、` +
        `没挂到走路或动作 ${camera.unfollowed.length}、写死 ${camera.counts.绝对秒} 个`,
    );
  } else {
    throw new InputError(USAGE);
  }
};

try {
  run();
} catch (err) {
  if (err instanceof WordCountError) {
    console.error(err.message);
    process.exit(1);
  }
  if (err instanceof InputError || (err as {code?: string}).code?.startsWith("ERR_PARSE_ARGS")) {
    console.error((err as Error).message);
    process.exit(2);
  }
  throw err;
}
