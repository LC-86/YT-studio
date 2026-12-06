// 结束语按钮（route.json 的 front.buttons）和身后画布的虚化（front.backdrop）。
// 按钮画在画面坐标里，压在画布之上、前景小炸之下（FRONT_Z 40），手指指到按钮时盖住按钮。
// 按一下的动画和点击线与结束语预览（episodes/01-page-three/outro/render_preview.py）同一套：
// 缩到 0.86 再弹回、略过冲（0.45 秒）；点击线 0.5 秒淡出。
import React from "react";
import {Img} from "remotion";
import type {Clock} from "./anim";
import type {Front} from "./contract/schema";
import {episodeAsset} from "./elements";
import {type Frame, toScreen} from "./front";

/** 在前景小炸（40）之下、画布之上 */
export const BUTTONS_Z = 35;

const smooth = (u: number) => {
  const v = Math.max(0, Math.min(1, u));
  return v * v * (3 - 2 * v);
};

/** t 时刻身后画布的模糊半径（画面像素），没有虚化时为 0 */
export const backdropBlur = (front: Front | undefined, frame: Frame, t: number): number => {
  const b = front?.backdrop;
  if (!b || t <= b.from) return 0;
  return toScreen(front, frame).len(b.blur) * smooth((t - b.from) / (b.to - b.from));
};

/** 按下后 u 秒的缩放 */
export const pressScale = (u: number): number => {
  if (u < 0 || u >= 0.45) return 1;
  const p = u / 0.45;
  return p < 0.7 ? 1 - 0.14 * Math.sin(Math.PI * Math.min(p / 0.7, 1)) : 1 + 0.03 * Math.sin((Math.PI * (p - 0.7)) / 0.3);
};

export const OutroButtons: React.FC<{front: Front; c: Clock; frame: Frame}> = ({front, c, frame}) => {
  const b = front.buttons;
  if (!b || c.t < b.from) return null;
  const m = toScreen(front, frame);
  const fade = smooth((c.t - b.from) / (b.to - b.from));
  return (
    <div style={{position: "absolute", inset: 0, zIndex: BUTTONS_Z, opacity: fade, pointerEvents: "none"}}>
      {b.items.map((it) => {
        const u = c.t - it.at;
        const s = pressScale(u);
        const w = m.len(it.width);
        const h = m.len(it.height);
        return (
          <React.Fragment key={it.id}>
            <Img
              src={episodeAsset(u >= 0 ? it.on : it.off)}
              style={{
                position: "absolute",
                left: m.x(it.x) + (w - w * s) / 2,
                top: m.len(it.y) + (h - h * s) / 2,
                width: w * s,
                height: h * s,
                display: "block",
              }}
            />
            {it.burst && u >= 0 && u < 0.5 ? (
              <Img
                src={episodeAsset(it.burst.src)}
                style={{
                  position: "absolute",
                  left: m.x(it.burst.x),
                  top: m.len(it.burst.y),
                  width: m.len(it.burst.width),
                  height: m.len(it.burst.height),
                  opacity: 1 - u / 0.5,
                  display: "block",
                }}
              />
            ) : null}
          </React.Fragment>
        );
      })}
    </div>
  );
};
