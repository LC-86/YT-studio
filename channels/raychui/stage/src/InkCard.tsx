// 手绘墨线卡片：不规则描边的矩形，带一层投影。形状由 seed 决定，同 seed 同形状。
import React from "react";
import {PALETTE} from "./theme";

const mulberry32 = (a: number) => {
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

/** 不规则墨线矩形，略往里收，让描边落在盒子内。 */
const wobbleRectPath = (w: number, h: number, seed: number, jag: number, segs: number, inset: number): string => {
  const rand = mulberry32(seed);
  const pts: Array<[number, number]> = [];
  const x0 = inset;
  const y0 = inset;
  const x1 = w - inset;
  const y1 = h - inset;
  const edge = (n: number, fn: (i: number, r: number) => [number, number]) => {
    for (let i = 0; i < n; i++) pts.push(fn(i, (rand() * 2 - 1) * jag));
  };
  edge(segs, (i, r) => [x0 + ((x1 - x0) * i) / segs + r * 0.35, y0 + r]);
  edge(segs, (i, r) => [x1 + r, y0 + ((y1 - y0) * i) / segs + r * 0.35]);
  edge(segs, (i, r) => [x1 - ((x1 - x0) * i) / segs + r * 0.35, y1 + r]);
  edge(segs, (i, r) => [x0 + r, y1 - ((y1 - y0) * i) / segs + r * 0.35]);
  return `M${pts.map((p) => p.map((n) => n.toFixed(1)).join(",")).join("L")}Z`;
};

export const InkCard: React.FC<{
  width: number;
  height: number;
  seed: number;
  fill?: string;
  heavy?: boolean;
  jag?: number;
  strokeWidth?: number;
  style?: React.CSSProperties;
  children?: React.ReactNode;
}> = ({width, height, seed, fill = PALETTE.card, heavy, jag, strokeWidth, style, children}) => {
  const sw = strokeWidth ?? (heavy ? 5.4 : 4.4);
  const path = wobbleRectPath(width, height, seed, jag ?? (heavy ? 5.5 : 4), 6, sw);
  return (
    <div style={{position: "relative", width, height, boxSizing: "border-box", ...style}}>
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{position: "absolute", inset: 0, overflow: "visible", pointerEvents: "none"}}
      >
        {heavy ? (
          <path d={path} fill="rgba(26,26,26,0.16)" transform="translate(6 7)" />
        ) : (
          <path d={path} fill="rgba(26,26,26,0.07)" transform="translate(3 4)" />
        )}
        <path d={path} fill={fill} stroke={PALETTE.ink} strokeWidth={sw} strokeLinejoin="round" strokeLinecap="round" />
      </svg>
      <div
        style={{
          position: "relative",
          zIndex: 1,
          height: "100%",
          padding: "16px 18px",
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
        }}
      >
        {children}
      </div>
    </div>
  );
};
