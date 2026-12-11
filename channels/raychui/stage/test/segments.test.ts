// 整片分段渲染（scripts/lib/segments.ts），在命令行 scripts/render.ts 上验证。段长调到几十帧、门槛调小；
// 队列状态、进程清单、段目录和工作目录都是临时的，不碰真实队列和段目录。
import {type ChildProcess, spawn, spawnSync} from "node:child_process";
import {cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, symlinkSync, truncateSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {afterEach, beforeEach, describe, expect, it} from "vitest";
import {killRendersUnder, ROOT} from "./support";

const MEDIA = process.env.RAYCHUI_MEDIA_ROOT;
const ASSETS = path.join(MEDIA ?? "", "reference/v11/assets");
const FIX = path.join(ROOT, "fixtures/v11");

let tmp: string;
let env: NodeJS.ProcessEnv;
let segments: string;
let children: ChildProcess[];

beforeEach(() => {
  tmp = mkdtempSync(path.join(tmpdir(), "stage-seg-"));
  writeFileSync(path.join(tmp, "ps.json"), "[]");
  segments = path.join(tmp, "segments");
  env = {
    ...process.env,
    RENDER_QUEUE_DIR: path.join(tmp, "state"),
    RENDER_QUEUE_PS_FIXTURE: path.join(tmp, "ps.json"),
    RENDER_QUEUE_HEAVY_FRAMES: "10",
    RAYCHUI_RENDER_SEGMENTS_DIR: segments,
    RAYCHUI_RENDER_SEGMENT_FRAMES: "30",
    RAYCHUI_TMP: tmp,
    RAYCHUI_RENDER_CONCURRENCY: "2",
  };
  delete env.RENDER_QUEUE_TICKET;
  delete env.RAYCHUI_RENDER_SEGMENTS;
  // 用出成片的默认浏览器模式：vitest 全局设置的 chrome-for-testing 会随机丢整条字幕（逐帧比对对不上），
  // 机器忙时开 8 并发还会偶发连不上本机渲染服务
  delete env.RAYCHUI_RENDER_CHROME_MODE;
  children = [];
});

afterEach(() => {
  for (const c of children) if (c.exitCode === null) c.kill("SIGKILL");
  // kill -9 留下的渲染浏览器不会自己退出，留着会被本机队列当成队列外渲染
  killRendersUnder(tmp);
  rmSync(tmp, {recursive: true, force: true, maxRetries: 5, retryDelay: 100});
});

const render = (out: string, o: {frames?: string; data?: string; assets?: string; extra?: NodeJS.ProcessEnv} = {}) => {
  const child = spawn(
    process.execPath,
    ["--import", "tsx", "scripts/render.ts", "--data", o.data ?? FIX, "--assets", o.assets ?? ASSETS, "--out", out, "--frames", o.frames ?? "0-149"],
    {cwd: ROOT, env: {...env, ...o.extra}, stdio: ["ignore", "pipe", "pipe"]},
  );
  children.push(child);
  let output = "";
  child.stdout?.on("data", (d) => (output += d));
  child.stderr?.on("data", (d) => (output += d));
  const done = new Promise<number | null>((resolve) => child.once("close", resolve));
  return {child, done, output: () => output};
};

const finish = async (out: string, o: Parameters<typeof render>[1] = {}) => {
  const r = render(out, o);
  expect(await r.done, r.output()).toBe(0);
  return r.output();
};

const segmentDirs = () => (existsSync(segments) ? readdirSync(segments).map((n) => path.join(segments, n)) : []);
const records = () => segmentDirs().flatMap((d) => readdirSync(d).filter((f) => /^seg-.*\.json$/.test(f)).map((f) => path.join(d, f)));

/** 渲到第 2 段完成后 kill -9 */
const interrupted = async (out: string, o: Parameters<typeof render>[1] = {}) => {
  const r = render(out, o);
  const end = Date.now() + 300_000;
  while (!r.output().includes("第 2/5 段完成")) {
    if (r.child.exitCode !== null || Date.now() > end) throw new Error(r.output());
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
  r.child.kill("SIGKILL");
  await r.done;
  killRendersUnder(tmp);
  expect(existsSync(out)).toBe(false);
  expect(records()).toHaveLength(2);
};

const probe = (file: string, args: string[]) => {
  const r = spawnSync("ffprobe", ["-v", "error", ...args, "-of", "json", file], {encoding: "utf8", maxBuffer: 1 << 26});
  expect(r.status, r.stderr).toBe(0);
  return JSON.parse(r.stdout);
};
const frameCount = (file: string) => Number(probe(file, ["-select_streams", "v:0", "-count_frames", "-show_entries", "stream=nb_read_frames"]).streams[0].nb_read_frames);
const streamTypes = (file: string) => probe(file, ["-show_entries", "stream=codec_type,codec_name"]).streams.map((s: any) => `${s.codec_type}:${s.codec_name}`);

describe.skipIf(!MEDIA)("分段渲染", {timeout: 900_000}, () => {
  it("渲到一半被杀，重跑只补剩余段", async () => {
    const out = path.join(tmp, "out.mp4");
    await interrupted(out);
    const log = await finish(out);
    expect(log).toContain("已有 2/5 段，补渲 3 段");
    expect(log.match(/第 \d\/5 段完成/g)).toEqual(["第 3/5 段完成", "第 4/5 段完成", "第 5/5 段完成"]);
    expect(frameCount(out)).toBe(150);
    expect(segmentDirs()).toEqual([]);
  });

  const rq = (...args: string[]) => {
    const r = spawnSync(path.resolve(ROOT, "../../../tools/render-queue/render-queue"), args, {env, encoding: "utf8", timeout: 60_000});
    expect(r.status, r.stdout + r.stderr).toBe(0);
    return r.stdout;
  };
  const until = async (r: ReturnType<typeof render>, found: () => boolean) => {
    const end = Date.now() + 300_000;
    while (!found()) {
      if (r.child.exitCode !== null || Date.now() > end) throw new Error(r.output());
      await new Promise((resolve) => setTimeout(resolve, 100));
    }
  };

  for (const [how, args, when] of [
    ["渲完当前段就让出", ["pause"], /第 1\/3 段完成/],
    ["--now 放弃当前段", ["pause", "--now"], /第 1\/3 段完成[\s\S]*  [45]\d%/],
  ] as const) {
    it(`暂停（${how}），别的先跑完，续渲出整片`, async () => {
      const out = path.join(tmp, "out.mp4");
      const r = render(out, {frames: "0-359", extra: {RAYCHUI_RENDER_SEGMENT_FRAMES: "120"}});
      await until(r, () => when.test(r.output()));
      rq(...args);
      await until(r, () => r.output().includes("让出渲染位置"));
      if (args.length > 1) expect(r.output()).toContain("放弃（立刻暂停）");
      const [paused] = JSON.parse(rq("status", "--json")).paused;
      expect(paused.segments).toEqual([args.length > 1 ? 1 : 2, 3]);
      expect(spawnSync("ps", ["-axww", "-o", "command="], {encoding: "utf8", maxBuffer: 1 << 24}).stdout.split("\n").filter((l) => l.includes(tmp) && /chrom/i.test(l))).toEqual([]);
      rq("run", "--", "true");
      rq("resume", paused.id);
      expect(await r.done, r.output()).toBe(0);
      expect(r.output()).toContain(`接着渲：已有 ${paused.segments[0]}/3 段`);
      expect(frameCount(out)).toBe(360);
    });
  }

  it("被叫停时记中断、不留渲染浏览器", async () => {
    const r = render(path.join(tmp, "out.mp4"));
    const end = Date.now() + 300_000;
    while (!r.output().includes("第 2/5 段完成")) {
      if (r.child.exitCode !== null || Date.now() > end) throw new Error(r.output());
      await new Promise((resolve) => setTimeout(resolve, 50));
    }
    r.child.kill("SIGTERM");
    await r.done;
    expect(r.child.signalCode, r.output()).toBe("SIGTERM");
    const journal = () => readFileSync(path.join(env.RENDER_QUEUE_DIR as string, "journal.jsonl"), "utf8").trim().split("\n").map((l) => JSON.parse(l).event);
    for (let i = 0; i < 100 && journal().at(-1) === "开渲"; i++) await new Promise((resolve) => setTimeout(resolve, 100));
    expect(journal().at(-1)).toBe("中断");
    const browsers = spawnSync("ps", ["-axww", "-o", "command="], {encoding: "utf8", maxBuffer: 1 << 24}).stdout.split("\n").filter((l) => l.includes(tmp) && /chrom/i.test(l));
    expect(browsers).toEqual([]);
  });

  it("坏段会被发现", async () => {
    const out = path.join(tmp, "out.mp4");
    await interrupted(out);
    const first = path.join(segmentDirs()[0], "seg-0-29.mp4");
    truncateSync(first, statSync(first).size - 100);
    const log = await finish(out);
    expect(log).toMatch(/第 1\/5 段（帧 0-29）不完整：画面字节数与记录不符/);
    expect(log).toContain("已有 1/5 段，补渲 4 段");
    expect(frameCount(out)).toBe(150);
  });

  it("数据变了旧段作废", async () => {
    const data = path.join(tmp, "data");
    cpSync(FIX, data, {recursive: true});
    const out = path.join(tmp, "out.mp4");
    await interrupted(out, {data});
    const words = path.join(data, "words.json");
    const w = JSON.parse(readFileSync(words, "utf8"));
    w.sentences[0].lines[0][0].text = "That";
    writeFileSync(words, JSON.stringify(w));
    const log = await finish(out, {data});
    expect(log).toContain("旧的 2 段作废");
    expect(log).toContain("已有 0/5 段，补渲 5 段");
  });

  it("浏览器模式变了旧段作废", async () => {
    const out = path.join(tmp, "out.mp4");
    await interrupted(out);
    const log = await finish(out, {extra: {RAYCHUI_RENDER_CHROME_MODE: "chrome-for-testing"}});
    expect(log).toContain("旧的 2 段作废");
    expect(log).toContain("已有 0/5 段，补渲 5 段");
  });

  it("素材根里有断掉的链接、无关的大目录也照样分段", async () => {
    // 真片的素材根是整个大文件库：算指纹只能看画面会读的文件
    const assets = path.join(tmp, "assets");
    mkdirSync(path.join(assets, "别的期"), {recursive: true});
    for (const name of readdirSync(ASSETS)) symlinkSync(path.join(ASSETS, name), path.join(assets, name));
    symlinkSync(path.join(tmp, "不存在"), path.join(assets, "别的期", "videos"));
    const out = path.join(tmp, "out.mp4");
    expect(await finish(out, {assets, frames: "0-59"})).toContain("补渲 2 段");
    expect(frameCount(out)).toBe(60);
  });

  it("短的不分段", async () => {
    await finish(path.join(tmp, "one.mp4"), {frames: "0-29"});
    const light = await finish(path.join(tmp, "light.mp4"), {frames: "0-59", extra: {RENDER_QUEUE_HEAVY_FRAMES: "1800"}});
    expect(light).not.toContain("段");
    expect(segmentDirs()).toEqual([]);
    expect(existsSync(segments)).toBe(false);
  });

  it("关掉开关走老路", async () => {
    const out = path.join(tmp, "out.mp4");
    await finish(out, {frames: "0-59", extra: {RAYCHUI_RENDER_SEGMENTS: "off"}});
    expect(existsSync(segments)).toBe(false);
    expect(frameCount(out)).toBe(60);
  });

  it("拼接后和一口气渲的一致", async () => {
    const part = path.join(tmp, "part.mp4");
    const whole = path.join(tmp, "whole.mp4");
    const log = await finish(part, {frames: "0-239", extra: {RAYCHUI_RENDER_SEGMENT_FRAMES: "60"}});
    expect(log).toContain("补渲 4 段");
    await finish(whole, {frames: "0-239", extra: {RAYCHUI_RENDER_SEGMENTS: "off"}});

    expect(frameCount(part)).toBe(240);
    expect(frameCount(whole)).toBe(240);
    expect(streamTypes(part)).toEqual(streamTypes(whole));
    const times = probe(part, ["-select_streams", "v:0", "-show_entries", "frame=pts_time"]).frames.map((f: any) => Number(f.pts_time));
    for (let i = 1; i < times.length; i++) expect(Math.abs(times[i] - times[i - 1] - 1 / 60), `第 ${i} 帧`).toBeLessThan(1e-4);

    for (const n of [58, 59, 60, 61, 118, 119, 120, 121, 178, 179, 180, 181]) {
      const r = spawnSync(
        "ffmpeg",
        ["-i", part, "-i", whole, "-lavfi", `[0:v]select=eq(n\\,${n})[a];[1:v]select=eq(n\\,${n})[b];[a][b]psnr`, "-frames:v", "1", "-f", "null", "-"],
        {encoding: "utf8"},
      );
      const psnr = /average:(inf|[\d.]+)/.exec(r.stderr)?.[1];
      expect(psnr === "inf" ? 100 : Number(psnr), `第 ${n} 帧 PSNR`).toBeGreaterThanOrEqual(38);
    }

    const pcm = (file: string) => {
      const r = spawnSync("ffmpeg", ["-v", "error", "-i", file, "-vn", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], {maxBuffer: 1 << 26});
      expect(r.status).toBe(0);
      return new Float32Array(r.stdout.buffer.slice(r.stdout.byteOffset, r.stdout.byteOffset + r.stdout.byteLength));
    };
    const a = pcm(part);
    const b = pcm(whole);
    expect(Math.abs(a.length - b.length)).toBeLessThanOrEqual(1024);
    for (const seam of [48000, 96000, 144000]) {
      const [from, to] = [seam - 24000, seam + 24000];
      const score = (lag: number) => {
        let sum = 0;
        for (let i = from; i < to; i++) sum += a[i] * b[i + lag];
        return sum;
      };
      const lags = Array.from({length: 401}, (_, i) => i - 200);
      const best = lags.reduce((x, y) => (score(y) > score(x) ? y : x));
      let diff = 0;
      let level = 0;
      for (let i = from; i < to; i++) {
        diff += (a[i] - b[i]) ** 2;
        level += b[i] ** 2;
      }
      expect(level, `接缝 ${seam}：对照片这一段要有声音，比对才有意义`).toBeGreaterThan(0);
      expect(best, `接缝 ${seam} 的对齐偏移`).toBe(0);
      expect(10 * Math.log10(diff / (to - from) + 1e-20), `接缝 ${seam} 的差值 dBFS`).toBeLessThan(-40);
    }
  });

  it("没有声音的片子和一口气渲的一样没有音轨", async () => {
    const data = path.join(tmp, "data");
    cpSync(FIX, data, {recursive: true});
    const route = path.join(data, "route.json");
    writeFileSync(route, JSON.stringify({...JSON.parse(readFileSync(route, "utf8")), audio: [], sfx: []}));
    const part = path.join(tmp, "part.mp4");
    const whole = path.join(tmp, "whole.mp4");
    const log = await finish(part, {data, frames: "0-59"});
    await finish(whole, {data, frames: "0-59", extra: {RAYCHUI_RENDER_SEGMENTS: "off"}});
    expect(log).toContain("这条片子没有声音");
    expect(streamTypes(part)).toEqual(streamTypes(whole));
    expect(frameCount(part)).toBe(60);
  });
});
