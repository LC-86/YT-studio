import React, {useMemo} from "react";
import {balancedWrap, measure, widest} from "../fit";
import {useFontsReady} from "../fonts";
import type {PageCopy} from "../input";
import {CLIP, COLORS, FONT_PRINT} from "../theme";

// Printed screenshot area inside the torn clipping (clipping minus its white rim).
export const PRINT_W = CLIP.w - 2 * CLIP.printInset;
export const PRINT_H = CLIP.h - 2 * CLIP.printInset;

const BAR_H = 22;
const PAD = 28;
const HEADER_TOP = BAR_H + 14;
const HEADER_H = 24;
const HERO_TOP = HEADER_TOP + HEADER_H + 10;
const HERO_BOTTOM = PRINT_H - 20;
const HERO_H = HERO_BOTTOM - HERO_TOP;
const ART_W = 214;

type HeroLayout = {
  headSize: number;
  head: string[];
  subSize: number;
  sub: string[];
  audSize: number;
  aud: string[];
  eyebrowH: number;
  gapHead: number;
  gapSub: number;
  ctaGap: number;
  ctaH: number;
  total: number;
};

const headFont = (s: number) => `800 ${s}px ${FONT_PRINT}`;
const subFont = (s: number) => `500 ${s}px ${FONT_PRINT}`;
const audFont = (s: number) => `600 ${s}px ${FONT_PRINT}`;

/**
 * Largest headline size at which the whole hero stack fits the column.
 * Supporting lines scale with the headline inside fixed bounds. Throws with a
 * producer-facing message when even the smallest size cannot hold the copy.
 */
const fitHero = (page: PageCopy, colW: number): HeroLayout => {
  const fits: HeroLayout[] = [];
  for (let headSize = 56; headSize >= 22; headSize--) {
    const head = balancedWrap(page.headline, headFont(headSize), colW);
    if (head.length > 4 || widest(head, headFont(headSize)) > colW) continue;
    const subSize = Math.max(13, Math.min(20, Math.round(headSize * 0.4)));
    const sub = page.subtitle ? balancedWrap(page.subtitle, subFont(subSize), colW) : [];
    if (sub.length > 3 || widest(sub, subFont(subSize)) > colW) continue;
    const audSize = Math.max(13, Math.min(18, Math.round(headSize * 0.36)));
    const aud = page.audience ? balancedWrap(page.audience, audFont(audSize), colW) : [];
    if (aud.length > 2 || widest(aud, audFont(audSize)) > colW) continue;
    const eyebrowH = page.eyebrow ? 12 * 1.25 + 10 : 0;
    const gapHead = sub.length || aud.length ? Math.round(headSize * 0.36) : 0;
    const gapSub = sub.length && aud.length ? 10 : 0;
    const ctaGap = page.cta ? 22 : 0;
    const ctaH = page.cta ? 40 : 0;
    const total =
      eyebrowH +
      head.length * headSize * 1.06 +
      gapHead +
      sub.length * subSize * 1.38 +
      gapSub +
      aud.length * audSize * 1.32 +
      ctaGap +
      ctaH;
    if (total <= HERO_H) {
      fits.push({headSize, head, subSize, sub, audSize, aud, eyebrowH, gapHead, gapSub, ctaGap, ctaH, total});
      break;
    }
  }
  if (!fits.length) {
    throw new Error(
      `homepage-recall: page copy does not fit the clipping even at the smallest size. ` +
        `Shorten headline (max 4 lines), subtitle (max 3) or audience (max 2), or set heroArt to "none" for a wider column.`,
    );
  }
  return fits[0];
};

const AbstractArt: React.FC<{w: number; h: number}> = ({w, h}) => (
  <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{display: "block"}}>
    <circle cx={w * 0.56} cy={h * 0.5} r={Math.min(w, h) * 0.42} fill="#A8B596" opacity={0.3} />
    <circle cx={w * 0.2} cy={h * 0.22} r={18} fill={COLORS.coral} opacity={0.3} />
    <g transform={`rotate(-5 ${w / 2} ${h / 2})`}>
      <rect
        x={w * 0.2}
        y={h * 0.26}
        width={w * 0.62}
        height={h * 0.5}
        rx={10}
        fill="#FFFFFF"
        opacity={0.85}
        stroke={COLORS.navy}
        strokeOpacity={0.35}
        strokeWidth={2}
      />
      {[0, 1, 2].map((i) => (
        <rect
          key={i}
          x={w * 0.27}
          y={h * (0.34 + i * 0.12)}
          width={w * (i === 2 ? 0.28 : 0.44)}
          height={7}
          rx={3.5}
          fill={COLORS.navy}
          opacity={0.16}
        />
      ))}
    </g>
  </svg>
);

export const PrintedPage: React.FC<{page: PageCopy}> = ({page}) => {
  const ready = useFontsReady();
  const colW = page.heroArt === "none" ? PRINT_W - 2 * PAD : PRINT_W - 2 * PAD - ART_W - 18;
  const layout = useMemo(() => (ready ? fitHero(page, colW) : null), [ready, page, colW]);
  if (!layout) return null;

  const stackTop = HERO_TOP + Math.max(0, (HERO_H - layout.total) / 2);
  const navW = page.nav.length ? page.nav.map((n) => measure(n, `500 13px ${FONT_PRINT}`)) : [];

  return (
    <div style={{position: "absolute", inset: 0, fontFamily: FONT_PRINT}}>
      {/* printed browser bar */}
      <div style={{position: "absolute", left: 0, top: 0, right: 0, height: BAR_H, background: "#EEEBE3"}}>
        {[0, 1, 2].map((i) => (
          <div
            key={i}
            style={{
              position: "absolute",
              left: 11 + i * 12,
              top: BAR_H / 2 - 3.5,
              width: 7,
              height: 7,
              borderRadius: 4,
              background: "#D5D0C6",
            }}
          />
        ))}
        <div
          style={{
            position: "absolute",
            left: 62,
            top: BAR_H / 2 - 5,
            width: 220,
            height: 10,
            borderRadius: 5,
            background: "#E1DCD2",
          }}
        />
      </div>

      {/* header */}
      <div style={{position: "absolute", left: PAD, top: HEADER_TOP, height: HEADER_H, display: "flex", alignItems: "center", gap: 9}}>
        <div style={{width: 22, height: 22, borderRadius: 6, background: COLORS.navy, position: "relative"}}>
          <div style={{position: "absolute", left: 5, top: 6, width: 12, height: 3, borderRadius: 2, background: "#F3EFE6"}} />
          <div style={{position: "absolute", left: 5, top: 12, width: 8, height: 3, borderRadius: 2, background: COLORS.coral}} />
        </div>
        {page.brand ? (
          <div style={{fontWeight: 700, fontSize: 16, color: COLORS.navy, whiteSpace: "nowrap"}}>{page.brand}</div>
        ) : null}
      </div>
      <div
        style={{
          position: "absolute",
          right: PAD,
          top: HEADER_TOP,
          height: HEADER_H,
          display: "flex",
          alignItems: "center",
          gap: 16,
        }}
      >
        {page.nav.length
          ? page.nav.map((n, i) => (
              <div key={n + i} style={{fontWeight: 500, fontSize: 13, color: COLORS.muted, whiteSpace: "nowrap", width: navW[i]}}>
                {n}
              </div>
            ))
          : [34, 30, 38].map((w, i) => (
              <div key={i} style={{width: w, height: 6, borderRadius: 3, background: "#DCD7CD"}} />
            ))}
      </div>

      {/* hero stack */}
      <div style={{position: "absolute", left: PAD, top: stackTop, width: colW}}>
        {page.eyebrow ? (
          <div
            style={{
              fontWeight: 700,
              fontSize: 12,
              lineHeight: 1.25,
              letterSpacing: "0.08em",
              textTransform: "uppercase",
              color: COLORS.coral,
              marginBottom: 10,
              whiteSpace: "nowrap",
            }}
          >
            {page.eyebrow}
          </div>
        ) : null}
        {layout.head.map((l, i) => (
          <div
            key={`h${i}`}
            style={{
              fontWeight: 800,
              fontSize: layout.headSize,
              lineHeight: 1.06,
              color: COLORS.navy,
              whiteSpace: "nowrap",
            }}
          >
            {l}
          </div>
        ))}
        {layout.gapHead ? <div style={{height: layout.gapHead}} /> : null}
        {layout.sub.map((l, i) => (
          <div key={`s${i}`} style={{fontWeight: 500, fontSize: layout.subSize, lineHeight: 1.38, color: "#4A453F", whiteSpace: "nowrap"}}>
            {l}
          </div>
        ))}
        {layout.gapSub ? <div style={{height: layout.gapSub}} /> : null}
        {layout.aud.map((l, i) => (
          <div key={`a${i}`} style={{fontWeight: 600, fontSize: layout.audSize, lineHeight: 1.32, color: "#5A544C", whiteSpace: "nowrap"}}>
            {l}
          </div>
        ))}
        {page.cta ? (
          <div style={{marginTop: layout.ctaGap, height: layout.ctaH, display: "flex", alignItems: "center", gap: 12}}>
            <div
              style={{
                height: 38,
                padding: "0 18px",
                borderRadius: 7,
                background: COLORS.coral,
                color: "#FFFFFF",
                fontWeight: 700,
                fontSize: 15,
                display: "flex",
                alignItems: "center",
                whiteSpace: "nowrap",
              }}
            >
              {page.cta}
            </div>
            {page.ctaNote ? (
              <div style={{fontWeight: 500, fontSize: 12, color: COLORS.muted, whiteSpace: "nowrap"}}>{page.ctaNote}</div>
            ) : null}
          </div>
        ) : null}
      </div>

      {page.heroArt === "abstract" ? (
        <div style={{position: "absolute", right: PAD - 6, top: HERO_TOP + 6}}>
          <AbstractArt w={ART_W} h={HERO_H - 12} />
        </div>
      ) : null}
    </div>
  );
};

/**
 * Blank page shown whenever the copy must stay hidden (the flap is moving
 * over it). Fixed bars, independent of the copy: it reveals nothing about
 * length or wording.
 */
export const Skeleton: React.FC<{heroArt: PageCopy["heroArt"]}> = ({heroArt}) => {
  const colW = heroArt === "none" ? PRINT_W - 2 * PAD : PRINT_W - 2 * PAD - ART_W - 18;
  const bar = (w: number, h: number, extra?: React.CSSProperties): React.CSSProperties => ({
    width: w,
    height: h,
    borderRadius: h / 2,
    background: "#E2DDD3",
    ...extra,
  });
  return (
    <div style={{position: "absolute", inset: 0}}>
      <div style={{position: "absolute", left: 0, top: 0, right: 0, height: BAR_H, background: "#EEEBE3"}} />
      <div style={{position: "absolute", left: PAD, top: HEADER_TOP, ...bar(22, 22, {borderRadius: 6})}} />
      <div style={{position: "absolute", right: PAD, top: HEADER_TOP + 9, display: "flex", gap: 16}}>
        {[34, 30, 38].map((w, i) => (
          <div key={i} style={bar(w, 6)} />
        ))}
      </div>
      <div style={{position: "absolute", left: PAD, top: HERO_TOP + 34, display: "flex", flexDirection: "column", gap: 16}}>
        <div style={bar(colW * 0.86, 30)} />
        <div style={bar(colW * 0.72, 30)} />
        <div style={bar(colW * 0.5, 30)} />
        <div style={bar(colW * 0.56, 12, {marginTop: 10})} />
        <div style={bar(116, 38, {borderRadius: 7, marginTop: 14})} />
      </div>
      {heroArt === "abstract" ? (
        <div
          style={{
            position: "absolute",
            right: PAD - 6,
            top: HERO_TOP + 6,
            width: ART_W,
            height: HERO_H - 12,
            borderRadius: 14,
            background: "#ECE8DF",
          }}
        />
      ) : null}
    </div>
  );
};
