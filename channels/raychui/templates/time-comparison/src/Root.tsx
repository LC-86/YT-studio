import React from "react";
import {Composition, getInputProps} from "remotion";
import P31 from "../inputs/p31.json";
import {loadFonts} from "./fonts";
import {validate, type ComparisonInput} from "./input";
import {TimeComparison} from "./TimeComparison";
import {FPS, HEIGHT, WIDTH} from "./theme";

loadFonts();

// Remotion merges --props over defaultProps key by key. Only fall back to P31 when no
// props were passed, so another input can never silently inherit P31's fields.
const passed = getInputProps();
const defaults = (Object.keys(passed).length ? {} : P31) as ComparisonInput;

export const RemotionRoot: React.FC = () => (
  <Composition
    id="TimeComparison"
    component={TimeComparison}
    fps={FPS}
    width={WIDTH}
    height={HEIGHT}
    durationInFrames={600}
    defaultProps={defaults}
    calculateMetadata={({props}) => ({durationInFrames: validate(props).duration})}
  />
);
