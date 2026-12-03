// 会动的贴纸：剪下来贴在纸上的电视、手机等，纸边、胶带、外框都不动，只有窗口里的画面在播。
// 画面是序列帧，按片内时间 clip.start–clip.end 播，之外停住（镜头拉远时停在当时那一帧）。
import type {BaseFields, Element, PartKit} from "../../stage/src/contract/schema";
import {type TapeParams, tapeSpec, tapesFrom} from "./tape";

type Box = {x: number; y: number; width: number; height: number};
type P = {
  frame: string;
  width: number;
  clip: {src: string; fps: number; count: number; start: number; end: number};
  window?: Box;
  frameSize?: {width: number; height: number};
  tapes: Array<TapeParams & BaseFields>;
  caption?: {kicker?: string; title?: string; note?: string};
  children: Element[];
};

const pct = (v: number, of: number) => `${(v / of) * 100}%`;

const expand = (p: P, base: BaseFields): Element => {
  const w = p.window;
  const fs = p.frameSize;
  const box =
    w && fs
      ? {x: pct(w.x, fs.width), y: pct(w.y, fs.height), width: pct(w.width, fs.width), height: pct(w.height, fs.height)}
      : {x: 0, y: 0, width: "100%", height: "100%"};
  const cap = p.caption;
  const captionLines: Element[] = cap
    ? [
        ...(cap.kicker === undefined
          ? []
          : [{type: "text", text: cap.kicker, font: {family: "marker", size: 16, color: "coral", lineHeight: 1}} satisfies Element]),
        ...(cap.title === undefined
          ? []
          : [
              {
                type: "text",
                text: cap.title,
                font: {family: "marker", size: 26, color: "navy", lineHeight: 0.92, stroke: {width: 1.1, color: "navy"}},
              } satisfies Element,
            ]),
        ...(cap.note === undefined
          ? []
          : [
              {
                type: "text",
                text: cap.note,
                font: {family: "hand", size: 17, color: "muted", lineHeight: 1},
                style: {marginTop: 0},
              } satisfies Element,
            ]),
      ]
    : [];
  return {
    type: "group",
    ...base,
    children: [
      {
        type: "group",
        position: "relative",
        width: p.width,
        children: [
          {
            type: "group",
            position: "relative",
            width: p.width,
            style: {lineHeight: 0},
            children: [
              {type: "image", src: p.frame, width: p.width, style: {display: "block"}},
              {
                type: "group",
                show: [{from: p.clip.start}],
                ...box,
                z: 2,
                ...(w ? {style: {overflow: "hidden"}} : {}),
                children: [
                  {
                    type: "frames",
                    src: p.clip.src,
                    fps: p.clip.fps,
                    count: p.clip.count,
                    clock: {start: p.clip.start, end: p.clip.end},
                    width: "100%",
                    height: "100%",
                    style: w ? {display: "block", objectFit: "fill"} : {display: "block"},
                  },
                ],
              },
              ...tapesFrom(p.tapes),
            ],
          },
          ...(cap ? [{type: "group", rotate: -1.5, style: {marginTop: -2, marginLeft: 10}, children: captionLines} satisfies Element] : []),
          ...p.children,
        ],
      },
    ],
  };
};

export default (k: PartKit) => {
  const box = k.z.strictObject({x: k.num(), y: k.num(), width: k.num(), height: k.num()});
  return {
    name: "live-sticker",
    params: k.z
      .strictObject({
        frame: k.assetPath,
        width: k.num(),
        clip: k.z.strictObject({
          src: k.framesSrc,
          fps: k.num().refine((v) => v > 0, "fps 必须大于 0"),
          count: k.z.number().int().positive(),
          start: k.time(),
          end: k.time(),
        }),
        window: box.optional(),
        frameSize: k.z.strictObject({width: k.num(), height: k.num()}).optional(),
        tapes: k.z.array(tapeSpec(k)).default([]),
        caption: k.z
          .strictObject({kicker: k.z.string().optional(), title: k.z.string().optional(), note: k.z.string().optional()})
          .optional(),
        children: k.z.array(k.element).default([]),
      })
      .refine((p) => (p.window === undefined) === (p.frameSize === undefined), {
        message: "window 和 frameSize 要一起写（窗口位置按外框贴图的原始像素算）",
        path: ["window"],
      })
      .refine((p) => p.clip.end > p.clip.start, {message: "clip.end 必须晚于 clip.start", path: ["clip", "end"]}),
    expand,
  };
};
