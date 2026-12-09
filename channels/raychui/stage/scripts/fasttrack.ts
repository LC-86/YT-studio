// 快轨模板（A04 快轨制作卡、A05）：
//   npm run fasttrack -- build --spec <spec.json> --out <数据目录>     模板数据 → layout.json、route.json、words.json（底座直接渲染），
//                                                                      外加 props.json（本期要做的纸张和道具贴图，交 fasttrack/tools/make_props.py）和 sizes.json（屏上尺寸清单）
//   npm run fasttrack -- plan --minutes 10 [--stations 23] [--chapters 7] [--json]   全片结构：章节、片中订阅句、片尾留位、画布格数
// 退出码：0 成功；1 模板数据不合法（列出原因，不写文件）；2 用法错。
import {mkdirSync, writeFileSync} from "node:fs";
import path from "node:path";
import {parseArgs} from "node:util";
import {validateEpisode, formatProblems} from "../src/contract/validate";
import {build, SpecError} from "./lib/fasttrack/build";
import {LENGTH_MINUTES, plan} from "./lib/fasttrack/plan";

const [cmd, ...rest] = process.argv.slice(2);
const usage = "用法：npm run fasttrack -- build --spec <spec.json> --out <目录> ｜ plan --minutes <分钟> [--stations N] [--chapters N] [--json]";

if (cmd === "build") {
  const {values: a} = parseArgs({args: rest, options: {spec: {type: "string"}, out: {type: "string"}}});
  if (!a.spec || !a.out) {
    console.error(usage);
    process.exit(2);
  }
  let out;
  try {
    out = build(path.resolve(a.spec));
  } catch (e) {
    if (e instanceof SpecError) {
      console.error(`模板数据不合法：\n${e.message}`);
      process.exit(1);
    }
    throw e;
  }
  const checked = validateEpisode({layout: out.layout, route: out.route, words: out.words});
  if (!checked.ok) {
    console.error(`生成的底座数据不合法（模板的问题，不是数据的问题）：\n${formatProblems(checked.problems)}`);
    process.exit(1);
  }
  const dir = path.resolve(a.out);
  mkdirSync(dir, {recursive: true});
  const write = (name: string, v: unknown) => writeFileSync(path.join(dir, name), JSON.stringify(v, null, 1) + "\n");
  write("layout.json", out.layout);
  write("route.json", out.route);
  write("words.json", out.words);
  write("props.json", out.props);
  write("sizes.json", out.sizes);
  const n = out.layout.stations.length;
  console.log(`已写出 ${dir}：${n} 站，${out.route.duration} 秒，镜头关键帧 ${out.route.camera.keys.length} 个，小炸动作 ${out.route.zig.actions.length} 个，贴图 ${Object.keys(out.props).length} 张`);
  for (const r of out.report) console.log(`提醒：${r}`);
} else if (cmd === "plan") {
  const {values: a} = parseArgs({args: rest, options: {minutes: {type: "string"}, stations: {type: "string"}, chapters: {type: "string"}, json: {type: "boolean"}}});
  const minutes = Number(a.minutes);
  if (!Number.isFinite(minutes) || minutes <= 1) {
    console.error(usage);
    process.exit(2);
  }
  if (minutes < LENGTH_MINUTES.min || minutes > LENGTH_MINUTES.max) {
    const why = minutes < LENGTH_MINUTES.min ? `低于下限 ${LENGTH_MINUTES.min} 分钟` : `超过上限 ${LENGTH_MINUTES.max} 分钟`;
    console.error(`不通过：片长 ${minutes} 分钟，${why}（频道档案：${LENGTH_MINUTES.min}–${LENGTH_MINUTES.max} 分钟，按内容定，${LENGTH_MINUTES.target} 分钟左右即可）`);
    process.exit(1);
  }
  const p = plan(minutes, a.stations ? Number(a.stations) : undefined, a.chapters ? Number(a.chapters) : undefined);
  if (a.json) console.log(JSON.stringify(p, null, 1));
  else {
    const mmss = (s: number) => `${Math.floor(s / 60)}:${(s % 60).toFixed(1).padStart(4, "0")}`;
    console.log(`全片 ${mmss(p.total)}；冷开场 0:00–0:30；${p.chapters.length} 章`);
    for (const c of p.chapters) console.log(`  第 ${c.no} 章 ${mmss(c.from)}–${mmss(c.to)}`);
    console.log(`片中订阅句 ${mmss(p.subscribe.from)}–${mmss(p.subscribe.to)}（第 ${p.subscribe.after} 章末）`);
    console.log(`结束语 ${mmss(p.outro.from)}–${mmss(p.outro.to)}；片尾画面：订阅圆 ${mmss(p.endScreen.subscribe.from)} 起、推荐视频 ${mmss(p.endScreen.video.from)} 起`);
    console.log(`画布 ${p.grid.cols} 列 × ${p.grid.rows} 行（${p.stations} 站），${p.canvas.width}×${p.canvas.height}`);
  }
} else {
  console.error(usage);
  process.exit(2);
}
