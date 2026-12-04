import { execFileSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readdirSync, rmSync, symlinkSync } from "node:fs";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { autoRevision, makeVideo, shasum, tempDir } from "./fixtures.ts";

const work = tempDir("review-desk-recdir-");
const servers: RunningServer[] = [];
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});
let n = 0;
const source = makeVideo(work, "source.mp4", { fps: "25", seconds: 2 });

async function boot() {
  const i = n++;
  const repo = join(work, `repo-${i}`);
  const outside = join(work, `outside-${i}`);
  const videoDir = join(work, `video-${i}`);
  for (const d of [repo, outside, videoDir]) mkdirSync(d, { recursive: true });
  execFileSync("git", ["init", "-q"], { cwd: repo });
  const videoPath = join(videoDir, "成片.mp4");
  copyFileSync(source, videoPath);
  const s = await startServer({ stateDir: join(work, `state-${i}`), port: 0 });
  servers.push(s);
  const call = autoRevision((method, path, body) =>
    fetch(s.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));
  const register = (recordDir: string) => call("POST", "/api/registrations", { videoPath, ticket: 9, recordDir, repoPath: repo });
  const sha = shasum(videoPath);
  return { call, register, repo, outside, sha };
}

describe("记录目录边界（C10）", () => {
  it("路径任意一段是 .git 都拒绝（不只是第一段），大小写也不放过", async () => {
    const t = await boot();
    for (const dir of [".git", "nested/.git", "a/.git/b", "x/.GIT/reviews"]) {
      const res = await t.register(join(t.repo, dir));
      expect(res.status, dir).toBe(400);
      expect((await res.json()).error.code).toBe("record_dir_outside_repo");
    }
    expect((await t.register(join(t.repo, "episodes", "ep01", "reviews"))).status).toBe(201);
    expect((await t.register(join(t.repo, ".github", "reviews"))).status).toBe(200); // 名字像但不是 .git：放行（同版本同票是更新原登记）
  });

  it("登记后记录目录被换成指向仓库外的符号链接：提交被拒，仓库外什么都没写，草稿原样", async () => {
    const t = await boot();
    const recordDir = join(t.repo, "reviews");
    mkdirSync(recordDir);
    const reg = await (await t.register(recordDir)).json();
    rmSync(recordDir, { recursive: true });
    symlinkSync(t.outside, recordDir);
    const opened = await (await t.call("POST", `/api/registrations/${reg.id}/open`)).json();
    await t.call("POST", `/api/videos/${t.sha}/draft/annotations`, { startFrame: 3, text: "甲" });
    const res = await t.call("POST", `/api/videos/${t.sha}/reviews`, { verdict: "needs-revision", contextId: opened.video.contextId });
    expect(res.status).toBe(400);
    expect((await res.json()).error.code).toBe("record_dir_outside_repo");
    expect(readdirSync(t.outside)).toEqual([]);
    expect((await (await t.call("GET", `/api/videos/${t.sha}/draft`)).json()).annotations).toHaveLength(1);
  });

  it("记录目录的上一级被换成符号链接（目录本身还不存在）：同样拒绝，不会在仓库外创建目录", async () => {
    const t = await boot();
    const reg = await (await t.register(join(t.repo, "episodes", "ep01", "reviews"))).json();
    symlinkSync(t.outside, join(t.repo, "episodes"));
    const opened = await (await t.call("POST", `/api/registrations/${reg.id}/open`)).json();
    const res = await t.call("POST", `/api/videos/${t.sha}/reviews`, { verdict: "approved", contextId: opened.video.contextId });
    expect(res.status).toBe(400);
    expect(existsSync(join(t.outside, "ep01"))).toBe(false);
  });

  it("记录目录是仓库里指向 .git 的符号链接：拒绝，不往 Git 元数据目录里写", async () => {
    const t = await boot();
    const link = join(t.repo, "reviews");
    const reg = await (await t.register(link)).json();
    symlinkSync(join(t.repo, ".git"), link);
    const opened = await (await t.call("POST", `/api/registrations/${reg.id}/open`)).json();
    const res = await t.call("POST", `/api/videos/${t.sha}/reviews`, { verdict: "approved", contextId: opened.video.contextId });
    expect(res.status).toBe(400);
    expect(readdirSync(join(t.repo, ".git")).some((f) => f.startsWith("review-"))).toBe(false);
  });
});
