// 只校验不渲染：
//   npm run validate -- --data <数据目录> [--assets <素材根>]   三份本期数据一起校验；给了 --assets 时顺带检查素材是否存在
//   npm run validate -- --words <words.json>                    只校验逐词时间表（画布布局和路线还没有时用）
//   加 --expanded <文件>（与 --data 同用）：合法时把纸面部件全部展开后的画布布局写到该文件（检查工具读它）
//   加 --zig <文件>（与 --data 同用）：合法时把小炸每帧（60 fps，0 到末尾共 总长×60+1 帧）的脚底位置写到该文件（检查工具读它）：
//     {"fps": 60, "scale": 精灵缩放, "sprite": {"width", "height", "feetX", "feetY"}, "feet": [[x, y], …]}
//     小炸按动作库取用时要先从动作库取用（需 RAYCHUI_MEDIA_ROOT 和 uv，结果缓存在 .work/zig/）。
// 合法时退出码 0，否则列出全部问题、退出码 1。
import {readFileSync, writeFileSync} from "node:fs";
import path from "node:path";
import {parseArgs} from "node:util";
import type {Route} from "../src/contract/schema";
import {formatProblems, validateWords} from "../src/contract/validate";
import {VIDEO} from "../src/theme";
import {pathAt, zigAt} from "../src/zigPlan";
import {loadEpisode} from "./lib/episode";
import {ZigTakeError, takeZig} from "./lib/zig-take";

const {values: a} = parseArgs({
  options: {data: {type: "string"}, assets: {type: "string"}, words: {type: "string"}, expanded: {type: "string"}, zig: {type: "string"}},
});

const fail = (problems: Parameters<typeof formatProblems>[0]): never => {
  console.error(`不合法（${problems.length} 处）：\n${formatProblems(problems)}`);
  process.exit(1);
};
/** 小炸每帧脚底位置（与底座画小炸的位置相同） */
const zigFeet = async (route: Route) => {
  const n = Math.round(route.duration * VIDEO.fps);
  const r3 = (v: number) => Math.round(v * 1000) / 1000;
  const src = route.zig.source;
  if (src.kind === "sequence") {
    const feet = Array.from({length: n + 1}, (_, i) => pathAt(route.zig.path, i / VIDEO.fps));
    return {fps: VIDEO.fps, scale: route.zig.height / src.sprite.height, sprite: src.sprite, feet: feet.map((p) => [r3(p.x), r3(p.y)])};
  }
  if (!process.env.RAYCHUI_MEDIA_ROOT) {
    fail([{file: "route.json", path: "zig.source", message: "小炸按动作库取用，要算小炸位置得先从动作库取用：需要环境变量 RAYCHUI_MEDIA_ROOT（频道大文件库）"}]);
  }
  let plan;
  try {
    plan = await takeZig(route);
  } catch (err) {
    if (err instanceof ZigTakeError) fail(err.problems);
    throw err;
  }
  const feet = Array.from({length: n + 1}, (_, i) => zigAt(route.zig, plan, i / VIDEO.fps));
  return {fps: VIDEO.fps, scale: plan.spriteScale, sprite: plan.sprite, feet: feet.map((p) => [r3(p.x), r3(p.y)])};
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
    if (a.zig) writeFileSync(path.resolve(a.zig), JSON.stringify(await zigFeet(route)));
    console.log(
      `合法：${layout.stations.length} 个站点，镜头关键帧 ${route.camera.keys.length} 个，小炸动作 ${route.zig.actions.length} 个，` +
        `${words.sentences.length} 句 ${countWords(words)} 词，总长 ${route.duration} 秒${a.assets ? "；素材齐全" : ""}`,
    );
  }
} else {
  console.error("用法：npm run validate -- --data <数据目录> [--assets <素材根>]\n      npm run validate -- --words <words.json>");
  process.exit(2);
}
