import React from "react";
import {Easing, Img, interpolate, staticFile} from "remotion";
import {balancedWrap, measure, widest} from "../fit";
import {STAMP_TEXT, type ComparisonInput, type Timeline} from "../input";
import type {ZigGeom} from "../layout";
import {pop, progress} from "../motion";
import {COLORS, FONT_HAND, FONT_MARKER, WIDTH} from "../theme";
import {DrawPath, InkCard, Stamp} from "./Ink";

/*
 * TITLE zone (world 0,0): the title is the only thing on screen when the camera arrives, so it is
 * the first focus. An optional lead card is written in on its trigger; an early evidence stamp
 * (e.g. on "Say…") is pressed beside the title. Zig already stands at his screen spot (the paper scrolls
 * behind him on the way down), so the heading starts just past his pen; when the title framing opens
 * the segment he writes the heading in.
 * RECAP zone (world RECAP_X,0): the P31-revision callback — stamp + line + sticky notes, FILED.
 */
const TITLE_WITH_LEAD = {left: 110, top: 150, size: 64};
const TITLE_ALONE = {left: 110, top: 250, size: 92};
const TITLE_MIN = 42;
const TITLE_MAX_W = 1040;
const LEAD = {left: 116, top: 300, size: 36, maxW: 600, rot: -1.2};
const EV_SIZE = 34;

export type IntroGeom = {
  /** Heading is written in on screen (title framing opens the segment, no recap pan). */
  write: boolean;
  leadLeft: number;
  titleSize: number;
  titlePos: {left: number; top: number};
  /** Where an early evidence stamp is pressed (right of the title row), world px. */
  evStart: {x: number; y: number};
  leadLines: string[];
  leadW: number;
  leadH: number;
};

export const introGeom = (input: ComparisonInput, tl: Timeline, zig: ZigGeom): IntroGeom => {
  const pos = input.lead ? TITLE_WITH_LEAD : TITLE_ALONE;
  // keep clear of Zig: start past his pen tip when he stands left, stop short of him when he stands right
  const left = zig.side === -1 ? Math.max(pos.left, Math.ceil(zig.tip.x + 16)) : pos.left;
  const room = zig.side === -1 ? WIDTH - left - 60 : Math.min(TITLE_MAX_W, zig.body.l - 30 - left);
  const ev = tl.evidenceSpot === "title" && tl.tilt && tl.evidenceAt < tl.tilt[0] ? measure(STAMP_TEXT[input.evidence.kind], `400 ${EV_SIZE}px ${FONT_MARKER}`) + 60 : 0;
  const tw = measure(input.title.toUpperCase(), `400 ${pos.size}px ${FONT_MARKER}`) * 1.0 + measure(input.quantity, `700 ${pos.size * 0.62}px ${FONT_HAND}`) + 60;
  const titleSize = Math.floor(Math.min(pos.size, (pos.size * (room - ev)) / tw));
  if (titleSize < TITLE_MIN) throw new Error(`title + quantity are too long for the heading ("${input.title}" / "${input.quantity}"); shorten them`);
  const titlePos = {left, top: pos.top};
  const qSize = Math.round(titleSize * 0.62);
  const evStart = {
    x: left + measure(input.title.toUpperCase(), `400 ${titleSize}px ${FONT_MARKER}`) + 22 + 22 + measure(input.quantity, `700 ${qSize}px ${FONT_HAND}`) + 34,
    y: pos.top + (titleSize + 9 - (EV_SIZE + 9)) / 2,
  };
  const write = !tl.pan;
  const leadLeft = left + (LEAD.left - pos.left);
  if (!input.lead) return {write, leadLeft, titleSize, titlePos, evStart, leadLines: [], leadW: 0, leadH: 0};
  const font = `700 ${LEAD.size}px ${FONT_HAND}`;
  const leadMax = Math.min(LEAD.maxW, (zig.side === -1 ? WIDTH - 60 : zig.body.l - 30) - leadLeft - 64);
  const leadLines = balancedWrap(input.lead.text, font, leadMax);
  if (leadLines.length > 2) throw new Error(`lead.text needs ${leadLines.length} lines; keep it to one short sentence (2 lines max)`);
  return {write, leadLeft, titleSize, titlePos, evStart, leadLines, leadW: Math.ceil(widest(leadLines, font) + 64), leadH: Math.ceil(leadLines.length * LEAD.size * 1.25 + 40)};
};

export const TitleZone: React.FC<{input: ComparisonInput; tl: Timeline; geom: IntroGeom; t: number}> = ({input, tl, geom, t}) => {
  const lead = input.lead;
  const card = lead ? pop(t, lead.at) : 0;
  const write = lead ? progress(t, lead.at + 0.06, lead.at + 0.06 + Math.min(0.9, 0.035 * lead.text.length), Easing.linear) : 0;
  return (
    <>
      <div
        style={{
          position: "absolute",
          left: geom.titlePos.left,
          top: geom.titlePos.top,
          display: "flex",
          alignItems: "baseline",
          gap: 22,
          // written in from Zig's pen when the heading opens the segment
          clipPath: geom.write && t < 0.85 ? `inset(-30px ${100 - progress(t, 0.05, 0.85, Easing.linear) * 100}% -30px -30px)` : undefined,
        }}
      >
        <Stamp fontSize={geom.titleSize} style={{rotate: "-3deg"}}>
          {input.title.toUpperCase()}
        </Stamp>
        <div style={{fontFamily: FONT_HAND, fontWeight: 700, fontSize: Math.round(geom.titleSize * 0.62), color: COLORS.navy, whiteSpace: "nowrap"}}>{input.quantity}</div>
      </div>

      {lead && card > 0 ? (
        <div
          style={{
            position: "absolute",
            left: geom.leadLeft,
            top: LEAD.top,
            rotate: `${LEAD.rot}deg`,
            transformOrigin: "0% 0%",
            scale: `${card}`,
            opacity: Math.min(1, card * 2),
            filter: "drop-shadow(-3px 6px 4px rgba(40, 30, 16, 0.2))",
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
    </>
  );
};

/**
 * An evidence stamp spoken early (e.g. on "Say…") stays visible until it settles at its spot on the
 * index line under the ruler — one stamp, never a jump:
 *   said before the camera moves → pressed beside the title, slides down with the camera;
 *   said during the move         → appears at Zig's pen tip (he keeps his screen spot) and he sets it down.
 */
export const EvidenceTraveller: React.FC<{
  input: ComparisonInput;
  tl: Timeline;
  geom: IntroGeom;
  zig: ZigGeom;
  t: number;
  /** camera's downward progress at t (0 title framing … 1 compare framing) */
  down: number;
  compareY: number;
  end: {x: number; y: number};
}> = ({input, tl, geom, zig, t, down, compareY, end}) => {
  if (tl.evidenceSpot !== "title" || !tl.tilt) return null;
  const s = pop(t, tl.evidenceAt);
  if (s <= 0) return null;
  const byZig = tl.evidenceAt >= tl.tilt[0];
  const w = measure(STAMP_TEXT[input.evidence.kind], `400 ${EV_SIZE}px ${FONT_MARKER}`) + 22;
  const start = byZig
    ? {x: zig.side === -1 ? zig.tip.x + 6 : zig.tip.x - 6 - w, y: zig.tip.y + 18 + compareY * down}
    : geom.evStart;
  const p = byZig
    ? progress(t, tl.evidenceAt + 0.3, Math.max(tl.evidenceAt + 1.0, tl.tilt[1] + 0.1))
    : progress(t, tl.tilt[0] + 0.05, tl.tilt[1] - 0.05);
  const x = start.x + (end.x - start.x) * p;
  const y = start.y + (end.y - start.y) * p;
  const size = 1 + (27 / EV_SIZE - 1) * p;
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        zIndex: 20,
        transformOrigin: "0% 0%",
        scale: `${s * size}`,
        rotate: `${-7 + 3 * p}deg`,
        filter: "drop-shadow(2px 3px 2px rgba(40,30,16,0.2))",
      }}
    >
      <Stamp fontSize={EV_SIZE}>{STAMP_TEXT[input.evidence.kind]}</Stamp>
    </div>
  );
};

// Sticky slots from the P31 revision's RANGE zone (local px of the recap framing).
const SLOTS = [
  {img: "props/sticky-yellow.png", x: 150, y: 274, w: 258, h: 228, rot: -4, tape: {x: 90, y: -26, rot: 6}},
  {img: "props/sticky-mint.png", x: 430, y: 320, w: 228, h: 198, rot: 3, tape: {x: -30, y: -22, rot: -30}},
  {img: "props/sticky-kraft.png", x: 680, y: 274, w: 238, h: 208, rot: -2.5, tape: {x: 160, y: -24, rot: 24}},
];
const RECAP_STAMP = {left: 150, top: 130, size: 50};

export const RecapZone: React.FC<{input: ComparisonInput; t: number}> = ({input, t}) => {
  const r = input.recap;
  if (!r) return null;
  const notes = r.notes.slice(0, 3);
  const filed = r.filedAt !== undefined ? pop(t, r.filedAt) : 0;
  const stampW = measure(r.stamp.toUpperCase(), `400 ${RECAP_STAMP.size}px ${FONT_MARKER}`) + 22;
  const lineX = RECAP_STAMP.left + stampW + 20;
  const lineW = measure(r.line, `700 40px ${FONT_HAND}`);
  const ul0 = r.filedAt !== undefined ? r.filedAt + 0.55 : 0.5;
  const underline = progress(t, ul0, Math.min(r.until - 0.1, ul0 + 1.2));
  const filedSlot = SLOTS[Math.min(1, notes.length - 1)] ?? SLOTS[0];
  return (
    <>
      <div style={{position: "absolute", left: RECAP_STAMP.left, top: RECAP_STAMP.top, display: "flex", alignItems: "baseline", gap: 20}}>
        <Stamp fontSize={RECAP_STAMP.size} style={{rotate: "-3deg"}}>
          {r.stamp.toUpperCase()}
        </Stamp>
        <div style={{fontFamily: FONT_HAND, fontWeight: 700, fontSize: 40, color: COLORS.navy, whiteSpace: "nowrap"}}>{r.line}</div>
      </div>
      <svg width={1280} height={720} style={{position: "absolute", left: 0, top: 0, overflow: "visible", zIndex: 3}}>
        <DrawPath d={`M${lineX},196 C${lineX + lineW * 0.3},190 ${lineX + lineW * 0.6},198 ${lineX + lineW},191`} p={underline} stroke={COLORS.coral} width={4.5} />
      </svg>
      {notes.map((n, i) => {
        const s = SLOTS[i];
        return (
          <div
            key={i}
            style={{position: "absolute", left: s.x, top: s.y, width: s.w, height: s.h, rotate: `${s.rot}deg`, filter: "drop-shadow(2px 5px 4px rgba(40, 30, 16, 0.18))"}}
          >
            <Img src={staticFile(s.img)} style={{position: "absolute", inset: 0, width: s.w, height: s.h}} />
            <div style={{position: "absolute", left: 26, right: 22, top: 44, fontFamily: FONT_HAND, fontWeight: 700, lineHeight: 1.15}}>
              <div style={{fontSize: 25, color: COLORS.navy}}>{n.title}</div>
              {n.text ? <div style={{fontSize: 23, color: COLORS.coralDark, marginTop: 10}}>{n.text}</div> : null}
            </div>
            <Img src={staticFile("paper/tape-cream.png")} style={{position: "absolute", left: s.tape.x, top: s.tape.y, width: 84, rotate: `${s.tape.rot}deg`}} />
          </div>
        );
      })}
      {filed > 0 ? (
        <Img
          src={staticFile("props/stamp-filed.png")}
          style={{
            position: "absolute",
            left: filedSlot.x - 18,
            top: filedSlot.y + filedSlot.h - 40,
            width: 196,
            height: "auto",
            rotate: "-9deg",
            scale: interpolate(filed, [0.4, 1], [1.5, 1], {extrapolateRight: "clamp"}),
            opacity: Math.min(1, filed * 1.6),
            zIndex: 4,
          }}
        />
      ) : null}
    </>
  );
};
