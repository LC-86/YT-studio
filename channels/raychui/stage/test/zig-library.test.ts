// 按路线从动作库取用小炸：行走速度由路线决定，按 v11 的路线走，各停留点的到达时刻与原片相同。
// 需要 RAYCHUI_MEDIA_ROOT 和 uv（动作库的取用命令）。
import {beforeAll, describe, expect, it} from "vitest";
import type {Route} from "../src/contract/schema";
import {type ZigPlan, zigAt} from "../src/zigPlan";
import {sampleZig} from "../src/Zig";
import {takeZig} from "../scripts/lib/zig-take";
import {readFixture, v11LibraryRoute} from "./support";

const v11Route = readFixture("v11", "route.json");

// v11 的停留点（src/data/timeline.ts 的小炸关键帧）：到达位置与到达时刻（60 fps 成片的帧号）
const V11_STOPS = [
  {x: 740, y: 900, arrive: 2.4 * 60, leave: 6.2 * 60},
  {x: 2420, y: 940, arrive: 14.2 * 60, leave: 15.5 * 60},
  {x: 2700, y: 1520, arrive: 17.2 * 60, leave: 20.2 * 60},
  {x: 2180, y: 1520, arrive: 28 * 60, leave: 30.2 * 60},
  {x: 1100, y: 1540, arrive: 32.2 * 60, leave: 38 * 60},
];

/** 从这一帧起一直停在 (x, y)、直到 leave 的第一帧 */
const arrival = (pos: (f: number) => {x: number; y: number}, stop: (typeof V11_STOPS)[number]) => {
  const at = (f: number) => Math.hypot(pos(f).x - stop.x, pos(f).y - stop.y) < 0.01;
  let f = Math.round(stop.leave) - 1;
  if (!at(f)) return null;
  while (f > 0 && at(f - 1)) f--;
  return f;
};

describe("按 v11 的路线用动作库行走", () => {
  let route: Route;
  let plan: ZigPlan;
  beforeAll(async () => {
    route = v11LibraryRoute();
    plan = await takeZig(route);
  }, 300_000);

  it("各停留点的到达时刻与原片相同：到点停步，0.25 秒内收脚站定在停留点", () => {
    for (const stop of V11_STOPS) {
      const arrive = Math.round(stop.arrive);
      expect(arrival((f) => sampleZig(v11Route.zig, f / 60), stop), `原片 ${stop.x},${stop.y}`).toBe(arrive);
      // 走到这里的那段走路正好在原片的到达时刻停步；收脚（动作库的 settle 帧）至多 7 个 30 fps 帧
      for (const w of plan.walks.filter((w) => Math.abs(w.end * 60 - arrive) < 1e-6)) expect(w.settle - w.last).toBeLessThanOrEqual(7);
      const got = arrival((f) => zigAt(route.zig, plan, f / 60), stop);
      expect(got, `动作库 ${stop.x},${stop.y}`).not.toBeNull();
      expect(got! - arrive, `动作库 ${stop.x},${stop.y}`).toBeGreaterThanOrEqual(0);
      expect(got! - arrive, `动作库 ${stop.x},${stop.y}`).toBeLessThanOrEqual(15);
    }
  });

  it("步子跟得上的路段按步子前进，不再匀速滑动", () => {
    // 15.5–17.2 秒从 (2420,940) 走到 (2700,1520)：横向 165 像素/秒，在动作库可调范围内
    const mid = Array.from({length: 80}, (_, i) => 15.6 + i * 0.02);
    const off = mid.map((t) => Math.abs(zigAt(route.zig, plan, t).x - sampleZig(v11Route.zig, t).x));
    expect(Math.max(...off)).toBeGreaterThan(2);
  });
});
