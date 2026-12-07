// 小炸：位置取路线的 zig.path（脚底在画布上的点），画面取 zig.source。
// kind "sequence"：整段序列帧，帧号 = round(t × fps)（v11 的做法）。
// kind "library"：按 zig.actions 从动作库取用，渲染脚本取好后以 ZigPlan 传进来；放法见 zigPlan.ts。
import React from "react";
import {Img, staticFile} from "remotion";
import {type Clock, evalTrack, sampleKeys} from "./anim";
import type {Route} from "./contract/schema";
import {framePath} from "./contract/validate";
import {episodeAsset} from "./elements";
import {holdPlacement} from "./holdPlacement";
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

/**
 * 动作库精灵里他画出来的脚下那一点（精灵像素，按 644×874 的库精灵；zigkit/draw.py 的 CX − CROP[0]、GY − CROP[1]）。
 * 不是 zig.path 的脚底点（精灵的 feetX、feetY，沿用 v11 的约定，在它右下方）。道具 anchor: "feet" 挂在这里，
 * 朝左时也以这一点为轴镜像（引擎朝左画侧身时人仍站在这一点上）。
 */
export const ZIG_GROUND = {x: 289, y: 824};

type Hold = Zig["holds"][number];
type Item = LibrarySource["items"][string];
type PlanFrame = ZigPlan["frames"][number];

/** 道具挂在哪一点（精灵像素，未乘显示比例）：手，或脚下 */
const anchorOf = (plan: ZigPlan, f: PlanFrame, item: Item): [number, number] => {
  const [, , facing, lx, ly, rx, ry] = f;
  if (item.anchor === "feet") {
    const k = plan.sprite.width / 644;
    return [ZIG_GROUND.x * k, ZIG_GROUND.y * k];
  }
  const hand = item.hand ?? (facing > 0 ? "R" : "L");
  return hand === "L" ? [lx, ly] : [rx, ry];
};

/** 道具的转角：自己的 rotate 加上 holds[].rotate（可为动画轨道） */
const itemWithRotate = (item: Item, h: Hold, c: Clock): Item =>
  h.rotate === undefined ? item : {...item, rotate: (item.rotate ?? 0) + evalTrack(h.rotate, c)};

const ItemView: React.FC<{item: Item; p: ReturnType<typeof holdPlacement>; style: React.CSSProperties}> = ({item, p, style}) => (
  <div
    style={{
      position: "absolute",
      left: p.left,
      top: p.top,
      width: p.width,
      ...(p.rotate === undefined ? {} : {rotate: `${p.rotate}deg`}),
      ...(p.transformOrigin === undefined ? {} : {transformOrigin: p.transformOrigin}),
      ...style,
    }}
  >
    <Img src={episodeAsset(item.src)} style={{width: "100%", height: "auto", display: "block", ...(p.flip ? {transform: "scaleX(-1)"} : {})}} />
  </div>
);

/** holds[].onPage 的道具此刻是否留在纸上：拿着的时候不算；拿起之前看 true / "before"（写了 from 时从那一刻起），放下之后看 true / "after"（写了 until 时只到那一刻） */
export const onPageNow = (h: {onPage?: boolean | "before" | "after"; start: number; end: number; until?: number; from?: number}, t: number): boolean => {
  if (!h.onPage || (t >= h.start && t < h.end)) return false;
  if (h.until !== undefined && t >= h.until) return false;
  if (h.from !== undefined && t < h.from) return false;
  return t < h.start ? h.onPage !== "after" : h.onPage !== "before";
};

/** holds[].fade：放下后留在纸上的最后 fade 秒，不透明度从 1 线性降到 0（到 until 正好看不见）；
 *  holds[].fadeIn：拿起之前从 from 起的 fadeIn 秒，不透明度从 0 线性升到 1；其余时刻为 1 */
export const pageFade = (h: {start?: number; end: number; until?: number; fade?: number; from?: number; fadeIn?: number}, t: number): number => {
  if (h.start !== undefined && t < h.start) {
    if (h.from === undefined || h.fadeIn === undefined) return 1;
    return Math.max(0, Math.min(1, (t - h.from) / h.fadeIn));
  }
  if (h.until === undefined || h.fade === undefined || t < h.end) return 1;
  return Math.max(0, Math.min(1, (h.until - t) / h.fade));
};

/** holds[].onPage：拿起之前、放下之后，道具留在纸上（拿起、放下那一刻的位置、朝向和转角） */
const PageItems: React.FC<{zig: Zig; source: LibrarySource; plan: ZigPlan; c: Clock; behind: boolean}> = ({zig, source, plan, c, behind}) => {
  const out: React.ReactNode[] = [];
  zig.holds.forEach((h, i) => {
    if (!onPageNow(h, c.t)) return;
    const item = source.items[h.item];
    if (!!item.behind !== behind) return;
    // 拿起前取拿起那一帧；放下后取还拿着的最后一帧
    const T = c.t < h.start ? h.start : (Math.ceil(h.end * c.fps - 1e-6) - 1) / c.fps;
    const at: Clock = {t: T, frame: Math.round(T * c.fps), fps: c.fps};
    const s = plan.spriteScale;
    const f = plan.frames[planFrame(plan, T) - plan.first];
    const pos = zigAt(zig, plan, T);
    const [ax, ay] = anchorOf(plan, f, item);
    const p = holdPlacement(itemWithRotate(item, h, at), ax * s, ay * s, f[2]);
    out.push(
      <ItemView
        key={`page-${h.item}-${i}`}
        item={item}
        p={{...p, left: pos.x - plan.sprite.feetX * s + p.left, top: pos.y - plan.sprite.feetY * s + p.top}}
        style={{zIndex: ZIG_Z, pointerEvents: "none", ...(pageFade(h, c.t) < 1 ? {opacity: pageFade(h, c.t)} : {})}}
      />,
    );
  });
  return <>{out}</>;
};

const LibraryZig: React.FC<{zig: Zig; source: LibrarySource; plan: ZigPlan; c: Clock}> = ({zig, source, plan, c}) => {
  const s = plan.spriteScale;
  const displayW = plan.sprite.width * s;
  const displayH = plan.sprite.height * s;
  const n = planFrame(plan, c.t);
  const f = plan.frames[n - plan.first];
  const [file, , facing] = f;
  const pos = zigAt(zig, plan, c.t);
  const held = zig.holds.filter((h) => c.t >= h.start && c.t < h.end);
  const onPage = zig.holds.some((h) => h.onPage);

  const body = (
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
        const [hx, hy] = anchorOf(plan, f, item);
        const p = holdPlacement(itemWithRotate(item, h, c), hx * s, hy * s, facing);
        // 身后的道具 z −1：在小炸这一层里画在精灵之下
        return <ItemView key={`${h.item}-${h.start}`} item={item} p={p} style={{zIndex: item.behind ? -1 : 2}} />;
      })}
    </div>
  );
  if (!onPage) return body;
  return (
    <>
      <PageItems zig={zig} source={source} plan={plan} c={c} behind />
      {body}
      <PageItems zig={zig} source={source} plan={plan} c={c} behind={false} />
    </>
  );
};
