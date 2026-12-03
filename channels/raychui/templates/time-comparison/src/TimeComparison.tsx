import React, {useMemo} from "react";
import {AbsoluteFill, Audio, Easing, Img, Sequence, interpolate, staticFile, useCurrentFrame} from "remotion";
import {measure} from "./fit";
import {useFontsReady} from "./fonts";
import {makeAxis, validate, STAMP_TEXT, type ComparisonInput, type Timeline} from "./input";
import {makeLayout} from "./layout";
import {Captions} from "./parts/Captions";
import {Compare} from "./parts/Compare";
import {Intro, introGeom} from "./parts/Intro";
import {COLORS, COMPARE_Y, FONT_HAND, FONT_MARKER, FPS, HEIGHT, RULER, WIDTH} from "./theme";

/*
 * Channel master "time comparison" (from the accepted P31 revision).
 *   intro    0 … tilt      title first, optional lead card on its trigger, Zig quiet
 *   tilt     first-1.9 … first-0.9   camera moves down one sheet; intro leaves the frame,
 *                                    the ruler and its index line land (focus before any number)
 *   numbers  each item.at  pole + card with the whole value pop in on the spoken number
 *   method   method.at … end   dashed exploring path + handwritten label; ghost ring on an empty target
 *   hold     voice end …   silent END HOLD so the last number is readable >= 3 s
 * Without room for an intro (first number < 2.9 s) the camera starts on the ruler.
 */

const camY = (t: number, tl: Timeline): number => {
  const down = COMPARE_Y + HEIGHT / 2;
  if (!tl.tilt) return down;
  return interpolate(t, tl.tilt, [HEIGHT / 2, down], {easing: Easing.inOut(Easing.cubic), extrapolateLeft: "clamp", extrapolateRight: "clamp"});
};

const sfxCues = (input: ComparisonInput, tl: Timeline): Array<{file: string; at: number; volume: number}> => {
  const cues = input.items.flatMap((it, i) =>
    i === tl.keyIndex
      ? [
          {file: "sfx/thump.wav", at: it.at, volume: 0.48},
          {file: "sfx/pop-hi.wav", at: it.at + 0.06, volume: 0.3},
        ]
      : [{file: "sfx/thump.wav", at: it.at, volume: 0.42}],
  );
  cues.push({file: "sfx/thump.wav", at: tl.evidenceAt, volume: 0.32});
  cues.push({file: "sfx/whoosh.wav", at: tl.method[0], volume: 0.16});
  if (tl.tilt) cues.push({file: "sfx/whoosh.wav", at: tl.tilt[0] + 0.05, volume: 0.16});
  if (input.lead) cues.push({file: "sfx/pop.wav", at: input.lead.at, volume: 0.22});
  if (input.outro) cues.push({file: "sfx/pop-hi.wav", at: input.outro.at, volume: 0.24});
  return cues;
};

/** Index line vs outro on the same row: fail loudly instead of overlapping. */
const checkIndexRow = (input: ComparisonInput, caption: string) => {
  if (!input.outro) return;
  const stamp = measure(STAMP_TEXT[input.evidence.kind], `400 27px ${FONT_MARKER}`) + 40;
  const left = 90 + stamp + 16 + measure(caption, `700 25px ${FONT_HAND}`);
  const outro = measure(input.outro.text, `700 29px ${FONT_HAND}`);
  if (left + 30 > RULER.x1 - outro) throw new Error(`outro.text ("${input.outro.text}") does not fit beside the index line; shorten it or the title/quantity`);
};

export const TimeComparison: React.FC<ComparisonInput> = (input) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const ready = useFontsReady();
  const tl = useMemo(() => validate(input), [input]);
  const axis = useMemo(() => makeAxis(input), [input]);
  const geo = useMemo(() => {
    if (!ready) return null;
    const caption = input.evidence.source ? `${axis.caption} · ${input.evidence.source}` : axis.caption;
    checkIndexRow(input, caption);
    return {layout: makeLayout(input, axis, tl.keyIndex), intro: introGeom(input)};
  }, [ready, input, axis, tl]);

  const ty = HEIGHT / 2 - camY(t, tl);
  return (
    <AbsoluteFill style={{backgroundColor: COLORS.paper, overflow: "hidden"}}>
      <div style={{position: "absolute", left: 0, top: 0, width: WIDTH, height: COMPARE_Y + HEIGHT, transform: `translateY(${ty}px)`}}>
        <Img src={staticFile("paper/lab-notes-canvas.png")} style={{position: "absolute", left: -960, top: -300, width: 3200, height: 1800}} />
        {geo ? (
          <>
            {tl.tilt ? <Intro input={input} geom={geo.intro} t={t} /> : null}
            <div style={{position: "absolute", left: 0, top: COMPARE_Y, width: WIDTH, height: HEIGHT}}>
              <Compare input={input} tl={tl} axis={axis} layout={geo.layout} t={t} />
            </div>
          </>
        ) : null}
      </div>
      {ready ? <Captions input={input} voiceEnd={tl.voiceEnd} t={t} /> : null}
      {/* build.mjs sets voiceInPicture=false and muxes the clip at unity gain afterwards */}
      {input.voiceInPicture === false ? null : <Audio src={staticFile("audio/voice.wav")} />}
      {sfxCues(input, tl).map((c, i) => (
        <Sequence key={i} from={Math.round(c.at * FPS)} layout="none">
          <Audio src={staticFile(c.file)} volume={c.volume} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
