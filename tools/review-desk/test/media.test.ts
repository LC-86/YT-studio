import { execFileSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { makeVfrVideo, makeVideo, tempDir } from "./fixtures.ts";

const work = tempDir("review-desk-media-");
let server: RunningServer;
// 每个请求用新连接：本文件在起服务的同一进程里同步跑 ffmpeg，机器忙时会把服务卡住几秒，
// 期间空闲连接过了期限却没来得及关，下一个请求复用它就是 ECONNRESET。
const fresh = { connection: "close" };
const get = (path: string) => fetch(server.url + path, { headers: fresh });
const post = (path: string, body: unknown) => fetch(server.url + path, { method: "POST", headers: { ...fresh, "content-type": "application/json" }, body: JSON.stringify(body) });

beforeAll(async () => {
  server = await startServer({ stateDir: join(work, "state"), port: 0 });
});
afterAll(async () => {
  await server.close();
});

describe("可变帧率视频被拒绝（C11）：Remotion 导出是固定帧率，按“帧号 / 帧率”定位在可变帧率视频上会错位", () => {
  it("打开：422 variable_frame_rate，说明原因", async () => {
    const vfr = makeVfrVideo(work, "vfr.mp4");
    const res = await post("/api/videos/open", { path: vfr });
    expect(res.status).toBe(422);
    const err = (await res.json()).error;
    expect(err.code).toBe("variable_frame_rate");
    expect(err.message).toContain("可变帧率");
    expect(err.message).toContain("Remotion");
  });

  it("登记：同样被拒，什么都不登记", async () => {
    const vfr = makeVfrVideo(work, "vfr2.mp4");
    const repo = join(work, "repo");
    mkdirSync(repo, { recursive: true });
    execFileSync("git", ["init", "-q"], { cwd: repo });
    const res = await post("/api/registrations", { videoPath: vfr, ticket: 7, recordDir: join(repo, "r"), repoPath: repo });
    expect(res.status).toBe(422);
    expect((await res.json()).error.code).toBe("variable_frame_rate");
    expect((await (await get("/api/registrations")).json()).registrations).toEqual([]);
  });

  it("丢了一帧（时间戳出现一个双倍间隔）也算可变帧率", async () => {
    const out = join(work, "dropped.mp4");
    execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=25:duration=4", "-f", "lavfi", "-i", "sine=duration=4", "-vf", "select='not(eq(n,40))'", "-fps_mode", "vfr", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out]);
    const res = await post("/api/videos/open", { path: out });
    expect(res.status).toBe(422);
    expect((await res.json()).error.code).toBe("variable_frame_rate");
  });

  it("固定帧率照常接受：25、30000/1001、60 帧每秒", async () => {
    for (const fps of ["25", "30000/1001", "60"]) {
      const file = makeVideo(work, `cfr-${fps.replace("/", "_")}.mp4`, { fps, seconds: 3 });
      const res = await post("/api/videos/open", { path: file });
      expect(res.status, fps).toBe(200);
    }
  });

  // N2：旧判据累计“舍入后的中位帧间隔”，在十分钟级的合法固定帧率视频上漂移超过半帧而误拒。极小分辨率、放临时目录。
  it("长的固定帧率视频照常接受：10 分钟 60 帧每秒、10 分钟 30000/1001、10 分钟 25（时间基不同、舍入不同）", { timeout: 120_000 }, async () => {
    for (const [fps, seconds] of [["60", 600], ["30000/1001", 600], ["25", 600], ["24000/1001", 600]] as const) {
      const out = join(work, `long-${fps.replace("/", "_")}.mp4`);
      execFileSync("ffmpeg", [
        "-v", "error", "-y",
        "-f", "lavfi", "-i", `color=size=16x16:rate=${fps}:duration=${seconds}`,
        "-f", "lavfi", "-i", "anullsrc=r=8000:cl=mono",
        "-t", String(seconds), "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out,
      ]);
      const res = await post("/api/videos/open", { path: out });
      expect(res.status, `${fps} fps ${seconds} 秒：${JSON.stringify(await res.clone().json().catch(() => null))}`).toBe(200);
    }
  });

  it("固定帧率但整体有起始偏移（第一帧不在 0 秒）、120 帧每秒、B 帧重排：照常接受", { timeout: 20_000 }, async () => {
    const shifted = join(work, "shifted.mp4");
    execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=64x64:rate=30:duration=20", "-f", "lavfi", "-i", "sine=duration=20", "-vf", "setpts=PTS+3.3/TB", "-c:v", "libx264", "-bf", "3", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", shifted]);
    expect((await post("/api/videos/open", { path: shifted })).status).toBe(200);
    const fast = makeVideo(work, "fps120.mp4", { fps: "120", seconds: 20 });
    expect((await post("/api/videos/open", { path: fast })).status).toBe(200);
  });

  // N7：容差不得随时间基无界放大。时间基粗到一帧一个刻度时，丢一帧只差一个刻度，旧容差 max(2 刻度, 1/4 帧) 会放过它。
  it("粗时间基（1/25）的真实丢帧 VFR 必须被拒；粗时间基但确实固定帧率的 25 fps 不误拒", async () => {
    const coarse = (name: string, vf: string) => {
      const out = join(work, name);
      execFileSync("ffmpeg", [
        "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=64x64:rate=25:duration=4", "-f", "lavfi", "-i", "sine=duration=4",
        ...(vf ? ["-vf", vf, "-fps_mode", "vfr"] : []),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-video_track_timescale", "25", "-shortest", out,
      ]);
      return out;
    };
    const vfr = coarse("coarse-vfr.mp4", "select='not(eq(n,40))'");
    const probe = JSON.parse(execFileSync("ffprobe", ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=time_base,avg_frame_rate,r_frame_rate,nb_frames", "-of", "json", vfr], { encoding: "utf8" })).streams[0];
    expect(probe.time_base).toBe("1/25"); // 确实是粗时间基
    const res = await post("/api/videos/open", { path: vfr });
    expect(res.status).toBe(422);
    expect((await res.json()).error.code).toBe("variable_frame_rate");
    const cfr = coarse("coarse-cfr.mp4", "");
    expect(JSON.parse(execFileSync("ffprobe", ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=time_base", "-of", "json", cfr], { encoding: "utf8" })).streams[0].time_base).toBe("1/25");
    expect((await post("/api/videos/open", { path: cfr })).status).toBe(200);
  });

  it("长视频里中途换帧率（前半 25、后半 24，时间戳累计偏差越来越大）仍被拒绝", { timeout: 120_000 }, async () => {
    const a = join(work, "mix-a.mp4");
    const b = join(work, "mix-b.mp4");
    const list = join(work, "mix.txt");
    for (const [file, fps] of [[a, "25"], [b, "24"]] as const)
      execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", `testsrc2=size=64x64:rate=${fps}:duration=60`, "-f", "lavfi", "-i", "sine=duration=60", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", file]);
    writeFileSync(list, `file '${a}'\nfile '${b}'\n`);
    const out = join(work, "mix.mp4");
    execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", list, "-c", "copy", out]);
    const res = await post("/api/videos/open", { path: out });
    expect(res.status).toBe(422);
    expect((await res.json()).error.code).toBe("variable_frame_rate");
  });
});
