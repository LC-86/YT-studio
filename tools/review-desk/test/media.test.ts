import { execFileSync } from "node:child_process";
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { makeVfrVideo, makeVideo, tempDir } from "./fixtures.ts";

const work = tempDir("review-desk-media-");
let server: RunningServer;
const post = (path: string, body: unknown) => fetch(server.url + path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });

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
    expect((await (await fetch(server.url + "/api/registrations")).json()).registrations).toEqual([]);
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
});
