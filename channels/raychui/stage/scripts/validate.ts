// 只校验不渲染：
//   npm run validate -- --data <数据目录> [--assets <素材根>]   三份本期数据一起校验；给了 --assets 时顺带检查素材是否存在
//   npm run validate -- --words <words.json>                    只校验逐词时间表（画布布局和路线还没有时用）
//   加 --expanded <文件>（与 --data 同用）：合法时把纸面部件全部展开后的画布布局写到该文件（检查工具读它）
// 合法时退出码 0，否则列出全部问题、退出码 1。
import {readFileSync, writeFileSync} from "node:fs";
import path from "node:path";
import {parseArgs} from "node:util";
import {formatProblems, validateWords} from "../src/contract/validate";
import {loadEpisode} from "./lib/episode";

const {values: a} = parseArgs({
  options: {data: {type: "string"}, assets: {type: "string"}, words: {type: "string"}, expanded: {type: "string"}},
});

const fail = (problems: Parameters<typeof formatProblems>[0]): never => {
  console.error(`不合法（${problems.length} 处）：\n${formatProblems(problems)}`);
  process.exit(1);
};
const countWords = (w: {sentences: {lines: unknown[][]}[]}) => w.sentences.reduce((n, s) => n + s.lines.flat().length, 0);

if (a.words) {
  const file = path.resolve(a.words);
  let raw: unknown;
  try {
    raw = JSON.parse(readFileSync(file, "utf8"));
  } catch (err) {
    fail([{file: "words.json", path: "", message: `读不到或 JSON 语法错误：${(err as Error).message}`}]);
  }
  const r = validateWords(raw);
  if (!r.ok) fail(r.problems);
  else console.log(`合法：${r.data.sentences.length} 句 ${countWords(r.data)} 词`);
} else if (a.data) {
  const r = loadEpisode(path.resolve(a.data), a.assets ? path.resolve(a.assets) : undefined);
  if (!r.ok) fail(r.problems);
  else {
    const {layout, route, words} = r.data;
    if (a.expanded) writeFileSync(path.resolve(a.expanded), JSON.stringify(layout));
    console.log(
      `合法：${layout.stations.length} 个站点，镜头关键帧 ${route.camera.keys.length} 个，小炸动作 ${route.zig.actions.length} 个，` +
        `${words.sentences.length} 句 ${countWords(words)} 词，总长 ${route.duration} 秒${a.assets ? "；素材齐全" : ""}`,
    );
  }
} else {
  console.error("用法：npm run validate -- --data <数据目录> [--assets <素材根>]\n      npm run validate -- --words <words.json>");
  process.exit(2);
}
