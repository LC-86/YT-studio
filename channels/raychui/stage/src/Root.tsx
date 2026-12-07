import React from "react";
import {type CalculateMetadataFunction, Composition} from "remotion";
import {formatProblems, validateEpisode} from "./contract/validate";
import {loadFonts} from "./fonts";
import {ShortLayout, type ShortLayoutProps} from "./ShortLayout";
import {shortLength, ZONES} from "./shortZones";
import {Stage, type StageProps} from "./Stage";
import {frameOf, VIDEO} from "./theme";

loadFonts();

// 数据通过 inputProps 传入（渲染脚本或 `remotion studio --props=<文件>`）。
// 不合法时在这里抛错，渲染不会开始。小炸按动作库取用时，渲染脚本另传取用结果 zig。
export const calculateMetadata: CalculateMetadataFunction<StageProps> = ({props}) => {
  const r = validateEpisode(props as unknown as {layout: unknown; route: unknown; words: unknown});
  if (!r.ok) {
    throw new Error(`本期数据不合法：\n${formatProblems(r.problems)}`);
  }
  if (r.data.route.zig.source.kind === "library" && !props.zig) {
    throw new Error("小炸按动作库取用（zig.source.kind = library），缺少取用结果；请用 npm run render 渲染");
  }
  if (r.data.route.front && !props.front) {
    throw new Error("有前景小炸（route.json 的 front），缺少取用结果；请用 npm run render 渲染");
  }
  const frame = frameOf(r.data.route);
  return {
    durationInFrames: Math.round(r.data.route.duration * VIDEO.fps),
    width: frame.width,
    height: frame.height,
    props: {...r.data, ...(props.zig ? {zig: props.zig} : {}), ...(props.front ? {front: props.front} : {})},
  };
};

// 竖版 Shorts 的分区版式（npm run short -- make，Shorts 设计里写了 zones 时）：画布镜头画进左右贴边的画面条，外面是 1080×1920 的版面；
// ui 为 true 时叠 Shorts 播放界面示意（只给 stills --ui 自查用）
export const calculateShortMetadata: CalculateMetadataFunction<ShortLayoutProps> = async (args) => {
  if (!args.props.short) throw new Error("缺少分区版式（short）；请用 npm run short -- make 渲染");
  const base = await calculateMetadata({...args, props: args.props as StageProps} as never);
  return {
    durationInFrames: Math.round(shortLength(args.props.short) * VIDEO.fps),
    width: ZONES.width,
    height: ZONES.height,
    props: {...(base.props as StageProps), short: args.props.short, ...(args.props.ui ? {ui: true} : {})},
  };
};

export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="Stage"
      component={Stage}
      fps={VIDEO.fps}
      width={VIDEO.width}
      height={VIDEO.height}
      durationInFrames={1}
      defaultProps={{} as StageProps}
      calculateMetadata={calculateMetadata}
    />
    <Composition
      id="Short"
      component={ShortLayout}
      fps={VIDEO.fps}
      width={ZONES.width}
      height={ZONES.height}
      durationInFrames={1}
      defaultProps={{} as ShortLayoutProps}
      calculateMetadata={calculateShortMetadata}
    />
  </>
);
