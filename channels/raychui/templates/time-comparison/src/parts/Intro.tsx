import React from "react";
import {Easing, Img, staticFile} from "remotion";
import {balancedWrap, measure, widest} from "../fit";
import type {ComparisonInput} from "../input";
import {pop, progress} from "../motion";
import {COLORS, FONT_HAND, FONT_MARKER, ZIG} from "../theme";
import {InkCard, Stamp} from "./Ink";

// INTRO zone (world y 0-720): the title is the first thing the eye lands on; the optional
// lead card is written in on its trigger; Zig waits quietly at the right (calm idle only).
const TITLE = {left: 110, top: 150, size: 64, minSize: 42, maxW: 760};
const LEAD = {left: 116, top: 300, size: 36, maxW: 600, rot: -1.2};
const ZIG_FEET = {x: 1010, y: 650};

export type IntroGeom = {titleSize: number; leadLines: string[]; leadW: number; leadH: number};

export const introGeom = (input: ComparisonInput): IntroGeom => {
  const tw = measure(input.title.toUpperCase(), `400 ${TITLE.size}px ${FONT_MARKER}`) + measure(input.quantity, `700 40px ${FONT_HAND}`) + 60;
  const titleSize = Math.floor(Math.min(TITLE.size, (TITLE.size * TITLE.maxW) / tw));
  if (titleSize < TITLE.minSize) throw new Error(`title + quantity are too long for the heading ("${input.title}" / "${input.quantity}"); shorten them`);
  if (!input.lead) return {titleSize, leadLines: [], leadW: 0, leadH: 0};
  const font = `700 ${LEAD.size}px ${FONT_HAND}`;
  const leadLines = balancedWrap(input.lead.text, font, LEAD.maxW);
  if (leadLines.length > 2) throw new Error(`lead.text needs ${leadLines.length} lines; keep it to one short sentence (2 lines max)`);
  return {titleSize, leadLines, leadW: Math.ceil(widest(leadLines, font) + 64), leadH: Math.ceil(leadLines.length * LEAD.size * 1.25 + 40)};
};

const zigSprite = (t: number): number => {
  const [a, b] = ZIG.idle;
  const len = b - a;
  const k = Math.floor(t * ZIG.fps) % (2 * len);
  return a + (k <= len ? k : 2 * len - k);
};

export const Intro: React.FC<{input: ComparisonInput; geom: IntroGeom; t: number}> = ({input, geom, t}) => {
  const lead = input.lead;
  const card = lead ? pop(t, lead.at) : 0;
  const write = lead ? progress(t, lead.at + 0.06, lead.at + 0.06 + Math.min(0.9, 0.035 * lead.text.length), Easing.linear) : 0;
  const scale = ZIG.displayH / ZIG.height;
  const zw = ZIG.width * scale;
  return (
    <>
      <div style={{position: "absolute", left: TITLE.left, top: TITLE.top, display: "flex", alignItems: "baseline", gap: 22}}>
        <Stamp fontSize={geom.titleSize} style={{rotate: "-3deg"}}>
          {input.title.toUpperCase()}
        </Stamp>
        <div style={{fontFamily: FONT_HAND, fontWeight: 700, fontSize: Math.round(geom.titleSize * 0.62), color: COLORS.navy}}>{input.quantity}</div>
      </div>

      {lead && card > 0 ? (
        <div
          style={{
            position: "absolute",
            left: LEAD.left,
            top: LEAD.top,
            rotate: `${LEAD.rot}deg`,
            transformOrigin: "10% 0%",
            scale: `${card}`,
            opacity: Math.min(1, card * 2),
          }}
        >
          <InkCard width={geom.leadW} height={geom.leadH} seed={41} pad="20px 32px">
            <div
              style={{
                fontFamily: FONT_HAND,
                fontWeight: 700,
                fontSize: LEAD.size,
                lineHeight: 1.25,
                color: COLORS.navy,
                whiteSpace: "nowrap",
                clipPath: `inset(-10px ${100 - write * 100}% -10px -10px)`,
              }}
            >
              {geom.leadLines.map((l, i) => (
                <div key={i}>{l}</div>
              ))}
            </div>
          </InkCard>
          <Img src={staticFile("paper/tape-sage.png")} style={{position: "absolute", left: -34, top: -26, width: 104, rotate: "-30deg"}} />
        </div>
      ) : null}

      <div
        style={{
          position: "absolute",
          left: ZIG_FEET.x - zw / 2,
          top: ZIG_FEET.y - ZIG.feetY * scale,
          width: zw,
          height: ZIG.displayH,
          transform: "scaleX(-1)",
        }}
      >
        <Img src={staticFile(`zig/frames/${String(zigSprite(t)).padStart(5, "0")}.png`)} style={{width: zw, height: ZIG.displayH, display: "block"}} />
      </div>
    </>
  );
};
