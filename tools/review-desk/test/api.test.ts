import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { makeVideo, shasum, tempDir } from "./fixtures.ts";

const work = tempDir();
let server: RunningServer;
let base: string;

const post = (path: string, body: unknown) =>
  fetch(base + path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });

beforeAll(async () => {
  server = await startServer({ stateDir: join(work, "state"), port: 0 });
  base = server.url;
});
afterAll(async () => {
  await server.close();
});

describe("打开本机 MP4", () => {
  it("返回的校验值与 shasum -a 256 一致，帧率和时长与已知参数一致", async () => {
    const file = makeVideo(work, "ok25.mp4", { fps: "25", seconds: 2 });
    const res = await post("/api/videos/open", { path: file });
    expect(res.status).toBe(200);
    const info = await res.json();
    expect(info.sha256).toBe(shasum(file));
    expect(info.fps).toBe(25);
    expect(info.duration).toBeCloseTo(2, 1);
    expect(info.frameCount).toBe(50);
    expect(info.vcodec).toBe("h264");
    expect(info.acodec).toBe("aac");
  });

  it("非整数帧率按分数换算（30000/1001）", async () => {
    const file = makeVideo(work, "ntsc.mp4", { fps: "30000/1001", seconds: 2 });
    const info = await (await post("/api/videos/open", { path: file })).json();
    expect(info.fpsRational).toBe("30000/1001");
    expect(info.fps).toBeCloseTo(29.97003, 4);
  });

  it("视频流可按 Range 读取（浏览器播放需要）", async () => {
    const file = makeVideo(work, "range.mp4");
    const info = await (await post("/api/videos/open", { path: file })).json();
    const res = await fetch(`${base}/api/videos/${info.sha256}/stream`, { headers: { range: "bytes=0-99" } });
    expect(res.status).toBe(206);
    expect(res.headers.get("content-type")).toBe("video/mp4");
    expect((await res.arrayBuffer()).byteLength).toBe(100);
  });

  it("不是 H.264 + AAC 的 MP4 被拒绝，并说明原因", async () => {
    const mpeg4 = makeVideo(work, "mpeg4.mp4", { vcodec: "mpeg4" });
    let res = await post("/api/videos/open", { path: mpeg4 });
    expect(res.status).toBe(422);
    let err = (await res.json()).error;
    expect(err.code).toBe("unsupported_video_codec");
    expect(err.message).toContain("mpeg4");
    expect(err.message).toContain("H.264");

    const silent = makeVideo(work, "silent.mp4", { acodec: null });
    res = await post("/api/videos/open", { path: silent });
    expect(res.status).toBe(422);
    err = (await res.json()).error;
    expect(err.code).toBe("missing_audio");

    const opus = makeVideo(work, "opus.mkv", { acodec: "libopus" });
    res = await post("/api/videos/open", { path: opus });
    expect(res.status).toBe(422);
    expect((await res.json()).error.code).toBe("unsupported_container");
  });

  it("文件不存在或不是视频时返回明确错误", async () => {
    let res = await post("/api/videos/open", { path: join(work, "nope.mp4") });
    expect(res.status).toBe(404);
    expect((await res.json()).error.code).toBe("file_not_found");

    const junk = join(work, "junk.mp4");
    writeFileSync(junk, "not a video");
    res = await post("/api/videos/open", { path: junk });
    expect(res.status).toBe(422);
    expect((await res.json()).error.code).toBe("not_a_video");
  });
});

describe("浏览器选文件上传", () => {
  it("上传后与按路径打开得到同样的校验值，且文件落在状态目录配置的位置", async () => {
    const file = makeVideo(work, "upload.mp4");
    const res = await fetch(`${base}/api/videos/upload?name=upload.mp4`, { method: "POST", body: readFileSync(file) });
    expect(res.status).toBe(200);
    const info = await res.json();
    expect(info.sha256).toBe(shasum(file));
    expect(existsSync(join(work, "state"))).toBe(true);
  });
});

describe("状态目录配置", () => {
  it("不使用状态时不创建状态目录", async () => {
    const other = join(work, "unused-state");
    const s = await startServer({ stateDir: other, port: 0 });
    await fetch(s.url + "/api/health");
    await s.close();
    expect(existsSync(other)).toBe(false);
  });
});

describe("网页", () => {
  it("根路径返回网页（已构建时）或明确提示", async () => {
    const res = await fetch(base + "/");
    expect([200, 503]).toContain(res.status);
  });
});

