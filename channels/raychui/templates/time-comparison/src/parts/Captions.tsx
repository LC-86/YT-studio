import React, {useMemo} from "react";
import {Img, interpolate, staticFile} from "remotion";
import {balancedWrap, measure} from "../fit";
import type {ComparisonInput, Cue} from "../input";
import {CAPTION, FONT_CAPTION} from "../theme";

// v11 cream-tape caption (P31 revision): whole sentence, Caveat, glyph-colour wipe
// (unsaid 600 grey, said 700 wine). Chunks marked reveal stay a pencil blank until spoken.
type Word = {text: string; start: number; end: number; reveal: boolean};
type Line = Word[];
type Shown = {start: number; end: number; lines: Line[]};

/** One-word chunks keep their measured times; longer chunks split by letters (estimate). */
const words = (cue: Cue): Word[] =>
  cue.chunks.flatMap((c) => {
    const ws = c.text.split(/\s+/).filter(Boolean);
    const total = ws.reduce((n, w) => n + w.length + 1, 0);
    let acc = 0;
    return ws.map((w) => {
      const s = c.start + ((c.end - c.start) * acc) / total;
      acc += w.length + 1;
      return {text: w, start: s, end: c.start + ((c.end - c.start) * acc) / total, reveal: Boolean(c.reveal)};
    });
  });

const toLines = (ws: Word[]): Line[] => {
  const font = `700 ${CAPTION.size}px ${FONT_CAPTION}`;
  const text = ws.map((w) => w.text).join(" ");
  const maxW = CAPTION.maxWidth - 60;
  if (measure(text, font) <= maxW) return [ws];
  const out: Line[] = [];
  let i = 0;
  for (const l of balancedWrap(text, font, maxW)) {
    const n = l.split(" ").length;
    out.push(ws.slice(i, i + n));
    i += n;
  }
  return out;
};

export const buildCues = (input: ComparisonInput, voiceEnd: number): Shown[] =>
  input.captions.map((c, i) => {
    const ws = words(c);
    const next = input.captions[i + 1]?.chunks[0].start;
    const start = ws[0].start - 0.06;
    const auto = next === undefined ? voiceEnd + 0.3 : Math.min(ws[ws.length - 1].end + 0.45, next - 0.12);
    return {start, end: c.end ?? auto, lines: toLines(ws)};
  });

const WordSpan: React.FC<{w: Word; t: number}> = ({w, t}) => {
  const p = t <= w.start ? 0 : t >= w.end ? 1 : (t - w.start) / Math.max(0.05, w.end - w.start);
  return (
    <span style={{position: "relative", display: "inline-block", margin: "0 0.11em", whiteSpace: "nowrap"}}>
      <span style={{color: w.reveal ? "transparent" : CAPTION.unsaid, fontWeight: 600}}>{w.text}</span>
      {w.reveal ? (
        <span
          style={{
            position: "absolute",
            left: 0,
            right: /[.,:;!?]$/.test(w.text) ? "0.25em" : 0,
            bottom: "0.16em",
            height: 2.5,
            background: CAPTION.unsaid,
            opacity: 0.55 * (1 - p),
            borderRadius: 2,
          }}
        />
      ) : null}
      {p > 0 ? (
        <span
          style={{
            position: "absolute",
            left: 0,
            top: 0,
            bottom: 0,
            // fully said: no clip, so the bolder 700 glyphs are never cut (v11 rule)
            width: p >= 1 ? undefined : `${p * 100}%`,
            overflow: p >= 1 ? "visible" : "hidden",
            color: CAPTION.said,
            fontWeight: 700,
            whiteSpace: "nowrap",
          }}
        >
          {w.text}
        </span>
      ) : null}
    </span>
  );
};

export const Captions: React.FC<{input: ComparisonInput; voiceEnd: number; t: number}> = ({input, voiceEnd, t}) => {
  const cues = useMemo(() => buildCues(input, voiceEnd), [input, voiceEnd]);
  const cue = cues.find((c) => t >= c.start && t < c.end);
  if (!cue) return null;
  const enter = interpolate(t, [cue.start, cue.start + 0.07], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const leave = interpolate(t, [cue.end - 0.05, cue.end], [1, 0], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  return (
    <div style={{position: "absolute", left: 0, right: 0, bottom: CAPTION.bottom, zIndex: 50, display: "flex", justifyContent: "center"}}>
      <div
        style={{
          opacity: Math.min(enter, leave),
          translate: `0 ${interpolate(enter, [0, 1], [8, 0])}px`,
          position: "relative",
          maxWidth: CAPTION.maxWidth,
          rotate: "1.2deg",
          filter: "drop-shadow(2px 4px 3px rgba(40, 30, 16, 0.26))",
        }}
      >
        <Img
          src={staticFile("paper/caption-cream-tape-fill.png")}
          style={{position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "fill"}}
        />
        <div
          style={{
            position: "relative",
            padding: "8px 28px 10px",
            fontFamily: FONT_CAPTION,
            fontSize: CAPTION.size,
            lineHeight: 1.16,
            letterSpacing: "0.01em",
            textAlign: "center",
          }}
        >
          {cue.lines.map((line, li) => (
            <div key={li} style={{whiteSpace: "nowrap"}}>
              {line.map((w, i) => (
                <WordSpan key={i} w={w} t={t} />
              ))}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
