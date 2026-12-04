import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { FakeFilePicker, osascriptFilePicker } from "../server/pickers.ts";
import { autoRevision, makeVideo, shasum, tempDir } from "./fixtures.ts";

const work = tempDir("review-desk-picker-");
const servers: RunningServer[] = [];
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});
const source = makeVideo(work, "source.mp4", { seconds: 2 });
let n = 0;

async function boot(picker?: FakeFilePicker) {
  const i = n++;
  const stateDir = join(work, `state-${i}`);
  const videoDir = join(work, `video-${i}`);
  mkdirSync(videoDir, { recursive: true });
  const videoPath = join(videoDir, "成片.mp4");
  copyFileSync(source, videoPath);
  const s = await startServer({ stateDir, port: 0, filePicker: picker });
  servers.push(s);
  const call = autoRevision((method, path, body) =>
    fetch(s.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));
  return { call, stateDir, videoDir, videoPath };
}

describe("选择本机 MP4：由本机服务调起文件选择（出口可替换，测试里绝不弹窗）", () => {
  it("选到文件：返回绝对路径，网页再按路径打开；记录落在视频旁边，状态目录没有 uploads 和 records", async () => {
    const picker = new FakeFilePicker();
    const t = await boot(picker);
    picker.next = t.videoPath;
    const picked = await (await t.call("POST", "/api/videos/pick")).json();
    expect(picked).toEqual({ path: t.videoPath });
    const info = await (await t.call("POST", "/api/videos/open", { path: picked.path })).json();
    expect(info.sha256).toBe(shasum(t.videoPath));
    await t.call("POST", `/api/videos/${info.sha256}/draft/annotations`, { startFrame: 3, text: "甲" });
    const res = await t.call("POST", `/api/videos/${info.sha256}/reviews`, { verdict: "needs-revision", contextId: info.contextId });
    expect(res.status).toBe(201);
    const body = await res.json();
    expect(dirname(body.recordPath)).toBe(t.videoDir);
    expect(readFileSync(body.recordPath, "utf8")).toContain(info.sha256);
    expect(existsSync(join(t.stateDir, "uploads"))).toBe(false);
    expect(existsSync(join(t.stateDir, "records"))).toBe(false);
    expect(readdirSync(t.stateDir)).not.toContain("uploads");
  });

  it("主编取消：返回 path: null，不打开任何视频", async () => {
    const picker = new FakeFilePicker();
    const t = await boot(picker);
    picker.next = null;
    expect(await (await t.call("POST", "/api/videos/pick")).json()).toEqual({ path: null });
    expect(picker.calls).toBe(1);
  });

  it("选择器出错：返回错误，不是 200", async () => {
    const picker = new FakeFilePicker();
    const t = await boot(picker);
    picker.next = new Error("坏了");
    const res = await t.call("POST", "/api/videos/pick");
    expect(res.status).toBe(500);
  });

  it("选择对话框还开着时再点：被拒，不会叠出第二个对话框", async () => {
    const picker = new FakeFilePicker();
    const t = await boot(picker);
    picker.next = t.videoPath;
    picker.delayMs = 300;
    const [a, b] = await Promise.all([t.call("POST", "/api/videos/pick"), new Promise((r) => setTimeout(r, 50)).then(() => t.call("POST", "/api/videos/pick"))]);
    expect(a.status).toBe(200);
    expect(b.status).toBe(409);
    expect((await b.json()).error.code).toBe("picker_busy");
    expect(picker.calls).toBe(1);
  });

  it("没有传选择出口（默认）：不会弹窗，返回不可用说明", async () => {
    const t = await boot();
    const res = await t.call("POST", "/api/videos/pick");
    expect(res.status).toBe(501);
    expect((await res.json()).error.code).toBe("picker_unavailable");
  });

  it("上传接口已经去掉", async () => {
    const t = await boot();
    const res = await t.call("POST", "/api/videos/upload?name=x.mp4");
    expect(res.status).toBe(404);
  });
});

describe("真实出口 osascriptFilePicker（命令用假的执行器，不会真的弹窗）", () => {
  it("取脚本输出的路径；取消（-128）返回 null；别的错误抛出；非 macOS 不可用", async () => {
    const calls: { file: string; args: string[] }[] = [];
    const ok = osascriptFilePicker({ platform: "darwin", run: async (file, args) => (calls.push({ file, args }), { stdout: "/Users/x/成片.mp4\n" }) });
    expect(await ok.pick()).toBe("/Users/x/成片.mp4");
    expect(calls[0].file).toBe("osascript");
    expect(calls[0].args.join(" ")).toContain("choose file");

    const cancel = osascriptFilePicker({ platform: "darwin", run: async () => { throw Object.assign(new Error("x"), { stderr: "execution error: User canceled. (-128)" }); } });
    expect(await cancel.pick()).toBeNull();

    const broken = osascriptFilePicker({ platform: "darwin", run: async () => { throw Object.assign(new Error("x"), { stderr: "boom" }); } });
    await expect(broken.pick()).rejects.toMatchObject({ code: "picker_failed" });

    const linux = osascriptFilePicker({ platform: "linux", run: async () => { throw new Error("不该被调用"); } });
    await expect(linux.pick()).rejects.toMatchObject({ code: "picker_unavailable" });
  });
});
