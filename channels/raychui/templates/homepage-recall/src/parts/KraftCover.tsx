import React, {useMemo} from "react";
import {Easing, interpolate} from "remotion";
import {measure} from "../fit";
import {useFontsReady} from "../fonts";
import {tornRectPath, wobblyLine} from "../paper";
import {CLIP, COLORS, COVER_INSET, FONT_HAND} from "../theme";
import {Grain, SheetLight} from "./Paper";

const W = CLIP.w - 2 * COVER_INSET;
const H = CLIP.h - 2 * COVER_INSET;

// Exit / entry paths, in px, one entry per frame. The first exit frame and the
// last entry frame already clear the clipping completely (right edge < 0).
const EXIT = [-820, -1150, -1500];
const ENTRY = [-1500, -1150, -820];
const SETTLE = [3, -2, 1, 0];

export type CoverState = {visible: boolean; dx: number; lift: number; rot: number; blur: number};

/**
 * Kraft cover choreography around the locked read window [reveal, cover).
 * Before: lies on the page (anticipation lift in the last 12 frames).
 * reveal: already yanked clear. cover: already slapped back down.
 */
export const coverState = (f: number, reveal: number, cover: number): CoverState => {
  if (f < reveal - 12) return {visible: true, dx: 0, lift: 0, rot: 0, blur: 0};
  if (f < reveal) {
    const u = interpolate(f, [reveal - 12, reveal - 1], [0, 1], {
      easing: Easing.out(Easing.quad),
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    return {visible: true, dx: -4 * u, lift: u, rot: -0.5 * u, blur: 0};
  }
  if (f < reveal + EXIT.length) return {visible: true, dx: EXIT[f - reveal], lift: 1, rot: -2, blur: 1.6};
  if (f < cover - ENTRY.length) return {visible: false, dx: 0, lift: 0, rot: 0, blur: 0};
  if (f < cover) return {visible: true, dx: ENTRY[f - (cover - ENTRY.length)], lift: 0.8, rot: -1.5, blur: 1.6};
  return {visible: true, dx: SETTLE[Math.min(f - cover, SETTLE.length - 1)], lift: 0, rot: 0, blur: 0};
};

const shadowFor = (lift: number) => {
  const near = `drop-shadow(0px ${1 + lift}px ${1.2 + lift}px rgba(45,28,10,${0.34 - 0.12 * lift}))`;
  const far = `drop-shadow(${3 + 6 * lift}px ${6 + 10 * lift}px ${8 + 10 * lift}px rgba(45,28,10,${0.22 - 0.04 * lift}))`;
  return `${near} ${far}`;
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
  const s = coverState(frame, reveal, cover);
  if (!s.visible) return null;

  const font = `700 ${WORD_SIZE}px ${FONT_HAND}`;
  return (
    <div
      style={{
        position: "absolute",
        left: COVER_INSET,
        top: COVER_INSET,
        width: W,
        height: H,
        transform: `translateX(${s.dx}px) rotate(${s.rot}deg) scale(${1 + 0.012 * s.lift})`,
        filter: `${shadowFor(s.lift)}${s.blur ? ` blur(${s.blur}px)` : ""}`,
        zIndex: 20,
      }}
    >
      <div style={{position: "absolute", inset: 0, clipPath: `path('${torn}')`, background: COLORS.kraft}}>
        <Grain id="kraftMottle" seed={9} opacity={0.32} tone={[110, 74, 36]} freq="0.011" octaves={3} alpha="1.3 0 0 0 -0.45" />
        <Grain id="kraftFibres" seed={5} opacity={0.22} tone={[90, 60, 28]} freq="0.035 0.5" octaves={2} alpha="2.2 0 0 0 -1.05" />
        <Grain id="kraftSpeck" seed={2} opacity={0.3} tone={[80, 55, 25]} />
        {/* old fold, slightly lighter on one side */}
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
        <SheetLight strength={1.2} />

        {ready && frame >= cover
          ? questions.map((q, i) => {
              if (i >= ROW_TOP.length) return null;
              const w = interpolate(frame, [q.frame, q.frame + WRITE_FRAMES], [0, 100], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              });
              if (w <= 0) return null;
              const wordW = measure(q.anchor, font);
              const lineStart = ROW_X + wordW + 20;
              const lineEnd = W - 70;
              const line = interpolate(
                frame,
                [q.frame + WRITE_FRAMES, q.frame + WRITE_FRAMES + LINE_FRAMES],
                [0, 1],
                {extrapolateLeft: "clamp", extrapolateRight: "clamp"},
              );
              const baseline = ROW_TOP[i] + WORD_SIZE * 1.02;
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
                    <svg
                      width={W}
                      height={H}
                      style={{position: "absolute", inset: 0, overflow: "visible", pointerEvents: "none"}}
                    >
                      <path
                        d={wobblyLine(lineStart, lineEnd, baseline, 31 + i)}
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
  );
};
