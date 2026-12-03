import {Config} from "@remotion/cli/config";
import {readFileSync} from "node:fs";
import {resolve} from "node:path";

// Same toolchain settings as the v11 lab-notes project.
Config.setRspack(true);
Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(92);
Config.setDefaultPremountInSeconds(2);

/*
 * Keep the read window sealed in the encoded MP4, not just in the frames.
 * H.264 B-frames borrow from the next frame, so the last blank frame before
 * the reveal would otherwise carry faint traces of the copy. Forcing a
 * keyframe (closed GOP) on the reveal and cover frames stops any prediction
 * across either edge. The frames come from the --props file passed to
 * `remotion render`; without it, B-frames are switched off instead.
 */
const propsArg = (): string | null => {
  const argv = process.argv;
  const i = argv.findIndex((a) => a === "--props" || a.startsWith("--props="));
  if (i < 0) return null;
  return argv[i].startsWith("--props=") ? argv[i].slice("--props=".length) : (argv[i + 1] ?? null);
};

const readWindow = (): {reveal: number; cover: number} | null => {
  const arg = propsArg();
  if (!arg) return null;
  try {
    const p = JSON.parse(arg.trim().startsWith("{") ? arg : readFileSync(resolve(arg), "utf8"));
    const reveal = Math.round((p.reveal.at - p.audio.sourceStart) * 60);
    const cover = reveal + p.reveal.readFrames;
    return Number.isInteger(reveal) && Number.isInteger(cover) ? {reveal, cover} : null;
  } catch {
    return null;
  }
};

const win = readWindow();

Config.overrideFfmpegCommand(({args}) => {
  const c = args.indexOf("-c:v");
  if (c < 0 || args[c + 1] === "copy") return args;
  const extra = win ? ["-force_key_frames", `expr:eq(n,${win.reveal})+eq(n,${win.cover})`] : ["-bf", "0"];
  const out = args.lastIndexOf("-y");
  return out < 0 ? [...args.slice(0, -1), ...extra, args[args.length - 1]] : [...args.slice(0, out), ...extra, ...args.slice(out)];
});
