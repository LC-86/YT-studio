// 测试用的小号上下文索引：一个 1000×500 的画面框，60 秒。
import type { ContextIndex, IndexElement } from "../server/frame-context.ts";

export const element = (
  id: string,
  o: { x: number; y: number; width?: number; height?: number; station?: string | null; appear?: [number, number | null][] },
): IndexElement => ({
  id,
  station: o.station === undefined ? "a" : o.station,
  path: `layout.json › ${id}`,
  appear: o.appear ?? [[0, null]],
  canvas: { x: o.x, y: o.y, width: o.width ?? null, height: o.height ?? null },
});

export const contextIndex = (over: Partial<ContextIndex>): ContextIndex => ({
  version: 1,
  fps: 60,
  duration: 60,
  frame: { width: 1920, height: 1080 },
  stations: [{ id: "a", title: null }],
  elements: [],
  camera: [{ index: 0, kind: "hold", from: 0, to: 60 }],
  viewport: { step: 0.1, rects: [[0, 0, 1000, 500]] },
  zig: [],
  ...over,
});
