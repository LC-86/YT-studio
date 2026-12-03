// 把布局数据里的元素画成 DOM。只输出数据里写了的样式，不加默认变换，
// 以免改变层叠关系（例如 rotate: 0deg 也会新建层叠上下文）。
import React from "react";
import {Img, staticFile} from "remotion";
import {type Clock, evalStr, evalTrack, holdClock} from "./anim";
import type {Element, Track} from "./contract/schema";
import {framePath} from "./contract/validate";
import {InkCard} from "./InkCard";
import {Placeholder} from "./Placeholder";
import {FONTS, PAPER_PREFIX, PUBLIC, resolveColor} from "./theme";

export const episodeAsset = (p: string) =>
  p.startsWith(PAPER_PREFIX)
    ? staticFile(`${PUBLIC.paper}/${p.slice(PAPER_PREFIX.length)}`)
    : staticFile(`${PUBLIC.episode}/${p}`);

type Len = Track | string;
const lenValue = (v: Len, c: Clock): number | string => (typeof v === "string" ? v : evalTrack(v, c));

const visible = (el: Element, t: number) =>
  !el.show || el.show.some((w) => (w.from === undefined || t >= w.from) && (w.to === undefined || t < w.to));

const boxStyle = (el: Element, c: Clock): React.CSSProperties => {
  const s: React.CSSProperties = {};
  const anchored = el.x !== undefined || el.y !== undefined || el.right !== undefined || el.bottom !== undefined;
  const position = el.position ?? (anchored ? "absolute" : undefined);
  if (position) s.position = position;
  if (el.x !== undefined) s.left = lenValue(el.x, c);
  if (el.y !== undefined) s.top = lenValue(el.y, c);
  if (el.right !== undefined) s.right = el.right;
  if (el.bottom !== undefined) s.bottom = el.bottom;
  if (el.type !== "path") {
    if (el.width !== undefined) s.width = el.width;
    if (el.height !== undefined) s.height = el.height;
  }
  if (el.opacity !== undefined) s.opacity = evalTrack(el.opacity, c);
  if (el.rotate !== undefined) s.rotate = `${evalTrack(el.rotate, c)}deg`;
  if (el.scale !== undefined) s.scale = evalTrack(el.scale, c);
  if (el.translateX !== undefined || el.translateY !== undefined) {
    const tx = el.translateX === undefined ? 0 : evalTrack(el.translateX, c);
    const ty = el.translateY === undefined ? 0 : evalTrack(el.translateY, c);
    s.translate = `${tx}px ${ty}px`;
  }
  if (el.wipe !== undefined) {
    const p = evalTrack(el.wipe, c);
    s.clipPath = `inset(0 ${Math.max(0, (1 - p) * 100)}% 0 0)`;
  }
  if (el.background !== undefined) s.background = resolveColor(evalStr(el.background, c.t));
  if (el.z !== undefined) s.zIndex = el.z;
  if (el.style) Object.assign(s, el.style);
  return s;
};

type TextEl = Extract<Element, {type: "text"}>;

const fontStyle = (f: TextEl["font"]): React.CSSProperties => {
  const s: React.CSSProperties = {fontFamily: FONTS[f.family].family, fontSize: f.size};
  const weight = f.weight ?? FONTS[f.family].weight;
  if (weight !== undefined) s.fontWeight = weight;
  if (f.color !== undefined) s.color = resolveColor(f.color);
  if (f.lineHeight !== undefined) s.lineHeight = f.lineHeight;
  if (f.letterSpacing !== undefined) s.letterSpacing = `${f.letterSpacing}em`;
  if (f.stroke) {
    s.WebkitTextStroke = `${f.stroke.width}px ${resolveColor(f.stroke.color)}`;
    s.paintOrder = "stroke fill";
  }
  return s;
};

const textContent = (el: TextEl): React.ReactNode => {
  const runs = Array.isArray(el.text) ? el.text : [el.text];
  const preLine = el.style?.whiteSpace === "pre-line";
  return runs.map((r, i) => {
    if (typeof r !== "string") {
      return (
        <span key={i} style={{textDecoration: "line-through", textDecorationThickness: r.strike}}>
          {r.text}
        </span>
      );
    }
    if (preLine || !r.includes("\n")) return <React.Fragment key={i}>{r}</React.Fragment>;
    return r.split("\n").map((part, j) => (
      <React.Fragment key={`${i}-${j}`}>
        {j > 0 ? <br /> : null}
        {part}
      </React.Fragment>
    ));
  });
};

export const ElementView: React.FC<{el: Element; c: Clock}> = ({el, c}) => {
  if (!visible(el, c.t)) return null;
  const style = boxStyle(el, c);
  const kids = (list?: Element[]) => list?.map((ch, i) => <ElementView key={ch.id ?? i} el={ch} c={c} />);
  switch (el.type) {
    case "image":
      return <Img src={episodeAsset(evalStr(el.src, c.t))} style={style} />;
    case "text":
      return <div style={{...style, ...fontStyle(el.font)}}>{textContent(el)}</div>;
    case "group":
      return <div style={style}>{kids(el.children)}</div>;
    case "inkCard":
      return (
        <InkCard
          width={el.width as number}
          height={el.height as number}
          seed={el.seed}
          jag={el.jag}
          strokeWidth={el.strokeWidth}
          heavy={el.heavy}
          fill={el.fill === undefined ? undefined : resolveColor(el.fill)}
          style={style}
        >
          {kids(el.children)}
        </InkCard>
      );
    case "path":
      return (
        <svg
          width={el.width as number}
          height={el.height as number}
          viewBox={el.viewBox}
          style={{...style, overflow: "visible"}}
        >
          {el.paths.map((p, i) => {
            const draw = p.draw === undefined ? undefined : evalTrack(p.draw, c);
            return (
              <path
                key={i}
                d={p.d}
                fill={p.fill === undefined ? "none" : resolveColor(p.fill)}
                stroke={resolveColor(p.stroke)}
                strokeWidth={p.strokeWidth}
                strokeLinecap={p.linecap}
                strokeLinejoin={p.linejoin}
                opacity={p.opacity === undefined ? undefined : evalTrack(p.opacity, c)}
                {...(draw === undefined ? {} : {pathLength: 1, strokeDasharray: "1", strokeDashoffset: 1 - draw})}
              />
            );
          })}
        </svg>
      );
    case "placeholder":
      return <Placeholder el={el} style={style} />;
    case "frames": {
      const idx = Math.max(0, Math.min(el.count - 1, Math.floor(holdClock(c.t, el.clock.start, el.clock.end) * el.fps)));
      return <Img src={episodeAsset(framePath(el.src, idx))} style={style} />;
    }
  }
};
