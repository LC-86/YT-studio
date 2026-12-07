// 编译产物里路线的两项检查：时间互相撞上（错误）、走路段速度超出步子能跟的范围（警告）。
import {round6} from "./expr";

/** 横向画布像素/秒；出处 docs/data-format.md「步子跟不上时」 */
const WALK_SPEED = {min: 60, max: 420};

type Ids = Map<string, Array<string | undefined>>;

const namer = (ids: Ids) => (path: string, i: number) => {
  const id = ids.get(path)?.[i];
  return `${path}[${i}]${id ? `（${id}）` : ""}`;
};

/** 动作开始、路径关键帧时间要严格递增，道具结束要晚于开始 */
export const routeConflicts = (route: any, ids: Ids): string[] => {
  const name = namer(ids);
  const out: string[] = [];
  const increasing = (path: string, list: any[], key: "start" | "t", what: string) => {
    for (let i = 1; i < list.length; i++) {
      const gap = round6(list[i][key] - list[i - 1][key]);
      if (gap <= 0) {
        out.push(`${name(path, i)} 的${what} ${list[i][key]} 撞上 ${name(path, i - 1)} 的 ${list[i - 1][key]}：要晚于它，差 ${round6(-gap)} 秒`);
      }
    }
  };
  const actions: any[] = route.zig.actions ?? [];
  increasing("zig.actions", actions, "start", "开始");
  const last = actions[actions.length - 1];
  if (last && last.end <= last.start) {
    out.push(`${name("zig.actions", actions.length - 1)} 的结束 ${last.end} 不晚于开始 ${last.start}，差 ${round6(last.start - last.end)} 秒`);
  }
  increasing("zig.path", route.zig.path ?? [], "t", "时间");
  (route.zig.holds ?? []).forEach((h: any, i: number) => {
    if (h.end <= h.start) out.push(`${name("zig.holds", i)} 的结束 ${h.end} 不晚于开始 ${h.start}，差 ${round6(h.start - h.end)} 秒`);
  });
  return out;
};

/** 走路段：walk 动作区间内的相邻路径点，返回后一个点的序号 */
export const walkSegments = (route: any): Array<{action: number; point: number}> => {
  const path: any[] = route.zig.path ?? [];
  return (route.zig.actions ?? []).flatMap((a: any, action: number) =>
    a.action !== "walk"
      ? []
      : path.flatMap((k, point) => (point > 0 && path[point - 1].t >= a.start - 1e-6 && k.t <= a.end + 1e-6 ? [{action, point}] : [])),
  );
};

export const walkSpeedWarnings = (route: any, ids: Ids): string[] => {
  const name = namer(ids);
  const path: any[] = route.zig.path ?? [];
  return walkSegments(route).flatMap(({action, point}) => {
    const dt = path[point].t - path[point - 1].t;
    const speed = Math.abs(path[point].x - path[point - 1].x) / dt;
    if (!(dt > 0) || (speed >= WALK_SPEED.min - 1e-6 && speed <= WALK_SPEED.max + 1e-6)) return [];
    return [
      `走路步子跟不上：${name("zig.actions", action)} 到 ${name("zig.path", point)}（${path[point].t} 秒）横向 ${Math.round(speed)} 画布像素/秒，范围 ${WALK_SPEED.min}–${WALK_SPEED.max}`,
    ];
  });
};
