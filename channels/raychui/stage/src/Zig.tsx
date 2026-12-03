// 小炸：位置取路线的 zig.path（脚底在画布上的点），画面取 zig.source。
// kind "sequence"：整段序列帧，帧号 = round(t × fps)（v11 的做法）。
// kind "library"：按 zig.actions 从动作库取用，渲染脚本取好后以 ZigPlan 传进来；放法见 zigPlan.ts。
import React from "react";
import {Img, staticFile} from "remotion";
import {type Clock, sampleKeys} from "./anim";
import type {Route} from "./contract/schema";
import {framePath} from "./contract/validate";
import {episodeAsset} from "./elements";
import {PUBLIC, ZIG_Z} from "./theme";
import {type ZigPlan, planFrame, zigAt} from "./zigPlan";

type Zig = Route["zig"];
type SequenceSource = Extract<Zig["source"], {kind: "sequence"}>;
type LibrarySource = Extract<Zig["source"], {kind: "library"}>;

export const sampleZig = (zig: Zig, t: number) => ({
  x: sampleKeys(zig.path.map((k) => ({t: k.t, v: k.x, ease: k.ease})), t),
  y: sampleKeys(zig.path.map((k) => ({t: k.t, v: k.y, ease: k.ease})), t),
});

export const ZigLayer: React.FC<{zig: Zig; c: Clock; plan?: ZigPlan}> = ({zig, c, plan}) => {
  if (zig.source.kind === "library") {
    if (!plan) throw new Error("小炸按动作库取用，需要先取用（用 npm run render 渲染）");
    return <LibraryZig zig={zig} source={zig.source} plan={plan} c={c} />;
  }
  return <SequenceZig zig={zig} source={zig.source} c={c} />;
};

const SequenceZig: React.FC<{zig: Zig; source: SequenceSource; c: Clock}> = ({zig, source: src, c}) => {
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

/** 镜像 transform-origin 的横向百分比（"14% 55%" → "86% 55%"） */
const mirrorOrigin = (o: string | undefined) => {
  if (o === undefined) return undefined;
  const m = /^(-?\d+(?:\.\d+)?)%(.*)$/.exec(o.trim());
  return m ? `${100 - Number(m[1])}%${m[2]}` : o;
};

const LibraryZig: React.FC<{zig: Zig; source: LibrarySource; plan: ZigPlan; c: Clock}> = ({zig, source, plan, c}) => {
  const s = plan.spriteScale;
  const displayW = plan.sprite.width * s;
  const displayH = plan.sprite.height * s;
  const n = planFrame(plan, c.t);
  const [file, , facing, lx, ly, rx, ry] = plan.frames[n - plan.first];
  const pos = zigAt(zig, plan, c.t);
  const held = zig.holds.filter((h) => c.t >= h.start && c.t < h.end);

  return (
    <div
      style={{
        position: "absolute",
        left: pos.x - plan.sprite.feetX * s,
        top: pos.y - plan.sprite.feetY * s,
        width: displayW,
        height: displayH,
        zIndex: ZIG_Z,
        pointerEvents: "none",
      }}
    >
      <Img src={staticFile(`${PUBLIC.zig}/${plan.files[file]}`)} style={{width: displayW, height: displayH, display: "block"}} />
      {held.map((h) => {
        const item = source.items[h.item];
        const hand = item.hand ?? (facing > 0 ? "R" : "L");
        const [hx, hy] = hand === "L" ? [lx, ly] : [rx, ry];
        const left = facing > 0 ? hx * s + item.dx : hx * s - item.dx - item.width;
        const rotate = item.rotate === undefined ? undefined : facing > 0 ? item.rotate : -item.rotate;
        const origin = facing > 0 ? item.transformOrigin : mirrorOrigin(item.transformOrigin);
        return (
          <Img
            key={`${h.item}-${h.start}`}
            src={episodeAsset(item.src)}
            style={{
              position: "absolute",
              left,
              top: hy * s + item.dy,
              width: item.width,
              height: "auto",
              ...(facing > 0 ? {} : {scale: "-1 1"}),
              ...(rotate === undefined ? {} : {rotate: `${rotate}deg`}),
              ...(origin === undefined ? {} : {transformOrigin: origin}),
              zIndex: 2,
            }}
          />
        );
      })}
    </div>
  );
};
