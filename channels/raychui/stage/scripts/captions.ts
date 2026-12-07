// 字幕排版检查：npm run captions -- --data <数据目录>（读 words.json、route.json）
// 报出超过 3 行、胶带出画面、一句拆块后尾巴单挂的字幕块；有问题时退出码 1。规则见 scripts/lib/caption-fit.ts。
import {existsSync, readFileSync} from "node:fs";
import path from "node:path";
import {parseArgs} from "node:util";
import {checkCaptions, formatCaptionProblems} from "./lib/caption-fit";

const {values: a} = parseArgs({options: {data: {type: "string"}}});
if (!a.data) {
  console.error("用法：npm run captions -- --data <数据目录>");
  process.exit(2);
}
const read = (name: string) => {
  const file = path.resolve(a.data!, name);
  if (!existsSync(file)) {
    console.error(`缺少文件 ${file}`);
    process.exit(2);
  }
  return JSON.parse(readFileSync(file, "utf8"));
};
const words = read("words.json");
const problems = checkCaptions({words, route: read("route.json")});
if (problems.length) {
  console.log(`字幕排版：${words.sentences.length} 块里 ${problems.length} 处不过\n${formatCaptionProblems(problems)}`);
  process.exit(1);
}
console.log(`字幕排版：${words.sentences.length} 块全部通过（不超过 3 行、胶带在画面内、拆块不留尾巴）`);
