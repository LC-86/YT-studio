import React, {useMemo} from "react";
import {Img, interpolate, staticFile} from "remotion";
import {measure} from "../fit";
import {useFontsReady} from "../fonts";
import {tornRectPath, wobblyLine} from "../paper";
import {CLIP, COLORS, COVER_INSET, FONT_HAND, FONT_MARKER, FPS} from "../theme";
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
 * (frame, art, no words), kept in the standing flap's shadow so the copy
 * appears and vanishes with the flick of the flap and the light, not on a
 * bare page.
 *   reveal-44 … reveal-30  free edge peels up a few degrees
 *   reveal-30 … reveal-1   turns up over the page, ~0.5 s; the page is
 *                          uncovered from the bottom up, blank and shaded
 *   reveal-1  … reveal     flicks over upright; light back on, copy printed
 *   reveal    … reveal+8   falls onto the desk above the clipping, short settle
 *   cover-30  … cover-1    lifts off the desk back to upright, above the page
 *   cover-1   … cover      tips over; copy gone, shadow sweeps the page
 *   cover     … cover+10   falls onto the page, slap + thump
 */
export const SLAP_DELAY = 10;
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
    if (f <= reveal + 8) {
      return hermite(f, [
        [reveal - 44, 0, 0],
        [reveal - 30, 6, 0.8],
        [reveal - 1, 79, 4.6],
        [reveal, 99, 13],
        [reveal + 8, 180, 8],
      ]);
    }
    return [176, 178, 179.5][f - reveal - 9] ?? 180;
  }
  if (f <= cover + SLAP_DELAY) {
    return hermite(f, [
      [cover - 30, 180, 0],
      [cover - 1, 90, -6],
      [cover, 76, -13],
      [cover + SLAP_DELAY, 0, -12],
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
 * Darkest at the flap's edge and fading further down. While the flap leans
 * over the page (below ~88°) it blocks most of the lamp, so the shadow is
 * deeper and longer; past upright it shrinks fast and is off the copy by
 * ~100°, so the page is in full light on the reveal frame.
 */
export const flapShade = (theta: number): {top: number; bottom: number; alpha: number} => {
  const r = (theta * Math.PI) / 180;
  const u = Math.min(1, Math.max(0, (88 - theta) / 14));
  const k = u * u * (3 - 2 * u); // 0 at >= 88°, 1 at <= 74°
  const tail = (0.38 + 0.17 * k) * H * Math.sin(r);
  const top = Math.max(0, flapEdge(theta));
  const bottom = theta <= 90 ? top + tail : Math.max(0, H * Math.cos(r) + tail);
  return {top, bottom, alpha: (0.3 + 0.14 * k) * Math.sin(r)};
};

/*
 * One focus before the reveal: the kraft itself carries the story.
 *   0 …               the episode's investigation note (input setupNote), e.g.
 *                     "TO INVESTIGATE / Distraction?"
 *   reveal-185 … -173 the note is rubbed out
 *   reveal-171 … -146 the rule is written in its place: "Look for 5 seconds, /
 *                     then recall." Short enough to take in at a glance next
 *                     to the running caption; left alone until the flap moves.
 *   cover+12 … +22    after the flap lands back, the rule is rubbed out so the
 *                     question words get a clean sheet
 * Dark graphite and rust, never the navy page ink, so the verifier and the
 * viewer never take them for page copy. Without a note the rule is written
 * at reveal-230.
 *
 * Shorter inputs (the master accepts reveal >= 150 and a first question from
 * cover+1) adapt instead of failing:
 *   - not enough setup for the note to be read and rubbed out (reveal-185 <
 *     NOTE_MIN, or reveal-230 < 12 without a note): the note is skipped and the
 *     rule is already on the kraft from frame 0, still >= 106 frames before the
 *     flap moves;
 *   - first question before the visible wipe would be done (cover+24): the rule
 *     comes off while the flap lies open with its face down, so the flap lands
 *     back clean; question words start writing once the flap has landed.
 */
const INK = "#3B342B";
const KICKER_INK = "#8A3B22";
const NOTE_ERASE: [number, number] = [185, 173]; // frames before reveal
const RULE_LEAD = 171; // first stroke of the rule, frames before reveal (with a note)
const RULE_LEAD_ALONE = 230; // same, when there is no note
const RULE_LINE_FRAMES = [14, 10];
const RULE_ERASE: [number, number] = [2, 12]; // frames after the flap lands back
const RULE_SIZE = 46;
const NOTE_MIN = 60; // frames the note must be on screen before it is rubbed out
const QUESTION_CLEAR = 24; // first question at or after cover+24: visible wipe, else wiped while face down

export const ruleLines = (readFrames: number): string[] => {
  const secs = Math.round((readFrames / FPS) * 10) / 10;
  return [`Look for ${secs} seconds,`, "then recall."];
};

const clamp01 = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

/** Handwriting on the kraft: written left to right by `write`, rubbed out left to right by `erase` (0…1). */
const Scrawl: React.FC<{
  top: number;
  write: number;
  erase: number;
  rotate: number;
  style: React.CSSProperties;
  children: React.ReactNode;
}> = ({top, write, erase, rotate, style, children}) => {
  if (write <= 0 || erase >= 1) return null;
  const a = erase * 112 - 12;
  const mask = erase > 0 ? `linear-gradient(90deg, transparent ${a}%, #000 ${a + 12}%)` : undefined;
  return (
    <div style={{position: "absolute", left: 0, top, width: W, display: "flex", justifyContent: "center"}}>
      <div style={{position: "relative", rotate: `${rotate}deg`}}>
        {erase > 0 ? (
          <div
            style={{
              position: "absolute",
              left: "-2%",
              top: "18%",
              width: `${erase * 104}%`,
              height: "64%",
              borderRadius: 30,
              background: "rgb(70,56,40)",
              filter: "blur(9px)",
              opacity: 0.16 * Math.sin(Math.PI * erase),
            }}
          />
        ) : null}
        <div
          style={{
            whiteSpace: "nowrap",
            clipPath: `inset(-20% ${100 - write * 100}% -20% -5%)`,
            WebkitMaskImage: mask,
            maskImage: mask,
            ...style,
          }}
        >
          {children}
        </div>
      </div>
    </div>
  );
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
  note: {kicker: string; text: string} | null;
}> = ({frame, reveal, cover, questions, note}) => {
  const ready = useFontsReady();
  const torn = useMemo(() => tornRectPath(W, H, 23, {fibre: 0.9, wander: 1.6, inset: 2}), []);
  const theta = flapAngle(frame, reveal, cover);
  const rad = (theta * Math.PI) / 180;
  const height = Math.sin(rad); // 0 lying flat (either side), 1 upright
  const back = theta > FLAP_CLEAR; // the camera sees the underside from here on
  const font = `700 ${WORD_SIZE}px ${FONT_HAND}`;
  const rule = ruleLines(cover - reveal);
  const fullSetup = note ? reveal - NOTE_ERASE[0] >= NOTE_MIN : reveal - RULE_LEAD_ALONE >= 12;
  const showNote = note !== null && fullSetup;
  const ruleAt = !fullSetup ? -Infinity : note ? reveal - RULE_LEAD : reveal - RULE_LEAD_ALONE;
  const noteErase = interpolate(frame, [reveal - NOTE_ERASE[0], reveal - NOTE_ERASE[1]], [0, 1], clamp01);
  const landed = cover + SLAP_DELAY;
  const earlyQuestion = questions.length > 0 && questions[0].frame < cover + QUESTION_CLEAR;
  const ruleErase = earlyQuestion
    ? frame >= cover
      ? 1 // rubbed out while the flap lay open, face down
      : 0
    : interpolate(frame, [landed + RULE_ERASE[0], landed + RULE_ERASE[1]], [0, 1], clamp01);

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

            {ready && !back && note && showNote ? (
              <>
                <Scrawl
                  top={128}
                  write={1}
                  erase={noteErase}
                  rotate={-1.2}
                  style={{fontFamily: FONT_MARKER, fontSize: 21, letterSpacing: "0.05em", textTransform: "uppercase", color: KICKER_INK, opacity: 0.9}}
                >
                  {note.kicker}
                </Scrawl>
                <Scrawl
                  top={156}
                  write={1}
                  erase={noteErase}
                  rotate={-1.2}
                  style={{fontFamily: FONT_HAND, fontWeight: 700, fontSize: 58, lineHeight: 1.2, color: INK, opacity: 0.9}}
                >
                  {note.text}
                </Scrawl>
              </>
            ) : null}
            {ready && !back
              ? rule.map((line, i) => {
                  const t0 = ruleAt + (i === 0 ? 0 : RULE_LINE_FRAMES[0] + 2);
                  const write = Number.isFinite(t0) ? interpolate(frame, [t0, t0 + RULE_LINE_FRAMES[i]], [0, 1], clamp01) : 1;
                  return (
                    <Scrawl
                      key={`rule-${i}`}
                      top={132 + i * RULE_SIZE * 1.25}
                      write={write}
                      erase={ruleErase}
                      rotate={-0.8}
                      style={{fontFamily: FONT_HAND, fontWeight: 700, fontSize: RULE_SIZE, lineHeight: 1.2, color: INK, opacity: 0.9}}
                    >
                      {line}
                    </Scrawl>
                  );
                })
              : null}

            {ready && !back && frame >= cover
              ? questions.map((q, i) => {
                  if (i >= ROW_TOP.length) return null;
                  const at = Math.max(q.frame, landed); // never on a flap still in the air
                  const w = interpolate(frame, [at, at + WRITE_FRAMES], [0, 100], {
                    extrapolateLeft: "clamp",
                    extrapolateRight: "clamp",
                  });
                  if (w <= 0) return null;
                  const lineStart = ROW_X + measure(q.anchor, font) + 20;
                  const line = interpolate(frame, [at + WRITE_FRAMES, at + WRITE_FRAMES + LINE_FRAMES], [0, 1], {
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
