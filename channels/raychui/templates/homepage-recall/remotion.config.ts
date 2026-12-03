import {Config} from "@remotion/cli/config";

// Same toolchain settings as the v11 lab-notes project.
Config.setRspack(true);
Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(92);
Config.setDefaultPremountInSeconds(2);
