// 从全片数据截出到某一时刻为止的一份，写进新目录（流程第 08 步交“开头部分”时用）。全片数据目录不动。
//
//   npm run cut -- --data <全片数据目录> --end <截止秒> --out <新目录> [--speech-end <旁白收住的秒>]
//
// --speech-end：字幕和旁白截到这一刻（要在句与句之间），画面截到 --end，中间是无声的尾巴。
//
// 规则见 scripts/lib/cut.ts。截出的数据先校验，合法才写；--out 已有文件时不覆盖。
import {existsSync, mkdirSync, readdirSync, writeFileSync} from "node:fs";
import path from "node:path";
import {parseArgs} from "node:util";
import {formatProblems, validateEpisode} from "../src/contract/validate";
import {cutEpisode} from "./lib/cut";
import {loadEpisode} from "./lib/episode";

const fail = (msg: string): never => {
  console.error(msg);
  process.exit(1);
};

const {values: a} = parseArgs({options: {data: {type: "string"}, end: {type: "string"}, out: {type: "string"}, "speech-end": {type: "string"}}});
if (!a.data || !a.end || !a.out) fail("用法：npm run cut -- --data <全片数据目录> --end <截止秒> --out <新目录> [--speech-end <秒>]");
const end = Number(a.end);
if (!Number.isFinite(end)) fail(`--end 要是秒数：${a.end}`);
const speechEnd = a["speech-end"] === undefined ? end : Number(a["speech-end"]);
if (!Number.isFinite(speechEnd)) fail(`--speech-end 要是秒数：${a["speech-end"]}`);
const out = path.resolve(a.out as string);
if (existsSync(out) && readdirSync(out).length) fail(`输出目录不是空的，不覆盖：${out}`);

const loaded = loadEpisode(path.resolve(a.data as string));
if (!loaded.ok) fail(`全片数据不合法：\n${formatProblems(loaded.problems)}`);
const raw = (loaded as {raw: Record<string, unknown>}).raw;
let cut: ReturnType<typeof cutEpisode>;
try {
  cut = cutEpisode({layout: raw.layout, route: raw.route, words: raw.words}, end, speechEnd);
} catch (err) {
  fail((err as Error).message);
}
const r = validateEpisode(cut!);
if (!r.ok) fail(`截出的数据不合法（截出规则有缺陷，请报告）：\n${formatProblems(r.problems)}`);
mkdirSync(out, {recursive: true});
for (const [name, v] of Object.entries({"layout.json": cut!.layout, "route.json": cut!.route, "words.json": cut!.words})) {
  writeFileSync(path.join(out, name), `${JSON.stringify(v, null, 1)}\n`);
}
const audio = cut!.route.audio.find((x: any) => x.end !== undefined);
console.log(
  `截出 0–${end} 秒：字幕 ${cut!.words.sentences.length} 句，镜头关键帧 ${cut!.route.camera.keys.length} 个，小炸动作 ${cut!.route.zig.actions.length} 个` +
    `${audio ? `，旁白在 ${audio.end} 秒收住` : ""} → ${out}`,
);
