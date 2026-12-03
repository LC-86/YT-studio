import React, {useMemo} from "react";
import {AbsoluteFill, Audio, Easing, Img, Sequence, interpolate, staticFile, useCurrentFrame} from "remotion";
import {sourceToFrame, validateInput, type Anchors, type RecallInput} from "./input";
import {Captions} from "./parts/Captions";
import {Clipping} from "./parts/Clipping";
import {KraftCover} from "./parts/KraftCover";
import {PencilLabel, StickyNote, Stopwatch, Zig, type ZigBeat} from "./parts/Props";
import {CLIP, COLORS, HEIGHT, WIDTH} from "./theme";

/*
 * Channel master "homepage clipping": reveal → read 5 s → cover → ask three.
 *
 * Beats are derived from the input anchors only:
 *   setup      0 … reveal-150   wide: clipping under kraft, Zig + optional sticky
 *   push-in    reveal-150 … reveal-16   camera eases onto the clipping, Zig turns to it
 *   grab       reveal-12 … reveal-1     kraft lifts (shadow grows), nothing readable yet
 *   READ       reveal … cover-1         exactly readFrames frames; only the stopwatch moves
 *   cover      cover                    kraft already down (slap + thump)
 *   ask        each question onset      anchor word written on the kraft, caption carries the sentence
 */

type Cam = {x: number; y: number; s: number};
// Framings (canvas px). The sticky lives left of x≈1070, so only SETUP sees it;
// READ keeps Zig whole and still at the left, clear of the clipping.
const SETUP_A: Cam = {x: 1540, y: 682, s: 0.88};
const SETUP_B: Cam = {x: 1552, y: 680, s: 0.895};
const READ_A: Cam = {x: 1696, y: 730, s: 1.04};
const READ_B: Cam = {x: 1692, y: 727, s: 1.07};
const ASK: Cam = {x: 1690, y: 732, s: 1.06};

const camAt = (f: number, a: Anchors): Cam => {
  const keys: Array<[number, Cam, "inout" | "linear"]> = [
    [0, SETUP_A, "linear"],
    [a.reveal - 150, SETUP_B, "linear"],
    [a.reveal - 16, READ_A, "inout"],
    [a.cover, READ_B, "inout"],
    [a.questions[0] - 30, READ_B, "linear"],
    [a.questions[0] + 70, ASK, "inout"],
    [a.duration, {...ASK, s: ASK.s + 0.012}, "linear"],
  ];
  for (let i = 0; i < keys.length - 1; i++) {
    const [f0, c0] = keys[i];
    const [f1, c1, ease] = keys[i + 1];
    if (f <= f1) {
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

const zigAt = (f: number, a: Anchors): ZigBeat => {
  if (f < a.setupLine) return {pose: "idle", mode: "pingpong", local: f, facing: 1};
  if (f < a.reveal - 150) return {pose: "present", mode: "pingpong", local: f - a.setupLine, facing: -1};
  if (f < a.reveal - 12) return {pose: "point", mode: "pingpong", local: f - (a.reveal - 150), facing: 1};
  if (f < a.reveal) return {pose: "push", mode: "hold", local: 0, facing: 1, hold: 276};
  // Read window: one held frame, arms down, clear of the clipping.
  if (f < a.cover) return {pose: "idle", mode: "hold", local: 0, facing: 1, hold: 1112};
  if (f < a.cover + 40) return {pose: "push", mode: "once", local: (f - a.cover) * 0.6 + 4, facing: 1};
  return {pose: "think", mode: "hold", local: 0, facing: 1, hold: 585};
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
  // Slap: a few px of camera shake right after the cover lands.
  const k = frame - cover;
  const shake = k >= 0 && k < 10 ? Math.sin(k * 2.4) * 3 * (1 - k / 10) : 0;
  const tx = WIDTH / 2 - cam.x * cam.s;
  const ty = HEIGHT / 2 - cam.y * cam.s + shake;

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

        {input.setupNote ? <StickyNote kicker={input.setupNote.kicker} text={input.setupNote.text} /> : null}
        {page.label ? <PencilLabel text={page.label} left={CLIP.cx - CLIP.w / 2 + 14} top={CLIP.cy - CLIP.h / 2 - 40} /> : null}
        <Stopwatch progress={readProgress} />

        <Clipping page={page} showPrint={showPrint}>
          <KraftCover frame={frame} reveal={reveal} cover={cover} questions={questions} />
        </Clipping>

        <Zig beat={zigAt(frame, anchors)} />
      </div>

      <Captions input={input} frame={frame} />

      <Audio src={staticFile(input.audio.file)} />
      <Sequence from={reveal - 9} layout="none">
        <Audio src={staticFile("sfx/whoosh.wav")} volume={0.3} />
      </Sequence>
      <Sequence from={cover} layout="none">
        <Audio src={staticFile("sfx/thump.wav")} volume={0.5} />
      </Sequence>
    </AbsoluteFill>
  );
};
