// 打印小炸两只手在画布上的位置（每 1/60 秒一行），给要贴着手走的零件用。
// 用法（在装好依赖的 stage 目录）：STAGE=<stage 目录> npx tsx <本文件> <route.json>
import {readFileSync} from "node:fs";
import path from "node:path";

const stage = process.env.STAGE ?? path.resolve(import.meta.dirname, "../../../stage");
const {takeZig} = await import(path.join(stage, "scripts/lib/zig-take.ts"));
const {planFrame, zigAt} = await import(path.join(stage, "src/zigPlan.ts"));

const route = JSON.parse(readFileSync(process.argv[2], "utf8"));
const plan = await takeZig(route);
const out: number[][] = [];
for (let i = 0; i <= Math.round(route.duration * 60); i++) {
  const t = i / 60, p = zigAt(route.zig, plan, t), f = plan.frames[planFrame(plan, t) - plan.first], s = plan.spriteScale;
  const at = (x: number, y: number) => [p.x + (x - plan.sprite.feetX) * s, p.y + (y - plan.sprite.feetY) * s];
  out.push([p.x, p.y, ...at(f[3], f[4]), ...at(f[5], f[6])].map((v) => Math.round(v * 10) / 10));
}
console.log(JSON.stringify({walks: plan.walks.map((w: any) => [w.start, w.end, w.mode, w.reason ?? ""]), at: out}));
