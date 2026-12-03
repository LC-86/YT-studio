import React, {useMemo} from "react";
import {Img, interpolate, staticFile} from "remotion";
import {balancedWrap, measure} from "../fit";
import {useFontsReady} from "../fonts";
import type {CaptionCue, RecallInput} from "../input";
import {CAPTION, FONT_CAPTION, FPS} from "../theme";

type Word = {text: string; start: number; end: number};
type Cue = {start: number; end: number; lines: Word[][]};

/**
 * Chunk start/end come from the measured narration; inside a chunk each word
 * gets a share proportional to its letters (estimate, flagged in the input notes).
 */
const chunkWords = (cue: CaptionCue, t0: number): Word[] =>
  cue.chunks.flatMap((c) => {
    const ws = c.text.split(/\s+/).filter(Boolean);
    const total = ws.reduce((n, w) => n + w.length + 1, 0);
    let acc = 0;
    return ws.map((w) => {
      const s = c.start + ((c.end - c.start) * acc) / total;
      acc += w.length + 1;
      const e = c.start + ((c.end - c.start) * acc) / total;
      return {text: w, start: s - t0, end: e - t0};
    });
  });

const toLines = (words: Word[]): Word[][] => {
  const font = `${CAPTION.weightSaid} ${CAPTION.size}px ${FONT_CAPTION}`;
  const text = words.map((w) => w.text).join(" ");
  if (measure(text, font) <= CAPTION.maxWidth - 60) return [words];
  const lines = balancedWrap(text, font, CAPTION.maxWidth - 60);
  const out: Word[][] = [];
  let i = 0;
  for (const l of lines) {
    const n = l.split(" ").length;
    out.push(words.slice(i, i + n));
    i += n;
  }
  return out;
};

const WordSpan: React.FC<{word: Word; t: number}> = ({word, t}) => {
  const span = Math.max(0.05, word.end - word.start);
  const p = t <= word.start ? 0 : t >= word.end ? 1 : (t - word.start) / span;
  return (
    <span style={{position: "relative", display: "inline-block", margin: "0 0.11em", whiteSpace: "nowrap"}}>
      <span style={{color: CAPTION.unsaid, fontWeight: CAPTION.weightUnsaid}}>{word.text}</span>
      {p > 0 ? (
        <span
          style={{
            position: "absolute",
            left: 0,
            top: 0,
            bottom: 0,
            width: p >= 1 ? undefined : `${p * 100}%`,
            overflow: "hidden",
            color: CAPTION.said,
            fontWeight: CAPTION.weightSaid,
            whiteSpace: "nowrap",
          }}
        >
          {word.text}
        </span>
      ) : null}
    </span>
  );
};

/** v11 cream-tape caption: full sentence, Caveat, letters turn wine red as they are said. */
export const Captions: React.FC<{input: RecallInput; frame: number}> = ({input, frame}) => {
  const ready = useFontsReady();
  const t0 = input.audio.sourceStart;
  const cues: Cue[] = useMemo(
    () =>
      ready
        ? input.captions.map((c) => ({start: c.start - t0, end: c.end - t0, lines: toLines(chunkWords(c, t0))}))
        : [],
    [ready, input.captions, t0],
  );
  const t = frame / FPS;
  const cue = cues.find((c) => t >= c.start && t < c.end);
  if (!cue) return null;

  const startF = cue.start * FPS;
  const endF = cue.end * FPS;
  const enter = interpolate(frame, [startF, startF + 4], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const leave = interpolate(frame, [endF - 3, endF], [1, 0], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});

  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: CAPTION.bottom,
        zIndex: 50,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          translate: `0px ${interpolate(enter, [0, 1], [8, 0])}px`,
          opacity: Math.min(enter, leave),
          position: "relative",
          maxWidth: 1100,
          rotate: "1.4deg",
          filter: "drop-shadow(2px 4px 3px rgba(40, 30, 16, 0.26))",
        }}
      >
        <div style={{position: "relative", display: "inline-block"}}>
          <Img
            src={staticFile("paper/caption-cream-tape-fill.png")}
            style={{position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "fill"}}
          />
          <div
            style={{
              position: "relative",
              padding: "8px 28px 10px",
              fontFamily: FONT_CAPTION,
              fontWeight: CAPTION.weightUnsaid,
              fontSize: CAPTION.size,
              lineHeight: 1.16,
              letterSpacing: "0.01em",
              textAlign: "center",
            }}
          >
            {cue.lines.map((line, li) => (
              <div key={`${cue.start}-${li}`} style={{whiteSpace: "nowrap"}}>
                {line.map((w, i) => (
                  <WordSpan key={`${cue.start}-${li}-${i}`} word={w} t={t} />
                ))}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
