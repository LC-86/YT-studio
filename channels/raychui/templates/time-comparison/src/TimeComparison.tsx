import React, {useMemo} from "react";
import {AbsoluteFill, Audio, Easing, Img, Sequence, interpolate, staticFile, useCurrentFrame} from "remotion";
import {measure} from "./fit";
import {useFontsReady} from "./fonts";
import {validate, type ComparisonInput, type Timeline} from "./input";
import {makeLayout} from "./layout";
import {Captions} from "./parts/Captions";
import {Compare} from "./parts/Compare";
import {EvidenceTraveller, RecapZone, TitleZone, introGeom} from "./parts/Intro";
import {ZigActor, zigPlan} from "./parts/Zig";
import {COLORS, COMPARE_Y, FONT_HAND, FONT_MARKER, FPS, HEIGHT, RECAP_X, RULER, WIDTH, ZIG} from "./theme";

/*
 * Channel master "time comparison" (from the accepted P31 revision).
 *   recap    0 … until            optional callback to the section being closed (stickies, FILED)
 *   pan      until … until+1.2    camera slides to the title; both zones share the frame mid-pan
 *   title    … tilt               title first (Zig writes it in when it opens the segment); optional
 *                                  lead card he points at; early evidence stamp beside it
 *   tilt     first-2.0 … first-1.0   camera moves down; Zig keeps his screen spot while the sheet scrolls,
 *                                    the ruler draws as the title leaves and he points along it
 *   (Zig: parts/Zig.tsx — points at later values, thinks through the method, pen on the key card)
 *   numbers  each item.at          taped flag with label + value + unit pops in on the spoken number
 *   method   method.at … end       dashed exploring path + handwritten label; ghost ring on an empty target
 *   outro    outro.at              taped sticky note under the ruler's end
 *   hold     voice end …           silent END HOLD so the last number is readable >= 3 s
 * Without room for an intro (first number < 3 s) the camera starts on the ruler.
 */

type Cam = {x: number; y: number};
const ease = Easing.inOut(Easing.cubic);
const TITLE_CAM: Cam = {x: WIDTH / 2, y: HEIGHT / 2};
const RECAP_CAM: Cam = {x: RECAP_X + 560, y: HEIGHT / 2};
const COMPARE_CAM: Cam = {x: WIDTH / 2, y: COMPARE_Y + HEIGHT / 2};

const downAt = (t: number, tl: Timeline): number =>
  tl.tilt ? interpolate(t, tl.tilt, [0, 1], {easing: ease, extrapolateLeft: "clamp", extrapolateRight: "clamp"}) : 1;

const camAt = (t: number, tl: Timeline): Cam => {
  if (!tl.tilt) return COMPARE_CAM;
  const down = downAt(t, tl);
  const across = tl.pan ? interpolate(t, tl.pan, [0, 1], {easing: ease, extrapolateLeft: "clamp", extrapolateRight: "clamp"}) : 1;
  return {
    x: RECAP_CAM.x + (TITLE_CAM.x - RECAP_CAM.x) * (tl.pan ? across : 1) + (COMPARE_CAM.x - TITLE_CAM.x) * down,
    y: TITLE_CAM.y + (COMPARE_CAM.y - TITLE_CAM.y) * down,
  };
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
  if (tl.pan) cues.push({file: "sfx/whoosh.wav", at: tl.pan[0] + 0.05, volume: 0.2});
  if (input.recap?.filedAt !== undefined && tl.pan) cues.push({file: "sfx/thump.wav", at: input.recap.filedAt, volume: 0.42});
  if (input.lead && tl.tilt) cues.push({file: "sfx/pop.wav", at: input.lead.at, volume: 0.22});
  if (input.outro) cues.push({file: "sfx/thump.wav", at: input.outro.at, volume: 0.36});
  return cues;
};

const checkRecap = (input: ComparisonInput) => {
  const r = input.recap;
  if (!r) return;
  const w = 150 + measure(r.stamp.toUpperCase(), `400 50px ${FONT_MARKER}`) + 42 + measure(r.line, `700 40px ${FONT_HAND}`);
  if (w > 1180) throw new Error(`recap.stamp + recap.line are too long ("${r.stamp}" / "${r.line}"); shorten them`);
  r.notes.forEach((n, i) => {
    if (measure(n.title, `700 25px ${FONT_HAND}`) > 210 * 2 || measure(n.text, `700 23px ${FONT_HAND}`) > 190 * 2) {
      throw new Error(`recap.notes[${i}] is too long for a sticky; keep title and text to a few words`);
    }
  });
};

export const TimeComparison: React.FC<ComparisonInput> = (input) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const ready = useFontsReady();
  const tl = useMemo(() => validate(input), [input]);
  const geo = useMemo(() => {
    if (!ready) return null;
    checkRecap(input);
    const layout = makeLayout(input, tl.keyIndex);
    const intro = introGeom(input, tl, layout.zig);
    return {layout, intro, plan: zigPlan(input, tl, intro.write)};
  }, [ready, input, tl]);

  const cam = camAt(t, tl);
  return (
    <AbsoluteFill style={{backgroundColor: COLORS.paper, overflow: "hidden"}}>
      <div style={{position: "absolute", left: 0, top: 0, width: RECAP_X + WIDTH, height: COMPARE_Y + HEIGHT, transform: `translate(${WIDTH / 2 - cam.x}px, ${HEIGHT / 2 - cam.y}px)`}}>
        <Img src={staticFile("paper/lab-notes-canvas.png")} style={{position: "absolute", left: -400, top: -300, width: 3200, height: 1800}} />
        {geo ? (
          <>
            {tl.tilt ? <TitleZone input={input} tl={tl} geom={geo.intro} t={t} /> : null}
            {tl.pan ? (
              <div style={{position: "absolute", left: RECAP_X, top: 0, width: WIDTH, height: HEIGHT}}>
                <RecapZone input={input} t={t} />
              </div>
            ) : null}
            <div style={{position: "absolute", left: 0, top: COMPARE_Y, width: WIDTH, height: HEIGHT}}>
              <Compare input={input} tl={tl} layout={geo.layout} t={t} />
            </div>
            {/* Zig keeps his screen spot while the camera moves down: the sheet scrolls behind him */}
            <ZigActor t={t} plan={geo.plan} zig={geo.layout.zig} feetY={ZIG.standY + COMPARE_Y * downAt(t, tl)} />
            {/* index row: top RULER.y+70, centred against a 1- or 2-line caption block */}
            <EvidenceTraveller
              input={input}
              tl={tl}
              geom={geo.intro}
              zig={geo.layout.zig}
              t={t}
              down={downAt(t, tl)}
              compareY={COMPARE_Y}
              end={{x: 90, y: COMPARE_Y + RULER.y + 70 + ((geo.layout.source ? 51 : 25) - 36) / 2}}
            />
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
