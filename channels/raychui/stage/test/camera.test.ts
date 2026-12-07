// 镜头在哪、动没动（src/camera.ts）：取镜头走关键帧的缓动；切段按同一套静止阈值。
import {describe, expect, it} from "vitest";
import {cameraRuns, sampleCamera} from "../src/camera";

describe("镜头在哪、动没动", () => {
  it("取镜头：片头片尾停在两端，中间按所在那一段的缓动插值", () => {
    const camera = {
      keys: [
        {t: 1, x: 0, y: 0, scale: 1},
        {t: 2, x: 100, y: 0, scale: 1},
        {t: 4, x: 300, y: 0, scale: 2, ease: "cubic" as const},
      ],
    };
    const at = (t: number) => sampleCamera(camera, t);
    expect([at(0).x, at(1.5).x, at(2).x, at(4).x, at(9).x]).toEqual([0, 50, 100, 300, 300]);
    expect(at(2.5).x).toBeCloseTo(112.5, 6); // 三次缓动走到 1/4 时是 1/16
    expect(at(2.5).scale).toBeCloseTo(1.0625, 6);
  });

  it("切段：停—移—停首尾相接；平移阈值随画面高折算，缩放超过每秒 2% 也算动", () => {
    // 前 1 秒不动，后 1 秒横移 40 画布像素
    const pan = {keys: [{t: 0, x: 0, y: 0, scale: 1}, {t: 1, x: 0, y: 0, scale: 1}, {t: 2, x: 40, y: 0, scale: 1}]};
    expect(cameraRuns(pan, 120, 60, 720)).toEqual([
      {still: true, from: 0, to: 60},
      {still: false, from: 60, to: 120},
    ]);
    expect(cameraRuns(pan, 120, 60, 1080)).toEqual([{still: true, from: 0, to: 120}]);
    const zoom = {keys: [{t: 0, x: 0, y: 0, scale: 1}, {t: 1, x: 0, y: 0, scale: 1.03}]};
    expect(cameraRuns(zoom, 60, 60, 1080)).toEqual([{still: false, from: 0, to: 60}]);
  });
});
