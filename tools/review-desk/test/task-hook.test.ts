import { execFileSync } from "node:child_process";
import { chmodSync, copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { execTaskHook, FakeCommentOutlet, FakeTaskHook, type TaskHook } from "../server/outlets.ts";
import { autoRevision, makeVideo, shasum, tempDir } from "./fixtures.ts";

const work = tempDir();
const servers: RunningServer[] = [];
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});
const source = makeVideo(work, "source.mp4", { fps: "25", seconds: 4 });
let counter = 0;
const git = (cwd: string, ...args: string[]) => execFileSync("git", args, { cwd, encoding: "utf8" }).trim();

/** 临时仓库 + 本机裸仓库做远端 + 假评论出口。 */
async function boot(hook: TaskHook | null) {
  const dir = join(work, `case-${counter++}`);
  const repo = join(dir, "repo");
  const bare = join(dir, "remote.git");
  mkdirSync(repo, { recursive: true });
  git(repo, "init", "-q", "-b", "main");
  git(repo, "config", "user.name", "测试");
  git(repo, "config", "user.email", "t@example.com");
  git(repo, "commit", "-q", "--allow-empty", "-m", "初始");
  execFileSync("git", ["init", "-q", "--bare", "-b", "main", bare]);
  git(repo, "remote", "add", "origin", bare);
  git(repo, "push", "-q", "origin", "main");
  const videoPath = join(dir, "成片.mp4");
  copyFileSync(source, videoPath);
  const outlet = new FakeCommentOutlet();
  const server = await startServer({ stateDir: join(dir, "state"), port: 0, commentOutlet: outlet, taskHook: hook });
  servers.push(server);
  const call = autoRevision((method, path, body) =>
    fetch(server.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));
  const sha = shasum(videoPath);
  const reg = await (await call("POST", "/api/registrations", { videoPath, ticket: 31, recordDir: join(repo, "reviews"), repoPath: repo })).json();
  const { video } = await (await call("POST", `/api/registrations/${reg.id}/open`)).json();
  await call("POST", `/api/videos/${sha}/draft/annotations`, { startFrame: 10, text: "改一下" });
  const submit = async () => {
    const res = await call("POST", `/api/videos/${sha}/reviews`, { verdict: "needs-revision", contextId: video.contextId });
    expect(res.status).toBe(201);
    return res.json();
  };
  const retry = async (id: string) => (await call("POST", `/api/deliveries/${id}/retry`)).json();
  const undelivered = async () => (await (await call("GET", "/api/deliveries")).json()).deliveries as { reviewId: string }[];
  return { submit, retry, undelivered, outlet, repo, dir };
}

describe("任务钩子：送达两步都成功后的第三步", () => {
  it("成功：拿到记录文件绝对路径、票号、结论；只跑一次", async () => {
    const hook = new FakeTaskHook();
    const t = await boot(hook);
    const { id, recordPath, delivery } = await t.submit();
    expect(delivery).toMatchObject({ delivered: true, hook: { state: "done", error: null } });
    expect(hook.runs).toEqual([{ repoPath: t.repo, recordPath, ticket: 31, verdict: "needs-revision" }]);
    expect(await t.undelivered()).toEqual([]);
    await t.retry(id);
    expect(hook.runs).toHaveLength(1);
  });

  it("失败：仍算已送达，但留在列表里；重试只补跑钩子", async () => {
    const hook = new FakeTaskHook();
    hook.failNext = 1;
    const t = await boot(hook);
    const { id, delivery } = await t.submit();
    expect(delivery).toMatchObject({ delivered: true, hook: { state: "failed", error: "模拟的钩子失败" } });
    expect((await t.undelivered()).map((d) => d.reviewId)).toEqual([id]);
    const head = git(t.repo, "rev-parse", "HEAD");
    expect(await t.retry(id)).toMatchObject({ delivered: true, hook: { state: "done", error: null } });
    expect(hook.runs).toHaveLength(2);
    expect(t.outlet.posts).toHaveLength(1);
    expect(git(t.repo, "rev-parse", "HEAD")).toBe(head);
    expect(await t.undelivered()).toEqual([]);
  });

  it("评论没成功时不跑钩子，补上评论后才跑", async () => {
    const hook = new FakeTaskHook();
    const t = await boot(hook);
    t.outlet.loggedIn = false;
    const { id, delivery } = await t.submit();
    expect(delivery).toMatchObject({ delivered: false, hook: { state: "waiting" } });
    expect(hook.runs).toHaveLength(0);
    t.outlet.loggedIn = true;
    expect(await t.retry(id)).toMatchObject({ delivered: true, hook: { state: "done" } });
    expect(hook.runs).toHaveLength(1);
  });

  it("没有配置钩子：已跳过，已送达，不在列表里", async () => {
    const t = await boot(null);
    expect((await t.submit()).delivery).toMatchObject({ delivered: true, hook: { state: "skipped", error: null } });
    expect(await t.undelivered()).toEqual([]);
  });

  it("真实出口：不过 shell 运行可执行文件，参数原样传入；非零退出和超时算失败", async () => {
    const script = (name: string, body: string) => {
      const path = join(work, name);
      writeFileSync(path, `#!/bin/sh\n${body}\n`);
      chmodSync(path, 0o755);
      return path;
    };
    const out = join(work, "args.txt");
    const record = join(work, "记录 $(echo x).json");
    const t = await boot(execTaskHook(script("ok.sh", `printf '%s\\n' "$@" > '${out}'`)));
    expect((await t.submit()).delivery.hook.state).toBe("done");
    expect(readFileSync(out, "utf8").split("\n")).toEqual([expect.stringMatching(/\/reviews\/review-.*\.json$/), "31", "needs-revision", ""]);

    const args = { repoPath: work, recordPath: record, ticket: 5, verdict: "approved" };
    await execTaskHook(join(work, "ok.sh")).run(args);
    expect(readFileSync(out, "utf8")).toBe(`${record}\n5\napproved\n`);
    await expect(execTaskHook(script("fail.sh", "echo 坏了 >&2; exit 3")).run(args)).rejects.toThrow(/坏了/);
    await expect(execTaskHook(script("slow.sh", "exec sleep 20"), { timeoutMs: 200 }).run(args)).rejects.toThrow(/超时/);
    await expect(execTaskHook("relative.sh").run(args)).rejects.toThrow(/绝对路径/);
    // 钩子自己退出了，后台子进程还占着输出：不一直等
    await execTaskHook(script("bg.sh", "sleep 5 &"), { timeoutMs: 20_000 }).run(args);
  }, 15_000);
});
