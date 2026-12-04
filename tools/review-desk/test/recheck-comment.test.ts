import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { FakeCommentOutlet } from "../server/outlets.ts";
import { autoRevision, makeVideo, shasum, tempDir } from "./fixtures.ts";

const work = tempDir("review-desk-recheck-comment-");
const servers: RunningServer[] = [];
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});
const v1Source = makeVideo(work, "v1.mp4", { fps: "25", seconds: 4 });
const v2Source = makeVideo(work, "v2.mp4", { fps: "25", seconds: 3 });
const git = (cwd: string, ...args: string[]) => execFileSync("git", args, { cwd, encoding: "utf8" }).trim();

/** 临时仓库 + 本机裸仓库做远端 + 假评论出口；首审（两条本期修改）→ 返修登记 → 复审。 */
async function boot() {
  const repo = join(work, "repo");
  const bare = join(work, "remote.git");
  mkdirSync(repo, { recursive: true });
  git(repo, "init", "-q", "-b", "main");
  git(repo, "config", "user.name", "测试");
  git(repo, "config", "user.email", "t@example.com");
  writeFileSync(join(repo, "README.md"), "hello\n");
  git(repo, "add", "."); git(repo, "commit", "-q", "-m", "初始");
  execFileSync("git", ["init", "-q", "--bare", "-b", "main", bare]);
  git(repo, "remote", "add", "origin", bare);
  git(repo, "push", "-q", "origin", "main");
  const recordDir = join(repo, "episodes", "ep01", "reviews");
  const v1 = join(work, "v1.mp4");
  const v2 = join(work, "v2.mp4");
  copyFileSync(v1Source, v1);
  copyFileSync(v2Source, v2);
  const outlet = new FakeCommentOutlet();
  const s = await startServer({ stateDir: join(work, "state"), port: 0, commentOutlet: outlet });
  servers.push(s);
  const send = autoRevision((method, path, body) =>
    fetch(s.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));
  const call = async (method: string, path: string, body?: unknown) => {
    const res = await send(method, path, body);
    return { status: res.status, body: res.status === 204 ? null : await res.json() };
  };
  const register = (videoPath: string, ticket: number, over: object = {}) => call("POST", "/api/registrations", { videoPath, ticket, recordDir, repoPath: repo, ...over });
  const cur = { contextId: "" };
  const openReg = async (regId: string) => {
    const res = await call("POST", `/api/registrations/${regId}/open`);
    cur.contextId = res.body.video.contextId;
  };
  const open = async (videoPath: string, ticket: number, over: object = {}) => {
    const reg = (await register(videoPath, ticket, over)).body;
    await openReg(reg.id);
  };
  return { call, register, open, openReg, cur, outlet, v1, v2, sha1: shasum(v1), sha2: shasum(v2) };
}

describe("复审的验收票评论：上次意见的核对", () => {
  it("评论含「上次意见的核对」：旧文字、回应、核对结果和各自条数；非复审的评论没有这一节", async () => {
    const t = await boot();
    await t.open(t.v1, 22);
    const A = (await t.call("POST", `/api/videos/${t.sha1}/draft/annotations`, { startFrame: 10, text: "字幕太小" })).body;
    const B = (await t.call("POST", `/api/videos/${t.sha1}/draft/annotations`, { startFrame: 60, text: "结尾黑屏" })).body;
    const first = await t.call("POST", `/api/videos/${t.sha1}/reviews`, { verdict: "needs-revision", contextId: t.cur.contextId });
    expect(first.body.delivery.delivered).toBe(true);
    expect(t.outlet.posts).toHaveLength(1);
    expect(t.outlet.posts[0]!.body).not.toContain("上次意见的核对");

    const revised = await t.register(t.v2, 22, { previousRecordPaths: [first.body.recordPath], responses: { [A.id]: "已放大到 48 号", [B.id]: "补了结尾画面" } });
    expect(revised.status).toBeLessThan(300);
    await t.openReg(revised.body.id);
    await t.call("PUT", `/api/videos/${t.sha2}/recheck/${A.id}?context=${t.cur.contextId}`, { result: "resolved" });
    await t.call("PUT", `/api/videos/${t.sha2}/recheck/${B.id}?context=${t.cur.contextId}`, { result: "unresolved" });
    const second = await t.call("POST", `/api/videos/${t.sha2}/reviews`, { verdict: "needs-revision", contextId: t.cur.contextId });
    expect(second.status).toBe(201);
    expect(second.body.delivery.delivered).toBe(true);

    expect(t.outlet.posts).toHaveLength(2);
    const body = t.outlet.posts[1]!.body;
    expect(body).toContain("### 上次意见的核对");
    expect(body).toContain("共 2 条：已解决 1 条 · 仍有问题 1 条");
    expect(body).toMatch(/1\. 帧 10[\s\S]*旧意见：字幕太小[\s\S]*回应：已放大到 48 号[\s\S]*核对：已解决/);
    expect(body).toMatch(/2\. 帧 60[\s\S]*旧意见：结尾黑屏[\s\S]*回应：补了结尾画面[\s\S]*核对：仍有问题/);
    expect(body).toContain("条数：共 1 条（本期修改 1 条"); // 带入的那条仍有问题的标注
    expect(t.outlet.calls).toEqual(["post", "post"]); // 不关票
  });
});
