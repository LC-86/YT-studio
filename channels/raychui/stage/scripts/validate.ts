// 只校验不渲染：npm run validate -- --data <数据目录> [--assets <素材根>]
// 给了 --assets 时顺带检查引用的素材是否存在。合法时退出码 0，否则列出全部问题、退出码 1。
import path from "node:path";
import {parseArgs} from "node:util";
import {formatProblems} from "../src/contract/validate";
import {loadEpisode} from "./lib/episode";

const {values: a} = parseArgs({options: {data: {type: "string"}, assets: {type: "string"}}});
if (!a.data) {
  console.error("用法：npm run validate -- --data <数据目录> [--assets <素材根>]");
  process.exit(2);
}
const r = loadEpisode(path.resolve(a.data), a.assets ? path.resolve(a.assets) : undefined);
if (!r.ok) {
  console.error(`不合法（${r.problems.length} 处）：\n${formatProblems(r.problems)}`);
  process.exit(1);
}
const {layout, route, words} = r.data;
const nWords = words.sentences.reduce((n, s) => n + s.lines.flat().length, 0);
console.log(
  `合法：${layout.stations.length} 个站点，镜头关键帧 ${route.camera.keys.length} 个，小炸动作 ${route.zig.actions.length} 个，` +
    `${words.sentences.length} 句 ${nWords} 词，总长 ${route.duration} 秒${a.assets ? "；素材齐全" : ""}`,
);
