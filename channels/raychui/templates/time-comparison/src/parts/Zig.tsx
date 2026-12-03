import React from "react";
import {Img, staticFile} from "remotion";
import type {ComparisonInput, Timeline} from "../input";
import type {ZigGeom} from "../layout";
import {ZIG, ZIG_SCALE} from "../theme";

/*
 * Zig's performance, derived from the input's beats (no per-episode code):
 *   opening   he writes the title with his pen (title framing first) or points at the lead card as it is written
 *   ruler     one point along the ruler while it draws
 *   numbers   a point as each later non-key value lands
 *   method    thinks ("?") while the dashed path explores, and holds the thought until the key is due
 *   key       raises the pen so its tip lands on the key card exactly as it pops, and keeps it there to the end
 * Poses are contiguous v11 frames; the pen is shown only on the pointing hold (v11 ZigActor HAND / showPen).
 */
type Beat = {kind: "point" | "think"; at: number; until: number};

const RAISE = 0.4;

export const zigPlan = (input: ComparisonInput, tl: Timeline, titleWrite: boolean): Beat[] => {
  const beats: Beat[] = [];
  if (tl.tilt) {
    if (titleWrite) beats.push({kind: "point", at: 0, until: 0.95});
    else if (input.lead) beats.push({kind: "point", at: input.lead.at + 0.05, until: input.lead.at + 0.06 + Math.min(0.9, 0.035 * input.lead.text.length) + 0.3});
  }
  beats.push({kind: "point", at: tl.zigAct + RAISE, until: tl.zigAct + 0.75});
  const key = input.items[tl.keyIndex];
  input.items.forEach((it, i) => {
    if (i === 0 || i === tl.keyIndex) return;
    beats.push({kind: "point", at: it.at, until: it.at + 0.6});
  });
  const [m0, m1] = tl.method;
  beats.push({kind: "think", at: m0, until: key.at > m0 + 0.6 ? key.at - RAISE : m1 + 0.5});
  beats.push({kind: "point", at: key.at, until: Infinity});
  beats.sort((a, b) => a.at - b.at);
  // Points that would barely lower before rising again become one hold.
  const out: Beat[] = [];
  for (const b of beats) {
    const prev = out[out.length - 1];
    const start = b.kind === "point" ? b.at - RAISE : b.at;
    if (prev && prev.kind === "point" && b.kind === "point" && start < prev.until + RAISE + 0.6) {
      prev.until = Math.max(prev.until, b.until);
      continue;
    }
    out.push({...b});
  }
  return out;
};

const spriteAt = (t: number, plan: Beat[]): number => {
  let sprite: number = ZIG.rest;
  const n = ZIG.armDown - ZIG.point;
  for (let i = 0; i < plan.length; i++) {
    const b = plan[i];
    const next = plan[i + 1];
    const start = b.kind === "point" ? b.at - RAISE : b.at;
    const cut = next ? (next.kind === "point" ? next.at - RAISE : next.at) : Infinity;
    if (t < start || t >= cut) continue;
    if (b.kind === "think") {
      const f = Math.floor((t - b.at) * 15);
      sprite = t < b.until ? Math.min(ZIG.think1, ZIG.think0 + f) : ZIG.rest;
    } else if (t < b.at) {
      sprite = ZIG.armDown - Math.min(n, Math.floor(((t - start) / RAISE) * (n + 1)));
    } else if (t < b.until) {
      sprite = ZIG.point;
    } else {
      const k = (t - b.until) / RAISE;
      sprite = k >= 1 ? ZIG.rest : ZIG.point + Math.min(n, Math.floor(k * (n + 1)));
    }
  }
  return sprite;
};

/** Zig at his stand (zone pixels), feet on `feetY`. Facing right when he stands left of the ruler. */
export const ZigActor: React.FC<{t: number; plan: Beat[]; zig: ZigGeom; feetY: number}> = ({t, plan, zig, feetY}) => {
  const sprite = spriteAt(t, plan);
  const w = ZIG.width * ZIG_SCALE;
  const S = ZIG_SCALE;
  return (
    <div
      style={{
        position: "absolute",
        left: zig.feetX - ZIG.feetX * S,
        top: feetY - ZIG.feetY * S,
        width: w,
        height: ZIG.displayH,
        zIndex: 12,
        transformOrigin: `${ZIG.feetX * S}px 0px`,
        transform: zig.side === 1 ? "scaleX(-1)" : undefined,
        pointerEvents: "none",
      }}
    >
      <Img src={staticFile(`zig/frames/${String(sprite).padStart(5, "0")}.png`)} style={{width: w, height: ZIG.displayH, display: "block"}} />
      {sprite === ZIG.point ? (
        <Img
          src={staticFile("props/pen.png")}
          style={{
            position: "absolute",
            left: ZIG.hand.x * S - 14,
            top: ZIG.hand.y * S - 18,
            width: ZIG.pen.w,
            height: "auto",
            rotate: `${ZIG.pen.rot}deg`,
            transformOrigin: "14% 55%",
          }}
        />
      ) : null}
    </div>
  );
};
