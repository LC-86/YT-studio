// 占位块（预演用）：代替还没做的内容。虚线框、浅底，写明这里将放什么（label）和要交代的信息（note）。
import React from "react";
import type {Element} from "./contract/schema";
import {FONTS, PALETTE, resolveColor} from "./theme";

type PlaceholderEl = Extract<Element, {type: "placeholder"}>;

export const Placeholder: React.FC<{el: PlaceholderEl; style: React.CSSProperties}> = ({el, style}) => {
  const ink = resolveColor(el.color ?? "navy");
  const size = Math.max(28, Math.min(96, Math.min(el.width / 9, el.height / 3.2)));
  return (
    <div
      style={{
        boxSizing: "border-box",
        border: `6px dashed ${ink}`,
        borderRadius: 18,
        background: "rgba(255, 253, 248, 0.72)",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        gap: size * 0.3,
        padding: size * 0.5,
        textAlign: "center",
        ...style,
        width: el.width,
        height: el.height,
      }}
    >
      <div style={{fontFamily: FONTS.marker.family, fontSize: size, lineHeight: 1.05, color: ink}}>{el.label}</div>
      {el.note ? (
        <div style={{fontFamily: FONTS.hand.family, fontWeight: FONTS.hand.weight, fontSize: size * 0.48, lineHeight: 1.25, color: PALETTE.muted}}>
          {el.note}
        </div>
      ) : null}
    </div>
  );
};
