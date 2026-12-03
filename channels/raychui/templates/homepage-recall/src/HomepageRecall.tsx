import React, {useMemo} from "react";
import {AbsoluteFill, Audio, Easing, Img, Sequence, interpolate, staticFile, useCurrentFrame} from "remotion";
import {sourceToFrame, validateInput, type Anchors, type RecallInput} from "./input";
import {Captions} from "./parts/Captions";
import {Clipping} from "./parts/Clipping";
import {KraftCover, SLAP_DELAY, flapAngle} from "./parts/KraftCover";
import {PencilLabel, Stopwatch, Zig} from "./parts/Props";
import poses from "./poses.json";
import {CLIP, COLORS, HEIGHT, WIDTH} from "./theme";

/*
 * Channel master "homepage clipping": reveal → read 5 s → cover → ask three.
 *
 * Beats are derived from the input anchors only:
 *   setup      0 … reveal-150   clipping under kraft, Zig pointing at it; the kraft
 *                               carries the investigation note (setupNote)
 *   rule       reveal-185 … -146  note rubbed out, "Look for 5 seconds, / then recall."
 *                               written in its place, then left alone to be read
 *   push-in    reveal-150 … reveal-48   camera eases onto the clipping and settles
 *   gesture    reveal-48 … reveal-22    Zig: point → present, leading the flap
 *   flip open  reveal-44 … reveal+11    taped kraft flap peels, turns up over the page
 *                                       (~0.5 s, page still blank), passes upright on the
 *                                       reveal frame and falls onto the desk above the clipping
 *   READ       reveal … cover-1         exactly readFrames frames; only the stopwatch moves,
 *                                       plus the flap lifting off the desk in the last 0.5 s
 *   flip shut  cover … cover+11         flap falls onto the page; from cover on the page is
 *                                       blank, slap + thump at cover+11
 *   wipe       cover+12 … cover+22      the rule is rubbed off the landed flap
 *   ask        each question onset      anchor word written on the clean kraft,
 *                                       caption carries the sentence
 */

type Cam = {x: number; y: number; s: number};
// Framings (canvas px). SETUP centres the kraft with Zig beside it, nothing
// else on the desk. READ keeps Zig whole and still at the left and sits low
// enough that only a narrow strip of the opened flap shows above the tapes.
const SETUP_A: Cam = {x: 1620, y: 690, s: 0.9};
const SETUP_B: Cam = {x: 1628, y: 692, s: 0.915};
const READ_A: Cam = {x: 1680, y: 760, s: 1.07};
const READ_B: Cam = {x: 1678, y: 757, s: 1.09};
const ASK: Cam = {x: 1690, y: 732, s: 1.06};

const camAt = (f: number, a: Anchors): Cam => {
  const keys: Array<[number, Cam, "inout" | "linear"]> = [
    [0, SETUP_A, "linear"],
    [a.reveal - 150, SETUP_B, "linear"],
    [a.reveal - 48, READ_A, "inout"],
    [a.cover, READ_B, "inout"],
    [a.questions[0] - 30, READ_B, "linear"],
    [a.questions[0] + 70, ASK, "inout"],
    [a.duration, {...ASK, s: ASK.s + 0.012}, "linear"],
  ];
  // Short inputs (reveal at 150, first question right after the cover) make
  // neighbouring keys meet or cross; keep them in order and cut on a zero-length step.
  for (let i = 1; i < keys.length; i++) keys[i][0] = Math.max(keys[i][0], keys[i - 1][0]);
  for (let i = 0; i < keys.length - 1; i++) {
    const [f0, c0] = keys[i];
    const [f1, c1, ease] = keys[i + 1];
    if (f <= f1) {
      if (f1 <= f0) return c1;
      const u = interpolate(f, [f0, f1], [0, 1], {
        easing: ease === "inout" ? Easing.inOut(Easing.cubic) : (x) => x,
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
      return {x: c0.x + (c1.x - c0.x) * u, y: c0.y + (c1.y - c0.y) * u, s: c0.s + (c1.s - c0.s) * u};
    }
  }
  return keys[keys.length - 1][1];
};

/*
 * Zig stays on his spot outside the page. Two moves only, both played from
 * contiguous v11 frames: point → present as the flap opens, present → think
 * after it closes. Everything else is a held frame (no idle blinks).
 */
const run = (f: number, f0: number, [a, b]: number[], framesPerSprite: number): number => {
  const k = Math.floor((f - f0) / framesPerSprite);
  const n = Math.abs(b - a);
  return a + Math.sign(b - a) * Math.min(n, Math.max(0, k));
};

const zigAt = (f: number, a: Anchors): number => {
  if (f < a.reveal - 48) return poses.point;
  if (f < a.reveal - 22) return run(f, a.reveal - 48, poses.pointToPresent, 2);
  const thinkAt = a.cover + SLAP_DELAY + 14; // after the rule is wiped
  if (f < thinkAt) return poses.present;
  return run(f, thinkAt, poses.presentToThink, 2);
};

export const HomepageRecall: React.FC<RecallInput> = (input) => {
  const frame = useCurrentFrame();
  const anchors = useMemo(() => validateInput(input), [input]);
  const {reveal, cover} = anchors;
  const questions = useMemo(
    () => input.questions.map((q) => ({anchor: q.anchor, frame: Math.round(sourceToFrame(input, q.at))})),
    [input],
  );

  const cam = camAt(frame, anchors);
  const tx = WIDTH / 2 - cam.x * cam.s;
  const ty = HEIGHT / 2 - cam.y * cam.s;

  const showPrint = frame >= reveal && frame < cover;
  const readProgress = interpolate(frame, [reveal, cover], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const page = input.page;

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.paper, overflow: "hidden"}}>
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          width: 3200,
          height: 1800,
          transform: `translate(${tx}px, ${ty}px) scale(${cam.s})`,
          transformOrigin: "0 0",
        }}
      >
        <Img src={staticFile("paper/lab-notes-canvas.png")} style={{position: "absolute", left: 0, top: 0, width: 3200, height: 1800}} />

        {page.label ? <PencilLabel text={page.label} left={CLIP.cx - CLIP.w / 2 + 16} top={CLIP.cy + CLIP.h / 2 + 6} /> : null}
        <Stopwatch progress={readProgress} />

        <Clipping page={page} showPrint={showPrint} theta={flapAngle(frame, reveal, cover)}>
          <KraftCover frame={frame} reveal={reveal} cover={cover} questions={questions} note={input.setupNote} />
        </Clipping>

        <Zig sprite={zigAt(frame, anchors)} />
      </div>

      <Captions input={input} frame={frame} />

      <Audio src={staticFile(input.audio.file)} />
      <Sequence from={reveal - 22} layout="none">
        <Audio src={staticFile("sfx/whoosh.wav")} volume={0.3} />
      </Sequence>
      <Sequence from={cover + SLAP_DELAY} layout="none">
        <Audio src={staticFile("sfx/thump.wav")} volume={0.5} />
      </Sequence>
    </AbsoluteFill>
  );
};
