#!/usr/bin/env node
// Build the Remotion public dir for one input: channel assets from the v11
// lab-notes project + the narration window cut from the episode WAV.
//
//   YT_STUDIO_ROOT=/path/to/YT-studio node scripts/prepare.mjs inputs/a.json [--public DIR]
//
// Paths:
//   input.audio.source       relative to $YT_STUDIO_ROOT (absolute also accepted)
//   v11 assets               $RAYCHUI_V11_PUBLIC, default
//                            $YT_STUDIO_ROOT/samples/lab-notes-oneshot/ray-remotion-oneshot/public
//   public dir (output)      --public DIR, default /tmp/raychui-homepage-recall/public
import {execFileSync} from "node:child_process";
import {copyFileSync, existsSync, mkdirSync, readFileSync, statSync} from "node:fs";
import {dirname, isAbsolute, join, resolve} from "node:path";
import {fileURLToPath} from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const inputPath = args.find((a) => !a.startsWith("--"));
const pubIdx = args.indexOf("--public");
const publicDir = resolve(pubIdx >= 0 ? args[pubIdx + 1] : "/tmp/raychui-homepage-recall/public");

const fail = (msg) => {
  console.error(`prepare: ${msg}`);
  process.exit(1);
};

if (!inputPath) fail("usage: node scripts/prepare.mjs inputs/<x>.json [--public DIR]");
const root = process.env.YT_STUDIO_ROOT;
if (!root) fail("set YT_STUDIO_ROOT to the YT-studio checkout that holds sources/ and samples/");
const v11 = process.env.RAYCHUI_V11_PUBLIC ?? join(root, "samples/lab-notes-oneshot/ray-remotion-oneshot/public");
if (!existsSync(v11)) fail(`v11 asset dir not found: ${v11} (set RAYCHUI_V11_PUBLIC)`);

const input = JSON.parse(readFileSync(resolve(inputPath), "utf8"));
const poses = JSON.parse(readFileSync(join(here, "../src/poses.json"), "utf8"));

const files = [
  "fonts/PermanentMarker-Regular.ttf",
  "fonts/Kalam-Bold.ttf",
  "fonts/Caveat-SemiBold.ttf",
  "fonts/Caveat-Bold.ttf",
  "fonts/Inter-500.ttf",
  "fonts/Inter-600.ttf",
  "fonts/Inter-700.ttf",
  "fonts/Inter-800.ttf",
  "paper/lab-notes-canvas.png",
  "paper/caption-cream-tape-fill.png",
  "paper/tape-sage.png",
  "paper/tape-cream.png",
  "props/sticky-yellow.png",
  "sfx/whoosh.wav",
  "sfx/thump.wav",
];
for (const [name, r] of Object.entries(poses)) {
  if (name.startsWith("_")) continue;
  for (let i = r.from; i <= r.to; i++) files.push(`zig/frames/${String(i).padStart(5, "0")}.png`);
}
// Held frames referenced directly by the master.
for (const i of [276, 585, 1112]) files.push(`zig/frames/${String(i).padStart(5, "0")}.png`);

let copied = 0;
for (const rel of new Set(files)) {
  const src = join(v11, rel);
  const dst = join(publicDir, rel);
  if (!existsSync(src)) fail(`missing v11 asset: ${src}`);
  if (existsSync(dst) && statSync(dst).size === statSync(src).size) continue;
  mkdirSync(dirname(dst), {recursive: true});
  copyFileSync(src, dst);
  copied++;
}

const a = input.audio;
const source = isAbsolute(a.source) ? a.source : join(root, a.source);
if (!existsSync(source)) fail(`narration not found: ${source}`);
const dur = a.sourceEnd - a.sourceStart;
const out = join(publicDir, a.file);
mkdirSync(dirname(out), {recursive: true});
execFileSync("ffmpeg", [
  "-v", "error", "-y",
  "-ss", String(a.sourceStart), "-t", dur.toFixed(3), "-i", source,
  "-af", `volume=${a.gainDb ?? 0}dB,afade=t=in:st=0:d=0.03,afade=t=out:st=${(dur - 0.08).toFixed(3)}:d=0.08`,
  "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", out,
]);

console.log(`prepare: ${copied} assets copied, narration ${a.sourceStart}s–${a.sourceEnd}s → ${out}`);
console.log(`prepare: public dir ready: ${publicDir}`);
