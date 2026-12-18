import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {copyFileSync, mkdirSync, readFileSync, readdirSync, realpathSync, renameSync, rmSync, writeFileSync} from "node:fs";
import path from "node:path";
import {VERSION} from "remotion/version";
import type {EpisodeData} from "../../src/contract/schema";
import {framePath, listAssets} from "../../src/contract/validate";
import {PAPER_PREFIX, VIDEO} from "../../src/theme";
import {holdClock} from "../../src/anim";
import type {ZigPlan} from "../../src/zigPlan";
import type {FrontPlan} from "../../src/front";
import {PARTS_MANIFEST, STAGE_MANIFEST, readManifest} from "./media";
import {plan, segmentFrames} from "./segments";
import {atomic, bj, checkPlan, hash, type Job, read, segment, verifySegment, verifyVideo} from "../remote-agent";

export type Target = Pick<Job, "job_id" | "epoch" | "platform" | "machine_name" | "browser_version">;
export const fingerprint = (metadata: Omit<Job, "fingerprint">, manifest: string) => createHash("sha256").update(JSON.stringify(metadata)).update(manifest).digest("hex");

// 只从结构化画面字段取引用，不把任意字幕、文件夹或素材根当清单。序列帧按声明的 count 展开。
export const pictureFiles = (data: EpisodeData, range?: [number, number]) => {
  const files = new Set(listAssets(data).filter((r) => !/^(audio|sfx)\[/.test(r.path)).map((r) => r.asset));
  const visit = (value: unknown) => {
    if (!value || typeof value !== "object") return;
    const {src, count, frame, fps, kind, clock} = value as Record<string, unknown>;
    if (typeof src === "string") {
      if (typeof count === "number") {
        // 与 Zig、frames 和 live-sticker 的取帧时钟一致；短样片不应传整期序列。
        const {start, end} = (clock ?? value) as {start?: number; end?: number};
        const index = (t: number) => kind === "sequence" ? Math.round(t * Number(fps)) : Math.floor(holdClock(t, start!, end!) * Number(fps));
        const clipped = range && typeof fps === "number" && (kind === "sequence" || (start !== undefined && end !== undefined));
        const first = clipped ? Math.max(0, Math.min(count - 1, index(range[0] / VIDEO.fps))) : 0;
        const last = clipped ? Math.min(count - 1, index(range[1] / VIDEO.fps)) : count - 1;
        for (let n = first; n <= last; n++) files.add(framePath(src, n));
      } else files.add(src);
    } else if (src && typeof src === "object" && "steps" in src) {
      for (const step of src.steps as {v: string}[]) files.add(step.v);
    }
    if (typeof frame === "string") files.add(frame);
    Object.values(value).forEach(visit);
  };
  visit(data.layout);
  visit(data.route.zig.source);
  return files;
};

export const copyPicture = (root: string, rel: string, dest: string) => {
  if (rel.split("/").some((p) => !p || p.startsWith(".") || /[:\\\x00-\x1f]/.test(p) || /^(?:evidence|proof|secrets?|voice|audio|raw|证据|原声)$/i.test(p)) ||
      !/\.(png|webp|jpe?g|gif|ttf)$/i.test(rel)) throw Error(`非画面白名单素材：${rel}`);
  const base = realpathSync(root);
  const file = realpathSync(path.join(base, rel));
  if (!file.startsWith(base + path.sep) || file !== path.join(base, rel)) throw Error(`素材路径越界或含链接：${rel}`);
  // 不允许把音频、密钥等改个后缀塞进任务包。
  const head = readFileSync(file).subarray(0, 12).toString("hex");
  if (!/^(89504e470d0a1a0a|ffd8ff|47494638|52494646........57454250|00010000|4f54544f)/.test(head)) throw Error(`素材格式不符：${rel}`);
  mkdirSync(path.dirname(dest), {recursive: true});
  copyFileSync(file, dest);
};

export const exportJob = async (dir: string, target: Target, bundle: string, publicDir: string,
  data: EpisodeData, zig: ZigPlan | undefined, front: FrontPlan | undefined,
  {width, height, fps, durationInFrames}: {width: number; height: number; fps: number; durationInFrames: number}, range: [number, number]) => {
  if (range[0] < 0 || range[1] >= durationInFrames || range[1] < range[0]) throw Error("帧范围越界");
  const meta = {...target, schema: "raychui.render_job.v1" as const, width, height, fps, frames: range[1] - range[0] + 1,
    segments: plan(range, segmentFrames()), remotion_version: VERSION};
  const props = {...data, route: {...data.route, audio: [], sfx: []}, zig, front};
  const dest = path.join(dir, "bundle");
  mkdirSync(dir, {recursive: true});
  // 仅本机 --video-only 可在上次保留的段目录里重建输入；远端导出必须是全新的白名单目录。
  const cached = readdirSync(dir, {withFileTypes: true});
  if (cached.some((e) => target.platform !== process.platform || !e.isFile() || !/^seg-\d+-\d+\.(mp4|json)$/.test(e.name))) {
    throw Error(`任务包输出目录必须为空：${dir}`);
  }
  mkdirSync(dest);
  const names = ["props.json", "remote-agent.ts"];
  atomic(path.join(dir, "props.json"), props);
  copyFileSync(path.join(import.meta.dirname, "../remote-agent.ts"), path.join(dir, "remote-agent.ts"));
  // 只拷构建产物，不递归复制 public（含整库链接）或源码 map。
  for (const name of readdirSync(bundle).filter((n) => /^(index\.html|favicon\.ico|[\w.-]+\.(js|css|wasm))$/.test(n))) {
    const src = path.join(bundle, name);
    const dst = path.join(dest, name);
    if (name.endsWith(".js")) writeFileSync(dst, readFileSync(src, "utf8").replace(/^\/\/# sourceMappingURL=.*$/gm, ""));
    else if (name === "index.html") writeFileSync(dst, readFileSync(src, "utf8").replace(/window\.remotion_cwd = .*?;<\/script>/, 'window.remotion_cwd = ".";</script>'));
    else copyFileSync(src, dst);
    names.push(`bundle/${name}`);
  }
  const add = (group: string, rel: string) => {
    const name = `bundle/public/${group}/${rel}`;
    copyPicture(path.join(publicDir, group), rel, path.join(dir, name));
    names.push(name);
  };
  for (const manifest of [STAGE_MANIFEST, PARTS_MANIFEST]) {
    for (const r of await readManifest(manifest)) if (/^(stage|paper)\//.test(r.path)) add(r.path.split("/")[0], r.path.slice(6));
  }
  for (const asset of pictureFiles(props, range)) if (!asset.startsWith(PAPER_PREFIX)) add("episode", asset);
  for (const file of zig?.files ?? []) add("zig-take", file);
  for (const file of front?.files ?? []) add("zig-front", file);
  let manifest = "";
  for (const name of names.sort()) manifest += `${await hash(path.join(dir, name))}  ${name}\n`;
  const j: Job = {...meta, fingerprint: fingerprint(meta, manifest)};
  checkPlan(j);
  atomic(path.join(dir, "job.json"), j);
  writeFileSync(path.join(dir, "manifest.sha256"), manifest + `${await hash(path.join(dir, "job.json"))}  job.json\n`);
  return j;
};

export const finishJob = async (dir: string, out: string, audio?: string, epoch?: number) => {
  const j: Job = read(path.join(dir, "job.json"));
  checkPlan(j);
  if (epoch !== undefined && epoch !== j.epoch) throw Error("拒收旧 epoch");
  const parts = [];
  for (const i of j.segments.keys()) parts.push(await verifySegment(dir, j, i));
  const list = path.join(dir, `concat-${process.pid}.txt`);
  const tmp = `${out}.${process.pid}.part.mp4`;
  mkdirSync(path.dirname(out), {recursive: true});
  try {
    // 容器 duration 可能被舍入到毫秒。按累计帧数给 concat 微秒级切点，防止长片累积漂移。
    const offset = (n: number) => Math.round((n - j.segments[0][0]) * 1e6 / j.fps);
    writeFileSync(list, j.segments.map(([a, b], i) => `file ${path.basename(segment(dir, j, i))}.mp4\nduration ${(offset(b + 1) - offset(a)) / 1e6}\n`).join(""));
    execFileSync("ffmpeg", ["-v", "error", "-nostdin", "-f", "concat", "-i", list,
      ...(audio ? ["-i", audio, "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-ar", "48000", "-b:a", "320k"] : ["-an"]),
      "-map_metadata", "-1", "-c:v", "copy", "-movflags", "+faststart", "-y", tmp]);
    await verifyVideo(tmp, j, Boolean(audio));
    const receipt = {...j, parts, audio: Boolean(audio), sha256: await hash(tmp), finished_at_bj: bj()};
    renameSync(tmp, out);
    atomic(path.join(path.dirname(out), "finish-receipt.json"), receipt);
  } finally {
    rmSync(list, {force: true});
    rmSync(tmp, {force: true});
  }
};
