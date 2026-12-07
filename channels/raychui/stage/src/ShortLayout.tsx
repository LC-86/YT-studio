// 竖版 Shorts 的分区版式（频道档案「Shorts」）：近黑上区（钩子问题 → 随口播打勾的清单）、
// 白边照片卡里的 4:3 画布镜头、整条米白胶带上的大字幕、近黑平台底栏。尺寸和时间换算见 shortZones.ts。
// 画布镜头就是底座 Stage，按 1440×1080 画好再缩进照片卡；冷开场时先放全片里钩子那一小段。
import React from "react";
import {AbsoluteFill, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {episodeAsset} from "./elements";
import {Stage, type StageProps} from "./Stage";
import {captionAt, coldFrames, filmTimeAt, headerAt, type ItemState, type ShortZones, ZONES} from "./shortZones";
import {PUBLIC} from "./theme";

export type ShortLayoutProps = StageProps & {short: ShortZones};

const C = ZONES.colors;
const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const easeOut = (p: number) => 1 - (1 - clamp01(p)) ** 3;

/** 稳定的伪随机：手绘抖动每帧一样 */
const rng = (seed: number) => () => (seed = (seed * 16807) % 2147483647) / 2147483647;

/** 撕纸边：从 x0 到 x1、平均高度 y 的锯齿折线 */
const tornPoints = (y: number, seed: number, amp = 8, step = 26): Array<[number, number]> => {
  const r = rng(seed);
  const pts: Array<[number, number]> = [];
  for (let x = -20; x <= ZONES.width + 20; x += step) pts.push([x, y + (r() - 0.5) * 2 * amp]);
  return pts;
};
const TOP_EDGE = tornPoints(ZONES.head, 7);
const FOOT_EDGE = tornPoints(ZONES.foot, 23);

/** 近黑底带浅方格，像一张黑色方格纸；edge 是撕边，down 为 true 时撕边在下沿（上区），否则在上沿（底栏） */
const DarkBand: React.FC<{edge: Array<[number, number]>; down: boolean; id: string}> = ({edge, down, id}) => {
  const W = ZONES.width;
  const H = ZONES.height;
  const line = edge.map(([x, y]) => `L${x} ${y.toFixed(1)}`).join(" ");
  const d = down ? `M-20 -20 H${W + 20} ${[...edge].reverse().map(([x, y]) => `L${x} ${y.toFixed(1)}`).join(" ")} Z` : `M-20 ${H + 20} ${line} L${W + 20} ${H + 20} Z`;
  return (
    <svg style={{position: "absolute", left: 0, top: 0, overflow: "visible"}} width={W} height={H}>
      <defs>
        <pattern id={`grid-${id}`} width="56" height="56" patternUnits="userSpaceOnUse">
          <path d="M56 0H0V56" fill="none" stroke="rgba(250,246,236,.06)" strokeWidth="2" />
        </pattern>
        <filter id={`shadow-${id}`} x="-5%" y="-5%" width="110%" height="120%">
          <feDropShadow dx="0" dy={down ? 5 : -4} stdDeviation="4" floodColor="rgba(20,14,8,.35)" />
        </filter>
      </defs>
      <path d={d} fill={C.dark} filter={`url(#shadow-${id})`} />
      <path d={d} fill={`url(#grid-${id})`} />
    </svg>
  );
};

/** YouTube 红框白字（同缩略图模板：黑描边、黑色硬投影、斜线底纹、转 2°） */
const Badge: React.FC<{children: React.ReactNode; size?: number}> = ({children, size}) => (
  <span
    style={{
      display: "inline-block",
      position: "relative",
      background: "#FF0000",
      backgroundImage: "repeating-linear-gradient(45deg, rgba(176,0,0,.57) 0 3px, transparent 3px 17px)",
      color: "#FFFFFF",
      border: "6px solid #1A1A1A",
      borderRadius: 12,
      boxShadow: "9px 9px 0 #000",
      padding: "0.06em 0.16em 0.02em",
      transform: "rotate(2deg)",
      ...(size ? {fontSize: size} : {}),
    }}
  >
    {children}
  </span>
);

/** 手绘红圈圈住的重点数字：固定大小的框，字居中，圈画满整个框 */
const Circled: React.FC<{text: string}> = ({text}) => (
  <span style={{position: "relative", display: "inline-flex", alignItems: "center", justifyContent: "center", width: 236, height: 128, marginLeft: 14, flex: "none"}}>
    <svg style={{position: "absolute", inset: 0, overflow: "visible"}} width={236} height={128} viewBox="0 0 210 130" preserveAspectRatio="none">
      <path
        d="M26 34 C60 6 170 4 198 38 C220 70 184 112 112 117 C50 122 6 100 10 66 C12 44 34 30 74 22"
        fill="none"
        stroke={C.tick}
        strokeWidth="8"
        strokeLinecap="round"
        vectorEffect="non-scaling-stroke"
      />
    </svg>
    <span style={{position: "relative", fontFamily: "Permanent Marker", fontSize: 70, lineHeight: 1, transform: "rotate(-6deg)", textTransform: "none", marginTop: 8}}>
      {text}
    </span>
  </span>
);

/** 手绘方框（四边略抖），seed 不同每行不一样 */
const roughBox = (seed: number, s = 52, j = 5): string => {
  const r = rng(seed);
  const p = [
    [3 + r() * j, 3 + r() * j],
    [3 + s - r() * j, 3 + r() * j],
    [3 + s - r() * j, 3 + s - r() * j],
    [3 + r() * j, 3 + s - r() * j],
  ];
  return `M${p[0]} Q${(p[0][0] + p[1][0]) / 2} ${p[0][1] - j * 0.6} ${p[1]} Q${p[1][0] + j * 0.5} ${(p[1][1] + p[2][1]) / 2} ${p[2]} Q${(p[2][0] + p[3][0]) / 2} ${p[2][1] + j * 0.5} ${p[3]} Q${p[3][0] - j * 0.5} ${(p[3][1] + p[0][1]) / 2} ${p[0]}Z`;
};

const TICK_LEN = 90;

const ListRow: React.FC<{item: ItemState; i: number; activeFor: number}> = ({item, i, activeFor}) => {
  const top = 268 + i * 90;
  const lit = item.state !== "todo";
  const active = item.state === "active";
  // 涂黄 0.2 秒从左往右刷开：底下一层浅色字，上面一层深色字只露出已经刷到黄的部分（不然刷开前深色字压在近黑底上看不见）
  const wipe = active ? easeOut(activeFor / 0.2) : 0;
  const color = lit ? C.paperText : C.dim;
  return (
    <>
      <svg style={{position: "absolute", left: 64, top: top + 4, overflow: "visible"}} width={58} height={58}>
        <path d={roughBox(31 + i * 7)} fill="transparent" stroke={lit ? C.paperText : C.dim} strokeWidth={5} strokeLinejoin="round" />
        {item.tick > 0 ? (
          <path
            d="M10 30 L24 46 L58 -6"
            fill="none"
            stroke={C.tick}
            strokeWidth={10}
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeDasharray={TICK_LEN}
            strokeDashoffset={TICK_LEN * (1 - item.tick)}
          />
        ) : null}
      </svg>
      <div style={{position: "absolute", left: 146, top, fontFamily: "Permanent Marker", fontSize: 60, lineHeight: 1.05, whiteSpace: "nowrap", color}}>
        <span style={{position: "relative", zIndex: 0, padding: "0 10px"}}>
          {active ? (
            <span
              style={{
                position: "absolute",
                zIndex: -1,
                left: 0,
                right: 0,
                top: 12,
                bottom: 2,
                background: C.highlight,
                borderRadius: "6px 14px 8px 12px",
                transform: `rotate(-1deg) scaleX(${wipe})`,
                transformOrigin: "left center",
              }}
            />
          ) : null}
          {item.text}
          {active ? (
            <span style={{position: "absolute", inset: 0, padding: "0 10px", color: "#1A1A1A", clipPath: `inset(0 ${(1 - wipe) * 100}% 0 0)`}}>{item.text}</span>
          ) : null}
        </span>
      </div>
    </>
  );
};

const Header: React.FC<{z: ShortZones; t: number; cold: boolean}> = ({z, t, cold}) => {
  const h = headerAt(z, t, cold);
  if (h.mode === "hook") {
    const {kicker, lines, badge, circle} = z.hook;
    return (
      <>
        <div style={{position: "absolute", left: 66, top: 204, fontFamily: "Permanent Marker", fontSize: 46, lineHeight: 1.05, color: C.kick}}>{kicker}</div>
        <div style={{position: "absolute", left: 62, top: 256, fontFamily: "Anton", fontSize: 124, lineHeight: 1, color: C.paperText, textTransform: "uppercase", whiteSpace: "nowrap"}}>
          {lines.map((l, i) => (
            <div key={i} style={{display: "flex", alignItems: "center", gap: 30, height: 124}}>
              <span>{l}</span>
              {i === lines.length - 1 && badge ? <Badge>{badge}</Badge> : null}
              {i === 0 && circle ? <Circled text={circle} /> : null}
            </div>
          ))}
        </div>
      </>
    );
  }
  // 换成清单：整块从 0.92 倍弹到 1 倍
  const p = easeOut(h.since / 0.3);
  const items = z.list!.items;
  return (
    <div style={{position: "absolute", inset: 0, opacity: p, transform: `scale(${0.92 + 0.08 * p})`, transformOrigin: "80px 300px"}}>
      <div style={{position: "absolute", left: 66, top: 198, fontFamily: "Permanent Marker", fontSize: 46, lineHeight: 1.05, color: C.kick}}>{z.list!.kicker}</div>
      {h.items.map((it, i) => (
        <ListRow key={i} item={it} i={i} activeFor={t - items[i].at} />
      ))}
    </div>
  );
};

/** 画面卡：白边、细墨线框、投影、顶上一条胶带；里面是 1440×1080 的画布镜头缩进来 */
const PictureCard: React.FC<{props: ShortLayoutProps}> = ({props}) => {
  const {fps} = useVideoConfig();
  const z = props.short;
  const {card, picture} = ZONES;
  const iw = card.width - 2 * card.border;
  const ih = card.height - 2 * card.border;
  const k = iw / picture.width;
  const cf = coldFrames(z, fps);
  const stage = <Stage {...props} viewport={picture} embedded />;
  return (
    <>
      <div
        style={{
          position: "absolute",
          left: card.x,
          top: card.y,
          width: card.width,
          height: card.height,
          padding: card.border,
          background: "#FFFDF8",
          boxShadow: "0 2px 0 rgba(0,0,0,.08), 6px 12px 20px rgba(40,30,16,.25)",
          transform: `rotate(${card.rotate}deg)`,
        }}
      >
        <div style={{position: "relative", width: iw, height: ih, overflow: "hidden"}}>
          <div style={{position: "absolute", left: 0, top: 0, width: picture.width, height: picture.height, transform: `scale(${k})`, transformOrigin: "0 0"}}>
            {z.coldOpen ? (
              <Sequence durationInFrames={cf}>
                <Sequence from={-Math.round(z.coldOpen.from * fps)}>{stage}</Sequence>
              </Sequence>
            ) : null}
            <Sequence from={cf}>
              <Sequence from={-Math.round(z.from * fps)}>{stage}</Sequence>
            </Sequence>
          </div>
          <div style={{position: "absolute", inset: 0, border: "3px solid #1A1A1A"}} />
        </div>
      </div>
      <Img
        src={episodeAsset("@paper/tape/cream-long.png")}
        style={{position: "absolute", left: 410, top: card.y - 26, width: 260, transform: "rotate(-2.5deg)"}}
      />
    </>
  );
};

/** 字幕区：整条米白胶带，两行以内的大字，正在读的词涂黄；片尾换成引导 */
const CaptionBand: React.FC<{props: ShortLayoutProps; t: number; cold: boolean; frame: number}> = ({props, t, cold, frame}) => {
  const {fps} = useVideoConfig();
  const z = props.short;
  const {top, bottom, size} = ZONES.caption;
  const h = bottom - top;
  const cap = captionAt(props.words.sentences as never, t, cold ? z.coldOpen : undefined);
  const ctaAt = z.to + 0.3;
  const ctaP = t >= ctaAt ? easeOut((t - ctaAt) / 0.35) : 0;
  let n = -1;
  return (
    <>
      <div style={{position: "absolute", left: -30, top, width: 1140, height: h, transform: "rotate(-0.7deg)", filter: "drop-shadow(0 6px 5px rgba(40,30,16,.28))"}}>
        <Img src={staticFile(`${PUBLIC.stage}/caption/cream-tape-fill.png`)} style={{position: "absolute", inset: 0, width: "100%", height: "100%"}} />
      </div>
      {cap && !ctaP ? (
        <div
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            top,
            height: h,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            textAlign: "center",
            fontFamily: "Kalam",
            fontWeight: 700,
            fontSize: size,
            lineHeight: 1.02,
            color: "#1A1A1A",
            transform: "rotate(-0.7deg)",
            paddingTop: 6,
          }}
        >
          {cap.chunk.lines.map((line, li) => (
            <div key={li} style={{whiteSpace: "nowrap"}}>
              {line.map((w, wi) => {
                n += 1;
                const now = n === cap.current;
                return (
                  <React.Fragment key={wi}>
                    {wi ? " " : null}
                    {now ? (
                      <span style={{position: "relative", zIndex: 0}}>
                        <span
                          style={{
                            position: "absolute",
                            zIndex: -1,
                            left: "-0.12em",
                            right: "-0.12em",
                            top: "0.16em",
                            bottom: "0.04em",
                            background: C.highlight,
                            transform: "rotate(-1.5deg)",
                            borderRadius: "0.12em 0.3em 0.14em 0.26em",
                          }}
                        />
                        {w.text}
                      </span>
                    ) : (
                      w.text
                    )}
                  </React.Fragment>
                );
              })}
            </div>
          ))}
        </div>
      ) : null}
      {ctaP ? <Cta z={z} p={ctaP} frame={frame} fps={fps} /> : null}
    </>
  );
};

/** 片尾引导：红框 badge + 一句引导，黄色箭头（墨线描边，米白和近黑上都醒目）往下指相关视频链接 */
const Cta: React.FC<{z: ShortZones; p: number; frame: number; fps: number}> = ({z, p}) => {
  const {top} = ZONES.caption;
  const {x: lx, y: ly} = ZONES.link;
  const x1 = 128;
  const y1 = top + 34;
  const d = `M${x1} ${y1} Q${(x1 + lx) / 2 - 46} ${(y1 + ly) / 2} ${lx} ${ly}`;
  const a = Math.atan2(ly - (y1 + ly) / 2, lx - ((x1 + lx) / 2 - 46));
  const A = 34;
  const head = `M${lx - A * Math.cos(a - 0.5)} ${ly - A * Math.sin(a - 0.5)} L${lx} ${ly} L${lx - A * Math.cos(a + 0.5)} ${ly - A * Math.sin(a + 0.5)}`;
  const L = 260;
  const draw = clamp01(p * 1.3);
  return (
    <>
      <div
        style={{
          position: "absolute",
          left: 186,
          top: top + 30,
          display: "flex",
          alignItems: "center",
          gap: 26,
          transform: `rotate(-0.7deg) scale(${0.85 + 0.15 * p})`,
          transformOrigin: "left center",
          opacity: p,
        }}
      >
        <span style={{fontFamily: "Anton", fontSize: 68, lineHeight: 1, textTransform: "uppercase"}}>
          <Badge>{z.cta.badge}</Badge>
        </span>
        <span style={{fontFamily: "Permanent Marker", fontSize: 50, lineHeight: 1.04, color: "#1A1A1A", whiteSpace: "pre-line"}}>{z.cta.text}</span>
      </div>
      <svg style={{position: "absolute", left: 0, top: 0, overflow: "visible"}} width={ZONES.width} height={ZONES.height}>
        {[{c: "#1A1A1A", w: 20}, {c: C.arrow, w: 11}].map((s) => (
          <g key={s.c} fill="none" stroke={s.c} strokeWidth={s.w} strokeLinecap="round" strokeLinejoin="round">
            <path d={d} strokeDasharray={L} strokeDashoffset={L * (1 - draw)} />
            {draw >= 1 ? <path d={head} /> : null}
          </g>
        ))}
      </svg>
    </>
  );
};

export const ShortLayout: React.FC<ShortLayoutProps> = (props) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const z = props.short;
  const {t, cold} = filmTimeAt(z, frame, fps);
  const paper = episodeAsset(props.layout.canvas.paper.src);
  return (
    <AbsoluteFill style={{backgroundColor: "#FAF6EC", overflow: "hidden"}}>
      {/* 纸面：和画布同一张方格纸（3200×1800），按 0.7 倍上下平铺 */}
      {[0, 1].map((r) => (
        <Img key={r} src={paper} style={{position: "absolute", left: 0, top: r * 1260, width: 2240, height: 1260, maxWidth: "none"}} />
      ))}
      <DarkBand edge={TOP_EDGE} down id="top" />
      <DarkBand edge={FOOT_EDGE} down={false} id="foot" />
      <Header z={z} t={t} cold={cold} />
      <PictureCard props={props} />
      <CaptionBand props={props} t={t} cold={cold} frame={frame} />
    </AbsoluteFill>
  );
};
