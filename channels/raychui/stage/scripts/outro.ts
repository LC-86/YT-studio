// 把片尾结束语接到某一期的末尾，写出一份新的本期数据（原数据目录不动）。
//
//   npm run outro -- --data <本期数据目录> --outro <outro.json> --at <秒> --out <新目录> [--tail <秒>] [--audio-src <路径>]
//   npm run outro -- --data <编译产物目录> --outro <outro.json> --out <新目录>
//
// 第二种写法用于路线里已经带着结束语的数据（anchors compile 的产物）：只把结束语字幕补进 words.json，
// 时间取路线里结束语录音开始的时刻；layout.json、route.json 原样复制。
//
// --data      本期的 layout.json、route.json、words.json 所在目录
// --outro     结束语这一组数据的 outro.json（它的 words.json 按其中 words 字段、相对 outro.json 找）
// --at        本期里结束语开始的时刻：镜头停在全景、小炸站定之后，小炸起跳的那一刻
// --out       写出新的三份数据（layout.json 原样复制）；目录里已有这些文件时不覆盖
// --tail      口播说完后留几秒（1–2），默认按 outro.json
// --audio-src 结束语录音在本期素材根下的路径，默认 outro.json 的 voice.src（本期素材根取大文件库根时就是它）
// 接好后照常校验；写出后用 render 渲染，前景小炸在渲染时从动作库取用。
import {copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync} from "node:fs";
import path from "node:path";
import {parseArgs} from "node:util";
import {formatProblems, validateEpisode} from "../src/contract/validate";
import {attachOutro, type Outro, type OutroWords, restoreOutroCaptions} from "./lib/outro";

const fail = (msg: string): never => {
  console.error(msg);
  process.exit(1);
};

const {values: a} = parseArgs({
  options: {
    data: {type: "string"},
    outro: {type: "string"},
    at: {type: "string"},
    out: {type: "string"},
    tail: {type: "string"},
    "audio-src": {type: "string"},
  },
});
const USAGE = `用法：npm run outro -- --data <本期数据目录> --outro <outro.json> --at <秒> --out <新目录> [--tail <秒>] [--audio-src <路径>]
路线里已经带结束语（anchors compile 的产物）时只补字幕：npm run outro -- --data <编译产物目录> --outro <outro.json> --out <新目录>`;
if (!a.data || !a.outro || !a.out) fail(USAGE);
const dataDir = path.resolve(a.data as string);
const outDir = path.resolve(a.out as string);
const outroFile = path.resolve(a.outro as string);
const read = (f: string) => JSON.parse(readFileSync(f, "utf8"));
const outro = read(outroFile) as Outro;
const outroWords = read(path.resolve(path.dirname(outroFile), outro.words)) as OutroWords;
const data = {layout: read(path.join(dataDir, "layout.json")), route: read(path.join(dataDir, "route.json")), words: read(path.join(dataDir, "words.json"))};

// 路线里已经带着这段结束语：只补字幕
const restore = () => {
  const found = restoreOutroCaptions(data.route, data.words, outro, outroWords, a.at === undefined ? undefined : Number(a.at));
  if (found && (a.tail !== undefined || a["audio-src"] !== undefined)) {
    throw new Error("本期路线已经带着结束语，这里只补字幕，不收 --tail、--audio-src（要改它们改路线源后重新编译）");
  }
  return found;
};

let result: {data: typeof data; notes: string[]; done: string};
let restored = false;
try {
  const found = restore();
  if (found) {
    restored = true;
    result = {
      data: {...data, words: found.words},
      notes: found.added ? [] : ["结束语字幕已经在，没有再接"],
      done: `补上 ${found.added} 句结束语字幕，结束语从 ${found.at} 秒开始`,
    };
  } else {
    if (a.at === undefined) {
      if (!data.route.front) fail(USAGE);
      throw new Error("本期路线的前景小炸和这段结束语对不上（动作或录音开始时刻不同），不能只补字幕");
    }
    const attached = attachOutro(data, outro, outroWords, {
      at: Number(a.at),
      ...(a.tail === undefined ? {} : {tail: Number(a.tail)}),
      ...(a["audio-src"] ? {audioSrc: a["audio-src"]} : {}),
    });
    result = {data: attached.data as typeof data, notes: attached.notes, done: `片长 ${(attached.data.route as any).duration} 秒，结束语从 ${a.at} 秒开始`};
  }
} catch (err) {
  fail(`不能接结束语：${(err as Error).message}`);
}
const r = validateEpisode(result!.data);
if (!r.ok) fail(`接上结束语后数据不合法，未写出：\n${formatProblems(r.problems)}`);
for (const n of ["layout.json", "route.json", "words.json"]) {
  if (existsSync(path.join(outDir, n))) fail(`${path.join(outDir, n)} 已存在，不覆盖`);
}
mkdirSync(outDir, {recursive: true});
copyFileSync(path.join(dataDir, "layout.json"), path.join(outDir, "layout.json"));
if (restored) copyFileSync(path.join(dataDir, "route.json"), path.join(outDir, "route.json"));
else writeFileSync(path.join(outDir, "route.json"), `${JSON.stringify(result!.data.route, null, 1)}\n`);
writeFileSync(path.join(outDir, "words.json"), `${JSON.stringify(result!.data.words, null, 1)}\n`);
for (const n of result!.notes) console.log(`提醒：${n}`);
console.log(`完成：${outDir}（${result!.done}）`);
