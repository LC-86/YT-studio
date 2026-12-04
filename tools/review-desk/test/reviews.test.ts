import { execFileSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { autoRevision, makeVideo, shasum, tempDir } from "./fixtures.ts";

const work = tempDir();
let counter = 0;
const servers: RunningServer[] = [];
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});

/** 每个测试自己的状态目录和视频副本（相同内容的视频校验值相同，不能共用草稿与记录目录）。 */
const source = makeVideo(work, "source.mp4", { fps: "25", seconds: 4 }); // 100 帧
async function boot(crashPoint?: (step: string, videoPath: string) => void | Promise<void>) {
  const n = counter++;
  const stateDir = join(work, `state-${n}`);
  const videoDir = join(work, `video-${n}`);
  mkdirSync(videoDir, { recursive: true });
  const videoPath = join(videoDir, "成片.mp4");
  copyFileSync(source, videoPath);
  const s = await startServer({ stateDir, port: 0, crashPoint: crashPoint && ((step) => crashPoint(step, videoPath)) });
  servers.push(s);
  const call = autoRevision((method, path, body) =>
    fetch(s.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));
  const info = (await (await call("POST", "/api/videos/open", { path: videoPath })).json()) as { sha256: string; fps: number; duration: number; contextId: string };
  const note = (body: object) => call("POST", `/api/videos/${info.sha256}/draft/annotations`, body).then((r) => r.json());
  const submit = (verdict?: unknown) => call("POST", `/api/videos/${info.sha256}/reviews`, { contextId: info.contextId, ...(verdict === undefined ? {} : { verdict }) });
  return { s, call, info, stateDir, videoDir, videoPath, note, submit, sha: info.sha256 };
}

/** 画面内容的指纹（解码后的像素，不受 PNG 文件头差异影响）。 */
const pixelsMd5 = (args: string[]) => execFileSync("ffmpeg", ["-v", "error", ...args, "-an", "-frames:v", "1", "-f", "md5", "-"], { encoding: "utf8" }).trim();
const frameMd5 = (video: string, n: number) => pixelsMd5(["-i", video, "-vf", `select=eq(n\\,${n}),format=rgb24`]); // 按帧号逐帧解码取出，与被测代码的做法无关
const imageMd5 = (png: string) => pixelsMd5(["-i", png, "-vf", "format=rgb24"]);

describe("提交：结论与规则", () => {
  it("必须选结论：没选或选了别的值都被拒绝，不生成任何文件", async () => {
    const t = await boot();
    await t.note({ startFrame: 5, text: "改" });
    for (const v of [undefined, "", "maybe", "通过"]) {
      const res = await t.submit(v);
      expect(res.status).toBe(400);
      expect((await res.json()).error.code).toBe("invalid_verdict");
    }
    expect(readdirSync(t.videoDir)).toEqual(["成片.mp4"]);
  });

  it("存在本期修改标注时不能选通过；草稿原样保留", async () => {
    const t = await boot();
    const fix = await t.note({ startFrame: 5, text: "字幕太小" });
    await t.note({ startFrame: 9, text: "建议以后统一字号", destination: "channel-rule" });
    const res = await t.submit("approved");
    expect(res.status).toBe(409);
    const err = (await res.json()).error;
    expect(err.code).toBe("cannot_approve_with_fixes");
    expect(err.details.annotations.map((a: { id: string }) => a.id)).toEqual([fix.id]);
    expect(readdirSync(t.videoDir)).toEqual(["成片.mp4"]);
    const draft = await (await t.call("GET", `/api/videos/${t.sha}/draft`)).json();
    expect(draft.annotations).toHaveLength(2);
  });

  it("全部是频道规则建议时可以通过，建议带进记录", async () => {
    const t = await boot();
    await t.note({ startFrame: 9, text: "建议以后统一字号", destination: "channel-rule" });
    const res = await t.submit("approved");
    expect(res.status).toBe(201);
    const body = await res.json();
    const record = JSON.parse(readFileSync(body.recordPath, "utf8"));
    expect(record.verdict).toBe("approved");
    expect(record.annotations.map((a: { destination: string }) => a.destination)).toEqual(["channel-rule"]);
  });

  it("没有标注时可以通过：记录照常生成，不生成截图", async () => {
    const t = await boot();
    const res = await t.submit("approved");
    expect(res.status).toBe(201);
    const body = await res.json();
    expect(JSON.parse(readFileSync(body.recordPath, "utf8")).annotations).toEqual([]);
    expect(readdirSync(t.videoDir).filter((f) => !f.endsWith(".json"))).toEqual(["成片.mp4"]);
  });

  it("有标注文字为空（含全是空白）时拒绝，并指出是哪几条", async () => {
    const t = await boot();
    await t.note({ startFrame: 5, text: "有字" });
    const empty = await t.note({ startFrame: 20, text: "" });
    const blank = await t.note({ startFrame: 10, text: "  \n " });
    const res = await t.submit("needs-revision");
    expect(res.status).toBe(400);
    const err = (await res.json()).error;
    expect(err.code).toBe("annotation_text_empty");
    expect(err.details.annotations).toEqual([
      { id: blank.id, startFrame: 10, startSeconds: 0.4 },
      { id: empty.id, startFrame: 20, startSeconds: 0.8 },
    ]);
    expect(readdirSync(t.videoDir)).toEqual(["成片.mp4"]);
  });
});

describe("提交：记录与截图", () => {
  it("记录落在视频旁边，字段齐全；帧号与秒按帧率一致；id 体现在文件名里", async () => {
    const t = await boot();
    const a = await t.note({ startFrame: 50, text: "这里糊了", rect: { x: 0.25, y: 0.5, w: 0.5, h: 0.25 } });
    const b = await t.note({ startFrame: 10, endFrame: 35, text: "这一段口播对不上" });
    const before = Date.now();
    const res = await t.submit("needs-revision");
    expect(res.status).toBe(201);
    const body = await res.json();
    expect(dirname(body.recordPath)).toBe(t.videoDir);
    expect(body.recordPath).toContain(body.id);
    expect(body.recordPath.endsWith(".json")).toBe(true);

    const record = JSON.parse(readFileSync(body.recordPath, "utf8"));
    expect(record.formatVersion).toBe(1);
    expect(record.id).toBe(body.id);
    expect(record.sha256).toBe(shasum(t.videoPath));
    expect(record.fps).toBe(25);
    expect(record.duration).toBeCloseTo(4, 1);
    expect(record.verdict).toBe("needs-revision");
    expect(new Date(record.submittedAt).getTime()).toBeGreaterThanOrEqual(before - 1000);
    expect(record.annotations.map((x: { startFrame: number }) => x.startFrame)).toEqual([10, 50]); // 按时间排序
    const [r10, r50] = record.annotations;
    expect(r10).toMatchObject({ id: b.id, startFrame: 10, startSeconds: 0.4, endFrame: 35, endSeconds: 1.4, rect: null, text: "这一段口播对不上", destination: "this-episode" });
    expect(r50).toMatchObject({ id: a.id, startFrame: 50, startSeconds: 2, endFrame: null, endSeconds: null, rect: { x: 0.25, y: 0.5, w: 0.5, h: 0.25 } });
    for (const x of record.annotations) expect(x.startSeconds).toBeCloseTo(x.startFrame / 25, 6);
    expect(existsSync(body.recordPath + ".tmp")).toBe(false);
    expect(readdirSync(t.videoDir).some((f) => f.includes(".tmp"))).toBe(false);
  });

  it("每条标注截一帧存在记录旁边：就是该帧画面；记录里写明截图文件名", async () => {
    const t = await boot();
    await t.note({ startFrame: 50, text: "甲" });
    await t.note({ startFrame: 10, endFrame: 35, text: "乙" });
    const body = await (await t.submit("needs-revision")).json();
    const record = JSON.parse(readFileSync(body.recordPath, "utf8"));
    expect(body.screenshotErrors).toEqual([]);
    for (const a of record.annotations) {
      const shot = join(t.videoDir, a.screenshot);
      expect(imageMd5(shot)).toBe(frameMd5(t.videoPath, a.startFrame)); // 以 ffmpeg 按帧号取出的画面为准
    }
    expect(new Set(record.annotations.map((a: { screenshot: string }) => a.screenshot)).size).toBe(2);
  });

  it("截图失败不回滚记录：记录在，界面据 screenshotErrors 说明", async () => {
    // 视频文件在记录落盘之后、截图之前没了（提交前视频不在会被直接拒绝，见 video-change.test.ts），ffmpeg 截不出图
    const t = await boot((step, videoPath) => {
      if (step === "screenshots") rmSync(videoPath);
    });
    const a = await t.note({ startFrame: 7, text: "甲" });
    const res = await t.submit("needs-revision");
    expect(res.status).toBe(201);
    const body = await res.json();
    expect(existsSync(body.recordPath)).toBe(true);
    expect(body.screenshotErrors).toHaveLength(1);
    expect(body.screenshotErrors[0].annotationId).toBe(a.id);
    expect(body.screenshotErrors[0].message).toBeTruthy();
  });
});

describe("同一个版本同时到达的两个提交", () => {
  it("第一个还在处理时（日志已写、记录未写）第二个到达：被拒 409 submit_in_progress；只有一份记录", async () => {
    let release!: () => void;
    const gate = new Promise<void>((r) => (release = r));
    const t = await boot(async (step) => {
      if (step === "record") await gate; // 把第一个提交停在“日志已写、记录未写”
    });
    await t.note({ startFrame: 5, text: "甲" });
    const first = t.submit("needs-revision");
    await new Promise((r) => setTimeout(r, 200));
    const second = await t.submit("needs-revision");
    expect(second.status).toBe(409);
    expect((await second.json()).error.code).toBe("submit_in_progress");
    release();
    expect((await first).status).toBe(201);
    expect(readdirSync(t.videoDir).filter((f) => f.endsWith(".json"))).toHaveLength(1);
  });
});

describe("提交后：只读、草稿清空、再提交一份", () => {
  it("记录文件只读，接口没有修改或删除入口", async () => {
    const t = await boot();
    await t.note({ startFrame: 5, text: "甲" });
    const body = await (await t.submit("needs-revision")).json();
    const bytes = readFileSync(body.recordPath);
    expect(statSync(body.recordPath).mode & 0o222).toBe(0);
    for (const method of ["PUT", "PATCH", "DELETE"]) {
      const res = await t.call(method, `/api/videos/${t.sha}/reviews/${body.id}`, { verdict: "approved" });
      expect(res.status).toBe(405);
    }
    expect(readFileSync(body.recordPath).equals(bytes)).toBe(true);
  });

  it("提交后草稿清空；同一版本可以再提交第二份，第一份保持不变", async () => {
    const t = await boot();
    await t.note({ startFrame: 5, text: "第一份" });
    const first = await (await t.submit("needs-revision")).json();
    const firstBytes = readFileSync(first.recordPath);
    expect((await (await t.call("GET", `/api/videos/${t.sha}/draft`)).json()).annotations).toEqual([]);

    await t.note({ startFrame: 8, text: "补充" });
    const second = await (await t.submit("needs-revision")).json();
    expect(second.id).not.toBe(first.id);
    expect(second.recordPath).not.toBe(first.recordPath);
    expect(readFileSync(first.recordPath).equals(firstBytes)).toBe(true);
    expect(JSON.parse(readFileSync(second.recordPath, "utf8")).annotations.map((a: { text: string }) => a.text)).toEqual(["补充"]);
    // 草稿为空时再提交也是新的一份，不覆盖
    const third = await (await t.submit("approved")).json();
    expect(new Set([first.id, second.id, third.id]).size).toBe(3);
    expect(readdirSync(t.videoDir).filter((f) => f.endsWith(".json"))).toHaveLength(3);
  });

  it("手动选片审的提交只在本机落盘：视频所在目录不会出现 Git 相关文件", async () => {
    const t = await boot();
    await t.note({ startFrame: 5, text: "甲" });
    await t.submit("needs-revision");
    expect(existsSync(join(t.videoDir, ".git"))).toBe(false);
  });
});
