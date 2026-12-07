// 锚点编译器：期目录 source/ 里的时间可以写成“某个词 ± 偏移”，编译成 layout.json、route.json。
//   npm run anchors -- check   --episode <期目录> [--shift <秒>] [--stretch <倍数> --paras <段范围>]
//   npm run anchors -- compile --episode <期目录> [--words <words.json>] --out <新数据目录> [--report <目录>]
//   npm run anchors -- lift    --data <数据目录> --script <配音稿> --out <期目录>/source [--report <目录>]
// 退出码：0 成功；1 有错误（引用解不出、成环、和 data/ 不一致等），不写产物；2 输入有误。
import {copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync} from "node:fs";
import path from "node:path";
import {parseArgs} from "node:util";
import {formatProblems, validateEpisode, validateWords} from "../src/contract/validate";
import {layoutBases, routeBases} from "./lib/anchors/bases";
import {type Compiled, LAYOUT_SRC, ROUTE_SRC, type Source, compile} from "./lib/anchors/compile";
import {diffValues} from "./lib/anchors/diff";
import {parseExpr, round6} from "./lib/anchors/expr";
import {liftLayout} from "./lib/anchors/lift-layout";
import {TRIGGERS, liftRoute} from "./lib/anchors/lift-route";
import {walkSegments} from "./lib/anchors/route-checks";
import {type Visit, layoutTimes, routeTimes} from "./lib/anchors/source-schema";
import {WordCountError, type WordsJson, pairWords} from "./lib/anchors/words";

const USAGE = `用法：
  npm run anchors -- check   --episode <期目录> [--shift <秒>] [--stretch <倍数> --paras <段范围>]
  npm run anchors -- compile --episode <期目录> [--words <words.json>] --out <新数据目录> [--report <目录>]
  npm run anchors -- lift    --data <数据目录> --script <配音稿> --out <期目录>/source [--report <目录>]`;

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
const writeJson = (dir: string, name: string, value: unknown, indent = 1) => {
  mkdirSync(dir, {recursive: true});
  writeFileSync(path.join(dir, name), JSON.stringify(value, null, indent) + "\n");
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
const succeeded = (r: Compiled): Extract<Compiled, {ok: true}> => {
  warn(r.warnings);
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
/** 镜头本阶段还是绝对秒，不参加路线的自测 */
const withoutCamera = (route: any) => new Map([...timesOf(routeTimes, route)].filter(([p]) => !p.startsWith("camera")));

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
};

/** "P06" 或 "P06-P10" 里的词拉长 factor 倍，后面的词整体平移 */
const stretched = (words: WordsJson, script: string, paras: string, factor: number): WordsJson => {
  const m = /^(P\d{2,3})(?:-(P\d{2,3}))?$/.exec(paras);
  const table = pairWords(script, words);
  const first = m && table.segments.get(m[1]);
  const last = m && table.segments.get(m[2] ?? m[1]);
  if (!first || !last || first[0].start > last[0].start) throw new InputError(`--paras 要写配音稿里有的段范围，如 P06-P10（现在是 ${paras}）`);
  const from = first[0].start;
  const to = last[last.length - 1].end;
  const at = (t: number) => round6(t <= from ? t : t <= to ? from + (t - from) * factor : t + (to - from) * (factor - 1));
  const move = <T extends {start: number; end: number}>(x: T): T => ({...x, start: at(x.start), end: at(x.end)});
  return {...words, sentences: words.sentences.map((s) => ({...move(s), lines: s.lines.map((l) => l.map(move))}))};
};

/** 自测：一段拉长或缩短后，走路时长和“动作对显现”的偏移是否不变，有没有撞车 */
const checkStretch = (source: Source, words: WordsJson, data: {route: any}, paras: string, factor: number) => {
  const before = succeeded(compile(source, words));
  const after = succeeded(compile(source, stretched(words, source.script, paras, factor), {validate: false}));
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

  let conflicts = after.conflicts;
  if (!conflicts.length) {
    // 没有撞车时再过一遍底座校验（镜头本阶段不动，它的问题不算）
    const r = validateEpisode({layout: after.layout, route: after.route, words: stretched(words, source.script, paras, factor)});
    if (!r.ok) conflicts = r.problems.filter((p) => !p.path.startsWith("camera")).map((p) => `${p.file} › ${p.path}：${p.message}`);
  }
  if (!conflicts.length) return console.log("无冲突");
  console.log(`冲突 ${conflicts.length} 条：\n${conflicts.map((c) => `  ${c}`).join("\n")}`);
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
  } else if (command === "compile") {
    const episode = need(a.episode, "episode");
    const out = need(a.out, "out");
    const wordsFile = a.words ? path.resolve(a.words) : path.join(episode, "data", "words.json");
    const words = readWords(wordsFile);
    const r = compile(readSource(episode), words);
    if (a.report) writeJson(path.resolve(a.report), "compile-report.json", {ok: r.ok, warnings: r.warnings, problems: r.ok ? [] : r.problems});
    const done = succeeded(r);
    writeJson(out, "layout.json", done.layout);
    writeJson(out, "route.json", done.route);
    const target = path.join(out, "words.json");
    if (path.resolve(wordsFile) !== target) copyFileSync(wordsFile, target);
    console.log(`已编译到 ${out}（layout.json、route.json；words.json 原样带过）`);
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
    const {route, far: routeFar} = liftRoute(raw.route, table, appearances);
    writeJson(out, LAYOUT_SRC, layout);
    writeJson(out, ROUTE_SRC, route);
    const scriptOut = path.join(out, "script.txt");
    if (scriptFile !== scriptOut) copyFileSync(scriptFile, scriptOut);

    const bases = layoutBases(layout);
    const routeCounts = routeBases(route);
    if (a.report) {
      writeJson(path.resolve(a.report), "lift-report.json", {
        layout: {
          at: bases.at,
          元素内时间: bases.times,
          '"=0" 个数': bases.zeros,
          不为0的绝对秒个数: bases.absolute.length,
          不为0的绝对秒位置: bases.absolute,
        },
        // 镜头本阶段整份机械转成 "=秒数"，位置就是全部关键帧，不逐个列
        route: {不含镜头: routeCounts.counts, 不含镜头的绝对秒位置: routeCounts.absolute, 镜头: routeCounts.camera},
        路线写成词但离最近词边界超过0点6秒: routeFar.map((f) => ({位置: f.path, 原时刻: f.time, 距离: f.distance})),
        离最近词边界超过0点6秒的at: far.map((f) => ({id: f.id, 原时刻: f.time, 距离: f.distance, 位置: f.path})),
      });
    }
    console.log(
      `已生成源数据 ${out}：布局 at ${bases.at.总数} 个（词 ${bases.at.词}），元素内时间 ${bases.times.总数} 个；` +
        `"=0" ${bases.zeros} 个、不为 0 的绝对秒 ${bases.absolute.length} 个；离词边界超过 0.6 秒的 at ${far.length} 个；\n` +
        `路线（不含镜头）${routeSummary(routeCounts)}，写成词但离词边界超过 0.6 秒的 ${routeFar.length} 个；镜头 ${routeCounts.camera.总数} 个仍是 "=秒数"`,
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
