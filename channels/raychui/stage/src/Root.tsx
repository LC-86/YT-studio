import React from "react";
import {type CalculateMetadataFunction, Composition} from "remotion";
import type {EpisodeData} from "./contract/schema";
import {formatProblems, validateEpisode} from "./contract/validate";
import {loadFonts} from "./fonts";
import {Stage} from "./Stage";
import {VIDEO} from "./theme";

loadFonts();

// 数据通过 inputProps 传入（渲染脚本或 `remotion studio --props=<文件>`）。
// 不合法时在这里抛错，渲染不会开始。
const calculateMetadata: CalculateMetadataFunction<EpisodeData> = ({props}) => {
  const r = validateEpisode(props as unknown as {layout: unknown; route: unknown; words: unknown});
  if (!r.ok) {
    throw new Error(`本期数据不合法：\n${formatProblems(r.problems)}`);
  }
  return {durationInFrames: Math.round(r.data.route.duration * VIDEO.fps), props: r.data};
};

export const RemotionRoot: React.FC = () => (
  <Composition
    id="Stage"
    component={Stage}
    fps={VIDEO.fps}
    width={VIDEO.width}
    height={VIDEO.height}
    durationInFrames={1}
    defaultProps={{} as EpisodeData}
    calculateMetadata={calculateMetadata}
  />
);
