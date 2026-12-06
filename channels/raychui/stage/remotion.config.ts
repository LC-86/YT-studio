// 只影响 `npx remotion studio/render` 命令行；渲染脚本 scripts/render.ts 自己传参。
import {Config} from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
Config.setDefaultPremountInSeconds(2);
