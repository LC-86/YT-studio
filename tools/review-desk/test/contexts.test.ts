import { execFileSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { autoRevision, makeVideo, shasum, tempDir } from "./fixtures.ts";

const work = tempDir("review-desk-contexts-");
const servers: RunningServer[] = [];
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});
let counter = 0;
const source = makeVideo(work, "source.mp4", { fps: "25", seconds: 4 });

const git = (cwd: string, ...args: string[]) => execFileSync("git", args, { cwd, encoding: "utf8" }).trim();
function makeRepo(name: string) {
  const repo = join(work, name);
  mkdirSync(repo, { recursive: true });
  git(repo, "init", "-q", "-b", "main");
  git(repo, "config", "user.name", "测试");
  git(repo, "config", "user.email", "t@example.com");
  return repo;
}

/** 一个视频、两个仓库检出（票 #12 和 #13 各一个），可重启服务。 */
async function boot() {
  const n = counter++;
  const stateDir = join(work, `state-${n}`);
  const videoDir = join(work, `video-${n}`);
  mkdirSync(videoDir, { recursive: true });
  const videoPath = join(videoDir, "成片.mp4");
  copyFileSync(source, videoPath);
  const repo12 = makeRepo(`repo12-${n}`);
  const repo13 = makeRepo(`repo13-${n}`);
  let s = await startServer({ stateDir, port: 0 });
  servers.push(s);
  const call = autoRevision((method, path, body) =>
    fetch(s.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));
  const sha = shasum(videoPath);
  const register = async (ticket: number, repo: string) =>
    (await (await call("POST", "/api/registrations", { videoPath, ticket, recordDir: join(repo, "reviews"), repoPath: repo })).json()) as { id: string };
  const openManual = async () => (await (await call("POST", "/api/videos/open", { path: videoPath })).json()).contextId as string;
  const openRegistered = async (regId: string) => (await (await call("POST", `/api/registrations/${regId}/open`)).json()).video.contextId as string;
  const note = (text: string) => call("POST", `/api/videos/${sha}/draft/annotations`, { startFrame: 5, text }).then((r) => r.json());
  const submit = (contextId: string | undefined, verdict = "needs-revision") => call("POST", `/api/videos/${sha}/reviews`, { verdict, ...(contextId === undefined ? {} : { contextId }) });
  const restart = async () => {
    await s.close();
    s = await startServer({ stateDir, port: 0 });
    servers.push(s);
  };
  return { call, sha, stateDir, videoDir, videoPath, repo12, repo13, register, openManual, openRegistered, note, submit, restart };
}

describe("审片上下文：提交目的地只由上下文决定", () => {
  it("打开视频返回上下文标识；手动和登记各是各的", async () => {
    const t = await boot();
    const reg = await t.register(12, t.repo12);
    const manual = await t.openManual();
    const registered = await t.openRegistered(reg.id);
    expect(manual).toMatch(/^ctx-/);
    expect(registered).toMatch(/^ctx-/);
    expect(manual).not.toBe(registered);
    expect(await t.openManual()).not.toBe(manual); // 每次打开都是新的上下文
  });

  it("手动打开一个已登记的视频，写意见，重启服务后提交：意见留在视频旁边，不送达，登记仍待审", async () => {
    const t = await boot();
    await t.register(12, t.repo12);
    const ctxId = await t.openManual();
    await t.note("手动写的");
    await t.restart();
    const res = await t.submit(ctxId);
    expect(res.status).toBe(201);
    const body = await res.json();
    expect(dirname(body.recordPath)).toBe(t.videoDir);
    expect(body.delivery).toBeNull();
    expect(body).not.toHaveProperty("ticket");
    expect(existsSync(join(t.repo12, "reviews"))).toBe(false);
    expect(() => git(t.repo12, "rev-parse", "HEAD")).toThrow(); // 没有任何 Git 提交
    expect((await (await t.call("GET", "/api/registrations")).json()).registrations).toHaveLength(1); // 还是待审
    expect((await (await t.call("GET", "/api/deliveries?status=all")).json()).deliveries).toEqual([]);
  });

  it("同一视频登记到 #12 和 #13：各自的页面提交到各自的票和记录目录", async () => {
    const t = await boot();
    const r12 = await t.register(12, t.repo12);
    const r13 = await t.register(13, t.repo13);
    const ctx12 = await t.openRegistered(r12.id);
    const ctx13 = await t.openRegistered(r13.id); // 后开的 #13 接管编辑权；旧页面（#12）不能提交，更不会被带到 #13
    await t.note("共用草稿");
    const old = await t.submit(ctx12);
    expect(old.status).toBe(409);
    expect((await old.json()).error.code).toBe("not_editor");
    expect(existsSync(join(t.repo12, "reviews"))).toBe(false);
    expect((await t.call("POST", `/api/videos/${t.sha}/edit`, { contextId: ctx12 })).status).toBe(200); // 在 #12 的页面点“在这里继续编辑”
    const first = await (await t.submit(ctx12)).json();
    expect(first).toMatchObject({ ticket: 12, registrationId: r12.id });
    expect(dirname(first.recordPath)).toBe(join(t.repo12, "reviews"));
    expect((await t.call("POST", `/api/videos/${t.sha}/edit`, { contextId: ctx13 })).status).toBe(200);
    const second = await (await t.submit(ctx13)).json();
    expect(second).toMatchObject({ ticket: 13, registrationId: r13.id });
    expect(dirname(second.recordPath)).toBe(join(t.repo13, "reviews"));
    expect(readdirSync(join(t.repo12, "reviews"))).toHaveLength(1);
    expect(readdirSync(join(t.repo13, "reviews"))).toHaveLength(1);
  });

  it("上下文存在状态目录：服务重启后，登记上下文仍然提交到它的登记", async () => {
    const t = await boot();
    const reg = await t.register(12, t.repo12);
    const ctxId = await t.openRegistered(reg.id);
    await t.restart();
    const body = await (await t.submit(ctxId)).json();
    expect(body).toMatchObject({ ticket: 12, registrationId: reg.id });
  });

  it("提交不带上下文：400，什么都不写", async () => {
    const t = await boot();
    const reg = await t.register(12, t.repo12);
    await t.openRegistered(reg.id);
    const res = await t.submit(undefined);
    expect(res.status).toBe(400);
    expect(readdirSync(t.videoDir)).toEqual(["成片.mp4"]);
    expect(existsSync(join(t.repo12, "reviews"))).toBe(false);
  });

  it("上下文找不到（状态目录里没有）：409 要求重新打开，不按校验值去猜登记", async () => {
    const t = await boot();
    const reg = await t.register(12, t.repo12);
    const ctxId = await t.openRegistered(reg.id);
    rmSync(join(t.stateDir, "contexts"), { recursive: true });
    for (const id of [ctxId, "ctx-不存在"]) {
      const res = await t.submit(id);
      expect(res.status).toBe(409);
      expect((await res.json()).error.code).toBe("review_context_not_found");
    }
    expect(existsSync(join(t.repo12, "reviews"))).toBe(false);
    expect(readdirSync(t.videoDir)).toEqual(["成片.mp4"]);
    // 重新打开后恢复
    const again = await t.openRegistered(reg.id);
    expect((await t.submit(again)).status).toBe(201);
  });

  it("上下文属于另一个版本：409，不能拿别的版本的上下文提交", async () => {
    const t = await boot();
    const other = join(t.videoDir, "另一版.mp4");
    copyFileSync(makeVideo(t.videoDir, "tmp.mp4", { fps: "25", seconds: 3 }), other);
    const otherCtx = (await (await t.call("POST", "/api/videos/open", { path: other })).json()).contextId as string;
    await t.openManual();
    const res = await t.submit(otherCtx);
    expect(res.status).toBe(409);
    expect((await res.json()).error.code).toBe("review_context_mismatch");
  });

  it("手动上下文的记录位置跟随打开时的路径：另一份拷贝从别的目录打开，记录在那份拷贝旁边", async () => {
    const t = await boot();
    const copyDir = join(work, `copy-${counter}`);
    mkdirSync(copyDir);
    const copy = join(copyDir, "拷贝.mp4");
    copyFileSync(t.videoPath, copy);
    const ctxId = (await (await t.call("POST", "/api/videos/open", { path: copy })).json()).contextId as string;
    const body = await (await t.submit(ctxId, "approved")).json();
    expect(dirname(body.recordPath)).toBe(copyDir);
    expect(readFileSync(body.recordPath, "utf8")).toContain(t.sha);
  });
});
