import React from "react";
import {Easing, Img, staticFile} from "remotion";
import {tickLabel, STAMP_TEXT, type Axis, type ComparisonInput, type Timeline} from "../input";
import {OUTRO, type FlagBox, type Layout} from "../layout";
import {appear, pop, progress} from "../motion";
import {COLORS, FLAG, FLAG_FILL, FONT_HAND, FONT_MARKER, METHOD, RULER, ZIG, ZIG_SPOT} from "../theme";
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
            // taped at the pole-side top corner: the loose side droops a little and casts the shadow
            transformOrigin: box.side === 1 ? "0% 0%" : "100% 0%",
            scale: `${card}`,
            rotate: `${box.side * 1.3}deg`,
            opacity: Math.min(1, card * 2),
            filter: `drop-shadow(${box.side * 4}px 6px 4px rgba(40, 30, 16, ${heavy ? 0.3 : 0.22}))`,
          }}
        >
          <InkCard width={box.w} height={box.h} seed={Math.round(box.x)} fill={fill} heavy={heavy} dashed={dashed} pad="10px 14px">
            {children}
          </InkCard>
          <Img
            src={staticFile("paper/tape-cream.png")}
            style={{position: "absolute", left: box.side === 1 ? -34 : box.w - 58, top: -20, width: 92, rotate: `${box.side * -32}deg`, opacity: 0.94}}
          />
        </div>
      ) : null}
    </>
  );
};

const hand = (size: number, color: string): React.CSSProperties => ({fontFamily: FONT_HAND, fontWeight: 700, fontSize: size, color, lineHeight: 1});

/** Closing beat: a mint sticky (as in the hand-made P09) slapped under the ruler's end, taped, with its own shadow. */
const OutroNote: React.FC<{t: number; at: number; g: NonNullable<Layout["outro"]>}> = ({t, at, g}) => {
  const s = pop(t, at);
  if (s <= 0) return null;
  const write = progress(t, at + 0.12, at + 0.12 + Math.min(0.8, 0.04 * g.lines.join(" ").length), Easing.linear);
  return (
    <div
      style={{
        position: "absolute",
        left: g.left,
        top: g.top,
        width: g.w,
        height: g.h,
        zIndex: 10,
        rotate: "-2.5deg",
        transformOrigin: "0% 0%",
        scale: `${s}`,
        opacity: Math.min(1, s * 2),
        filter: "drop-shadow(3px 6px 4px rgba(40, 30, 16, 0.24))",
      }}
    >
      <Img src={staticFile("props/sticky-mint.png")} style={{position: "absolute", inset: 0, width: g.w, height: g.h}} />
      <div
        style={{
          position: "absolute",
          left: 30,
          top: 30,
          ...hand(OUTRO.size, COLORS.navy),
          lineHeight: 1.2,
          whiteSpace: "nowrap",
          clipPath: `inset(-10px ${100 - write * 100}% -10px -10px)`,
        }}
      >
        {g.lines.map((l, i) => (
          <div key={i}>{l}</div>
        ))}
      </div>
      <Img src={staticFile("paper/tape-sage.png")} style={{position: "absolute", left: -30, top: -24, width: 100, rotate: "-28deg"}} />
    </div>
  );
};

/**
 * Zig at the ruler's end, facing it. Brought in by the camera, one short point toward the ruler
 * while it lands, then still (calm frame) through every number.
 */
const Zig: React.FC<{t: number; act: number}> = ({t, act}) => {
  const k = t - act;
  const n = ZIG.armDown - ZIG.point;
  const sprite =
    k < 0 || k >= 1.15 + 0.05
      ? ZIG.rest
      : k < 0.4
        ? ZIG.armDown - Math.min(n, Math.floor((k / 0.4) * (n + 1)))
        : k < 0.75
          ? ZIG.point
          : ZIG.point + Math.min(n, Math.floor(((k - 0.75) / 0.4) * (n + 1)));
  const scale = ZIG_SPOT.displayH / ZIG.height;
  const w = ZIG.width * scale;
  return (
    <div
      style={{
        position: "absolute",
        left: ZIG_SPOT.x - w / 2,
        top: ZIG_SPOT.feetY - ZIG.feetY * scale,
        width: w,
        height: ZIG_SPOT.displayH,
        zIndex: 12,
        transform: "scaleX(-1)",
      }}
    >
      <Img src={staticFile(`zig/frames/${String(sprite).padStart(5, "0")}.png`)} style={{width: w, height: ZIG_SPOT.displayH, display: "block"}} />
    </div>
  );
};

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
              {/* the minor label right before the end label is dropped when they would touch */}
              {i === n - 1 && !major && (RULER.x1 - RULER.x0) / n < 90 ? null : (
                <text x={x} y={Y + 48} textAnchor="middle" fontFamily={FONT_HAND} fontWeight={700} fontSize={major ? 29 : 23} fill={major ? COLORS.navy : COLORS.muted}>
                  {tickLabel(axis, v, i === n)}
                </text>
              )}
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
        {/* an early stamp was pressed beside the title and travels down to this spot (EvidenceTraveller) */}
        <div style={tl.evidenceSpot === "index" ? {scale: pop(t, tl.evidenceAt), rotate: "-4deg"} : {visibility: "hidden"}}>
          <Stamp fontSize={27}>{STAMP_TEXT[ev.kind]}</Stamp>
        </div>
        <div style={{opacity: appear(t, r1, 0.3), whiteSpace: "nowrap"}}>
          <div style={hand(25, COLORS.muted)}>{layout.caption}</div>
          {layout.source ? <div style={{...hand(22, COLORS.muted), marginTop: 4}}>{layout.source}</div> : null}
        </div>
      </div>
      {input.outro && layout.outro ? <OutroNote t={t} at={input.outro.at} g={layout.outro} /> : null}
      <Zig t={t} act={tl.zigAct} />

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
