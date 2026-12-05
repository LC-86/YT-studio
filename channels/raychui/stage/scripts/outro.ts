// 把片尾结束语接到某一期的末尾，写出一份新的本期数据（原数据目录不动）。
//
//   npm run outro -- --data <本期数据目录> --outro <outro.json> --at <秒> --out <新目录> [--tail <秒>] [--audio-src <路径>]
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
import {attachOutro, type Outro, type OutroWords} from "./lib/outro";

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
if (!a.data || !a.outro || a.at === undefined || !a.out) {
  fail("用法：npm run outro -- --data <本期数据目录> --outro <outro.json> --at <秒> --out <新目录> [--tail <秒>] [--audio-src <路径>]");
}
const dataDir = path.resolve(a.data as string);
const outDir = path.resolve(a.out as string);
const outroFile = path.resolve(a.outro as string);
const read = (f: string) => JSON.parse(readFileSync(f, "utf8"));
const outro = read(outroFile) as Outro;
const outroWords = read(path.resolve(path.dirname(outroFile), outro.words)) as OutroWords;
const data = {layout: read(path.join(dataDir, "layout.json")), route: read(path.join(dataDir, "route.json")), words: read(path.join(dataDir, "words.json"))};

let result: ReturnType<typeof attachOutro>;
try {
  result = attachOutro(data, outro, outroWords, {
    at: Number(a.at),
    ...(a.tail === undefined ? {} : {tail: Number(a.tail)}),
    ...(a["audio-src"] ? {audioSrc: a["audio-src"]} : {}),
  });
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
writeFileSync(path.join(outDir, "route.json"), `${JSON.stringify(result!.data.route, null, 1)}\n`);
writeFileSync(path.join(outDir, "words.json"), `${JSON.stringify(result!.data.words, null, 1)}\n`);
for (const n of result!.notes) console.log(`提醒：${n}`);
console.log(`完成：${outDir}（片长 ${result!.data.route.duration} 秒，结束语从 ${a.at} 秒开始）`);
