import React, {useMemo} from "react";
import {Easing, Img, interpolate, staticFile} from "remotion";
import {measure} from "../fit";
import {useFontsReady} from "../fonts";
import {tornRectPath, wobblyLine} from "../paper";
import {CLIP, COLORS, COVER_INSET, FONT_HAND} from "../theme";
import {Grain, SheetLight} from "./Paper";

const W = CLIP.w - 2 * COVER_INSET;
const H = CLIP.h - 2 * COVER_INSET;
const PERSPECTIVE = 3000;

/*
 * The kraft is a flap taped along its top edge. It flips up over the hinge
 * and lies on the desk above the clipping, then flips back down. Every frame
 * of that motion is continuous; nothing jumps.
 *
 * With the perspective centred on the hinge, any angle >= 90° projects
 * entirely above the hinge, so from reveal-3 to cover-1 the page is clear.
 * The printed copy is only mounted on [reveal, cover); while the flap moves
 * over the page outside that window the page shows a blank skeleton.
 *   reveal-40 … reveal-20  free edge peels up a few degrees
 *   reveal-20 … reveal-3   lifts to upright, accelerating
 *   reveal-3  … reveal+1   falls over onto the desk (>= 90° by reveal-3)
 *   reveal+1  … reveal+5   tiny settle, still >= 170°
 *   cover-16  … cover-1    rises from the desk back to upright, above the page
 *   cover     … cover+4    falls onto the page; the page is already blank
 *   cover+4                slap (thump), short settle
 */
export const SLAP_DELAY = 4;

export const flapAngle = (f: number, reveal: number, cover: number): number => {
  const c = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
  if (f < reveal - 40) return 0;
  if (f < reveal - 20) return interpolate(f, [reveal - 40, reveal - 20], [0, 5], {...c, easing: Easing.out(Easing.quad)});
  if (f < reveal - 3) return interpolate(f, [reveal - 20, reveal - 3], [5, 90], {...c, easing: Easing.in(Easing.cubic)});
  if (f <= reveal + 1) return interpolate(f, [reveal - 3, reveal + 1], [90, 180], c);
  if (f < reveal + 5) return [174, 176, 178][f - reveal - 2] ?? 180;
  if (f < cover - 16) return 180;
  if (f < cover) return interpolate(f, [cover - 16, cover - 1], [180, 98], {...c, easing: Easing.inOut(Easing.sin)});
  if (f <= cover + SLAP_DELAY) return interpolate(f, [cover - 1, cover + SLAP_DELAY], [98, 0], {...c, easing: Easing.in(Easing.quad)});
  return [3, 1][f - cover - SLAP_DELAY - 1] ?? 0;
};

const WORD_SIZE = 54;
const ROW_X = 64;
const ROW_TOP = [74, 178, 282];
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
  const back = theta > 90;
  const font = `700 ${WORD_SIZE}px ${FONT_HAND}`;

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
            transform: `perspective(${PERSPECTIVE}px) rotateX(${theta}deg)`,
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
