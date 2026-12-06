// 从动作库取用小炸（route.json 的 zig.source.kind = "library"）。
//
// zig.actions 逐项写成动作库的轨道（channels/raychui/zig/README.md「轨道文件」）：动作名、朝向、开始时刻，
// 末项结束 = 轨道 end。走路段的距离取路线在该段起止时刻的横向位移：沿朝向前进时交给动作库按时到达
// （动作库随速度调步频和步幅，跟不上就滑步并标出）；横向不动或反向移动时只给时间，按 v11 滑步。
// 取用结果缓存在 .work/zig/<轨道与动作库的指纹>/，同一条轨道不重复取用。
import {execFile} from "node:child_process";
import {createHash} from "node:crypto";
import {existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync} from "node:fs";
import path from "node:path";
import {promisify} from "node:util";
import type {Front, Route} from "../../src/contract/schema";
import {DEFAULT_FRONT_RESOLUTION, type FrontPlan} from "../../src/front";
import type {Problem} from "../../src/contract/validate";
import {type ZigPlan, type ZigWalk, pathAt} from "../../src/zigPlan";

const run = promisify(execFile);
const ROOT = path.resolve(import.meta.dirname, "../..");
export const ZIG_DIR = path.resolve(ROOT, "../zig");
/** 动作库的精灵：644×874，脚底点 (322, 849)（channels/raychui/zig/README.md） */
export const ZIG_SPRITE = {width: 644, height: 874, feetX: 322, feetY: 849};
/** 横向位移小于这么多画布像素的走路段算没有移动 */
const MIN_TRAVEL = 1;

export class ZigTakeError extends Error {
  constructor(public problems: Problem[]) {
    super(problems.map((p) => `${p.file} › ${p.path}：${p.message}`).join("\n"));
  }
}

type TrackAction = {at: number; action: string; facing: "right" | "left"; distance?: number};
export type Track = {fps: 30; spriteScale: number; end: number; actions: TrackAction[]; resolution?: number};

/** 路线 → 动作库轨道 */
export const buildTrack = (zig: Route["zig"]): Track => ({
  fps: 30,
  spriteScale: zig.height / ZIG_SPRITE.height,
  end: zig.actions[zig.actions.length - 1].end,
  actions: zig.actions.map((a) => {
    const out: TrackAction = {at: a.start, action: a.action, facing: a.facing};
    if (a.action === "walk") {
      const along = (pathAt(zig.path, a.end).x - pathAt(zig.path, a.start).x) * (a.facing === "right" ? 1 : -1);
      if (along >= MIN_TRAVEL) out.distance = Math.round(along * 1000) / 1000;
    }
    return out;
  }),
});

const fingerprint = (track: Track): string => {
  const h = createHash("sha256").update(JSON.stringify(track));
  h.update(readFileSync(path.join(ZIG_DIR, "library/clips.json")));
  for (const dir of ["zigkit", "engine/canvas", "engine/doodle"]) {
    for (const f of readdirSync(path.join(ZIG_DIR, dir)).sort()) {
      if (f.endsWith(".py")) h.update(f).update(readFileSync(path.join(ZIG_DIR, dir, f)));
    }
  }
  return h.digest("hex").slice(0, 20);
};

type TakeJson = {
  fps: number;
  firstFrame: number;
  spriteScale: number;
  sprite: {width: number; height: number; anchor: [number, number]};
  resolution?: number;
  actions: Array<{
    action: string;
    facing: "right" | "left";
    start: number;
    end: number;
    firstFrame: number;
    lastFrame: number;
    /** 走路后接别的动作：收脚站定的最后一帧（含） */
    settleLast?: number;
    gait?: {cadence: number; stride: number; speed: number; needed: number; slide: boolean};
  }>;
  frames: Array<{frame: number; file: string; x: number; facing: "right" | "left"; hands: {L: [number, number]; R: [number, number]}}>;
};

/** 取用目录（已有就直接用）。返回目录和其中 zig.json 的内容 */
export const runTake = async (
  track: Track,
  cacheRoot = path.join(ROOT, ".work/zig"),
  problemPath = "zig",
): Promise<{dir: string; take: TakeJson}> => {
  const dir = path.join(cacheRoot, fingerprint(track));
  if (!existsSync(path.join(dir, "zig.json"))) {
    const tmp = `${dir}.part-${process.pid}`;
    rmSync(tmp, {recursive: true, force: true});
    mkdirSync(tmp, {recursive: true});
    const trackFile = path.join(tmp, "track.json");
    writeFileSync(trackFile, `${JSON.stringify(track, null, 1)}\n`);
    try {
      await run(path.join(ZIG_DIR, "zig"), ["take", "--track", trackFile, "--out", tmp], {maxBuffer: 1 << 24});
    } catch (err) {
      rmSync(tmp, {recursive: true, force: true});
      const e = err as {stderr?: string; message: string};
      const msg = (e.stderr || e.message).trim();
      const m = /track error: actions\[(\d+)\]: (.*)/.exec(msg);
      throw new ZigTakeError([
        m
          ? {file: "route.json", path: `${problemPath}.actions[${m[1]}]`, message: `动作库不能取用：${m[2]}`}
          : {file: "route.json", path: problemPath, message: `动作库取用失败：${msg}`},
      ]);
    }
    rmSync(dir, {recursive: true, force: true});
    renameSync(tmp, dir);
  }
  return {dir, take: JSON.parse(readFileSync(path.join(dir, "zig.json"), "utf8")) as TakeJson};
};

/** 取用结果 → 底座用的 ZigPlan */
export const toPlan = (zig: Route["zig"], track: Track, take: TakeJson): ZigPlan => {
  if (take.sprite.height !== ZIG_SPRITE.height || take.sprite.width !== ZIG_SPRITE.width) {
    throw new Error(`动作库的精灵尺寸变了（${take.sprite.width}×${take.sprite.height}），底座按 ${ZIG_SPRITE.width}×${ZIG_SPRITE.height} 换算`);
  }
  const files: string[] = [];
  const index = new Map<string, number>();
  const frames = take.frames.map((f): ZigPlan["frames"][number] => {
    let i = index.get(f.file);
    if (i === undefined) {
      i = files.length;
      files.push(f.file);
      index.set(f.file, i);
    }
    return [i, f.x, f.facing === "left" ? -1 : 1, f.hands.L[0], f.hands.L[1], f.hands.R[0], f.hands.R[1]];
  });
  const lastFrame = take.firstFrame + take.frames.length - 1;
  const walks: ZigWalk[] = [];
  let prevStepsLast = -Infinity;
  zig.actions.forEach((a, i) => {
    if (a.action !== "walk") return;
    const got = take.actions[i];
    const from = pathAt(zig.path, a.start);
    const to = pathAt(zig.path, a.end);
    const secs = a.end - a.start;
    const along = (to.x - from.x) * (a.facing === "right" ? 1 : -1);
    const timed = track.actions[i].distance !== undefined;
    const gait = got.gait;
    let mode: ZigWalk["mode"] = "steps";
    let reason: ZigWalk["reason"];
    if (!timed) {
      mode = "slide";
      reason = Math.abs(to.x - from.x) < MIN_TRAVEL ? "no-travel" : "backward";
    } else if (gait?.slide) {
      mode = "slide";
      reason = gait.needed > gait.speed ? "too-fast" : "too-slow";
    }
    // 下一个动作的第一帧仍是走路的最后一个姿势，这一步算在走路里（动作库同样计入）
    const last = Math.min(i + 1 < zig.actions.length ? got.lastFrame : got.lastFrame - 1, lastFrame);
    const settle = Math.min(Math.max(last, got.settleLast ?? last), lastFrame);
    const base = Math.max(got.firstFrame - 1, prevStepsLast);
    walks.push({
      action: i,
      facing: a.facing,
      start: a.start,
      end: a.end,
      base,
      last,
      settle,
      mode,
      ...(reason ? {reason} : {}),
      from,
      to,
      needed: Math.round((along / secs) * 100) / 100,
      cadence: gait?.cadence ?? 3,
      stride: gait?.stride ?? 0,
      speed: gait?.speed ?? 0,
    });
    if (mode === "steps") prevStepsLast = settle;
  });
  return {
    fps: take.fps,
    first: take.firstFrame,
    spriteScale: take.spriteScale,
    sprite: {width: take.sprite.width, height: take.sprite.height, feetX: take.sprite.anchor[0], feetY: take.sprite.anchor[1]},
    files,
    frames,
    walks,
  };
};

/** 路线 → 取用 → ZigPlan，以及取用目录（画面文件在其中） */
export const takeZigWithDir = async (route: Route, cacheRoot?: string) => {
  const track = buildTrack(route.zig);
  const {dir, take} = await runTake(track, cacheRoot);
  return {dir, plan: toPlan(route.zig, track, take)};
};

export const takeZig = async (route: Route, cacheRoot?: string): Promise<ZigPlan> => (await takeZigWithDir(route, cacheRoot)).plan;

// ---------- 前景小炸（route.json 的 front） ----------

/** front → 动作库轨道：动作照抄，按 resolution 倍重画（默认 2） */
export const buildFrontTrack = (front: Front): Track => ({
  fps: 30,
  spriteScale: 500 / ZIG_SPRITE.height, // 不走路，用不到；按 v11 的显示尺寸写
  end: front.actions[front.actions.length - 1].end,
  resolution: front.resolution ?? DEFAULT_FRONT_RESOLUTION,
  actions: front.actions.map((a) => ({at: a.start, action: a.action, facing: a.facing})),
});

export const toFrontPlan = (take: TakeJson): FrontPlan => {
  const files: string[] = [];
  const index = new Map<string, number>();
  const frames = take.frames.map((f) => {
    let i = index.get(f.file);
    if (i === undefined) {
      i = files.length;
      files.push(f.file);
      index.set(f.file, i);
    }
    return i;
  });
  return {
    fps: take.fps,
    first: take.firstFrame,
    sprite: {width: take.sprite.width, height: take.sprite.height, feetX: take.sprite.anchor[0], feetY: take.sprite.anchor[1]},
    files,
    frames,
  };
};

/** front → 取用 → FrontPlan，以及取用目录 */
export const takeFrontWithDir = async (front: Front, cacheRoot?: string) => {
  const {dir, take} = await runTake(buildFrontTrack(front), cacheRoot, "front");
  return {dir, plan: toFrontPlan(take)};
};
