// 前景小炸（route.json 的 front）：画在画面坐标里，不随镜头动；压在画布之上、字幕之下。
// 位置和大小的算法在 front.ts；画面是渲染脚本按 front.actions 从动作库重画取用的结果（FrontPlan）。
import React from "react";
import {Img, staticFile, useVideoConfig} from "remotion";
import type {Clock} from "./anim";
import type {Front, Route} from "./contract/schema";
import {type FrontPlan, canvasZigOnScreen, frontAt, frontFrame, frontStart, resolveFrontKeys} from "./front";
import type {ZigPlan} from "./zigPlan";

/** 渲染脚本把前景小炸的取用目录接到 Remotion public 的这个位置 */
export const FRONT_PUBLIC = "zig-front";
/** 在画布之上、字幕（zIndex 50）之下 */
export const FRONT_Z = 40;

export const FrontZigLayer: React.FC<{route: Route; front: Front; c: Clock; plan?: FrontPlan; zigPlan?: ZigPlan}> = ({
  route,
  front,
  c,
  plan,
  zigPlan,
}) => {
  const {width, height} = useVideoConfig();
  if (c.t < frontStart(front)) return null;
  if (!plan) throw new Error("前景小炸要先从动作库取用（用 npm run render 渲染）");
  const frame = {width, height};
  const keys = resolveFrontKeys(front, frame, (t) => canvasZigOnScreen(route, zigPlan, frame, t));
  const at = frontAt(keys, c.t);
  const s = at.height / plan.sprite.height;
  const file = plan.files[plan.frames[frontFrame(plan, c.t) - plan.first]];
  return (
    <div
      style={{
        position: "absolute",
        left: at.x - plan.sprite.feetX * s,
        top: at.y - plan.sprite.feetY * s,
        width: plan.sprite.width * s,
        height: at.height,
        zIndex: FRONT_Z,
        pointerEvents: "none",
      }}
    >
      <Img src={staticFile(`${FRONT_PUBLIC}/${file}`)} style={{width: "100%", height: "100%", display: "block"}} />
    </div>
  );
};
