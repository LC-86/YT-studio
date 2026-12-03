// 贴片：一张图（撕边照片、剪下的截图、抠好的物件）用胶带贴在纸上，可在下面写一行标注。
// 图的撕边和投影用贴图工序 `parts make edge` 做好，这里管摆放、胶带和标注。
import type {BaseFields, Element, PartKit} from "../../stage/src/contract/schema";
import {type TapeParams, tapeSpec, tapesFrom} from "./tape";

type P = {
  src: string | {steps: Array<{t: number; v: string}>};
  width: number;
  tapes: Array<TapeParams & BaseFields>;
  caption?: string;
  before: Element[];
  children: Element[];
};

const expand = (p: P, base: BaseFields): Element => ({
  type: "group",
  ...base,
  children: [
    ...p.before,
    {type: "image", src: p.src, width: p.width, style: {display: "block"}},
    ...tapesFrom(p.tapes),
    ...p.children,
    ...(p.caption === undefined
      ? []
      : [
          {
            type: "text",
            text: p.caption,
            font: {family: "marker", size: 16, color: "muted"},
            style: {textAlign: "center", marginTop: 2},
          } satisfies Element,
        ]),
  ],
});

export default (k: PartKit) => ({
  name: "patch",
  params: k.z.strictObject({
    src: k.imageSrc,
    width: k.num(),
    tapes: k.z.array(tapeSpec(k)).default([]),
    caption: k.z.string().optional(),
    before: k.z.array(k.element).default([]),
    children: k.z.array(k.element).default([]),
  }),
  expand,
});
