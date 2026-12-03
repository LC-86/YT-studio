// 便签：一张带投影的便利贴，上面手写几行字。不写 headline 是小便签（小标题 + 正文），
// 写了 headline 是备忘（小标题 + 大标题 + 正文）。字是实时排的，换文字不用重做贴图。
import type {BaseFields, Element, PartKit} from "../../stage/src/contract/schema";
import {LIBRARY_PREFIX, STICKY_PAPERS} from "./library";
import {type TapeParams, tapeSpec, tapesFrom} from "./tape";

type P = {
  paper?: (typeof STICKY_PAPERS)[number];
  src?: string;
  width: number;
  title?: string;
  headline?: string;
  body?: string;
  ink: string;
  tapes: Array<TapeParams & BaseFields>;
  children: Element[];
};

const expand = (p: P, base: BaseFields): Element => {
  const memo = p.headline !== undefined;
  const text: Element[] = [];
  if (p.title !== undefined) {
    text.push(
      memo
        ? {type: "text", text: p.title, font: {family: "marker", size: 18, color: "coral"}, style: {marginBottom: 6}}
        : {type: "text", text: p.title, font: {family: "marker", size: 16, color: "coral"}},
    );
  }
  if (memo) {
    text.push({
      type: "text",
      text: p.headline as string,
      font: {family: "marker", size: 28, color: p.ink, lineHeight: 1, stroke: {width: 1.2, color: p.ink}},
    });
  }
  if (p.body !== undefined) {
    text.push(
      memo
        ? {type: "text", text: p.body, font: {family: "hand", size: 20, color: p.ink}, style: {marginTop: 8}}
        : {
            type: "text",
            text: p.body,
            font: {family: "hand", size: 20, color: p.ink, lineHeight: 1.05},
            style: {whiteSpace: "pre-line", marginTop: 4},
          },
    );
  }
  const inset = memo ? {x: 22, right: 20, y: 32} : {x: 16, right: 14, y: 28};
  return {
    type: "group",
    ...base,
    children: [
      {
        type: "group",
        position: "relative",
        width: p.width,
        children: [
          {type: "image", src: p.src ?? `${LIBRARY_PREFIX}sticky/${p.paper}.png`, width: p.width, style: {display: "block"}},
          {type: "group", ...inset, children: text},
          ...tapesFrom(p.tapes),
          ...p.children,
        ],
      },
    ],
  };
};

export default (k: PartKit) => ({
  name: "sticky-note",
  params: k.z
    .strictObject({
      paper: k.z.enum(STICKY_PAPERS).optional(),
      src: k.assetPath.optional(),
      width: k.num(),
      title: k.z.string().optional(),
      headline: k.z.string().optional(),
      body: k.z.string().optional(),
      ink: k.color.default("muted"),
      tapes: k.z.array(tapeSpec(k)).default([]),
      children: k.z.array(k.element).default([]),
    })
    .refine((p) => (p.paper === undefined) !== (p.src === undefined), "paper（库里的便签纸）和 src（自己做的便签贴图）写且只写一个"),
  expand,
});
