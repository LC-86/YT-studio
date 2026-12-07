// 锚点编译器：期目录 source/ 里的时间可以写成“某个词 ± 偏移”，编译成 layout.json、route.json。
//   npm run anchors -- check   --episode <期目录> [--shift <秒>]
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
import {round6} from "./lib/anchors/expr";
import {liftLayout, liftRoute} from "./lib/anchors/lift-layout";
import {layoutTimes} from "./lib/anchors/source-schema";
import {WordCountError, type WordsJson, pairWords} from "./lib/anchors/words";

const USAGE = `用法：
  npm run anchors -- check   --episode <期目录> [--shift <秒>]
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

const shifted = (words: WordsJson, by: number): WordsJson => {
  const move = <T extends {start: number; end: number}>(x: T): T => ({...x, start: round6(x.start + by), end: round6(x.end + by)});
  return {...words, sentences: words.sentences.map((s) => ({...move(s), lines: s.lines.map((l) => l.map(move))}))};
};

const check = (episode: string, shift: number | undefined) => {
  const source = readSource(episode);
  const words = readWords(path.join(episode, "data", "words.json"));
  const data = {layout: readJson(path.join(episode, "data", "layout.json")), route: readJson(path.join(episode, "data", "route.json"))};
  const total: string[] = [];
  layoutTimes(data.layout, (s) => total.push(s.path));

  if (shift !== undefined) {
    // 自测：词整体后移，布局里的时间必须跟着走（写死成绝对秒的会在这里露出来）
    const out = succeeded(compile(source, shifted(words, shift), {validate: false}));
    const after = new Map<string, number>();
    layoutTimes(out.layout, (s) => after.set(s.path, s.holder[s.key]));
    let moved = 0;
    let still = 0;
    let movedZeros = 0;
    const wrong: string[] = [];
    layoutTimes(data.layout, (s) => {
      const before: number = s.holder[s.key];
      const now = after.get(s.path);
      if (now !== undefined && Math.abs(now - before - shift) <= 1e-6 + 1e-9) {
        moved++;
        if (before === 0) movedZeros++;
      } else if (now === 0 && before === 0) still++;
      else wrong.push(`layout.json › ${s.path}：原 ${before}，应为 ${round6(before + shift)}，编译出 ${now ?? "没有"}`);
    });
    if (after.size !== total.length) wrong.push(`时间值个数不同：data/ ${total.length} 个，编译出 ${after.size} 个`);
    if (wrong.length) {
      console.error(`平移自测不通过：${wrong.length} 个时间值没有 +${shift} 秒\n${list(wrong)}`);
      process.exit(1);
    }
    console.log(`布局：${moved} 个时间值全部 +${shift} 秒，${still} 个 0 秒起点不动（共 ${total.length} 个）`);
    if (movedZeros) console.log(`其中原值为 0、相对元素 at 而跟着移动的：${movedZeros} 个`);
    return;
  }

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
    check(need(a.episode, "episode"), shift);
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
    const {layout, far} = liftLayout(raw.layout, table);
    const route = liftRoute(raw.route);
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
        // 路线本阶段整份机械转成 "=秒数"，位置就是全部时间位置，不逐个列
        route: routeCounts,
        离最近词边界超过0点6秒的at: far.map((f) => ({id: f.id, 原时刻: f.time, 距离: f.distance, 位置: f.path})),
      });
    }
    console.log(
      `已生成源数据 ${out}：布局 at ${bases.at.总数} 个（词 ${bases.at.词}），元素内时间 ${bases.times.总数} 个；` +
        `"=0" ${bases.zeros} 个、不为 0 的绝对秒 ${bases.absolute.length} 个；离词边界超过 0.6 秒的 at ${far.length} 个；路线时间 ${routeCounts.总数} 个（全部 "=秒数"）`,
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
