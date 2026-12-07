// 第 08 步镜头规划用：按底座的字幕排法（stage/scripts/lib/caption-fit.ts 的 tapeBox）算出每块字幕胶带在画面里的外框。
// 用法（在 channels/raychui/stage 下）：npx tsx ../episodes/02-impeccable/scripts/tapes08.ts <words.json> <route.json> > tapes.json
import {readFileSync} from "node:fs";
import {tapeBox} from "../../../stage/scripts/lib/caption-fit";

const [wordsFile, routeFile] = process.argv.slice(2);
const words = JSON.parse(readFileSync(wordsFile, "utf8"));
const route = JSON.parse(readFileSync(routeFile, "utf8"));
const out = words.sentences.map((b: any) => {
  const box = tapeBox(b, {words, route});
  const xs = box.corners.map((c) => c.x);
  const ys = box.corners.map((c) => c.y);
  return {start: b.start, end: b.end, lines: b.lines.length, x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs), y1: Math.max(...ys)};
});
process.stdout.write(JSON.stringify(out));
