import { copyFileSync, existsSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { autoRevision, makeVideo, tempDir } from "./fixtures.ts";

const work = tempDir();
let counter = 0;
const freshState = () => join(work, `state-${counter++}`); // 每个测试自己的状态目录：相同内容的测试视频校验值相同，不能共用草稿
const servers: RunningServer[] = [];

async function boot(stateDir = freshState()) {
  const s = await startServer({ stateDir, port: 0 });
  servers.push(s);
  const call = autoRevision((method, path, body) =>
    fetch(s.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));
  const open = async (file: string) => (await (await call("POST", "/api/videos/open", { path: file })).json()) as { sha256: string; contextId: string };
  return { s, call, open, stateDir };
}
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});

const video = makeVideo(work, "a.mp4", { fps: "25", seconds: 4 }); // 100 帧

describe("新建标注", () => {
  it("时间点标注：帧号为准，秒按帧率换算，默认去向是本期修改，可以不画框", async () => {
    const { call, open } = await boot();
    const { sha256 } = await open(video);
    const res = await call("POST", `/api/videos/${sha256}/draft/annotations`, { startFrame: 50, text: "字幕遮住了图" });
    expect(res.status).toBe(201);
    const a = await res.json();
    expect(a).toMatchObject({
      startFrame: 50,
      startSeconds: 2,
      endFrame: null,
      endSeconds: null,
      rect: null,
      text: "字幕遮住了图",
      destination: "this-episode",
    });
    expect(typeof a.id).toBe("string");
  });

  it("时间段标注：起止两个帧号，各自换算成秒；终点必须晚于起点且在片内", async () => {
    const { call, open } = await boot();
    const { sha256 } = await open(video);
    const url = `/api/videos/${sha256}/draft/annotations`;
    const ok = await (await call("POST", url, { startFrame: 10, endFrame: 35, text: "" })).json();
    expect(ok).toMatchObject({ startFrame: 10, startSeconds: 0.4, endFrame: 35, endSeconds: 1.4 });
    for (const bad of [{ startFrame: 10, endFrame: 10 }, { startFrame: 10, endFrame: 5 }, { startFrame: 10, endFrame: 100 }, { startFrame: -1 }, { startFrame: 1.5 }, {}]) {
      const res = await call("POST", url, bad);
      expect(res.status, JSON.stringify(bad)).toBe(400);
      expect((await res.json()).error.code).toBe("invalid_annotation");
    }
  });

  it("矩形按画面宽高的比例保存，原样返回；越界、零面积的矩形被拒", async () => {
    const { call, open } = await boot();
    const { sha256 } = await open(video);
    const url = `/api/videos/${sha256}/draft/annotations`;
    const a = await (await call("POST", url, { startFrame: 3, rect: { x: 0.25, y: 0.5, w: 0.5, h: 0.125 } })).json();
    expect(a.rect).toEqual({ x: 0.25, y: 0.5, w: 0.5, h: 0.125 });
    for (const rect of [{ x: 0.6, y: 0, w: 0.5, h: 0.5 }, { x: -0.1, y: 0, w: 0.5, h: 0.5 }, { x: 0, y: 0, w: 0, h: 0.5 }, { x: 0, y: 0, w: 120, h: 50 }, { x: 0 }]) {
      expect((await call("POST", url, { startFrame: 3, rect })).status, JSON.stringify(rect)).toBe(400);
    }
  });

  it("去向只有两种：本期修改、频道规则建议", async () => {
    const { call, open } = await boot();
    const { sha256 } = await open(video);
    const url = `/api/videos/${sha256}/draft/annotations`;
    const a = await (await call("POST", url, { startFrame: 1, destination: "channel-rule" })).json();
    expect(a.destination).toBe("channel-rule");
    expect((await call("POST", url, { startFrame: 1, destination: "other" })).status).toBe(400);
  });

  it("没打开过、也没有草稿的版本不能写标注", async () => {
    const { call } = await boot();
    const res = await call("POST", `/api/videos/${"0".repeat(64)}/draft/annotations`, { startFrame: 1 });
    expect(res.status).toBe(404);
  });
});

describe("修改和删除", () => {
  it("可以改文字、去向、帧号、矩形；改帧号后秒同步；没提到的字段不变", async () => {
    const { call, open } = await boot();
    const { sha256 } = await open(video);
    const url = `/api/videos/${sha256}/draft/annotations`;
    const a = await (await call("POST", url, { startFrame: 10, rect: { x: 0.1, y: 0.1, w: 0.2, h: 0.2 }, text: "旧" })).json();
    const res = await call("PATCH", `${url}/${a.id}`, { text: "新", destination: "channel-rule", startFrame: 20, endFrame: 40 });
    expect(res.status).toBe(200);
    expect(await res.json()).toMatchObject({
      id: a.id,
      text: "新",
      destination: "channel-rule",
      startFrame: 20,
      startSeconds: 0.8,
      endFrame: 40,
      endSeconds: 1.6,
      rect: { x: 0.1, y: 0.1, w: 0.2, h: 0.2 },
    });
    const cleared = await (await call("PATCH", `${url}/${a.id}`, { rect: null, endFrame: null })).json();
    expect(cleared).toMatchObject({ rect: null, endFrame: null, endSeconds: null, startFrame: 20 });
    expect((await call("PATCH", `${url}/${a.id}`, { endFrame: 5 })).status).toBe(400); // 终点早于起点
    expect((await call("PATCH", `${url}/nope`, { text: "x" })).status).toBe(404);
  });

  it("删除后草稿里没有这条", async () => {
    const { call, open } = await boot();
    const { sha256 } = await open(makeVideo(work, "del.mp4", { seconds: 3 }));
    const url = `/api/videos/${sha256}/draft/annotations`;
    const a = await (await call("POST", url, { startFrame: 2 })).json();
    const b = await (await call("POST", url, { startFrame: 5 })).json();
    expect((await call("DELETE", `${url}/${a.id}`)).status).toBe(204);
    const draft = await (await call("GET", `/api/videos/${sha256}/draft`)).json();
    expect(draft.annotations.map((x: { id: string }) => x.id)).toEqual([b.id]);
    expect((await call("DELETE", `${url}/${a.id}`)).status).toBe(404);
  });
});

describe("草稿保存", () => {
  it("建 3 条标注后重启服务，时间、框选、文字、去向原样还在", async () => {
    const file = makeVideo(work, "persist.mp4", { fps: "25", seconds: 4 });
    const first = await boot();
    const stateDir = first.stateDir;
    const { sha256, contextId } = await first.open(file);
    const url = `/api/videos/${sha256}/draft/annotations`;
    const sent = [
      { startFrame: 5, text: "第一条" },
      { startFrame: 20, endFrame: 45, rect: { x: 0.1, y: 0.2, w: 0.3, h: 0.4 }, text: "第二条，带框和时间段", destination: "channel-rule" },
      { startFrame: 99, text: "最后一帧\n换行" },
    ];
    const created = [];
    for (const s of sent) created.push(await (await first.call("POST", url, s)).json());
    await first.s.close();
    servers.splice(servers.indexOf(first.s), 1);

    const second = await boot(stateDir); // 新进程里什么都没打开过
    const draft = await (await second.call("GET", `/api/videos/${sha256}/draft`)).json();
    expect(draft.sha256).toBe(sha256);
    expect(draft.annotations).toEqual(created);
    expect(draft.annotations[1]).toMatchObject({ startFrame: 20, endFrame: 45, rect: { x: 0.1, y: 0.2, w: 0.3, h: 0.4 }, text: "第二条，带框和时间段", destination: "channel-rule" });
    // 重启后无需重新打开也能继续改（页面带着打开时的审片上下文；编辑权持久化在状态目录）
    const res = await second.call("PATCH", `${url}/${created[0].id}?context=${contextId}`, { text: "改过" });
    expect(res.status).toBe(200);
  });

  it("同一个版本只有一份草稿：换路径、复制出的同内容文件打开，回到同一份", async () => {
    const { call, open, stateDir } = await boot();
    const orig = makeVideo(work, "same.mp4", { seconds: 2 });
    const copy = join(work, "same-copy.mp4");
    copyFileSync(orig, copy);
    const a = await open(orig);
    await call("POST", `/api/videos/${a.sha256}/draft/annotations`, { startFrame: 1, text: "x" });
    const b = await open(copy);
    expect(b.sha256).toBe(a.sha256);
    const draft = await (await call("GET", `/api/videos/${b.sha256}/draft`)).json();
    expect(draft.annotations).toHaveLength(1);
    expect(readdirSync(join(stateDir, "drafts")).filter((f) => f.startsWith(a.sha256))).toHaveLength(1);
  });

  it("不同版本的草稿互不干扰；没写过标注的版本草稿为空", async () => {
    const { call, open } = await boot();
    const v1 = await open(makeVideo(work, "v1.mp4", { seconds: 2 }));
    const v2 = await open(makeVideo(work, "v2.mp4", { seconds: 3 }));
    await call("POST", `/api/videos/${v1.sha256}/draft/annotations`, { startFrame: 1 });
    expect((await (await call("GET", `/api/videos/${v2.sha256}/draft`)).json()).annotations).toEqual([]);
    expect((await call("GET", `/api/videos/${"1".repeat(64)}/draft`)).status).toBe(404);
  });

  it("草稿存在状态目录里（本机固定位置），不是工作目录或视频旁边", async () => {
    const { call, open, stateDir } = await boot();
    const file = makeVideo(work, "where.mp4", { seconds: 2 });
    const { sha256 } = await open(file);
    await call("POST", `/api/videos/${sha256}/draft/annotations`, { startFrame: 1 });
    expect(existsSync(join(stateDir, "drafts", `${sha256}.json`))).toBe(true);
    expect(readdirSync(work).filter((f) => f.endsWith(".json"))).toEqual([]);
  });
});
