// 生成审片上下文索引（审片工作台登记时用 --context-index 带上）：
//   npm run review-context -- --data <数据目录> --out <索引.json>
// 退出码 0 成功；1 数据不合法；2 参数不对。
import {mkdirSync, writeFileSync} from "node:fs";
import path from "node:path";
import {parseArgs} from "node:util";
import type {Layout} from "../src/contract/schema";
import {formatProblems} from "../src/contract/validate";
import {loadEpisode} from "./lib/episode";
import {buildReviewContext} from "./lib/review-context";

const {values: a} = parseArgs({options: {data: {type: "string"}, out: {type: "string"}}});
if (!a.data || !a.out) {
  console.error("用法：npm run review-context -- --data <数据目录> --out <索引.json>");
  process.exit(2);
}
const loaded = loadEpisode(path.resolve(a.data));
if (!loaded.ok) {
  console.error(`不合法（${loaded.problems.length} 处）：\n${formatProblems(loaded.problems)}`);
  process.exit(1);
}
const index = buildReviewContext(loaded.raw.layout as Layout, loaded.data);
const out = path.resolve(a.out);
mkdirSync(path.dirname(out), {recursive: true});
writeFileSync(out, JSON.stringify(index));
console.log(
  `已写出 ${out}：${index.stations.length} 个站点，${index.elements.length} 个有 id 的元素，` +
    `${index.camera.length} 个镜头段（运动 ${index.camera.filter((s) => s.kind === "move").length}），${index.viewport.rects.length} 个画面框`,
);
