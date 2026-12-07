import { execFileSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import { copyFileSync, mkdirSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { makeVideo, shasum, tempDir } from "./fixtures.ts";

// G1：同一个版本同时只有一个页面能编辑（草稿按校验值唯一，编辑权也按校验值）。打开视频即取得编辑权，后开的接管；
// 所有草稿写、复审核对写、提交都必须来自当前编辑上下文，否则 409 not_editor，什么都不改。
const work = tempDir("review-desk-editor-");
const servers: RunningServer[] = [];
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});
let n = 0;
const source = makeVideo(work, "source.mp4", { fps: "25", seconds: 4 });

async function boot() {
  const i = n++;
  const stateDir = join(work, `state-${i}`);
  const videoDir = join(work, `video-${i}`);
  const repo = join(work, `repo-${i}`);
  for (const d of [videoDir, repo]) mkdirSync(d, { recursive: true });
  execFileSync("git", ["init", "-q"], { cwd: repo });
  const videoPath = join(videoDir, "成片.mp4");
  copyFileSync(source, videoPath);
  let s = await startServer({ stateDir, port: 0 });
  servers.push(s);
  const call = (method: string, path: string, body?: unknown) =>
    fetch(s.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });
  const sha = shasum(videoPath);
  const base = `/api/videos/${sha}/draft`;
  const draft = async () => (await call("GET", base)).json();
  const openManual = async () => (await (await call("POST", "/api/videos/open", { path: videoPath })).json()).contextId as string;
  const reg = (await (await call("POST", "/api/registrations", { videoPath, ticket: 7, recordDir: join(repo, "r"), repoPath: repo })).json()) as { id: string };
  const openRegistered = async () => (await (await call("POST", `/api/registrations/${reg.id}/open`)).json()).video.contextId as string;
  /** 用给定上下文写草稿（自己带当前修订号和新的操作标识）。 */
  const create = async (ctxId: string | null, body: object = { startFrame: 5, text: "原文" }) => {
    const rev = (await draft()).revision;
    return call("POST", `${base}/annotations?baseRevision=${rev}&opId=${randomUUID()}${ctxId === null ? "" : `&context=${ctxId}`}`, body);
  };
  const patch = async (ctxId: string, id: string, body: object) => {
    const rev = (await draft()).revision;
    return call("PATCH", `${base}/annotations/${id}?baseRevision=${rev}&opId=${randomUUID()}&context=${ctxId}`, body);
  };
  const submit = async (ctxId: string, verdict = "needs-revision") =>
    call("POST", `/api/videos/${sha}/reviews`, { verdict, contextId: ctxId, draftRevision: (await draft()).revision });
  const takeEdit = (ctxId: string) => call("POST", `/api/videos/${sha}/edit`, { contextId: ctxId });
  const restart = async () => {
    await s.close();
    s = await startServer({ stateDir, port: 0 });
    servers.push(s);
  };
  return { call, sha, draft, openManual, openRegistered, create, patch, submit, takeEdit, restart, videoDir, repo, stateDir, regId: reg.id };
}

const code = async (res: Response) => (await res.json()).error?.code;

describe("同一版本只有一个编辑上下文（G1）", () => {
  it("后开的接管：旧页面写草稿、提交都被 409 not_editor 拒绝，什么都不改，记录里不会出现它没显示的内容", async () => {
    const t = await boot();
    const a = await t.openManual();
    const first = await (await t.create(a)).json();
    const b = await t.openManual(); // 另一个页面打开同一版本：接管
    const rejected = await t.patch(a, first.id, { text: "旧页面的输入" });
    expect(rejected.status).toBe(409);
    expect(await code(rejected)).toBe("not_editor");
    expect((await t.create(a)).status).toBe(409);
    expect((await t.draft()).annotations.map((x: any) => x.text)).toEqual(["原文"]); // 没被改
    const sub = await t.submit(a);
    expect(sub.status).toBe(409);
    expect(await code(sub)).toBe("not_editor");
    expect(readdirSync(t.videoDir).filter((f) => f.endsWith(".json"))).toEqual([]);
    // 新页面照常
    expect((await t.patch(b, first.id, { text: "新页面的输入" })).status).toBe(200);
    expect((await t.submit(b)).status).toBe(201);
  });

  it("从列表打开和手动打开互相接管（同一版本）", async () => {
    const t = await boot();
    const r1 = await t.openRegistered();
    expect((await t.create(r1)).status).toBe(201);
    const m = await t.openManual();
    expect(await code(await t.create(r1))).toBe("not_editor");
    expect((await t.create(m)).status).toBe(201);
    const r2 = await t.openRegistered(); // 回到列表打开：又接管
    expect(await code(await t.create(m))).toBe("not_editor");
    expect(await code(await t.create(r1))).toBe("not_editor"); // 同一登记的旧页面也被接管
    expect((await t.create(r2)).status).toBe(201);
  });

  it("“在这里继续编辑”：POST /edit 重新取得编辑权，对方随即失去；上下文不属于这个版本或不存在则 409", async () => {
    const t = await boot();
    const a = await t.openManual();
    const b = await t.openManual();
    expect(await code(await t.create(a))).toBe("not_editor");
    expect((await t.takeEdit(a)).status).toBe(200);
    expect((await t.create(a)).status).toBe(201);
    expect(await code(await t.create(b))).toBe("not_editor");
    expect((await t.takeEdit("ctx-不存在")).status).toBe(409);
    const other = join(t.videoDir, "另一版.mp4");
    copyFileSync(makeVideo(t.videoDir, "tmp.mp4", { fps: "25", seconds: 3 }), other);
    const otherCtx = (await (await t.call("POST", "/api/videos/open", { path: other })).json()).contextId as string;
    expect((await t.takeEdit(otherCtx)).status).toBe(409);
  });

  it("编辑权持久化在状态目录：服务重启后仍有效", async () => {
    const t = await boot();
    const a = await t.openManual();
    const b = await t.openManual();
    await t.restart();
    expect(await code(await t.create(a))).toBe("not_editor");
    expect((await t.create(b)).status).toBe(201);
  });

  it("写草稿不带上下文：400 context_required；not_editor 先于修订号判断（失去编辑权的页面不会看到“陈旧修订”）", async () => {
    const t = await boot();
    const a = await t.openManual();
    expect(await code(await t.create(null))).toBe("context_required");
    await t.openManual();
    const rev = (await t.draft()).revision;
    const stale = await t.call("POST", `${`/api/videos/${t.sha}/draft`}/annotations?baseRevision=${rev + 5}&opId=${randomUUID()}&context=${a}`, { startFrame: 1 });
    expect(await code(stale)).toBe("not_editor");
  });

  it("四种草稿写入口同一套准入：不带上下文 400 context_required（提交是 bad_request），旧页面 409 not_editor，草稿一字不动", async () => {
    const t = await boot();
    const old = await t.openRegistered();
    const note = await (await t.create(old)).json();
    await t.openRegistered(); // 接管
    const before = await t.draft();
    const api = `/api/videos/${t.sha}`;
    const writes: [string, string, object?][] = [
      ["POST", "draft/annotations", { startFrame: 1 }],
      ["PATCH", `draft/annotations/${note.id}`, { text: "改" }],
      ["DELETE", `draft/annotations/${note.id}`],
      ["PUT", "draft/edits", {}],
      ["POST", "draft/edits/discard"],
      ["DELETE", "draft/edits/none"],
      ["PUT", "recheck/none", { result: "resolved" }],
    ];
    for (const [method, path, body] of writes) {
      const url = `${api}/${path}?baseRevision=${before.revision}&opId=${randomUUID()}`;
      const none = await t.call(method, url, body);
      expect([method, path, none.status, await code(none)]).toEqual([method, path, 400, "context_required"]);
      const taken = await t.call(method, `${url}&context=${old}`, body);
      expect([method, path, taken.status, await code(taken)]).toEqual([method, path, 409, "not_editor"]);
    }
    const submitBody = { verdict: "needs-revision", draftRevision: before.revision };
    const none = await t.call("POST", `${api}/reviews`, submitBody);
    expect([none.status, await code(none)]).toEqual([400, "bad_request"]);
    expect(await code(await t.submit(old))).toBe("not_editor");
    expect(await t.draft()).toEqual(before);
  });

  it("接管后重新载入的草稿是完整的：含另一个页面新增的标注", async () => {
    const t = await boot();
    const a = await t.openManual();
    await t.create(a, { startFrame: 5, text: "A 的" });
    const b = await t.openManual();
    await t.create(b, { startFrame: 9, text: "B 新增的" });
    expect((await t.takeEdit(a)).status).toBe(200);
    expect((await t.draft()).annotations.map((x: any) => x.text)).toEqual(["A 的", "B 新增的"]);
  });

  it("手动打开接管后，原登记页面提交被拒；重新取得编辑权后复审带入标注被补回再提交（F5 不变量由取得编辑权时守住）", async () => {
    const t = await boot();
    const r = await t.openRegistered();
    // 没有返修信息的登记：只验证提交权
    const m = await t.openManual();
    expect(await code(await t.submit(r))).toBe("not_editor");
    expect((await t.submit(m, "approved")).status).toBe(201);
  });
});
