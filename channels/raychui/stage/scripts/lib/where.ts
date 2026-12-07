// 某时刻镜头在哪：按路线的真实缓动取镜头中心和缩放，算出画面在画布上框住的范围，再找镜头中心落在哪个站点。
import {sampleCamera} from "../../src/camera";
import type {Layout, Route} from "../../src/contract/schema";
import {frameOf} from "../../src/theme";

type Rect = {x: number; y: number; width: number; height: number};

export type Where = {
  t: number;
  camera: {x: number; y: number; scale: number};
  /** 画面在画布上框住的范围（画布坐标） */
  frame: Rect;
  /** 镜头中心落在的站点；区域重叠时取面积最小的那个。不在任何站点里时为 null */
  station: {id: string; title?: string; region: Rect} | null;
  /** 镜头中心落在的全部站点（面积从小到大），用来看重叠 */
  containing: string[];
};

const inside = (r: Rect, x: number, y: number) => x >= r.x && x <= r.x + r.width && y >= r.y && y <= r.y + r.height;

export const whereAt = (layout: Pick<Layout, "stations">, route: Pick<Route, "camera" | "frame">, t: number): Where => {
  const cam = sampleCamera(route.camera, t);
  const f = frameOf(route);
  const w = f.width / cam.scale;
  const h = f.height / cam.scale;
  const hits = layout.stations
    .filter((s) => inside(s.region, cam.x, cam.y))
    .sort((a, b) => a.region.width * a.region.height - b.region.width * b.region.height);
  const top = hits[0];
  return {
    t,
    camera: cam,
    frame: {x: cam.x - w / 2, y: cam.y - h / 2, width: w, height: h},
    station: top ? {id: top.id, ...(top.title ? {title: top.title} : {}), region: top.region} : null,
    containing: hits.map((s) => s.id),
  };
};
