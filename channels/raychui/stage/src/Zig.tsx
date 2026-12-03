// 小炸：位置取路线的 zig.path（脚底在画布上的点），画面取 zig.source。
// 目前只支持 kind: "sequence"（整段序列帧，帧号 = round(t × fps)）；按动作取用由动作库那一票接入。
import React from "react";
import {Img} from "remotion";
import {type Clock, sampleKeys} from "./anim";
import type {Route} from "./contract/schema";
import {framePath} from "./contract/validate";
import {episodeAsset} from "./elements";
import {ZIG_Z} from "./theme";

type Zig = Route["zig"];

export const sampleZig = (zig: Zig, t: number) => ({
  x: sampleKeys(zig.path.map((k) => ({t: k.t, v: k.x, ease: k.ease})), t),
  y: sampleKeys(zig.path.map((k) => ({t: k.t, v: k.y, ease: k.ease})), t),
});

export const ZigLayer: React.FC<{zig: Zig; c: Clock}> = ({zig, c}) => {
  const src = zig.source;
  const scale = zig.height / src.sprite.height;
  const displayW = src.sprite.width * scale;
  const pos = sampleZig(zig, c.t);
  const idx = Math.max(0, Math.min(src.count - 1, Math.round(c.t * src.fps)));
  const held = zig.holds.filter((h) => c.t >= h.start && c.t < h.end);

  return (
    <div
      style={{
        position: "absolute",
        left: pos.x - src.sprite.feetX * scale,
        top: pos.y - src.sprite.feetY * scale,
        width: displayW,
        height: zig.height,
        zIndex: ZIG_Z,
        pointerEvents: "none",
      }}
    >
      <Img src={episodeAsset(framePath(src.src, idx))} style={{width: displayW, height: zig.height, display: "block"}} />
      {held.map((h) => {
        const item = src.items[h.item];
        return (
          <Img
            key={`${h.item}-${h.start}`}
            src={episodeAsset(item.src)}
            style={{
              position: "absolute",
              left: item.anchor.x * scale + item.dx,
              top: item.anchor.y * scale + item.dy,
              width: item.width,
              height: "auto",
              ...(item.rotate === undefined ? {} : {rotate: `${item.rotate}deg`}),
              ...(item.transformOrigin === undefined ? {} : {transformOrigin: item.transformOrigin}),
              zIndex: 2,
            }}
          />
        );
      })}
    </div>
  );
};
