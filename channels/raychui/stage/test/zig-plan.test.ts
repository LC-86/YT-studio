// 小炸走路收尾的位置换算（src/zigPlan.ts）：动作库在走路后接别的动作时让小炸收脚站定（settle 帧），
// 底座要照动作库的位移放，收完脚正好站在路线终点，中间不跳、不被截在终点。纯数据，不用动作库。
import {describe, expect, it} from "vitest";
import type {Route} from "../src/contract/schema";
import {type ZigPlan, type ZigWalk, zigAt} from "../src/zigPlan";

// 路线：1 秒从 x=100 走到 x=400（朝右），之后站着
const zig = {path: [{t: 0, x: 100, y: 2050}, {t: 1, x: 100, y: 2050}, {t: 2, x: 400, y: 2050}, {t: 4, x: 400, y: 2050}]} as unknown as Route["zig"];

/** 30 fps 的动作库帧：0–30 站着，31–60 走（位移 0→270），61–67 收脚（270→310→300，先越过再收回），之后站定 */
const cum = (n: number) => {
  if (n <= 30) return 0;
  if (n <= 60) return ((n - 30) / 30) * 270;
  const settle = [282, 296, 306, 310, 306, 302, 300];
  return n <= 67 ? settle[n - 61] : 300;
};
const plan = (mode: ZigWalk["mode"]): ZigPlan => ({
  fps: 30,
  first: 0,
  spriteScale: 1,
  sprite: {width: 644, height: 874, feetX: 322, feetY: 849},
  files: ["a.png"],
  frames: Array.from({length: 120}, (_, n) => [0, cum(n), 1, 0, 0, 0, 0] as ZigPlan["frames"][number]),
  walks: [{action: 1, facing: "right", start: 1, end: 2, base: 30, last: 60, settle: 67, mode, from: {x: 100, y: 2050}, to: {x: 400, y: 2050}, needed: 300, cadence: 3, stride: 100, speed: 300}],
});
const at = (p: ZigPlan, n: number) => zigAt(zig, p, n / 30).x;

describe("走路收尾：照动作库的收脚位移放到画布上", () => {
  it("按步子走：停步时差最后半步，收脚时照动作库越过终点再收回，收完正好在终点，之后不动", () => {
    const p = plan("steps");
    expect(at(p, 30)).toBeCloseTo(100, 6);
    expect(at(p, 60)).toBeCloseTo(370, 6);
    expect(at(p, 64)).toBeCloseTo(410, 6);
    expect(at(p, 67)).toBeCloseTo(400, 6);
    for (const n of [68, 80, 119]) expect(at(p, n)).toBeCloseTo(400, 6);
    for (let n = 31; n <= 70; n++) expect(at(p, n) - at(p, n - 1) - (cum(n) - cum(n - 1))).toBeCloseTo(0, 6);
  });

  it("滑步：段内按路线匀速滑、少滑收脚那一段，收脚帧照动作库的位移，衔接处不跳", () => {
    const p = plan("slide");
    expect(at(p, 45)).toBeCloseTo(250 - 30 * 0.5, 6);
    expect(at(p, 60)).toBeCloseTo(370, 6);
    expect(at(p, 61)).toBeCloseTo(400 - (300 - 282), 6);
    expect(at(p, 67)).toBeCloseTo(400, 6);
    expect(at(p, 90)).toBeCloseTo(400, 6);
  });

  it("没有收脚（settle 等于 last）时和以前一样：停步那一帧就在终点", () => {
    const p = plan("steps");
    p.walks[0].settle = 60;
    p.frames = p.frames.map((f, n) => [f[0], n <= 60 ? ((Math.max(0, n - 30)) / 30) * 300 : 300, 1, 0, 0, 0, 0]);
    expect(at(p, 60)).toBeCloseTo(400, 6);
    expect(at(p, 45)).toBeCloseTo(250, 6);
  });
});
