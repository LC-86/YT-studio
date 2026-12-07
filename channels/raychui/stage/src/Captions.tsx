// 字幕：整句写在米白胶带上，逐词变色（读到的字母变酒红并略加粗），不加底色块。
import React from "react";
import {Img, interpolate, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import type {Words} from "./contract/schema";
import {CAPTION, captionMetrics, PUBLIC} from "./theme";

type Word = Words["sentences"][number]["lines"][number][number];

const WordView: React.FC<{word: Word; t: number}> = ({word, t}) => {
  // 颜色从左往右走，可以停在一个字母中间
  const span = Math.max(0.05, word.end - word.start);
  const progress = t <= word.start ? 0 : t >= word.end ? 1 : (t - word.start) / span;
  const lit: React.CSSProperties = {
    position: "absolute",
    left: 0,
    top: 0,
    color: CAPTION.said,
    fontWeight: CAPTION.weightSaid,
    whiteSpace: "nowrap",
    pointerEvents: "none",
  };
  return (
    <span
      style={{
        position: "relative",
        display: "inline-block",
        margin: "0 0.11em",
        verticalAlign: "baseline",
        whiteSpace: "nowrap",
      }}
    >
      <span style={{color: CAPTION.unsaid, fontWeight: CAPTION.weightUnsaid}}>{word.text}</span>
      {progress >= 1 ? (
        <span style={lit}>{word.text}</span>
      ) : progress > 0 ? (
        <span style={{...lit, bottom: 0, width: `${progress * 100}%`, overflow: "hidden"}}>{word.text}</span>
      ) : null}
    </span>
  );
};

/**
 * k：画面高度相对 720 的倍数（1280×720 为 1，1920×1080 为 1.5）。字幕的全部像素量按 k 等比放大，
 * 宽度另外不超过画面宽减去两边各 CAPTION.maxWidthMargin × k（见 theme.ts 的 captionMetrics）。k = 1 时与原来逐像素相同。
 * bottom（可省）：胶带下沿离画面底边的距离（画面像素），竖版 Shorts 把字幕抬到平台界面之上时用。
 */
export const Captions: React.FC<{
  sentences: Words["sentences"];
  k?: number;
  frameWidth?: number;
  bottom?: number;
  seamless?: boolean;
}> = ({sentences, k = 1, frameWidth, bottom, seamless}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;

  const cue =
    sentences.find((c) => t >= c.start && t < c.end) ??
    sentences.find((c) => t >= c.start - CAPTION.preRoll && t < c.start);
  if (!cue) return null;

  const startF = cue.start * fps;
  const endF = cue.end * fps;
  // seamless：和前一条首尾相接时不淡入，和后一条首尾相接时不淡出
  const i = sentences.indexOf(cue);
  const joinedBefore = seamless && i > 0 && Math.abs(sentences[i - 1].end - cue.start) < 1e-6;
  const joinedAfter = seamless && i < sentences.length - 1 && Math.abs(sentences[i + 1].start - cue.end) < 1e-6;
  const enter = joinedBefore
    ? 1
    : interpolate(frame, [startF, startF + CAPTION.enterFrames], [0, 1], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
  const leave = joinedAfter
    ? 1
    : interpolate(frame, [endF - CAPTION.leaveFrames, endF], [1, 0], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
  const opacity = Math.min(enter, leave);
  const m = captionMetrics(k, frameWidth, bottom);
  const y = interpolate(enter, [0, 1], [m.enterShift, 0]);

  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: m.bottom,
        zIndex: 50,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          translate: `0px ${y}px`,
          opacity,
          position: "relative",
          maxWidth: m.maxWidth,
          rotate: `${CAPTION.rotateDeg}deg`,
          filter: m.shadow,
        }}
      >
        <div style={{position: "relative", display: "inline-block"}}>
          <Img
            src={staticFile(`${PUBLIC.stage}/${CAPTION.tape}`)}
            style={{position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "fill", pointerEvents: "none"}}
          />
          <div
            style={{
              position: "relative",
              padding: m.padding,
              fontFamily: CAPTION.font,
              fontWeight: CAPTION.weightUnsaid,
              fontSize: m.fontSize,
              lineHeight: CAPTION.lineHeight,
              letterSpacing: "0.01em",
              textAlign: "center",
            }}
          >
            {cue.lines.map((line, li) => (
              <div key={`${cue.start}-L${li}`} style={{whiteSpace: "nowrap"}}>
                {line.map((w, i) => (
                  <WordView key={`${cue.start}-${li}-${i}`} word={w} t={t} />
                ))}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
