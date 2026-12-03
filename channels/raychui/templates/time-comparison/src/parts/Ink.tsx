import React from "react";
import {COLORS, FONT_MARKER} from "../theme";

const mulberry32 = (a: number) => () => {
  a |= 0;
  a = (a + 0x6d2b79f5) | 0;
  let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

/** Irregular ink rectangle (from the v11 kit; parts copied from the P31 revision). */
export const wobbleRectPath = (w: number, h: number, seed = 1, jag = 5, segs = 6, inset = 4): string => {
  const rand = mulberry32(seed);
  const pts: Array<[number, number]> = [];
  const [x0, y0, x1, y1] = [inset, inset, w - inset, h - inset];
  const edge = (n: number, fn: (i: number, r: number) => [number, number]) => {
    for (let i = 0; i < n; i++) pts.push(fn(i, (rand() * 2 - 1) * jag));
  };
  edge(segs, (i, r) => [x0 + ((x1 - x0) * i) / segs + r * 0.35, y0 + r]);
  edge(segs, (i, r) => [x1 + r, y0 + ((y1 - y0) * i) / segs + r * 0.35]);
  edge(segs, (i, r) => [x1 - ((x1 - x0) * i) / segs + r * 0.35, y1 + r]);
  edge(segs, (i, r) => [x0 + r, y1 - ((y1 - y0) * i) / segs + r * 0.35]);
  return `M${pts.map((p) => p.map((n) => n.toFixed(1)).join(",")).join("L")}Z`;
};

/** Hand-drawn ellipse ring, slightly overshooting its start like a pen loop. */
export const ringPath = (cx: number, cy: number, rx: number, ry: number, seed = 3): string => {
  const rand = mulberry32(seed);
  const pts: string[] = [];
  const n = 28;
  for (let i = 0; i <= n + 3; i++) {
    const a = -Math.PI * 0.9 + (i / n) * Math.PI * 2;
    const j = 1 + (rand() * 2 - 1) * 0.04 + (i > n ? 0.06 : 0);
    pts.push(`${(cx + Math.cos(a) * rx * j).toFixed(1)},${(cy + Math.sin(a) * ry * j).toFixed(1)}`);
  }
  return `M${pts.join("L")}`;
};

export const Stamp: React.FC<{children: React.ReactNode; fontSize?: number; style?: React.CSSProperties}> = ({
  children,
  fontSize = 22,
  style,
}) => (
  <div
    style={{
      fontFamily: FONT_MARKER,
      fontSize,
      color: COLORS.ink,
      background: COLORS.yellow,
      padding: "4px 11px 5px",
      width: "fit-content",
      lineHeight: 1,
      letterSpacing: "0.04em",
      ...style,
    }}
  >
    {children}
  </div>
);

export const InkCard: React.FC<{
  width: number;
  height: number;
  seed?: number;
  fill?: string;
  heavy?: boolean;
  /** Pencil-dashed outline: a value that has not happened yet (target). */
  dashed?: boolean;
  /** Paper fibre speckle; a unique id per card on screen (flags use their pole x). */
  grain?: number;
  style?: React.CSSProperties;
  pad?: string;
  children?: React.ReactNode;
}> = ({width, height, seed = 1, fill = COLORS.card, heavy, dashed, grain, style, pad = "14px 16px", children}) => {
  const sw = heavy ? 5 : 4;
  const path = wobbleRectPath(width, height, seed, heavy ? 5 : 3.6, 6, sw);
  return (
    <div style={{position: "relative", width, height, boxSizing: "border-box", ...style}}>
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{position: "absolute", inset: 0, overflow: "visible"}}
      >
        <path d={path} fill={heavy ? "rgba(26,26,26,0.16)" : "rgba(26,26,26,0.08)"} transform={heavy ? "translate(6 7)" : "translate(3 4)"} />
        {grain ? (
          <>
            <defs>
              <filter id={`grain-${grain}`} x="0" y="0" width="100%" height="100%">
                <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves={2} seed={grain} />
                <feColorMatrix type="matrix" values="0 0 0 0 0.36  0 0 0 0 0.28  0 0 0 0 0.18  0.9 0 0 0 -0.36" />
              </filter>
              <clipPath id={`grain-clip-${grain}`}>
                <path d={path} />
              </clipPath>
            </defs>
            <path d={path} fill={fill} />
            <rect width={width} height={height} filter={`url(#grain-${grain})`} clipPath={`url(#grain-clip-${grain})`} />
          </>
        ) : null}
        <path
          d={path}
          fill={grain ? "none" : fill}
          stroke={COLORS.ink}
          strokeWidth={sw}
          strokeLinejoin="round"
          strokeLinecap="round"
          strokeDasharray={dashed ? "11 8" : undefined}
        />
      </svg>
      <div style={{position: "relative", height: "100%", padding: pad, boxSizing: "border-box"}}>{children}</div>
    </div>
  );
};

/** SVG path drawn on with a pen: p in [0,1]. */
export const DrawPath: React.FC<{
  d: string;
  p: number;
  stroke?: string;
  width?: number;
  opacity?: number;
}> = ({d, p, stroke = COLORS.coral, width = 4, opacity = 1}) =>
  p <= 0 ? null : (
    <path
      d={d}
      fill="none"
      stroke={stroke}
      strokeWidth={width}
      strokeLinecap="round"
      strokeLinejoin="round"
      pathLength={1}
      strokeDasharray="1 1"
      strokeDashoffset={1 - p}
      opacity={opacity}
    />
  );
