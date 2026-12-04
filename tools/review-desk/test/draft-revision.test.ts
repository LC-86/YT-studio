import { copyFileSync, mkdirSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { makeVideo, tempDir } from "./fixtures.ts";

const work = tempDir("review-desk-rev-");
const servers: RunningServer[] = [];
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});
let n = 0;
const source = makeVideo(work, "source.mp4", { fps: "25", seconds: 4 }); // 100 帧

/** 这里的请求都自己带修订号（不用自动补修订号的辅助），专门测修订号规则。 */
async function boot() {
  const i = n++;
  const stateDir = join(work, `state-${i}`);
  const videoDir = join(work, `video-${i}`);
  mkdirSync(videoDir, { recursive: true });
  const videoPath = join(videoDir, "成片.mp4");
  copyFileSync(source, videoPath);
  let s = await startServer({ stateDir, port: 0 });
  servers.push(s);
  const call = (method: string, path: string, body?: unknown) =>
    fetch(s.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });
  const info = (await (await call("POST", "/api/videos/open", { path: videoPath })).json()) as { sha256: string; contextId: string };
  const base = `/api/videos/${info.sha256}/draft`;
  const draft = async () => (await call("GET", base)).json();
  const revOf = (res: Response) => Number(res.headers.get("x-draft-revision"));
  const create = (baseRevision: number | string | undefined, body: object = { startFrame: 5, text: "原文" }) =>
    call("POST", `${base}/annotations${baseRevision === undefined ? "" : `?baseRevision=${baseRevision}`}`, body);
  const patch = (id: string, baseRevision: number | undefined, body: object) =>
    call("PATCH", `${base}/annotations/${id}${baseRevision === undefined ? "" : `?baseRevision=${baseRevision}`}`, body);
  const del = (id: string, baseRevision?: number) => call("DELETE", `${base}/annotations/${id}${baseRevision === undefined ? "" : `?baseRevision=${baseRevision}`}`);
  const submit = (body: object) => call("POST", `/api/videos/${info.sha256}/reviews`, { verdict: "needs-revision", contextId: info.contextId, ...body });
  const restart = async () => {
    await s.close();
    s = await startServer({ stateDir, port: 0 });
    servers.push(s);
  };
  return { restart, call, info, base, draft, revOf, create, patch, del, submit, videoDir, stateDir };
}

describe("草稿修订号：陈旧写入被拒绝（C3）", () => {
  it("草稿带修订号：新草稿是 0；每次写入加 1，响应头 x-draft-revision 给出写入后的修订号", async () => {
    const t = await boot();
    expect((await t.draft()).revision).toBe(0);
    const a = await t.create(0);
    expect(a.status).toBe(201);
    expect(t.revOf(a)).toBe(1);
    const aj = await a.json();
    const p = await t.patch(aj.id, 1, { text: "新" });
    expect(p.status).toBe(200);
    expect(t.revOf(p)).toBe(2);
    const d = await t.del(aj.id, 2);
    expect(d.status).toBe(204);
    expect(t.revOf(d)).toBe(3);
    expect((await t.draft()).revision).toBe(3);
  });

  it("乱序到达的旧保存被拒绝：第二次编辑先到，第一次编辑晚到——磁盘上保留第二次的内容", async () => {
    const t = await boot();
    const a = await (await t.create(0)).json();
    // 页面基于修订 1 发出第一次保存（FIRST EDIT），随后基于修订 1 又发出第二次（SECOND EDIT）——第二次先到
    expect((await t.patch(a.id, 1, { text: "SECOND EDIT" })).status).toBe(200);
    const late = await t.patch(a.id, 1, { text: "FIRST EDIT" });
    expect(late.status).toBe(409);
    expect((await late.json()).error.code).toBe("stale_draft_revision");
    const draft = await t.draft();
    expect(draft.annotations[0].text).toBe("SECOND EDIT");
    expect(JSON.parse(readFileSync(join(t.stateDir, "drafts", `${t.info.sha256}.json`), "utf8")).annotations[0].text).toBe("SECOND EDIT");
  });

  it("新建、删除、核对结果也要带修订号：陈旧的拒绝（409），缺少的 400，都不改草稿", async () => {
    const t = await boot();
    const a = await (await t.create(0)).json(); // 修订 1
    expect((await t.create(0)).status).toBe(409);
    expect((await t.del(a.id, 0)).status).toBe(409);
    expect((await t.create(undefined)).status).toBe(400);
    expect((await t.patch(a.id, undefined, { text: "x" })).status).toBe(400);
    expect((await t.del(a.id)).status).toBe(400);
    expect((await t.create("abc")).status).toBe(400);
    const draft = await t.draft();
    expect(draft.revision).toBe(1);
    expect(draft.annotations).toHaveLength(1);
    expect(draft.annotations[0].text).toBe("原文");
  });

  it("修订号单调：提交清空草稿之后继续增加，不会回到 0（旧页面的陈旧写入不会碰巧对上）", async () => {
    const t = await boot();
    await t.create(0); // 1
    const ok = await t.submit({ draftRevision: 1 });
    expect(ok.status).toBe(201);
    const d = await t.draft();
    expect(d.annotations).toEqual([]);
    expect(d.revision).toBeGreaterThan(1);
    expect((await t.create(1)).status).toBe(409); // 旧页面还以为是 1
    expect((await t.create(d.revision)).status).toBe(201);
  });

  it("修订号在服务重启后仍在", async () => {
    const t = await boot();
    const a = await (await t.create(0)).json();
    await t.restart();
    expect((await t.draft()).revision).toBe(1);
    expect((await t.patch(a.id, 0, { text: "x" })).status).toBe(409);
    expect((await t.patch(a.id, 1, { text: "x" })).status).toBe(200);
  });
});

describe("提交带上网页所见的草稿修订号（C4）", () => {
  it("修订号一致才提交；不一致 409 draft_revision_mismatch，什么都不写，草稿原样", async () => {
    const t = await boot();
    await t.create(0); // 1
    const stale = await t.submit({ draftRevision: 0 });
    expect(stale.status).toBe(409);
    expect((await stale.json()).error.code).toBe("draft_revision_mismatch");
    expect(readdirSync(t.videoDir)).toEqual(["成片.mp4"]);
    expect((await t.draft()).annotations).toHaveLength(1);
    expect((await t.submit({ draftRevision: 1 })).status).toBe(201);
  });

  it("不带修订号：400，什么都不写", async () => {
    const t = await boot();
    await t.create(0);
    const res = await t.submit({});
    expect(res.status).toBe(400);
    expect(readdirSync(t.videoDir)).toEqual(["成片.mp4"]);
  });
});

describe("修改标注起点（C12 的服务端规则）", () => {
  it("改起点：秒随之更新；起点不早于终点时被拒，提示怎么办，标注不变", async () => {
    const t = await boot();
    const a = await (await t.create(0, { startFrame: 10, endFrame: 30, text: "段" })).json();
    const ok = await t.patch(a.id, 1, { startFrame: 20 });
    expect(ok.status).toBe(200);
    expect(await ok.json()).toMatchObject({ startFrame: 20, startSeconds: 0.8, endFrame: 30 });
    const bad = await t.patch(a.id, 2, { startFrame: 30 });
    expect(bad.status).toBe(400);
    const err = (await bad.json()).error;
    expect(err.code).toBe("invalid_annotation");
    expect(err.message).toContain("起点必须早于终点");
    expect((await t.draft()).annotations[0]).toMatchObject({ startFrame: 20, endFrame: 30 });
  });
});
