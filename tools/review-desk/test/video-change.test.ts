import { copyFileSync, mkdirSync, readFileSync, readdirSync, utimesSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { autoRevision, makeVideo, shasum, tempDir } from "./fixtures.ts";

const work = tempDir("review-desk-change-");
const servers: RunningServer[] = [];
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});
let n = 0;
const v1 = makeVideo(work, "v1.mp4", { fps: "25", seconds: 4 });
const v2 = makeVideo(work, "v2.mp4", { fps: "25", seconds: 3 });

async function boot(crashPoint?: (step: string, videoPath: string) => void) {
  const i = n++;
  const videoDir = join(work, `video-${i}`);
  mkdirSync(videoDir, { recursive: true });
  const videoPath = join(videoDir, "成片.mp4");
  copyFileSync(v1, videoPath);
  const stateDir = join(work, `state-${i}`);
  let s = await startServer({ stateDir, port: 0, crashPoint: crashPoint && ((step) => crashPoint(step, videoPath)) });
  servers.push(s);
  const call = autoRevision((method, path, body) =>
    fetch(s.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));
  const info = (await (await call("POST", "/api/videos/open", { path: videoPath })).json()) as { sha256: string; contextId: string };
  const stream = (range?: string) => fetch(`${s.url}/api/videos/${info.sha256}/stream`, { headers: range ? { range } : {} });
  const submit = (verdict = "needs-revision") => call("POST", `/api/videos/${info.sha256}/reviews`, { verdict, contextId: info.contextId });
  const note = () => call("POST", `/api/videos/${info.sha256}/draft/annotations`, { startFrame: 5, text: "甲" });
  const restart = async () => {
    await s.close();
    s = await startServer({ stateDir, port: 0 });
    servers.push(s);
  };
  return { call, info, stream, submit, note, videoDir, videoPath, restart };
}

describe("视频文件变化检测（C6）：绝不以旧校验值记录新内容", () => {
  it("打开后文件被换成另一个视频：取流 409 video_changed（提示重新打开），不再返回新视频的字节", async () => {
    const t = await boot();
    expect((await t.stream("bytes=0-9")).status).toBe(206);
    copyFileSync(v2, t.videoPath); // 重新渲染覆盖了同一路径
    const res = await t.stream("bytes=0-9");
    expect(res.status).toBe(409);
    const err = (await res.json()).error;
    expect(err.code).toBe("video_changed");
    expect(err.message).toContain("文件已变化");
    expect(err.message).toContain("重新打开");
  });

  it("文件变化后提交被拒：什么都不写，草稿原样；记录里绝不会出现旧校验值配新内容", async () => {
    const t = await boot();
    await t.note();
    copyFileSync(v2, t.videoPath);
    const res = await t.submit();
    expect(res.status).toBe(409);
    expect((await res.json()).error.code).toBe("video_changed");
    expect(readdirSync(t.videoDir)).toEqual(["成片.mp4"]);
    expect((await (await t.call("GET", `/api/videos/${t.info.sha256}/draft`)).json()).annotations).toHaveLength(1);
  });

  it("重新打开：新内容是新版本（新校验值、新上下文）；文件改回原样后，旧版本又可以继续", async () => {
    const t = await boot();
    copyFileSync(v2, t.videoPath);
    expect((await t.stream()).status).toBe(409);
    const reopened = await (await t.call("POST", "/api/videos/open", { path: t.videoPath })).json();
    expect(reopened.sha256).toBe(shasum(v2));
    expect(reopened.sha256).not.toBe(t.info.sha256);
    copyFileSync(v1, t.videoPath); // 改回原来的内容
    expect((await t.stream("bytes=0-9")).status).toBe(206);
    expect((await t.submit("approved")).status).toBe(201);
  });

  it("只是修改时间变了、内容没变（如 touch）：重新算校验值后仍一致，照常播放和提交", async () => {
    const t = await boot();
    const later = new Date(Date.now() + 60_000);
    utimesSync(t.videoPath, later, later);
    expect((await t.stream("bytes=0-9")).status).toBe(206);
    expect((await t.submit("approved")).status).toBe(201);
  });

  it("内容变了但大小没变：靠重新算校验值发现", async () => {
    const t = await boot();
    const bytes = readFileSync(t.videoPath);
    const flipped = Buffer.from(bytes);
    flipped[flipped.length - 100] ^= 0xff; // 改一个字节，大小不变
    writeFileSync(t.videoPath, flipped);
    const later = new Date(Date.now() + 60_000);
    utimesSync(t.videoPath, later, later);
    expect((await t.stream("bytes=0-9")).status).toBe(409);
    expect((await t.submit("approved")).status).toBe(409);
  });

  it("服务重启后（内存里没有快照）取流同样会核对：文件变了就拒绝", async () => {
    const t = await boot();
    await t.restart();
    expect((await t.stream("bytes=0-9")).status).toBe(206);
    copyFileSync(v2, t.videoPath);
    await t.restart();
    expect((await t.stream("bytes=0-9")).status).toBe(404); // 找不回这个版本（内容已经不是它了）
  });

  it("提交落盘后、截图前文件又变了：记录照常保存，截图记为失败，不会拿新画面冒充旧版本的截图", async () => {
    // 故障注入钩子在“截图”这一步开始前换掉视频（不抛错，只是模拟文件在这个窗口里被覆盖）
    const t = await boot((step, videoPath) => {
      if (step === "screenshots") copyFileSync(v2, videoPath);
    });
    await t.note();
    const res = await t.submit();
    expect(res.status).toBe(201);
    const body = await res.json();
    expect(readdirSync(t.videoDir).filter((f) => f.endsWith(".json"))).toHaveLength(1); // 记录在
    expect(body.screenshotErrors).toHaveLength(1);
    expect(body.screenshotErrors[0].message).toContain("文件已变化");
    expect(readdirSync(t.videoDir).some((f) => f.endsWith(".png"))).toBe(false);
  });
});
