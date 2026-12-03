import React from "react";
import {Composition, getInputProps} from "remotion";
import A from "../inputs/a.json";
import {HomepageRecall} from "./HomepageRecall";
import {validateInput, type RecallInput} from "./input";
import {loadFonts} from "./fonts";
import {FPS, HEIGHT, WIDTH} from "./theme";

loadFonts();

// Remotion merges --props over defaultProps key by key. Only fall back to A when
// no props were passed, so a B input can never silently inherit A's fields.
const passed = getInputProps();
const defaults = (Object.keys(passed).length ? {} : A) as RecallInput;

export const RemotionRoot: React.FC = () => (
  <Composition
    id="HomepageRecall"
    component={HomepageRecall}
    fps={FPS}
    width={WIDTH}
    height={HEIGHT}
    durationInFrames={Math.round(A.durationSec * FPS)}
    defaultProps={defaults}
    calculateMetadata={({props}) => {
      const anchors = validateInput(props);
      return {durationInFrames: anchors.duration};
    }}
  />
);
