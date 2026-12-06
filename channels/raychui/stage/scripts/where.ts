// 某时刻画面在哪：
//   npm run where -- --data <数据目录> <秒> [<秒> …] [--json]
// 按路线的真实缓动算镜头中心、缩放和画面框住的画布范围，报出镜头中心落在的站点。
// 站点区域重叠时取面积最小的那个，另列出全部命中的站点。数据不合法时列出问题、退出码 1。
import path from "node:path";
import {parseArgs} from "node:util";
import {formatProblems} from "../src/contract/validate";
import {loadEpisode} from "./lib/episode";
import {whereAt} from "./lib/where";

const {values: a, positionals} = parseArgs({
  options: {data: {type: "string"}, json: {type: "boolean"}},
  allowPositionals: true,
});
const usage = "用法：npm run where -- --data <数据目录> <秒> [<秒> …] [--json]";
if (!a.data || positionals.length === 0) {
  console.error(usage);
  process.exit(1);
}
const times = positionals.map((p) => Number(p));
const bad = positionals.filter((_, i) => !Number.isFinite(times[i]) || times[i] < 0);
if (bad.length) {
  console.error(`时刻要写成不小于 0 的秒数：${bad.join("、")}\n${usage}`);
  process.exit(1);
}
const loaded = loadEpisode(path.resolve(a.data));
if (!loaded.ok) {
  console.error(`不合法（${loaded.problems.length} 处）：\n${formatProblems(loaded.problems)}`);
  process.exit(1);
}
const {layout, route} = loaded.data;
const late = times.filter((t) => t > route.duration);
if (late.length) {
  console.error(`时刻超出片长 ${route.duration} 秒：${late.join("、")}`);
  process.exit(1);
}
const results = times.map((t) => whereAt(layout, route, t));
if (a.json) {
  console.log(JSON.stringify(results, null, 1));
} else {
  const r1 = (v: number) => Math.round(v * 10) / 10;
  for (const r of results) {
    const st = r.station ? `${r.station.id}${r.station.title ? `（${r.station.title}）` : ""}` : "不在任何站点里";
    const also = r.containing.length > 1 ? `；镜头中心同时在 ${r.containing.join("、")} 里，取面积最小的` : "";
    console.log(
      `${r.t} 秒：站点 ${st}${also}\n  镜头中心 (${r1(r.camera.x)}, ${r1(r.camera.y)})，缩放 ${Math.round(r.camera.scale * 1000) / 1000}；` +
        `画面框住画布 (${r1(r.frame.x)}, ${r1(r.frame.y)}) 起 ${r1(r.frame.width)}×${r1(r.frame.height)}`,
    );
  }
}
