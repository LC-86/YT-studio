// 镜头：看向画布上的 (x, y)，按 scale 缩放（route.json 的 camera.keys）。
import {sampleKeys} from "./anim";
import type {Route} from "./contract/schema";

export const sampleCamera = (camera: Route["camera"], t: number) => {
  const ch = (f: (k: Route["camera"]["keys"][number]) => number) =>
    sampleKeys(camera.keys.map((k) => ({t: k.t, v: f(k), ease: k.ease})), t);
  return {x: ch((k) => k.x), y: ch((k) => k.y), scale: ch((k) => k.scale)};
};
