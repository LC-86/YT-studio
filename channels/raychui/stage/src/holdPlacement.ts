// 手持道具挂在手上的摆放（小炸按动作库取用时）。参数按朝右写，朝左时整体以手为轴左右镜像。
//
// 镜像分两层做：外框按镜像后的位置、旋转角、旋转中心摆好并旋转；框里的图以自己的中心翻面。
// 不能把翻面（scale -1 1）和旋转写在同一个元素上：CSS 的缩放也绕 transform-origin，
// 旋转中心不在图中央时，翻面会把整张图甩到旋转中心另一侧（握点离开手，道具像从手上反向伸出去）。

export type HoldItem = {dx: number; dy: number; width: number; rotate?: number; transformOrigin?: string};

export type HoldPlacement = {
  /** 外框左上角（相对小炸精灵框，画布像素） */
  left: number;
  top: number;
  width: number;
  rotate?: number;
  transformOrigin?: string;
  /** 框里的图是否以自己的中心左右翻面 */
  flip: boolean;
};

/** 镜像 transform-origin 的横向百分比（"14% 55%" → "86% 55%"） */
export const mirrorOrigin = (o: string | undefined) => {
  if (o === undefined) return undefined;
  const m = /^(-?\d+(?:\.\d+)?)%(.*)$/.exec(o.trim());
  return m ? `${100 - Number(m[1])}%${m[2]}` : o;
};

/** hx hy：手在精灵框里的位置（已乘显示比例）；facing：朝右 > 0，朝左 < 0 */
export const holdPlacement = (item: HoldItem, hx: number, hy: number, facing: number): HoldPlacement => {
  const right = facing > 0;
  return {
    left: right ? hx + item.dx : hx - item.dx - item.width,
    top: hy + item.dy,
    width: item.width,
    rotate: item.rotate === undefined ? undefined : right ? item.rotate : -item.rotate,
    transformOrigin: right ? item.transformOrigin : mirrorOrigin(item.transformOrigin),
    flip: !right,
  };
};
