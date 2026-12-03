// 画布底座：一张画布、一个镜头。镜头看向画布上的 (x, y)，按 scale 缩放；不切镜。
import React from "react";
import {AbsoluteFill, Audio, Img, Sequence, useCurrentFrame, useVideoConfig} from "remotion";
import {type Clock, sampleKeys} from "./anim";
import {Captions} from "./Captions";
import type {EpisodeData, Route} from "./contract/schema";
import {ElementView, episodeAsset} from "./elements";
import {resolveColor} from "./theme";
import {ZigLayer} from "./Zig";
import type {ZigPlan} from "./zigPlan";

/** 底座的输入：三份本期数据，加上小炸按动作库取用时渲染脚本取好的结果 */
export type StageProps = EpisodeData & {zig?: ZigPlan};

export const sampleCamera = (camera: Route["camera"], t: number) => {
  const ch = (f: (k: Route["camera"]["keys"][number]) => number) =>
    sampleKeys(camera.keys.map((k) => ({t: k.t, v: f(k), ease: k.ease})), t);
  return {x: ch((k) => k.x), y: ch((k) => k.y), scale: ch((k) => k.scale)};
};

export const Stage: React.FC<StageProps> = ({layout, route, words, zig}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const c: Clock = {t: frame / fps, frame, fps};
  const cam = sampleCamera(route.camera, c.t);
  const {width: W, height: H} = layout.canvas;

  const tx = width / 2 - cam.x * cam.scale;
  const ty = height / 2 - cam.y * cam.scale;

  return (
    <AbsoluteFill style={{backgroundColor: resolveColor(layout.canvas.color), overflow: "hidden"}}>
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          width: W,
          height: H,
          transform: `translate(${tx}px, ${ty}px) scale(${cam.scale})`,
          transformOrigin: "0 0",
          willChange: "transform",
        }}
      >
        <Img
          src={episodeAsset(layout.canvas.paper.src)}
          style={{position: "absolute", left: 0, top: 0, width: W, height: H, display: "block"}}
        />
        {layout.decor.map((d) => (
          <div
            key={d.id}
            style={{position: "absolute", inset: 0, pointerEvents: "none", ...(d.z === undefined ? {} : {zIndex: d.z})}}
          >
            {d.elements.map((el, i) => (
              <ElementView key={el.id ?? i} el={el} c={c} />
            ))}
          </div>
        ))}
        {layout.stations.map((s) => (
          <div
            key={s.id}
            style={{
              position: "absolute",
              left: s.region.x,
              top: s.region.y,
              width: s.region.width,
              height: s.region.height,
              ...(s.z === undefined ? {} : {zIndex: s.z}),
            }}
          >
            {s.elements.map((el, i) => (
              <ElementView key={el.id ?? i} el={el} c={c} />
            ))}
          </div>
        ))}
        <ZigLayer zig={route.zig} c={c} plan={zig} />
      </div>

      <Captions sentences={words.sentences} />
      {route.audio.map((a, i) => (
        <Audio key={`${a.src}-${i}`} src={episodeAsset(a.src)} {...(a.volume === undefined ? {} : {volume: a.volume})} />
      ))}
      {route.sfx.map((s, i) => (
        <Sequence key={`${s.src}-${s.at}-${i}`} from={Math.round(s.at * fps)} layout="none">
          <Audio src={episodeAsset(s.src)} volume={s.volume} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
