import React from "react";
import {Img, staticFile} from "remotion";
import {wobblyCircle} from "../paper";
import poses from "../poses.json";
import {COLORS, FONT_HAND, FONT_MARKER, STICKY_POS, STOPWATCH_POS, ZIG, ZIG_POS} from "../theme";

/**
 * One pencil stopwatch in the margin. It only fills during the read window
 * and stays full afterwards. Deliberately quiet: graphite, no colour.
 */
export const Stopwatch: React.FC<{progress: number}> = ({progress}) => {
  const r = 34;
  const cx = 52;
  const cy = 62;
  const a = -Math.PI / 2 + progress * Math.PI * 2;
  const hx = cx + Math.cos(a) * (r - 7);
  const hy = cy + Math.sin(a) * (r - 7);
  const large = progress > 0.5 ? 1 : 0;
  const wedge =
    progress >= 0.999
      ? `M${cx},${cy - r + 3} A${r - 3},${r - 3} 0 1 1 ${cx - 0.01},${cy - r + 3} Z`
      : `M${cx},${cy} L${cx},${cy - r + 3} A${r - 3},${r - 3} 0 ${large} 1 ${cx + Math.cos(a) * (r - 3)},${cy + Math.sin(a) * (r - 3)} Z`;
  return (
    <div
      style={{
        position: "absolute",
        left: STOPWATCH_POS.cx - cx,
        top: STOPWATCH_POS.cy - cy,
        width: 150,
        height: 120,
        rotate: "6deg",
        opacity: 0.82,
        zIndex: 6,
      }}
    >
      <svg width={150} height={120} viewBox="0 0 150 120" style={{overflow: "visible"}}>
        <defs>
          <pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
            <line x1="0" y1="0" x2="0" y2="5" stroke={COLORS.pencil} strokeWidth="2" />
          </pattern>
        </defs>
        {progress > 0 ? <path d={wedge} fill="url(#hatch)" opacity={0.75} /> : null}
        <path d={wobblyCircle(cx, cy, r, 5)} fill="none" stroke={COLORS.navy} strokeWidth={3} strokeLinecap="round" />
        <rect x={cx - 6} y={cy - r - 11} width={12} height={8} rx={2} fill="none" stroke={COLORS.navy} strokeWidth={2.6} />
        <line x1={cx + 24} y1={cy - 26} x2={cx + 30} y2={cy - 32} stroke={COLORS.navy} strokeWidth={2.6} strokeLinecap="round" />
        {[0, 1, 2, 3, 4].map((i) => {
          const t = -Math.PI / 2 + (i / 5) * Math.PI * 2;
          return (
            <line
              key={i}
              x1={cx + Math.cos(t) * (r - 4)}
              y1={cy + Math.sin(t) * (r - 4)}
              x2={cx + Math.cos(t) * (r - 10)}
              y2={cy + Math.sin(t) * (r - 10)}
              stroke={COLORS.navy}
              strokeWidth={2}
              strokeLinecap="round"
            />
          );
        })}
        <line x1={cx} y1={cy} x2={hx} y2={hy} stroke={COLORS.navy} strokeWidth={2.8} strokeLinecap="round" />
        <circle cx={cx} cy={cy} r={3} fill={COLORS.navy} />
      </svg>
      <div
        style={{
          position: "absolute",
          left: cx + r + 10,
          top: cy + 6,
          fontFamily: FONT_HAND,
          fontWeight: 700,
          fontSize: 22,
          color: COLORS.pencil,
          whiteSpace: "nowrap",
        }}
      >
        5 s
      </div>
    </div>
  );
};

export const StickyNote: React.FC<{kicker: string; text: string}> = ({kicker, text}) => (
  <div style={{position: "absolute", left: STICKY_POS.left, top: STICKY_POS.top, rotate: `${STICKY_POS.rot}deg`, zIndex: 5}}>
    <div style={{position: "relative", width: STICKY_POS.w, filter: "drop-shadow(2px 4px 4px rgba(40,30,16,0.18))"}}>
      <Img src={staticFile("props/sticky-yellow.png")} style={{width: STICKY_POS.w, display: "block"}} />
      <div
        style={{
          position: "absolute",
          left: 22,
          top: 40,
          right: 16,
          fontFamily: FONT_MARKER,
          fontSize: 18,
          color: COLORS.coral,
          letterSpacing: "0.03em",
          textTransform: "uppercase",
        }}
      >
        {kicker}
      </div>
      <div
        style={{
          position: "absolute",
          left: 22,
          top: 72,
          right: 14,
          fontFamily: FONT_HAND,
          fontWeight: 700,
          fontSize: 32,
          lineHeight: 1.08,
          color: COLORS.navy,
        }}
      >
        {text}
      </div>
    </div>
    <Img
      src={staticFile("paper/tape-cream.png")}
      style={{position: "absolute", left: 60, top: -18, width: 92, rotate: "-4deg"}}
    />
  </div>
);

export const PencilLabel: React.FC<{text: string; left: number; top: number}> = ({text, left, top}) => (
  <div
    style={{
      position: "absolute",
      left,
      top,
      rotate: "-1.5deg",
      fontFamily: FONT_HAND,
      fontWeight: 700,
      fontSize: 21,
      color: COLORS.pencil,
      whiteSpace: "nowrap",
      zIndex: 6,
    }}
  >
    {text}
  </div>
);

type PoseName = "idle" | "present" | "point" | "push" | "think";
export type ZigBeat = {pose: PoseName; mode: "pingpong" | "once" | "hold"; local: number; facing: 1 | -1; hold?: number};

const spriteIndex = (b: ZigBeat): number => {
  const range = (poses as unknown as Record<PoseName, {from: number; to: number}>)[b.pose];
  if (b.mode === "hold") return b.hold ?? range.from;
  const n = range.to - range.from;
  const step = Math.floor((b.local / 60) * ZIG.fps);
  if (b.mode === "once") return range.from + Math.min(n, step);
  const k = step % (2 * n);
  return range.from + (k <= n ? k : 2 * n - k);
};

const S = ZIG.displayH / ZIG.height;

export const Zig: React.FC<{beat: ZigBeat}> = ({beat}) => {
  const idx = spriteIndex(beat);
  const w = ZIG.width * S;
  return (
    <div
      style={{
        position: "absolute",
        left: ZIG_POS.x - (ZIG.width / 2) * S,
        top: ZIG_POS.y - ZIG.feetY * S,
        width: w,
        height: ZIG.displayH,
        transform: `scaleX(${beat.facing})`,
        zIndex: 30,
      }}
    >
      <Img src={staticFile(`zig/frames/${String(idx).padStart(5, "0")}.png`)} style={{width: w, height: ZIG.displayH, display: "block"}} />
    </div>
  );
};
