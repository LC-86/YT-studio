#!/usr/bin/env node
// One command from a public input to a checked MP4.
//
//   node scripts/build.mjs inputs/<x>.json <out.mp4>      prepare + render + check sheet
//   node scripts/build.mjs inputs/<x>.json --prepare-only  prepare only (then open Remotion Studio)
//
// Steps: copy v11 channel assets → cut/convert the voice clip → render picture + SFX →
// mux the voice at unity gain (Remotion's own mix lowers a mono WAV by 3 dB) → write
// <out>.check.jpg, a contact sheet of the moments the guide asks to check.
//
// Paths
//   audio.source / audio.clip  absolute, or relative to $YT_STUDIO_ROOT
//   $YT_STUDIO_ROOT            default: the main checkout of this git repo (works from any worktree)
//   v11 assets                 $RAYCHUI_V11_PUBLIC, default $YT_STUDIO_ROOT/samples/lab-notes-oneshot/ray-remotion-oneshot/public
//   public dir                 --public DIR, default /tmp/raychui-time-comparison/<id>/public
import {execFileSync} from "node:child_process";
import {copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync} from "node:fs";
import {dirname, isAbsolute, join, resolve} from "node:path";
import {fileURLToPath} from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const project = resolve(here, "..");
const args = process.argv.slice(2);
const opt = (name) => {
  const i = args.indexOf(name);
  return i >= 0 ? args[i + 1] : undefined;
};
const positional = args.filter((a, i) => !a.startsWith("--") && !(i > 0 && args[i - 1] === "--public"));
const [inputPath, outPath] = positional;
const prepareOnly = args.includes("--prepare-only");
const fail = (msg) => {
  console.error(`build: ${msg}`);
  process.exit(1);
};
const run = (cmd, argv, opts = {}) => execFileSync(cmd, argv, {stdio: ["ignore", "pipe", "inherit"], ...opts}).toString().trim();

if (!inputPath || (!outPath && !prepareOnly)) fail("usage: node scripts/build.mjs inputs/<x>.json <out.mp4> | --prepare-only");
const input = JSON.parse(readFileSync(resolve(inputPath), "utf8"));
if (!input.id) fail("input needs an id");

let root = process.env.YT_STUDIO_ROOT;
if (!root) {
  try {
    root = dirname(resolve(project, run("git", ["rev-parse", "--git-common-dir"], {cwd: project})));
  } catch {
    fail("set YT_STUDIO_ROOT to the YT-studio checkout that holds sources/ and samples/");
  }
}
const v11 = process.env.RAYCHUI_V11_PUBLIC ?? join(root, "samples/lab-notes-oneshot/ray-remotion-oneshot/public");
if (!existsSync(v11)) fail(`v11 asset dir not found: ${v11} (set RAYCHUI_V11_PUBLIC)`);
const pub = resolve(opt("--public") ?? `/tmp/raychui-time-comparison/${input.id}/public`);

// 1. channel assets (only what the master uses)
const files = [
  "fonts/PermanentMarker-Regular.ttf",
  "fonts/Kalam-Bold.ttf",
  "fonts/Caveat-SemiBold.ttf",
  "fonts/Caveat-Bold.ttf",
  "paper/lab-notes-canvas.png",
  "paper/caption-cream-tape-fill.png",
  "paper/tape-sage.png",
  "paper/tape-cream.png",
  "props/sticky-yellow.png",
  "props/sticky-mint.png",
  "props/sticky-kraft.png",
  "props/stamp-filed.png",
  "props/pen.png",
  "sfx/thump.wav",
  "sfx/pop.wav",
  "sfx/pop-hi.wav",
  "sfx/whoosh.wav",
];
// Zig: rest, point (1057→1045) and think (585→598) runs
for (const i of [1112, ...Array.from({length: 13}, (_, k) => 1045 + k), ...Array.from({length: 14}, (_, k) => 585 + k)]) files.push(`zig/frames/${String(i).padStart(5, "0")}.png`);
for (const rel of files) {
  const src = join(v11, rel);
  const dst = join(pub, rel);
  if (!existsSync(src)) fail(`missing v11 asset: ${src}`);
  if (existsSync(dst) && statSync(dst).size === statSync(src).size) continue;
  mkdirSync(dirname(dst), {recursive: true});
  copyFileSync(src, dst);
}

// 2. voice clip → public/audio/voice.wav (48 kHz mono PCM, original level, no fades)
const a = input.audio ?? {};
const abs = (p) => (isAbsolute(p) ? p : join(root, p));
const voice = join(pub, "audio/voice.wav");
mkdirSync(dirname(voice), {recursive: true});
if (a.clip) {
  if (!existsSync(abs(a.clip))) fail(`audio.clip not found: ${abs(a.clip)}`);
  run("ffmpeg", ["-v", "error", "-y", "-i", abs(a.clip), "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "1", voice]);
} else {
  if (!a.source || !(a.end > a.start)) fail("audio needs {source, start, end} with start < end, or {clip}");
  if (!existsSync(abs(a.source))) fail(`audio.source not found: ${abs(a.source)}`);
  run("ffmpeg", ["-v", "error", "-y", "-ss", String(a.start), "-to", String(a.end), "-i", abs(a.source), "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "1", voice]);
}
const voiceDuration = Number(run("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", voice]));
const props = join(dirname(pub), "props.json");
writeFileSync(props, JSON.stringify({...input, voiceDuration}, null, 2));
console.log(`build: public dir ${pub} (voice ${voiceDuration.toFixed(3)} s)`);

const remotion = join(project, "node_modules/.bin/remotion");
if (!existsSync(remotion)) fail(`Remotion not installed: run "npm ci" in ${project}, or link an existing node_modules there`);
if (prepareOnly) {
  console.log(`build: preview with\n  cd ${project} && npx remotion studio src/index.ts --props=${props} --public-dir=${pub}`);
  process.exit(0);
}

// 3. render picture + SFX, then mux the voice at unity gain
const out = resolve(outPath);
mkdirSync(dirname(out), {recursive: true});
const tmp = mkdtempSync("/tmp/raychui-time-comparison-render-");
const renderProps = join(tmp, "props.json");
writeFileSync(renderProps, JSON.stringify({...input, voiceDuration, voiceInPicture: false}));
execFileSync(
  remotion,
  ["render", "src/index.ts", "TimeComparison", join(tmp, "picture.mp4"), `--props=${renderProps}`, `--public-dir=${pub}`,
    "--codec=h264", "--crf=18", "--audio-codec=aac", "--audio-bitrate=192k", "--log=error"],
  {cwd: project, stdio: "inherit"},
);
const total = Number(run("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", join(tmp, "picture.mp4")]));
const where = a.clip ? `clip ${a.clip}` : `${a.start}-${a.end} s of ${a.source.split("/").pop()}`;
run("ffmpeg", [
  "-v", "error", "-y", "-i", join(tmp, "picture.mp4"), "-i", voice,
  "-filter_complex", "[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0[v];[0:a]aresample=48000[s];[v][s]amix=inputs=2:normalize=0:duration=longest[a]",
  "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
  "-metadata", `comment=${input.id}: 0-${voiceDuration.toFixed(3)} s = voice (${where}); ${voiceDuration.toFixed(3)}-${total.toFixed(2)} s = silent END HOLD`,
  out,
]);

// 4. check sheet: first glance, recap, lead, camera move, Zig's point, landing, each number, method, outro, end
const first = input.items[0].at;
const r = input.recap;
const moments = [
  ["first frame", 0.05],
  ...(r ? [["recap filed", Math.min(r.until - 0.1, (r.filedAt ?? 0) + 0.8)], ["recap → title", r.until + 0.6]] : []),
  ...(input.lead ? [["lead written", input.lead.at + 1.1]] : []),
  ...(first >= 3 ? [["camera moving down", first - 1.55]] : []),
  ["Zig points", first - 0.95],
  ["before first number", first - 0.2],
  ...input.items.map((it, i) => [`item ${i} +0.5 s`, it.at + 0.5]),
  ["Zig thinks (method)", input.method.at + 1.0],
  ["method drawn", (input.method.end ?? input.method.at + 1.4) + 0.3],
  ...(input.outro ? [["outro note", input.outro.at + 0.9]] : []),
  ["last frame", total - 0.05],
].filter(([, s]) => s >= 0 && s < total).sort((x, y) => x[1] - y[1]);
moments.forEach(([, s], i) =>
  run("ffmpeg", ["-v", "error", "-y", "-ss", s.toFixed(3), "-i", out, "-frames:v", "1", "-vf", "scale=640:-1", join(tmp, `m${String(i).padStart(2, "0")}.png`)]),
);
const sheet = out.replace(/\.mp4$/i, "") + ".check.jpg";
const cols = 3;
run("ffmpeg", ["-v", "error", "-y", "-i", join(tmp, "m%02d.png"), "-vf", `tile=${cols}x${Math.ceil(moments.length / cols)}:padding=6:color=white`, "-frames:v", "1", "-q:v", "3", sheet]);
rmSync(tmp, {recursive: true, force: true});
console.log(`build: ${out} (${total.toFixed(2)} s)`);
console.log(`build: check sheet ${sheet}: ${moments.map(([n, s]) => `${n} @${s.toFixed(2)}s`).join(" | ")}`);
