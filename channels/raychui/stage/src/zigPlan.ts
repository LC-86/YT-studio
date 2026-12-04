// 按动作库取用的小炸（route.json 的 zig.source.kind = "library"）：取用结果怎么放到画布上。
//
// 渲染脚本先用动作库把 zig.actions 取成逐帧画面（scripts/lib/zig-take.ts），压缩成 ZigPlan 交给底座。
// 位置规则（与 v11 相同，路线决定速度）：
// - 平时小炸的脚底在 zig.path 上，按时间插值，和 v11 一样；
// - 走路段若动作库的步子跟得上路线要的速度（mode "steps"），段内按步子前进：脚踩实时身体不动，
//   起止时刻和起止点仍由路线决定；跟不上的（mode "slide"）照 v11 按路线匀速滑动。
// - 走路后接别的动作时，动作库在过渡的约 0.22 秒里让小炸收脚站定（settle 帧，脚不动、身体跟着调整），
//   走路本身少走这一点；底座照动作库的位移放，收完脚正好站在路线的终点。
// 画面帧号 = floor(t × 30)，即动作库第 n 帧在 [n/30, (n+1)/30) 秒显示，所以到达时刻与路线写的一致。
import {sampleKeys} from "./anim";
import type {Route} from "./contract/schema";

/** 一段走路的取用结果 */
export type ZigWalk = {
  /** zig.actions 里的序号 */
  action: number;
  facing: "right" | "left";
  start: number;
  end: number;
  /** 段内按步子前进的动作库帧：从 base 之后到 last（含）。base 帧的累计位移是起点 */
  base: number;
  last: number;
  /** 收脚站定的最后一帧（含）；没有收脚时等于 last。last 之后到这一帧按动作库的位移收到终点 */
  settle: number;
  mode: "steps" | "slide";
  /** 滑步的原因：too-fast 太快、too-slow 太慢、backward 移动方向与朝向相反、no-travel 横向没有移动 */
  reason?: "too-fast" | "too-slow" | "backward" | "no-travel";
  from: {x: number; y: number};
  to: {x: number; y: number};
  /** 路线要的横向速度（画布像素/秒，沿朝向为正） */
  needed: number;
  /** 动作库选的步态：每秒几步、每步多少画布像素、步子能走出的速度 */
  cadence: number;
  stride: number;
  speed: number;
};

export type ZigPlan = {
  fps: number;
  /** 第一帧的动作库帧号 */
  first: number;
  /** 1 精灵像素 = 多少画布像素 */
  spriteScale: number;
  sprite: {width: number; height: number; feetX: number; feetY: number};
  /** 画面文件，相对取用目录 */
  files: string[];
  /** 每个动作库帧：[文件序号, 累计横向位移（画布像素）, 朝向 1/-1, 左手 x, 左手 y, 右手 x, 右手 y]（手为精灵像素） */
  frames: Array<[number, number, number, number, number, number, number]>;
  walks: ZigWalk[];
};

/** 脚底在路线上的位置（按时间插值） */
export const pathAt = (path: Route["zig"]["path"], t: number) => ({
  x: sampleKeys(path.map((k) => ({t: k.t, v: k.x, ease: k.ease})), t),
  y: sampleKeys(path.map((k) => ({t: k.t, v: k.y, ease: k.ease})), t),
});

/** t 秒显示的动作库帧号 */
export const planFrame = (plan: ZigPlan, t: number): number => {
  const n = Math.floor(t * plan.fps + 1e-6);
  return Math.max(plan.first, Math.min(plan.first + plan.frames.length - 1, n));
};

const cumX = (plan: ZigPlan, n: number) => {
  const i = n - plan.first;
  if (i < 0) return 0;
  return plan.frames[Math.min(i, plan.frames.length - 1)][1];
};

/** t 秒时小炸脚底在画布上的位置 */
export const zigAt = (zig: Route["zig"], plan: ZigPlan, t: number): {x: number; y: number} => {
  const n = Math.floor(t * plan.fps + 1e-6);
  for (const w of plan.walks) {
    const end = Math.max(w.last, w.settle ?? w.last);
    if (n <= w.base || n > end) continue;
    if (w.mode === "steps") {
      // 按动作库的累计位移占全程（含收脚）的比例在路线上取点；收脚时可能略越过终点再收回，按路线方向外推
      const x0 = cumX(plan, w.base);
      const total = cumX(plan, end) - x0;
      const p = total === 0 ? 1 : (cumX(plan, n) - x0) / total;
      const q = Math.max(0, Math.min(1, p));
      const at = pathAt(zig.path, w.start + (w.end - w.start) * q);
      return {x: at.x + (p - q) * (w.to.x - w.from.x), y: at.y};
    }
    // 滑步：按路线匀速滑，少滑收脚那一段；收脚帧照动作库的位移收到终点
    const settled = cumX(plan, end) - cumX(plan, w.last);
    if (settled === 0) continue;
    if (n > w.last) return {x: w.to.x - (cumX(plan, end) - cumX(plan, n)), y: w.to.y};
    const at = pathAt(zig.path, t);
    const u = Math.max(0, Math.min(1, (t - w.start) / (w.end - w.start)));
    return {x: at.x - settled * u, y: at.y};
  }
  return pathAt(zig.path, t);
};
