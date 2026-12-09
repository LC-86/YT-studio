// 画布底座：一张画布、一个镜头。镜头看向画布上的 (x, y)，按 scale 缩放；不切镜。
import React from "react";
import {AbsoluteFill, Audio, Img, Sequence, useCurrentFrame, useVideoConfig} from "remotion";
import type {Clock} from "./anim";
import {sampleCamera} from "./camera";
import {Captions} from "./Captions";
import type {EpisodeData} from "./contract/schema";
import type {FrontPlan} from "./front";
import {FrontZigLayer} from "./FrontZig";
import {OutroButtons, backdropBlur} from "./OutroButtons";
import {ElementView, episodeAsset} from "./elements";
import {paperTiles} from "./paper";
import {resolveColor, VIDEO} from "./theme";
import {ZigLayer} from "./Zig";
import type {ZigPlan} from "./zigPlan";

/** 底座的输入：三份本期数据，加上小炸按动作库取用时渲染脚本取好的结果（front：前景小炸的取用结果） */
export type StageProps = EpisodeData & {zig?: ZigPlan; front?: FrontPlan};

/** 嵌进别的版面时（竖版 Shorts 的 4:3 画面）：viewport 是这块画面的像素尺寸，不写时用整个合成的尺寸；
 *  embedded 为 true 时不画字幕、不出声（字幕和音轨由外层版面负责） */
export type StageEmbed = {viewport?: {width: number; height: number}; embedded?: boolean};

export {sampleCamera};

export const Stage: React.FC<StageProps & StageEmbed> = ({layout, route, words, zig, front, viewport, embedded}) => {
  const frame = useCurrentFrame();
  const config = useVideoConfig();
  const {fps} = config;
  const {width, height} = viewport ?? config;
  const c: Clock = {t: frame / fps, frame, fps};
  const cam = sampleCamera(route.camera, c.t);
  const {width: W, height: H} = layout.canvas;

  const tx = width / 2 - cam.x * cam.scale;
  const ty = height / 2 - cam.y * cam.scale;

  const blur = backdropBlur(route.front, {width, height}, c.t);

  return (
    <AbsoluteFill style={{backgroundColor: resolveColor(layout.canvas.color), overflow: "hidden"}}>
      {/* 结束语里身后的画布虚化（front.backdrop）：模糊加在不随镜头变换的外层，半径按画面像素算 */}
      <div style={{position: "absolute", inset: 0, ...(blur > 0 ? {filter: `blur(${blur}px)`} : {})}}>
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
        {layout.canvas.paper.tile ? (
          <PaperTiles src={episodeAsset(layout.canvas.paper.src)} width={W} height={H} tile={layout.canvas.paper.tile} />
        ) : (
          <Img
            src={episodeAsset(layout.canvas.paper.src)}
            style={{position: "absolute", left: 0, top: 0, width: W, height: H, display: "block"}}
          />
        )}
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
        {route.front && c.t >= route.front.actions[0].start ? null : <ZigLayer zig={route.zig} c={c} plan={zig} />}
      </div>
      </div>

      {route.front?.buttons ? <OutroButtons front={route.front} c={c} frame={{width, height}} /> : null}

      {route.front ? <FrontZigLayer route={route} front={route.front} c={c} plan={front} zigPlan={zig} /> : null}

      {embedded ? null : (
      <Captions
        sentences={words.sentences}
        k={route.captions?.scale ?? height / VIDEO.height}
        frameWidth={width}
        bottom={route.captions?.bottom}
        seamless={route.captions?.seamless}
      />
      )}
      {embedded ? null : route.audio.map((a, i) =>
        a.at !== undefined ? (
          <AudioFrom key={`${a.src}-${i}`} src={episodeAsset(a.src)} volume={a.volume ?? 1} at={a.at} end={a.end} from={a.from} fps={fps} />
        ) : a.end === undefined ? (
          <Audio key={`${a.src}-${i}`} src={episodeAsset(a.src)} {...(a.volume === undefined ? {} : {volume: a.volume})} />
        ) : (
          <AudioUntil key={`${a.src}-${i}`} src={episodeAsset(a.src)} volume={a.volume ?? 1} endFrame={Math.round(a.end * fps)} />
        ),
      )}
      {embedded ? null : route.sfx.map((s, i) => (
        <Sequence key={`${s.src}-${s.at}-${i}`} from={Math.round(s.at * fps)} layout="none">
          <Audio src={episodeAsset(s.src)} volume={s.volume} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

/** 纸张按贴图原始像素平铺：每块是贴图左上角 tile 大小的一块，接着排满画布 */
const PaperTiles: React.FC<{src: string; width: number; height: number; tile: {width: number; height: number}}> = ({
  src,
  width,
  height,
  tile,
}) => (
  <div style={{position: "absolute", left: 0, top: 0, width, height, overflow: "hidden"}}>
    {paperTiles(width, height, tile).map((c) => (
      <div
        key={`${c.x}-${c.y}`}
        style={{position: "absolute", left: c.x, top: c.y, width: tile.width, height: tile.height, overflow: "hidden"}}
      >
        <Img src={src} style={{position: "absolute", left: 0, top: 0, display: "block", maxWidth: "none"}} />
      </div>
    ))}
  </div>
);

/** 播到 endFrame 收住，最后 3 帧淡出，避免在声音中间硬切出咔声 */
const FADE_FRAMES = 3;
const AudioUntil: React.FC<{src: string; volume: number; endFrame: number}> = ({src, volume, endFrame}) => (
  <Sequence durationInFrames={Math.max(1, endFrame)} layout="none">
    <Audio src={src} volume={(f) => volume * Math.max(0, Math.min(1, (endFrame - f) / FADE_FRAMES))} />
  </Sequence>
);

/** 从 at 秒开始播（追加在整轨之后的录音，例如片尾结束语）；写了 end 时同样在 end 收住、末尾 3 帧淡出 */
const AudioFrom: React.FC<{src: string; volume: number; at: number; end?: number; from?: number; fps: number}> = ({src, volume, at, end, from: skip, fps}) => {
  const from = Math.round(at * fps);
  const trim = skip === undefined ? {} : {trimBefore: Math.round(skip * fps)};
  if (end === undefined) {
    return (
      <Sequence from={from} layout="none">
        <Audio src={src} volume={volume} {...trim} />
      </Sequence>
    );
  }
  const len = Math.max(1, Math.round(end * fps) - from);
  return (
    <Sequence from={from} durationInFrames={len} layout="none">
      <Audio src={src} volume={(f) => volume * Math.max(0, Math.min(1, (len - f) / FADE_FRAMES))} {...trim} />
    </Sequence>
  );
};
