import React from "react";
import {Easing} from "remotion";
import {tickLabel, STAMP_TEXT, type Axis, type ComparisonInput, type Timeline} from "../input";
import type {FlagBox, Layout} from "../layout";
import {appear, pop, progress} from "../motion";
import {COLORS, FLAG, FLAG_FILL, FONT_HAND, FONT_MARKER, METHOD, RULER} from "../theme";
import {DrawPath, InkCard, ringPath, Stamp} from "./Ink";

// The ruler strip (COMPARE zone, its own screen pixels). Generalised from the P31 RulerZone:
// one linear ruler in a shared unit, a flag per value, straight arrows, one dashed method path.
const Y = RULER.y;

const Flag: React.FC<{t: number; at: number; box: FlagBox; fill: string; heavy: boolean; dashed: boolean; children: React.ReactNode}> = ({
  t,
  at,
  box,
  fill,
  heavy,
  dashed,
  children,
}) => {
  const grow = progress(t, at, at + 0.2, Easing.out(Easing.cubic));
  const card = pop(t, at + 0.08);
  if (grow <= 0) return null;
  const poleTop = Y - (Y - box.top) * grow;
  return (
    <>
      <svg width={1280} height={720} style={{position: "absolute", left: 0, top: 0, overflow: "visible", zIndex: 8}}>
        <line x1={box.x} y1={Y + 2} x2={box.x} y2={poleTop} stroke={COLORS.ink} strokeWidth={4} strokeLinecap="round" />
        <circle cx={box.x} cy={Y} r={8} fill={COLORS.ink} />
      </svg>
      {card > 0 ? (
        <div
          style={{
            position: "absolute",
            left: box.left,
            top: box.top,
            zIndex: 9,
            transformOrigin: box.side === 1 ? "0% 20%" : "100% 20%",
            scale: `${card}`,
            opacity: Math.min(1, card * 2),
          }}
        >
          <InkCard width={box.w} height={box.h} seed={Math.round(box.x)} fill={fill} heavy={heavy} dashed={dashed} pad="10px 14px">
            {children}
          </InkCard>
        </div>
      ) : null}
    </>
  );
};

const hand = (size: number, color: string): React.CSSProperties => ({fontFamily: FONT_HAND, fontWeight: 700, fontSize: size, color, lineHeight: 1});

export const Compare: React.FC<{input: ComparisonInput; tl: Timeline; axis: Axis; layout: Layout; t: number}> = ({input, tl, axis, layout, t}) => {
  const items = input.items;
  const [r0, r1] = tl.ruler;
  const ruler = progress(t, r0, r1);
  const m = input.method;
  const [m0, m1] = tl.method;
  const methodP = progress(t, m0, m1, Easing.inOut(Easing.sin));
  const labelP = progress(t, m0 + 0.6 * (m1 - m0), m1, Easing.linear);
  const target = items[m.to];
  const ghost = target.at > m1 ? appear(t, m1 - 0.1, 0.25) * (1 - appear(t, target.at, 0.1)) : 0;
  const n = axis.ticks.length - 1;
  const ev = input.evidence;
  const caption = ev.source ? `${axis.caption} · ${ev.source}` : axis.caption;

  return (
    <>
      <svg width={1280} height={720} style={{position: "absolute", left: 0, top: 0, overflow: "visible", zIndex: 6}}>
        <DrawPath d={`M${RULER.x0 - 10},${Y} L${RULER.x1 + 18},${Y + 1}`} p={ruler} stroke={COLORS.ink} width={5} />
        {axis.ticks.map((v, i) => {
          const on = appear(t, r0 + (i / n) * (r1 - r0), 0.12);
          const major = i === 0 || i === n || (n % 2 === 0 && i === n / 2);
          const x = RULER.x0 + (i / n) * (RULER.x1 - RULER.x0);
          return (
            <g key={i} opacity={on}>
              <line x1={x} y1={Y - (major ? 16 : 9)} x2={x} y2={Y + (major ? 16 : 9)} stroke={COLORS.ink} strokeWidth={major ? 4 : 2.8} strokeLinecap="round" />
              <text x={x} y={Y + 48} textAnchor="middle" fontFamily={FONT_HAND} fontWeight={700} fontSize={major ? 29 : 23} fill={major ? COLORS.navy : COLORS.muted}>
                {tickLabel(axis, v, i === n)}
              </text>
            </g>
          );
        })}
        {/* straight arrows: "from A to B" along the ruler, ending as B lands */}
        {items.map((it, i) => {
          if (it.from === undefined) return null;
          const xa = layout.flags[it.from].x;
          const xb = layout.flags[i].x;
          const d = xb > xa ? 1 : -1;
          const y = layout.arrowsY[i];
          const a0 = Math.max(items[it.from].at + 0.3, it.at - 0.6);
          const s = xa + d * 12;
          const e = xb - d * 12;
          return (
            <g key={`arrow-${i}`}>
              <DrawPath
                d={`M${s},${y} C${s + (e - s) * 0.3},${y - 4} ${s + (e - s) * 0.7},${y + 2} ${e},${y - 1}`}
                p={progress(t, a0, it.at - 0.02)}
                stroke={COLORS.navy}
                width={4.6}
              />
              <DrawPath
                d={`M${e - d * 22},${y - 16} L${e},${y - 1} L${e - d * 22},${y + 14}`}
                p={progress(t, it.at - 0.06, it.at + 0.1)}
                stroke={COLORS.navy}
                width={4.6}
              />
            </g>
          );
        })}
        {/* the method: an exploring dashed path (mask reveals the dashes as it is drawn) */}
        <defs>
          <mask id="methodMask" maskUnits="userSpaceOnUse" x={-200} y={-200} width={1680} height={1120}>
            <path d={layout.method.d} fill="none" stroke="#fff" strokeWidth={16} strokeLinecap="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - methodP} />
          </mask>
        </defs>
        {methodP > 0 ? (
          <path d={layout.method.d} fill="none" stroke={COLORS.coral} strokeWidth={5} strokeLinecap="round" strokeDasharray="16 12" mask="url(#methodMask)" />
        ) : null}
        <DrawPath d={layout.method.head} p={progress(t, m1 - 0.08, m1 + 0.1)} stroke={COLORS.coral} width={5} />
        {ghost > 0 ? (
          <path d={ringPath(layout.flags[m.to].x, Y, 26, 26, 5)} fill="none" stroke={COLORS.coral} strokeWidth={3.4} strokeDasharray="7 6" opacity={ghost} />
        ) : null}
      </svg>

      <div
        style={{
          position: "absolute",
          left: layout.method.labelX,
          top: layout.method.labelY,
          zIndex: 7,
          ...hand(METHOD.font, COLORS.coralDark),
          whiteSpace: "nowrap",
          clipPath: `inset(-10px ${100 - labelP * 100}% -10px -10px)`,
          rotate: "-2deg",
        }}
      >
        {m.text}
      </div>

      {/* index line: what the ruler measures and how sure we are (stays as the section header) */}
      <div style={{position: "absolute", left: 90, top: Y + 70, zIndex: 7, display: "flex", alignItems: "center", gap: 16}}>
        <div style={{scale: pop(t, tl.evidenceAt), rotate: "-4deg"}}>
          <Stamp fontSize={27}>{STAMP_TEXT[ev.kind]}</Stamp>
        </div>
        <div style={{...hand(25, COLORS.muted), opacity: appear(t, r1, 0.3), whiteSpace: "nowrap"}}>{caption}</div>
      </div>
      {input.outro ? (
        <div
          style={{
            position: "absolute",
            right: 1280 - RULER.x1,
            top: Y + 74,
            zIndex: 7,
            ...hand(29, COLORS.coralDark),
            whiteSpace: "nowrap",
            clipPath: `inset(-10px ${100 - progress(t, input.outro.at, input.outro.at + 0.5, Easing.linear) * 100}% -10px -10px)`,
          }}
        >
          {input.outro.text}
        </div>
      ) : null}

      {items.map((it, i) => {
        const key = i === tl.keyIndex;
        const color = key ? COLORS.coralDark : COLORS.navy;
        return (
          <Flag
            key={i}
            t={t}
            at={it.at}
            box={layout.flags[i]}
            fill={key ? FLAG_FILL.key : FLAG_FILL[it.status]}
            heavy={key}
            dashed={it.status === "target"}
          >
            <div style={hand(FLAG.label, color)}>{it.label}:</div>
            <div style={{fontFamily: FONT_MARKER, fontSize: layout.flags[i].valueSize, color: key ? COLORS.coralDark : COLORS.ink, lineHeight: 1.05, marginTop: 6, whiteSpace: "nowrap"}}>
              {it.value}
            </div>
            {it.note ? <div style={{...hand(FLAG.note, COLORS.navy), marginTop: 4, opacity: appear(t, it.at + 0.55, 0.3)}}>{it.note}</div> : null}
          </Flag>
        );
      })}
    </>
  );
};
