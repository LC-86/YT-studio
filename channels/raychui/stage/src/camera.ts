// 镜头在哪、动没动：底座里只在这里算。镜头看向画布上的 (x, y)，按 scale 缩放（route.json 的 camera.keys）。
// 渲染、预演报告、审片上下文索引、锚点编译器、Shorts 都用这一份。
// 静止阈值和 channels/raychui/checks/checkkit/criteria.py 是同一口径；检查工具按说明独立重算（docs/adr/0001），改这里要同时改那边。
import {sampleKeys} from "./anim";
import type {Route} from "./contract/schema";

type Camera = Route["camera"];
export type Shot = {x: number; y: number; scale: number};

/** t 时刻的镜头。关键帧按时间先后排；只拿 t 所在那一段的两端插值（缓动只看这两个点），几万帧逐个取也不慢 */
export const sampleCamera = (camera: Camera, t: number): Shot => {
  let lo = 0;
  let hi = camera.keys.length - 2;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (t > camera.keys[mid + 1].t) lo = mid + 1;
    else hi = mid;
  }
  const pair = camera.keys.slice(lo, lo + 2);
  const ch = (f: "x" | "y" | "scale") => sampleKeys(pair.map((k) => ({t: k.t, v: k[f], ease: k.ease})), t);
  return {x: ch("x"), y: ch("y"), scale: ch("scale")};
};

/** 静止：平移不到这么多画面像素/秒（按 720 高的画面定）…… */
export const STILL_PAN_SPEED = 30;
/** ……并且缩放不到每秒这个比例 */
export const STILL_ZOOM_SPEED = 0.02;

/** 这个画面高度下的平移阈值（画面像素/秒）：720 高为 30，1080 高为 45 */
export const panLimit = (frameHeight = 720) => (STILL_PAN_SPEED * frameHeight) / 720;

/** pan：画面像素/秒；zoom：|ln 缩放比|/秒 */
export type Speed = {pan: number; zoom: number};

export const isStill = ({pan, zoom}: Speed, limit: number) => pan < limit && zoom < STILL_ZOOM_SPEED;

/**
 * 第 first 帧到第 last 帧之间，每相邻两帧的速度（共 last − first 个）。
 * 画布上的位移默认按后一帧的缩放折成画面像素；预演报告历来按两帧平均缩放，用 panScale 传入。
 */
export const frameSpeeds = (
  camera: Camera,
  first: number,
  last: number,
  fps: number,
  panScale: (a: Shot, b: Shot) => number = (_, b) => b.scale,
): Speed[] => {
  const shots = Array.from({length: Math.max(0, last - first + 1)}, (_, n) => sampleCamera(camera, (first + n) / fps));
  return shots.slice(1).map((b, i) => {
    const a = shots[i];
    return {pan: Math.hypot(b.x - a.x, b.y - a.y) * panScale(a, b) * fps, zoom: Math.abs(Math.log(b.scale / a.scale)) * fps};
  });
};

/** 第 0 到 n 帧切成停留段和运动段：首尾相接，相邻两段一停一动；from、to 是帧号 */
export const cameraRuns = (camera: Camera, n: number, fps: number, frameHeight?: number) => {
  const limit = panLimit(frameHeight);
  const runs: Array<{still: boolean; from: number; to: number}> = [];
  frameSpeeds(camera, 0, n, fps).forEach((speed, f) => {
    const still = isStill(speed, limit);
    const last = runs[runs.length - 1];
    if (last?.still === still) last.to = f + 1;
    else runs.push({still, from: f, to: f + 1});
  });
  return runs;
};
