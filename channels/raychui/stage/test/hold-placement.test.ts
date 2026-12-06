// 手持道具朝左时应是朝右的左右镜像（以手为轴）：道具上每一点都落在朝右时那一点的镜像位置。
import {describe, expect, it} from "vitest";
import {holdPlacement, mirrorOrigin} from "../src/holdPlacement";

/** 按 CSS 的做法算图上一点 (qx, qy) 落在哪：图先在自己框内以中心翻面（flip），外框再绕 transform-origin 旋转 */
const land = (p: ReturnType<typeof holdPlacement>, h: number, qx: number, qy: number) => {
  const w = p.width;
  const [ox, oy] = (p.transformOrigin ?? "50% 50%").split(/\s+/).map((v, i) => (parseFloat(v) / 100) * (i === 0 ? w : h));
  const x = p.flip ? w - qx : qx;
  const a = ((p.rotate ?? 0) * Math.PI) / 180;
  const [vx, vy] = [x - ox, qy - oy];
  return [p.left + ox + vx * Math.cos(a) - vy * Math.sin(a), p.top + oy + vx * Math.sin(a) + vy * Math.cos(a)];
};

describe("手持道具的摆放", () => {
  const cases = [
    {name: "笔（v11 的参数）", item: {dx: -14, dy: -18, width: 92, rotate: -8, transformOrigin: "14% 55%"}, h: 24},
    {name: "教鞭（握点在一端）", item: {dx: -21, dy: -13, width: 230, rotate: -22, transformOrigin: "9% 50%"}, h: 26},
    {name: "不转", item: {dx: 5, dy: 3, width: 60}, h: 40},
  ];
  for (const {name, item, h} of cases) {
    it(`${name}：朝左是朝右以手为轴的镜像`, () => {
      const [hx, hy] = [120, 300];
      const r = holdPlacement(item, hx, hy, 1);
      const l = holdPlacement(item, hx, hy, -1);
      for (const [qx, qy] of [[0, 0], [item.width, h], [item.width * 0.3, h * 0.5], [item.width, 0]]) {
        const [rx, ry] = land(r, h, qx, qy);
        const [lx, ly] = land(l, h, qx, qy);
        expect(lx).toBeCloseTo(2 * hx - rx, 6);
        expect(ly).toBeCloseTo(ry, 6);
      }
    });
  }

  it("朝右时原样摆放，不翻面", () => {
    const p = holdPlacement({dx: -14, dy: -18, width: 92, rotate: -8, transformOrigin: "14% 55%"}, 100, 200, 1);
    expect(p).toEqual({left: 86, top: 182, width: 92, rotate: -8, transformOrigin: "14% 55%", flip: false});
  });

  it("镜像旋转中心的横向百分比", () => {
    expect(mirrorOrigin("14% 55%")).toBe("86% 55%");
    expect(mirrorOrigin(undefined)).toBeUndefined();
  });
});
