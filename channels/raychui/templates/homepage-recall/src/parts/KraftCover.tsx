import React, {useMemo} from "react";
import {Img, interpolate, staticFile} from "remotion";
import {measure} from "../fit";
import {useFontsReady} from "../fonts";
import {tornRectPath, wobblyLine} from "../paper";
import {CLIP, COLORS, COVER_INSET, FONT_HAND, FPS} from "../theme";
import {Grain, SheetLight} from "./Paper";

const W = CLIP.w - 2 * COVER_INSET;
const H = CLIP.h - 2 * COVER_INSET;

/*
 * The kraft is a flap taped along its top edge. It turns up over the hinge
 * and lies on the desk above the clipping, then turns back down. Every frame
 * of that motion is continuous; nothing jumps.
 *
 * The flap is projected from the camera, which looks down at the middle of
 * the clipping (PERSP_DY below the hinge), so a flap standing near upright
 * still shows as a thin band above the hinge instead of vanishing. From
 * FLAP_CLEAR (atan(PERSPECTIVE / PERSP_DY) ≈ 84.5°) on, the whole flap
 * projects above the hinge and the printed page is uncovered.
 *
 * The printed copy is only mounted on [reveal, cover); while the flap moves
 * over the page outside that window the page shows a copy-independent blank
 * (frame, art, no words), dimmed by the flap's shadow.
 *   reveal-44 … reveal-30  free edge peels up a few degrees
 *   reveal-30 … reveal-1   turns up over the page, ~0.5 s; the page is
 *                          uncovered from the bottom up, still blank
 *   reveal                 just past upright; the copy is printed and readable
 *   reveal    … reveal+11  falls over onto the desk above the clipping, short settle
 *   cover-30  … cover-1    lifts off the desk back to upright, above the page
 *   cover     … cover+11   falls onto the page (already blank), slap + thump
 */
export const SLAP_DELAY = 11;
export const PERSPECTIVE = 2400;
export const PERSP_DY = 230;
export const FLAP_CLEAR = (Math.atan(PERSPECTIVE / PERSP_DY) * 180) / Math.PI;

type Key = [frame: number, angle: number, velocity: number];

/** Cubic Hermite through [frame, angle, degrees per frame] keys; each segment is monotone. */
const hermite = (f: number, keys: Key[]): number => {
  if (f <= keys[0][0]) return keys[0][1];
  for (let i = 0; i < keys.length - 1; i++) {
    const [f0, p0, v0] = keys[i];
    const [f1, p1, v1] = keys[i + 1];
    if (f <= f1) {
      const T = f1 - f0;
      const s = (f - f0) / T;
      const s2 = s * s;
      const s3 = s2 * s;
      return (2 * s3 - 3 * s2 + 1) * p0 + (s3 - 2 * s2 + s) * T * v0 + (-2 * s3 + 3 * s2) * p1 + (s3 - s2) * T * v1;
    }
  }
  return keys[keys.length - 1][1];
};

export const flapAngle = (f: number, reveal: number, cover: number): number => {
  if (f < cover - 30) {
    if (f <= reveal + 11) {
      return hermite(f, [
        [reveal - 44, 0, 0],
        [reveal - 30, 6, 0.8],
        [reveal - 1, 84, 4.2],
        [reveal, 92, 8],
        [reveal + 11, 180, 11],
      ]);
    }
    return [176, 178, 179.5][f - reveal - 12] ?? 180;
  }
  if (f <= cover + SLAP_DELAY) {
    return hermite(f, [
      [cover - 30, 180, 0],
      [cover - 1, 89, -4.5],
      [cover + SLAP_DELAY, 0, -15],
    ]);
  }
  return [2.2, 0.8][f - cover - SLAP_DELAY - 1] ?? 0;
};

/** Projected position of the free edge, in px below the hinge (negative = above it). */
export const flapEdge = (theta: number): number => {
  const r = (theta * Math.PI) / 180;
  return PERSP_DY + ((H * Math.cos(r) - PERSP_DY) * PERSPECTIVE) / (PERSPECTIVE - H * Math.sin(r));
};

/**
 * Shadow the standing flap throws on the clipping (lamp high and in front).
 * Darkest at the flap's edge, fading out `0.38·H·sin θ` further down; gone once
 * the flap leans back past ~111°, so the page is in full light a few frames
 * into the read window.
 */
export const flapShade = (theta: number): {top: number; bottom: number; alpha: number} => {
  const r = (theta * Math.PI) / 180;
  const tail = 0.38 * H * Math.sin(r);
  const top = Math.max(0, flapEdge(theta));
  const bottom = theta <= 90 ? top + tail : Math.max(0, H * Math.cos(r) + tail);
  return {top, bottom, alpha: 0.3 * Math.sin(r)};
};

/*
 * Task cue, written on the kraft before anything opens: the viewer learns
 * there is a home page under the flap and how long they will see it. Dark
 * graphite, not the navy ink, so it stays quieter than the question words and
 * never reads as page copy. It stays on the flap (it is the same paper); the
 * question words are written below it later.
 */
const CUE_SIZE = 32;
const CUE_TOP = 28;
const CUE_INK = "#3B342B";
export const CUE_LEAD = 230; // first stroke this many frames before reveal
const CUE_LINE_FRAMES = [18, 20];
const CUE_LINE_GAP = 4;

export const cueLines = (readFrames: number): string[] => {
  const secs = Math.round((readFrames / FPS) * 10) / 10;
  return [`You get ${secs} seconds`, "to look at the home page."];
};

const WORD_SIZE = 50;
const ROW_X = 64;
const ROW_TOP = [134, 218, 302];
const WRITE_FRAMES = 22;
const LINE_FRAMES = 14;

export const KraftCover: React.FC<{
  frame: number;
  reveal: number;
  cover: number;
  questions: Array<{anchor: string; frame: number}>;
}> = ({frame, reveal, cover, questions}) => {
  const ready = useFontsReady();
  const torn = useMemo(() => tornRectPath(W, H, 23, {fibre: 0.9, wander: 1.6, inset: 2}), []);
  const theta = flapAngle(frame, reveal, cover);
  const rad = (theta * Math.PI) / 180;
  const height = Math.sin(rad); // 0 lying flat (either side), 1 upright
  const back = theta > FLAP_CLEAR; // the camera sees the underside from here on
  const font = `700 ${WORD_SIZE}px ${FONT_HAND}`;
  const cue = cueLines(cover - reveal);
  const cueAt = Math.max(12, reveal - CUE_LEAD);

  const shadow =
    `drop-shadow(0px ${1 + height}px ${1.2 + height}px rgba(45,28,10,${0.32 - 0.14 * height})) ` +
    `drop-shadow(${3 + 7 * height}px ${6 + 14 * height}px ${8 + 12 * height}px rgba(45,28,10,${0.2 - 0.06 * height}))`;

  return (
    <>
      <div style={{position: "absolute", inset: 0, filter: shadow, zIndex: 20, pointerEvents: "none"}}>
        <div
          style={{
            position: "absolute",
            left: COVER_INSET,
            top: COVER_INSET,
            width: W,
            height: H,
            transformOrigin: "50% 0",
            // perspective centred PERSP_DY below the hinge (the camera's view of the clipping)
            transform: `translateY(${PERSP_DY}px) perspective(${PERSPECTIVE}px) translateY(${-PERSP_DY}px) rotateX(${theta}deg)`,
          }}
        >
          <div
            style={{
              position: "absolute",
              inset: 0,
              clipPath: `path('${torn}')`,
              background: back ? "#D3B485" : COLORS.kraft,
            }}
          >
            <Grain id="kraftMottle" seed={9} opacity={back ? 0.2 : 0.32} tone={[110, 74, 36]} freq="0.011" octaves={3} alpha="1.3 0 0 0 -0.45" />
            <Grain id="kraftFibres" seed={5} opacity={0.22} tone={[90, 60, 28]} freq="0.035 0.5" octaves={2} alpha="2.2 0 0 0 -1.05" />
            <Grain id="kraftSpeck" seed={2} opacity={0.3} tone={[80, 55, 25]} />
            {/* light falls off as the flap turns away from the lamp */}
            <div style={{position: "absolute", inset: 0, background: `rgba(40,25,8,${0.22 * height})`}} />
            {back ? null : (
              <div
                style={{
                  position: "absolute",
                  left: W * 0.62,
                  top: -10,
                  width: 2,
                  height: H + 20,
                  rotate: "4deg",
                  background: "linear-gradient(90deg, rgba(70,45,15,0.18), rgba(255,240,210,0.25))",
                }}
              />
            )}
            <SheetLight strength={back ? 0.6 : 1.2} />

            {ready && !back
              ? cue.map((line, i) => {
                  const t0 = cueAt + CUE_LINE_FRAMES.slice(0, i).reduce((n, d) => n + d + CUE_LINE_GAP, 0);
                  const w = interpolate(frame, [t0, t0 + CUE_LINE_FRAMES[i]], [0, 100], {
                    extrapolateLeft: "clamp",
                    extrapolateRight: "clamp",
                  });
                  if (w <= 0) return null;
                  return (
                    <div
                      key={`cue-${i}`}
                      style={{
                        position: "absolute",
                        left: ROW_X - 4,
                        top: CUE_TOP + i * CUE_SIZE * 1.25,
                        fontFamily: FONT_HAND,
                        fontWeight: 700,
                        fontSize: CUE_SIZE,
                        lineHeight: 1.2,
                        color: CUE_INK,
                        opacity: 0.88,
                        whiteSpace: "nowrap",
                        rotate: "-0.8deg",
                        clipPath: `inset(-20% ${100 - w}% -20% -5%)`,
                      }}
                    >
                      {line}
                    </div>
                  );
                })
              : null}

            {ready && !back && frame >= cover
              ? questions.map((q, i) => {
                  if (i >= ROW_TOP.length) return null;
                  const w = interpolate(frame, [q.frame, q.frame + WRITE_FRAMES], [0, 100], {
                    extrapolateLeft: "clamp",
                    extrapolateRight: "clamp",
                  });
                  if (w <= 0) return null;
                  const lineStart = ROW_X + measure(q.anchor, font) + 20;
                  const line = interpolate(frame, [q.frame + WRITE_FRAMES, q.frame + WRITE_FRAMES + LINE_FRAMES], [0, 1], {
                    extrapolateLeft: "clamp",
                    extrapolateRight: "clamp",
                  });
                  return (
                    <React.Fragment key={`${q.anchor}-${i}`}>
                      <div
                        style={{
                          position: "absolute",
                          left: ROW_X,
                          top: ROW_TOP[i],
                          fontFamily: FONT_HAND,
                          fontWeight: 700,
                          fontSize: WORD_SIZE,
                          lineHeight: 1.2,
                          color: COLORS.navy,
                          whiteSpace: "nowrap",
                          rotate: `${[-1.5, 0.8, -0.6][i]}deg`,
                          clipPath: `inset(-20% ${100 - w}% -20% -5%)`,
                        }}
                      >
                        {q.anchor}
                      </div>
                      {line > 0 ? (
                        <svg width={W} height={H} style={{position: "absolute", inset: 0, overflow: "visible"}}>
                          <path
                            d={wobblyLine(lineStart, W - 70, ROW_TOP[i] + WORD_SIZE * 1.02, 31 + i)}
                            fill="none"
                            stroke="#4F4537"
                            strokeOpacity={0.72}
                            strokeWidth={2.6}
                            strokeLinecap="round"
                            pathLength={1}
                            strokeDasharray="1"
                            strokeDashoffset={1 - line}
                          />
                        </svg>
                      ) : null}
                    </React.Fragment>
                  );
                })
              : null}
          </div>
        </div>
      </div>
      {/* hinge tape: holds the flap's top edge to the clipping in every state */}
      <Img
        src={staticFile("paper/tape-cream-long.png")}
        style={{
          position: "absolute",
          left: CLIP.w / 2 - 105,
          top: COVER_INSET - 34,
          width: 210,
          rotate: "-1.5deg",
          zIndex: 21,
          filter: "drop-shadow(0px 1px 1px rgba(40,30,16,0.14))",
        }}
      />
    </>
  );
};
