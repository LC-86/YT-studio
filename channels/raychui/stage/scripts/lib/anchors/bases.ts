// 统计源数据里各类时间写法的个数（lift 报告和 check 汇总用）。
// 没有生效 at 的元素里、以及路线里，裸数字就是绝对秒，按绝对秒计，不能算成“跟词走”。
import {parseExpr} from "./expr";
import {childElements, elementTimes, routeTimes, topElements} from "./source-schema";

const empty = () => ({总数: 0, 相对数字: 0, 词: 0, 事件: 0, "=0": 0, 非零绝对秒: 0});
export type Counts = ReturnType<typeof empty>;

const add = (counts: Counts, v: number | string, relative: boolean, where: string, absolute: string[]) => {
  counts.总数++;
  let seconds: number;
  if (typeof v === "number") {
    if (relative) return void counts.相对数字++;
    seconds = v;
  } else {
    const e = parseExpr(v);
    if (e.kind === "word") return void counts.词++;
    if (e.kind === "event") return void counts.事件++;
    seconds = e.t + e.offset;
  }
  if (seconds === 0) counts["=0"]++;
  else {
    counts.非零绝对秒++;
    absolute.push(`${where} = ${v}`);
  }
};

export const layoutBases = (layout: any) => {
  const at = empty();
  const times = empty();
  const absolute: string[] = [];
  const walk = ({el, path}: {el: any; path: string}, inherited: boolean) => {
    const relative = inherited || el.at !== undefined;
    if (el.at !== undefined) add(at, el.at, false, `${path}.at`, absolute);
    elementTimes(el, path, (s) => add(times, s.holder[s.key], relative, s.path, absolute));
    childElements(el, path).forEach((c) => walk(c, relative));
  };
  topElements(layout).forEach((e) => walk(e, false));
  return {at, times, zeros: at["=0"] + times["=0"], absolute};
};

/** 路线里写了的时间值（源里省掉的动作 end 不算）；镜头单列；events 里的定义也算 */
export const routeBases = (route: any) => {
  const counts = empty();
  const camera = empty();
  const absolute: string[] = [];
  routeTimes(route, (s) => {
    const isCamera = s.path.startsWith("camera");
    add(isCamera ? camera : counts, s.holder[s.key], false, s.path, isCamera ? [] : absolute);
  });
  for (const [name, v] of Object.entries<number | string>(route.events ?? {})) add(counts, v, false, `events.${name}`, absolute);
  return {counts, camera, absolute};
};
