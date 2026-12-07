import { execFileSync } from "node:child_process";
import { chmodSync, copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { CommentOutcomeUnknown, FakeCommentOutlet, ghCommentOutlet, type CommentOutlet } from "../server/outlets.ts";
import { autoRevision, makeVideo, shasum, tempDir } from "./fixtures.ts";

const work = tempDir();
const servers: RunningServer[] = [];
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});
let counter = 0;
const source = makeVideo(work, "source.mp4", { fps: "25", seconds: 4 }); // 100 帧

const git = (cwd: string, ...args: string[]) => execFileSync("git", args, { cwd, encoding: "utf8" }).trim();
const gitDir = (dir: string, ...args: string[]) => execFileSync("git", ["--git-dir", dir, ...args], { encoding: "utf8" }).trim();

interface BootOpts {
  branch?: string;
  remote?: boolean;
  /** 远端是否已有该分支（默认有） */
  remoteHasBranch?: boolean;
  outlet?: CommentOutlet;
  timeoutMs?: number;
  wordTiming?: boolean;
  /** 模拟落盘后进程在这一步退出（第一次启动有效，重启后不再退出）。 */
  crashAt?: string;
}

/** 临时仓库 + 本机裸仓库做远端；评论出口是假的。 */
async function boot(o: BootOpts = {}) {
  const n = counter++;
  const branch = o.branch ?? "main";
  const stateDir = join(work, `state-${n}`);
  const repo = join(work, `repo-${n}`);
  const bare = join(work, `remote-${n}.git`);
  mkdirSync(repo, { recursive: true });
  git(repo, "init", "-q", "-b", "main");
  git(repo, "config", "user.name", "测试");
  git(repo, "config", "user.email", "t@example.com");
  writeFileSync(join(repo, "README.md"), "hello\n");
  writeFileSync(join(repo, "tracked.txt"), "one\n");
  git(repo, "add", "."); git(repo, "commit", "-q", "-m", "初始");
  if (o.remote !== false) {
    execFileSync("git", ["init", "-q", "--bare", "-b", "main", bare]);
    git(repo, "remote", "add", "origin", bare);
    git(repo, "push", "-q", "origin", "main");
  }
  if (branch !== "main") git(repo, "checkout", "-q", "-b", branch);
  else if (o.remote !== false) git(repo, "branch", "-q", "--set-upstream-to=origin/main");
  if (o.remote !== false && branch !== "main" && o.remoteHasBranch) git(repo, "push", "-q", "origin", branch);

  const videoDir = join(work, `video-${n}`);
  mkdirSync(videoDir, { recursive: true });
  const videoPath = join(videoDir, "成片.mp4");
  copyFileSync(source, videoPath);
  const recordDir = join(repo, "episodes", "ep01", "reviews");
  const outlet = (o.outlet ?? new FakeCommentOutlet()) as FakeCommentOutlet; // 真实出口（gh 替身）的测试也经这个参数传入，只用 FakeCommentOutlet 的字段时才需要它的类型
  let s: RunningServer;
  let crashAt = o.crashAt;
  const start = async () => {
    s = await startServer({
      stateDir,
      port: 0,
      commentOutlet: outlet,
      deliveryTimeoutMs: o.timeoutMs,
      crashPoint: (step) => {
        if (step === crashAt) throw new Error(`模拟进程在“${step}”这一步退出`);
      },
    });
    servers.push(s);
  };
  await start();
  const call = autoRevision((method, path, body) =>
    fetch(s.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));
  let wordTimingPath: string | undefined;
  if (o.wordTiming) {
    wordTimingPath = join(videoDir, "words.json");
    writeFileSync(
      wordTimingPath,
      JSON.stringify({ words: [{ text: "这里", start: 0.0, end: 0.5 }, { text: "有问题。", start: 0.5, end: 1.5 }, { text: "下一句。", start: 2.0, end: 3.0 }] }),
    );
  }
  const reg = async (ticket = 12) => {
    const res = await call("POST", "/api/registrations", { videoPath, ticket, recordDir, repoPath: repo, wordTimingPath });
    expect(res.status).toBeLessThan(300);
    return res.json();
  };
  const sha = shasum(videoPath);
  let contextId = ""; // 最近一次打开视频得到的审片上下文
  const open = async () => {
    const r = await reg();
    const res = await call("POST", `/api/registrations/${r.id}/open`);
    expect(res.status).toBe(200);
    contextId = (await res.json()).video.contextId;
    return r;
  };
  const openManual = async () => {
    const res = await call("POST", "/api/videos/open", { path: videoPath });
    expect(res.status).toBe(200);
    contextId = (await res.json()).contextId;
  };
  const note = (body: object) => call("POST", `/api/videos/${sha}/draft/annotations`, body).then((r) => r.json());
  const submit = async (verdict = "needs-revision") => {
    const res = await call("POST", `/api/videos/${sha}/reviews`, { verdict, contextId });
    return { res, body: await res.json() };
  };
  const restart = async () => {
    await s.close();
    crashAt = undefined; // 重启后的新进程不再退出
    await start();
  };
  return { call, open, openManual, note, submit, restart, outlet, repo, bare, stateDir, videoDir, videoPath, recordDir, sha, branch, url: () => s.url };
}
type T = Awaited<ReturnType<typeof boot>>;
const recordTouches = (repo: string) => git(repo, "log", "--format=%H", "--", "episodes").split("\n").filter(Boolean);

async function oneNote(t: T, over: object = {}) {
  await t.open();
  await t.note({ startFrame: 10, text: "字幕遮住了图", ...over });
}

describe("提交后自动送达：Git 提交与推送", () => {
  it("提交产生一次提交，只含记录文件；中文说明含票号和结论；远端收到；通过评论出口发评论", async () => {
    const t = await boot();
    await oneNote(t);
    await t.note({ startFrame: 30, text: "建议统一字体", destination: "channel-rule" });
    const before = git(t.repo, "rev-parse", "HEAD");
    const { res, body } = await t.submit();
    expect(res.status).toBe(201);
    expect(body.delivery).toMatchObject({ delivered: true, git: { state: "done" }, comment: { state: "done" } });

    const head = git(t.repo, "rev-parse", "HEAD");
    expect(git(t.repo, "rev-parse", "HEAD~1")).toBe(before);
    const rel = `episodes/ep01/reviews/${body.recordPath.split("/").pop()}`;
    expect(git(t.repo, "show", "--name-status", "--format=%s", head)).toBe(`验收意见：#12 需返修（2 条）\n\nA\t${rel}`);
    expect(gitDir(t.bare, "rev-parse", "main")).toBe(head); // 远端收到
    expect(t.outlet.posts).toHaveLength(1);
    expect(t.outlet.posts[0]).toMatchObject({ ticket: 12, repoPath: t.repo });
    expect(t.outlet.calls).toEqual(["post"]); // 只发评论，不关票
  });

  it("工作区里已暂存、未暂存、未跟踪的改动原样保留，不被带进提交", async () => {
    const t = await boot();
    await oneNote(t);
    writeFileSync(join(t.repo, "staged.txt"), "staged\n");
    git(t.repo, "add", "staged.txt");
    writeFileSync(join(t.repo, "tracked.txt"), "one\nmodified\n");
    writeFileSync(join(t.repo, "untracked.txt"), "u\n");
    writeFileSync(join(t.repo, "README.md"), "hello\nstaged-edit\n");
    git(t.repo, "add", "README.md");
    writeFileSync(join(t.repo, "README.md"), "hello\nstaged-edit\nunstaged-edit\n");
    const status = git(t.repo, "status", "--porcelain");
    const cached = git(t.repo, "diff", "--cached", "--name-status");
    const cachedPatch = git(t.repo, "diff", "--cached");
    const worktreePatch = git(t.repo, "diff");

    const { body } = await t.submit();
    expect(body.delivery.delivered).toBe(true);
    expect(git(t.repo, "show", "--name-only", "--format=", "HEAD").split("\n")).toHaveLength(1);
    expect(git(t.repo, "status", "--porcelain")).toBe(status);
    expect(git(t.repo, "diff", "--cached", "--name-status")).toBe(cached);
    expect(git(t.repo, "diff", "--cached")).toBe(cachedPatch);
    expect(git(t.repo, "diff")).toBe(worktreePatch);
    expect(readFileSync(join(t.repo, "untracked.txt"), "utf8")).toBe("u\n");
  });

  it("推送到当前分支的同名分支；远端没有该分支时创建它", async () => {
    const t = await boot({ branch: "feature-x" });
    await oneNote(t);
    const { body } = await t.submit();
    expect(body.delivery.delivered).toBe(true);
    expect(body.delivery.git.branch).toBe("feature-x");
    expect(gitDir(t.bare, "rev-parse", "feature-x")).toBe(git(t.repo, "rev-parse", "HEAD"));
    expect(gitDir(t.bare, "rev-parse", "main")).not.toBe(git(t.repo, "rev-parse", "HEAD"));
  });

  it("分离头指针：按未送达处理并说明原因，不提交、不发评论", async () => {
    const t = await boot();
    git(t.repo, "checkout", "-q", "--detach");
    const head = git(t.repo, "rev-parse", "HEAD");
    await oneNote(t);
    const { res, body } = await t.submit();
    expect(res.status).toBe(201);
    expect(existsSync(body.recordPath)).toBe(true);
    expect(body.delivery).toMatchObject({ delivered: false, git: { state: "failed", code: "detached_head" }, comment: { state: "waiting" } });
    expect(body.delivery.git.error).toContain("分离头指针");
    expect(git(t.repo, "rev-parse", "HEAD")).toBe(head);
    expect(t.outlet.posts).toHaveLength(0);
  });

  it("仓库没有远端：按未送达处理并说明原因，不发评论", async () => {
    const t = await boot({ remote: false });
    await oneNote(t);
    const { body } = await t.submit();
    expect(body.delivery).toMatchObject({ delivered: false, git: { state: "failed", code: "no_remote" } });
    expect(body.delivery.git.error).toContain("没有配置远端");
    expect(t.outlet.posts).toHaveLength(0);
  });

  it("推送被远端拒绝（分支落后）：未送达，显示拒绝原因，不自动合并，不发评论；同步后重试送达，只有一次提交", async () => {
    const t = await boot();
    const other = join(work, `other-${counter}`);
    execFileSync("git", ["clone", "-q", t.bare, other]);
    git(other, "config", "user.name", "别人"); git(other, "config", "user.email", "o@example.com");
    writeFileSync(join(other, "x.txt"), "x\n");
    git(other, "add", "."); git(other, "commit", "-q", "-m", "远端新提交"); git(other, "push", "-q", "origin", "main");
    const remoteTip = gitDir(t.bare, "rev-parse", "main");

    await oneNote(t);
    const { body } = await t.submit();
    expect(body.delivery).toMatchObject({ delivered: false, git: { state: "failed", code: "push_rejected" } });
    expect(body.delivery.git.error).toMatch(/落后|拒绝/);
    expect(body.delivery.git.error).toMatch(/rejected|fetch first|non-fast-forward/);
    expect(t.outlet.posts).toHaveLength(0);
    expect(gitDir(t.bare, "rev-parse", "main")).toBe(remoteTip);
    expect(git(t.repo, "log", "--format=%s", "-3")).not.toContain("Merge"); // 没有自动合并

    const again = await (await t.call("POST", `/api/deliveries/${body.id}/retry`)).json();
    expect(again.git.state).toBe("failed"); // 还没同步，仍被拒，且不产生第二次提交
    expect(recordTouches(t.repo)).toHaveLength(1);

    git(t.repo, "pull", "-q", "--rebase", "origin", "main"); // 主编/Agent 自己同步
    const ok = await (await t.call("POST", `/api/deliveries/${body.id}/retry`)).json();
    expect(ok).toMatchObject({ delivered: true, git: { state: "done" }, comment: { state: "done" } });
    expect(recordTouches(t.repo)).toHaveLength(1);
    expect(gitDir(t.bare, "rev-parse", "main")).toBe(git(t.repo, "rev-parse", "HEAD"));
    expect(t.outlet.posts).toHaveLength(1);
    expect(t.outlet.posts[0].body).toContain(ok.git.commit.slice(0, 12)); // 变基后评论里是现在的提交号
  });
});

describe("提交后自动送达：评论与重试", () => {
  it("评论失败：记录与推送都在，标未送达；重试只发评论，不产生第二次提交；之后再重试什么都不做", async () => {
    const t = await boot();
    t.outlet.failNext = 1;
    await oneNote(t);
    const { body } = await t.submit();
    expect(body.delivery).toMatchObject({ delivered: false, git: { state: "done" }, comment: { state: "failed" } });
    expect(body.delivery.comment.error).toContain("模拟");
    const head = git(t.repo, "rev-parse", "HEAD");
    expect(gitDir(t.bare, "rev-parse", "main")).toBe(head);
    expect(t.outlet.posts).toHaveLength(0);

    const ok = await (await t.call("POST", `/api/deliveries/${body.id}/retry`)).json();
    expect(ok).toMatchObject({ delivered: true, git: { state: "done" }, comment: { state: "done" } });
    expect(git(t.repo, "rev-parse", "HEAD")).toBe(head);
    expect(recordTouches(t.repo)).toHaveLength(1);
    expect(t.outlet.posts).toHaveLength(1);

    const third = await (await t.call("POST", `/api/deliveries/${body.id}/retry`)).json();
    expect(third.delivered).toBe(true);
    expect(t.outlet.posts).toHaveLength(1);
  });

  it("评论出口超时算未送达，不使提交失败；记录仍在", async () => {
    // 时限同样约束 Git 那一步（十几个 git 子进程）；300 毫秒在整套并行跑时会让 Git 步骤先超时，所以放宽到 2 秒（评论出口永远卡住，照样超时）
    const t = await boot({ timeoutMs: 2000 });
    t.outlet.hang = true;
    await oneNote(t);
    const { res, body } = await t.submit();
    expect(res.status).toBe(201);
    expect(existsSync(body.recordPath)).toBe(true);
    // 超时 = 结果不明（评论可能已经发出）：不是“确定没发出”，重试要先查、查不到要主编确认才再发（见 F3）
    expect(body.delivery).toMatchObject({ delivered: false, git: { state: "done" }, comment: { state: "unknown" } });
    expect(body.delivery.comment.error).toContain("超时");
    t.outlet.hang = false;
    const ok = await (await t.call("POST", `/api/deliveries/${body.id}/retry`, { confirmResend: true })).json();
    expect(ok.delivered).toBe(true);
  });

  it("服务重启后未送达的意见还能列出并重试；已送达的默认不列", async () => {
    const t = await boot();
    t.outlet.failNext = 1;
    await oneNote(t);
    const { body } = await t.submit();
    await t.restart();
    const list = (await (await t.call("GET", "/api/deliveries")).json()).deliveries;
    expect(list.map((d: any) => d.reviewId)).toEqual([body.id]);
    expect(list[0]).toMatchObject({ ticket: 12, verdict: "needs-revision", annotationCount: 1, delivered: false });
    const ok = await (await t.call("POST", `/api/deliveries/${body.id}/retry`)).json();
    expect(ok.delivered).toBe(true);
    expect((await (await t.call("GET", "/api/deliveries")).json()).deliveries).toEqual([]);
    expect((await (await t.call("GET", "/api/deliveries?status=all")).json()).deliveries).toHaveLength(1);
    expect((await (await t.call("GET", `/api/deliveries/${body.id}`)).json()).delivered).toBe(true);
    expect((await t.call("GET", "/api/deliveries/nope")).status).toBe(404);
    expect((await t.call("POST", "/api/deliveries/nope/retry")).status).toBe(404);
  });

  it("通过的结论同样只发评论，不关票；评论正文是记录的可读版本", async () => {
    const t = await boot({ wordTiming: true });
    await t.open();
    await t.note({ startFrame: 12, text: "统一字体", destination: "channel-rule" }); // 0.48 秒，在第一句里
    await t.note({ startFrame: 60, endFrame: 70, text: "第二处\n换行", destination: "channel-rule" });
    const { body } = await t.submit("approved");
    expect(body.delivery.delivered).toBe(true);
    expect(t.outlet.calls).toEqual(["post"]);
    const text = t.outlet.posts[0].body;
    const rel = `episodes/ep01/reviews/${body.recordPath.split("/").pop()}`;
    const commit = git(t.repo, "rev-parse", "HEAD");
    expect(text).toContain("验收意见：通过（2 条）");
    expect(text).toContain(t.sha.slice(0, 12));
    expect(text).not.toContain(t.sha); // 只写前 12 位
    expect(text).toContain("频道规则建议 2 条");
    expect(text).toContain("本期修改 0 条");
    expect(text).toContain("00:00.480");
    expect(text).toContain("帧 12");
    expect(text).toContain("这里 有问题。"); // 口播句子
    expect(text).toContain("统一字体");
    expect(text).toContain("帧 60–70");
    expect(text).toContain("00:02.400–00:02.800");
    expect(text).toContain("第二处");
    expect(text).toContain("换行");
    expect(text).toContain(rel);
    expect(text).toContain(commit.slice(0, 12));
  });
});

describe("手动选片与登录状态", () => {
  it("手动选片的提交不产生 Git 提交，也不发评论，响应里没有送达信息", async () => {
    const t = await boot();
    await t.openManual();
    await t.note({ startFrame: 5, text: "临时想法" });
    const before = git(t.repo, "rev-parse", "HEAD");
    const { res, body } = await t.submit();
    expect(res.status).toBe(201);
    expect(body.delivery ?? null).toBeNull();
    expect(body.recordPath.startsWith(t.videoDir)).toBe(true);
    expect(git(t.repo, "rev-parse", "HEAD")).toBe(before);
    expect(t.outlet.posts).toHaveLength(0);
    expect((await (await t.call("GET", "/api/deliveries?status=all")).json()).deliveries).toEqual([]);
  });

  it("未登录：状态接口报未登录；写标注、落盘、Git 推送不受影响，只有评论未送达；登录后重试送达", async () => {
    const outlet = new FakeCommentOutlet();
    outlet.loggedIn = false;
    const t = await boot({ outlet });
    const st = await (await t.call("GET", "/api/github/status")).json();
    expect(st).toMatchObject({ loggedIn: false });
    expect(st.message).toEqual(expect.any(String));
    await oneNote(t);
    const { res, body } = await t.submit();
    expect(res.status).toBe(201);
    expect(existsSync(body.recordPath)).toBe(true);
    expect(body.delivery).toMatchObject({ delivered: false, git: { state: "done" }, comment: { state: "failed" } });
    expect(gitDir(t.bare, "rev-parse", "main")).toBe(git(t.repo, "rev-parse", "HEAD"));
    outlet.loggedIn = true;
    expect((await (await t.call("GET", "/api/github/status")).json()).loggedIn).toBe(true);
    expect((await (await t.call("POST", `/api/deliveries/${body.id}/retry`)).json()).delivered).toBe(true);
  });
});

describe("真实评论出口的命令拼装（用 gh 的替身可执行文件，不碰真实 GitHub）", () => {
  function stub(exitForAuth: number) {
    const dir = join(tempDir(), "bin");
    mkdirSync(dir, { recursive: true });
    const bin = join(dir, "gh");
    const log = join(dir, "log.txt");
    writeFileSync(
      bin,
      `#!/bin/sh\n{ echo "ARGS:$*"; echo "CWD:$(pwd)"; echo "STDIN:"; cat; } >> "${log}"\n[ "$1" = auth ] && exit ${exitForAuth}\nexit 0\n`,
    );
    chmodSync(bin, 0o755);
    return { bin, log };
  }

  it("在登记的仓库检出目录里运行 gh issue comment <票号>，正文走标准输入；不含关票参数", async () => {
    const { bin, log } = stub(0);
    const repo = tempDir("gh-cwd-");
    await ghCommentOutlet({ bin }).post({ repoPath: repo, ticket: 12, body: "正文第一行\n第二行" });
    const out = readFileSync(log, "utf8");
    expect(out).toContain("ARGS:issue comment 12 --body-file -");
    expect(out).not.toMatch(/close|--repo|-R /);
    expect(out).toContain(`CWD:${execFileSync("sh", ["-c", "cd '" + repo + "' && pwd -P"], { encoding: "utf8" }).trim()}`);
    expect(out).toContain("STDIN:\n正文第一行\n第二行");
  });

  it("登录检查：gh auth status 退出码 0 为已登录，否则未登录；gh 不存在也算未登录", async () => {
    expect((await ghCommentOutlet({ bin: stub(0).bin }).loginStatus()).loggedIn).toBe(true);
    const out = await ghCommentOutlet({ bin: stub(1).bin }).loginStatus();
    expect(out.loggedIn).toBe(false);
    expect((await ghCommentOutlet({ bin: "/nonexistent/gh" }).loginStatus()).loggedIn).toBe(false);
  });

  it("登录检查只看 github.com 的当前账号：本机另有失效账号时（不限定范围的 gh auth status 会退出 1）不误报未登录", async () => {
    const dir = tempDir();
    const bin = join(dir, "gh");
    // 模拟多账号：另一个账号失效，所以不限定范围的检查退出 1；限定到 github.com 当前账号则正常
    writeFileSync(bin, '#!/bin/sh\n[ "$1" = auth ] && { case "$*" in *--active*--hostname*github.com*) exit 0;; *) exit 1;; esac; }\nexit 0\n');
    chmodSync(bin, 0o755);
    expect((await ghCommentOutlet({ bin }).loginStatus()).loggedIn).toBe(true);
  });

  it("gh 失败时 post 抛错并带上原因", async () => {
    const dir = tempDir();
    const bin = join(dir, "gh");
    writeFileSync(bin, "#!/bin/sh\n[ \"$1\" = auth ] && exit 0\necho 'HTTP 404: Not Found' >&2\nexit 1\n");
    chmodSync(bin, 0o755);
    await expect(ghCommentOutlet({ bin }).post({ repoPath: dir, ticket: 1, body: "x" })).rejects.toThrow(/404/);
  });
});

const deliveries = async (t: T, all = false) => (await (await t.call("GET", `/api/deliveries${all ? "?status=all" : ""}`)).json()).deliveries as any[];
const followups = async (t: T) => (await (await t.call("GET", "/api/followups")).json()).followups as any[];
const pendingRegs = async (t: T) => (await (await t.call("GET", "/api/registrations")).json()).registrations as any[];
const draftOf = async (t: T) => (await (await t.call("GET", `/api/videos/${t.sha}/draft`)).json()).annotations as any[];

describe("落盘后的后续步骤可恢复（C5）", () => {
  it("截图目录建不出来：提交仍是 201，草稿清空、移出待审、照常送达；失败只体现在 screenshotErrors", async () => {
    const t = await boot();
    await oneNote(t);
    writeFileSync(join(t.stateDir, "screenshots"), "挡住截图目录的普通文件");
    const { res, body } = await t.submit();
    expect(res.status).toBe(201);
    expect(existsSync(body.recordPath)).toBe(true);
    expect(body.screenshotErrors).toHaveLength(1);
    expect(body.delivery).toMatchObject({ delivered: true, git: { state: "done" }, comment: { state: "done" } });
    expect(await draftOf(t)).toEqual([]);
    expect(await pendingRegs(t)).toEqual([]);
    expect(await followups(t)).toEqual([]); // 截图失败不算没做完的后续步骤
    expect(t.outlet.posts).toHaveLength(1);
  });

  it("记录落盘后、清草稿之前进程退出：重启后草稿已清、移出待审，这份意见在未送达列表里并可重试，不会重复", async () => {
    const t = await boot({ crashAt: "draft" });
    await oneNote(t);
    const { res } = await t.submit();
    expect(res.status).toBe(500); // 进程“退出”了
    const files = readdirSync(t.recordDir).filter((f) => f.endsWith(".json"));
    expect(files).toHaveLength(1); // 记录已经落盘
    const reviewId = files[0].replace(/^review-[0-9a-f]{12}-/, "").replace(/\.json$/, "");

    await t.restart();
    expect(await draftOf(t)).toEqual([]); // 启动时扫描并补做
    expect(await pendingRegs(t)).toEqual([]);
    const list = await deliveries(t);
    expect(list.map((d) => d.reviewId)).toEqual([reviewId]);
    expect(list[0]).toMatchObject({ delivered: false, ticket: 12 });
    expect(await followups(t)).toEqual([]);
    const ok = await (await t.call("POST", `/api/deliveries/${reviewId}/retry`)).json();
    expect(ok).toMatchObject({ delivered: true, git: { state: "done" }, comment: { state: "done" } });
    expect(t.outlet.posts).toHaveLength(1);
    expect(recordTouches(t.repo)).toHaveLength(1);
    expect(readdirSync(t.recordDir).filter((f) => f.endsWith(".json"))).toHaveLength(1);
  });

  it("记录落盘后、截图期间进程退出：重启后补做截图，送达照常可做", async () => {
    const t = await boot({ crashAt: "screenshots" });
    await oneNote(t);
    expect((await t.submit()).res.status).toBe(500);
    const record = JSON.parse(readFileSync(join(t.recordDir, readdirSync(t.recordDir).find((f) => f.endsWith(".json"))!), "utf8"));
    const shot = join(t.stateDir, "screenshots", record.id, record.annotations[0].screenshot);
    expect(existsSync(shot)).toBe(false);
    await t.restart();
    expect(existsSync(shot)).toBe(true);
    expect((await deliveries(t)).map((d) => d.reviewId)).toEqual([record.id]);
  });

  it("手动选片落盘后进程退出：重启后草稿已清，不会让主编以为没提交而重复提交", async () => {
    const t = await boot({ crashAt: "draft" });
    await t.openManual();
    await t.note({ startFrame: 5, text: "手动的" });
    expect((await t.submit()).res.status).toBe(500);
    expect(readdirSync(t.videoDir).filter((f) => f.endsWith(".json"))).toHaveLength(1);
    await t.restart();
    expect(await draftOf(t)).toEqual([]);
    expect(await deliveries(t, true)).toEqual([]); // 手动选片不送达
  });

  it("某个后续步骤失败（不是退出）：仍返回 201 并说明；首页待补做列表里有它；修好后重试补做", async () => {
    const t = await boot();
    await oneNote(t);
    writeFileSync(join(t.stateDir, "registration-status"), "挡住目录的普通文件"); // “移出待审”这一步会失败
    const { res, body } = await t.submit();
    expect(res.status).toBe(201);
    expect(existsSync(body.recordPath)).toBe(true);
    expect(body.followUps).toMatchObject({ complete: false });
    expect(body.followUps.steps.registration).toBe(false);
    expect(body.followUps.errors.registration).toBeTruthy();
    expect(body.delivery).toMatchObject({ delivered: true }); // 别的步骤不受影响，照常送达
    const list = await followups(t);
    expect(list).toHaveLength(1);
    expect(list[0]).toMatchObject({ reviewId: body.id, ticket: 12 });
    expect(await draftOf(t)).toEqual([]); // 清草稿这一步已经做了
    expect((await pendingRegs(t)).length).toBe(1); // 还在待审里

    rmSync(join(t.stateDir, "registration-status"));
    const retried = await t.call("POST", `/api/followups/${body.id}/retry`);
    expect(retried.status).toBe(200);
    expect((await retried.json()).complete).toBe(true);
    expect(await followups(t)).toEqual([]);
    expect(await pendingRegs(t)).toEqual([]);
    expect((await t.call("POST", "/api/followups/nope/retry")).status).toBe(404);
  });
});

describe("记录落盘与恢复日志的先后（F2）：先持久化预备日志，再落盘记录", () => {
  const recordFiles = (t: T) => (existsSync(t.recordDir) ? readdirSync(t.recordDir).filter((f) => f.endsWith(".json")) : []);

  it("状态目录里日志写不出来：提交整体失败，记录目录里没有新记录，草稿和待审原样；修好后再提交只有一份记录", async () => {
    const t = await boot();
    await oneNote(t);
    writeFileSync(join(t.stateDir, "submissions"), "挡住日志目录的普通文件");
    const { res } = await t.submit();
    expect(res.status).toBe(500);
    expect(recordFiles(t)).toEqual([]); // 什么都没落盘
    expect(await draftOf(t)).toHaveLength(1); // 草稿不动
    expect(await pendingRegs(t)).toHaveLength(1);
    expect(await deliveries(t, true)).toEqual([]);
    rmSync(join(t.stateDir, "submissions"));
    const ok = await t.submit();
    expect(ok.res.status).toBe(201);
    expect(recordFiles(t)).toHaveLength(1);
  });

  it("手动选片同样：日志写不出来就不落盘，视频旁没有记录", async () => {
    const t = await boot();
    await t.openManual();
    await t.note({ startFrame: 5, text: "手动的" });
    writeFileSync(join(t.stateDir, "submissions"), "挡住日志目录的普通文件");
    expect((await t.submit()).res.status).toBe(500);
    expect(readdirSync(t.videoDir).filter((f) => f.endsWith(".json"))).toEqual([]);
    expect(await draftOf(t)).toHaveLength(1);
  });

  it("日志已写、记录还没写时进程退出：重启后这次提交算没有发生——日志清掉，草稿不动，没有未送达或待补做；再提交只有一份", async () => {
    const t = await boot({ crashAt: "record" });
    await oneNote(t);
    expect((await t.submit()).res.status).toBe(500);
    expect(recordFiles(t)).toEqual([]);
    expect(readdirSync(join(t.stateDir, "submissions")).filter((f) => f.endsWith(".json"))).toHaveLength(1); // 日志在
    expect(await followups(t)).toEqual([]); // 记录不在的日志不当成待补做
    await t.restart();
    expect(readdirSync(join(t.stateDir, "submissions")).filter((f) => f.endsWith(".json"))).toEqual([]); // 清掉了
    expect(await draftOf(t)).toHaveLength(1);
    expect(await followups(t)).toEqual([]);
    expect(await deliveries(t, true)).toEqual([]);
    expect(await pendingRegs(t)).toHaveLength(1);
    const ok = await t.submit();
    expect(ok.res.status).toBe(201);
    expect(recordFiles(t)).toHaveLength(1);
    expect(ok.body.delivery.delivered).toBe(true);
  });

  it("记录写入本身失败（记录目录位置被普通文件占着）：日志随之撤销，不留下待补做，草稿不动", async () => {
    const t = await boot();
    await oneNote(t);
    mkdirSync(join(t.repo, "episodes", "ep01"), { recursive: true });
    writeFileSync(t.recordDir, "占着记录目录位置的普通文件");
    expect((await t.submit()).res.status).toBe(500);
    expect(await followups(t)).toEqual([]);
    expect(readdirSync(join(t.stateDir, "submissions")).filter((f) => f.endsWith(".json"))).toEqual([]);
    expect(await draftOf(t)).toHaveLength(1);
  });

  it("日志在、记录也在（记录已写、后续没做）时重启：续做后续步骤（草稿清空、记下待送达），不重复生成记录", async () => {
    const t = await boot({ crashAt: "draft" });
    await oneNote(t);
    expect((await t.submit()).res.status).toBe(500);
    expect(recordFiles(t)).toHaveLength(1);
    await t.restart();
    expect(recordFiles(t)).toHaveLength(1);
    expect(await draftOf(t)).toEqual([]);
    expect(await deliveries(t)).toHaveLength(1);
  });
});

describe("送达目标固定，推送后验证（C7）", () => {
  it("推送失败后切到别的分支重试：不会把别的分支的推送当成送达；切回原分支重试才成功，远端确有记录", async () => {
    const t = await boot();
    git(t.repo, "remote", "set-url", "origin", join(work, "不存在的远端.git"));
    await oneNote(t);
    const { body } = await t.submit();
    expect(body.delivery).toMatchObject({ delivered: false, git: { state: "failed", branch: "main" } });
    const recordCommit = git(t.repo, "rev-parse", "HEAD");

    git(t.repo, "remote", "set-url", "origin", t.bare); // 网络好了
    git(t.repo, "checkout", "-q", "-b", "other", "HEAD~1"); // 但检出被切到了不含记录的分支
    const wrong = await (await t.call("POST", `/api/deliveries/${body.id}/retry`)).json();
    expect(wrong).toMatchObject({ delivered: false, git: { state: "failed", code: "branch_changed", branch: "main" }, comment: { state: "waiting" } });
    expect(wrong.git.error).toContain("other");
    expect(() => gitDir(t.bare, "rev-parse", "refs/heads/other")).toThrow(); // 没有把别的分支推上去
    expect(t.outlet.posts).toHaveLength(0);

    git(t.repo, "checkout", "-q", "main");
    const ok = await (await t.call("POST", `/api/deliveries/${body.id}/retry`)).json();
    expect(ok).toMatchObject({ delivered: true, git: { state: "done", branch: "main" } });
    expect(gitDir(t.bare, "rev-parse", "main")).toBe(recordCommit);
    expect(gitDir(t.bare, "cat-file", "-e", `${recordCommit}:episodes/ep01/reviews/${body.recordPath.split("/").pop()}`)).toBe("");
    expect(t.outlet.posts).toHaveLength(1);
  });

  it("推送后验证远端分支确实包含记录提交：对不上就不算推送成功，也不发评论", async () => {
    const t = await boot();
    const elsewhere = join(work, `elsewhere-${counter}.git`);
    execFileSync("git", ["init", "-q", "--bare", "-b", "main", elsewhere]);
    git(t.repo, "config", "remote.origin.pushurl", elsewhere); // 推送去了别处，origin 本身没收到
    await oneNote(t);
    const { body } = await t.submit();
    expect(body.delivery).toMatchObject({ delivered: false, git: { state: "failed", code: "push_unverified" }, comment: { state: "waiting" } });
    expect(t.outlet.posts).toHaveLength(0);
    git(t.repo, "config", "--unset", "remote.origin.pushurl");
    const ok = await (await t.call("POST", `/api/deliveries/${body.id}/retry`)).json();
    expect(ok).toMatchObject({ delivered: true });
  });
});

describe("评论幂等（C8）", () => {
  it("评论正文末尾带含意见标识的隐藏标记", async () => {
    const t = await boot();
    await oneNote(t);
    const { body } = await t.submit();
    expect(t.outlet.posts[0].body).toContain(`<!-- review-desk:review=${body.id} -->`);
  });

  it("评论已发出但回执丢失（连接报错）：重试先查已有评论，已存在就直接记为已发出，不重复发", async () => {
    const t = await boot();
    t.outlet.loseReceiptNext = 1;
    await oneNote(t);
    const { body } = await t.submit();
    expect(body.delivery).toMatchObject({ delivered: false, git: { state: "done" }, comment: { state: "unknown" } }); // 回执丢了 = 结果不明
    expect(t.outlet.posts).toHaveLength(1); // 评论其实已经发出去了
    const ok = await (await t.call("POST", `/api/deliveries/${body.id}/retry`)).json();
    expect(ok).toMatchObject({ delivered: true, comment: { state: "done" } });
    expect(t.outlet.posts).toHaveLength(1); // 没有第二条
    expect(t.outlet.calls).toEqual(["post", "find"]);
  });

  it("回执没丢、评论真的没发出去：重试先查没有，再发一条", async () => {
    const t = await boot();
    t.outlet.failNext = 1;
    await oneNote(t);
    const { body } = await t.submit();
    expect(t.outlet.posts).toHaveLength(0);
    const ok = await (await t.call("POST", `/api/deliveries/${body.id}/retry`)).json();
    expect(ok.delivered).toBe(true);
    expect(t.outlet.posts).toHaveLength(1);
  });

  it("查询评论本身失败：评论保持未送达（不冒险重发），说明原因；查询恢复后重试成功", async () => {
    const t = await boot();
    t.outlet.loseReceiptNext = 1;
    await oneNote(t);
    const { body } = await t.submit();
    t.outlet.findFails = 1;
    const stuck = await (await t.call("POST", `/api/deliveries/${body.id}/retry`)).json();
    expect(stuck).toMatchObject({ delivered: false, comment: { state: "unknown" } }); // 仍是结果不明，没有查到之前不重发
    expect(stuck.comment.error).toContain("查询");
    expect(t.outlet.posts).toHaveLength(1);
    const ok = await (await t.call("POST", `/api/deliveries/${body.id}/retry`)).json();
    expect(ok.delivered).toBe(true);
    expect(t.outlet.posts).toHaveLength(1);
  });
});

describe("评论超时后迟到完成：结果不明，先查、不自动重发（F3）", () => {
  const retry = async (t: T, id: string, body: object = {}) => (await t.call("POST", `/api/deliveries/${id}/retry`, body)).json();

  it("超时终止了发送（出口守规矩）：评论步骤是“结果不明”，重试先查，查不到也不自动重发，主编确认后才再发一次，最终只有一条", async () => {
    const t = await boot({ timeoutMs: 1000 });
    t.outlet.hang = true;
    await oneNote(t);
    const { body } = await t.submit();
    expect(body.delivery).toMatchObject({ delivered: false, git: { state: "done" }, comment: { state: "unknown", needsConfirm: true } });
    expect(t.outlet.posts).toHaveLength(0);
    t.outlet.hang = false;
    const again = await retry(t, body.id); // 不带确认：只查，查不到不重发
    expect(again).toMatchObject({ delivered: false, comment: { state: "unknown", needsConfirm: true } });
    expect(again.comment.error).toContain("结果不明");
    expect(again.comment.error).toContain("暂未查到");
    expect(t.outlet.posts).toHaveLength(0);
    expect(t.outlet.postStarts).toBe(1); // 没有第二次发送
    const confirmed = await retry(t, body.id, { confirmResend: true });
    expect(confirmed).toMatchObject({ delivered: true, comment: { state: "done" } });
    expect(t.outlet.posts).toHaveLength(1);
  });

  it("出口不守规矩（超时后发送仍在途、之后才完成）：在途期间不会发起第二次发送；迟到的评论出现后重试直接记为已发出；最终只有一条", async () => {
    const t = await boot({ timeoutMs: 1000 });
    t.outlet.lateComplete = true;
    await oneNote(t);
    const { body } = await t.submit();
    expect(body.delivery).toMatchObject({ delivered: false, comment: { state: "unknown" } });
    expect(t.outlet.posts).toHaveLength(0);
    // 第一次发送还没结束：重试、确认再发都不会并发发第二次
    for (const extra of [{}, { confirmResend: true }]) {
      const r = await retry(t, body.id, extra);
      expect(r.delivered).toBe(false);
      expect(r.comment.error).toContain("还没有结束");
    }
    expect(t.outlet.postStarts).toBe(1);
    expect(t.outlet.maxInflight).toBe(1);
    t.outlet.completeLate(); // 迟到的评论出现了
    await new Promise((r) => setTimeout(r, 50));
    expect(t.outlet.posts).toHaveLength(1);
    const ok = await retry(t, body.id); // 先查：查到了，直接记为已发出
    expect(ok).toMatchObject({ delivered: true, comment: { state: "done" } });
    expect(t.outlet.posts).toHaveLength(1);
    expect(t.outlet.postStarts).toBe(1);
  });

  it("主编确认再发时评论其实已经迟到出现：确认也先查，查到就记为已发出，不重复", async () => {
    const t = await boot({ timeoutMs: 1000 });
    t.outlet.lateComplete = true;
    await oneNote(t);
    const { body } = await t.submit();
    t.outlet.completeLate();
    await new Promise((r) => setTimeout(r, 50));
    const ok = await retry(t, body.id, { confirmResend: true });
    expect(ok).toMatchObject({ delivered: true, comment: { state: "done" } });
    expect(t.outlet.posts).toHaveLength(1);
    expect(t.outlet.postStarts).toBe(1);
  });

  it("确定没发出的失败（未登录、命令报错）不是“结果不明”：可以直接重试，不需要确认，也不先查", async () => {
    const t = await boot();
    t.outlet.failNext = 1;
    await oneNote(t);
    const { body } = await t.submit();
    expect(body.delivery.comment).toMatchObject({ state: "failed", needsConfirm: false });
    const ok = await retry(t, body.id);
    expect(ok.delivered).toBe(true);
    expect(t.outlet.calls).toEqual(["post"]); // 没有 find
  });

  it("回执丢失属于结果不明：评论其实已发出，重试先查到并记为已发出（不需要确认）", async () => {
    const t = await boot();
    t.outlet.loseReceiptNext = 1;
    await oneNote(t);
    const { body } = await t.submit();
    expect(body.delivery.comment).toMatchObject({ state: "unknown", needsConfirm: true });
    const ok = await retry(t, body.id);
    expect(ok).toMatchObject({ delivered: true });
    expect(t.outlet.posts).toHaveLength(1);
  });

  it("结果不明期间推送状态不受影响，重试不会重复提交或重复推送", async () => {
    const t = await boot({ timeoutMs: 1000 });
    t.outlet.hang = true;
    await oneNote(t);
    const { body } = await t.submit();
    const head = git(t.repo, "rev-parse", "HEAD");
    t.outlet.hang = false;
    await retry(t, body.id);
    await retry(t, body.id, { confirmResend: true });
    expect(git(t.repo, "rev-parse", "HEAD")).toBe(head);
    expect(recordTouches(t.repo)).toHaveLength(1);
  });
});

describe("真实评论出口的终止（F3，用 gh 替身，不碰真实 GitHub）", () => {
  const sleeper = () => {
    const dir = tempDir("gh-sleep-");
    const pidFile = join(dir, "pid");
    const bin = join(dir, "gh");
    writeFileSync(bin, `#!/bin/sh\n[ "$1" = auth ] && exit 0\necho $$ > "${pidFile}"\nexec sleep 30\n`);
    chmodSync(bin, 0o755);
    return { bin, pidFile, dir };
  };
  const alive = (pid: number) => {
    try {
      process.kill(pid, 0);
      return true;
    } catch {
      return false;
    }
  };

  it("signal 触发：杀掉 gh 子进程，抛“结果不明”", async () => {
    const { bin, pidFile, dir } = sleeper();
    const ac = new AbortController();
    const p = ghCommentOutlet({ bin, timeoutMs: 20_000 }).post({ repoPath: dir, ticket: 1, body: "x", signal: ac.signal });
    for (let i = 0; i < 100 && !existsSync(pidFile); i++) await new Promise((r) => setTimeout(r, 50)); // 等 gh 替身起来
    await new Promise((r) => setTimeout(r, 100));
    const pid = Number(readFileSync(pidFile, "utf8").trim());
    expect(alive(pid)).toBe(true);
    ac.abort();
    await expect(p).rejects.toBeInstanceOf(CommentOutcomeUnknown);
    await new Promise((r) => setTimeout(r, 200));
    expect(alive(pid)).toBe(false); // 子进程确实被终止了，不会在后台把评论发出去
  });

  it("自身超时同样杀掉 gh 并抛“结果不明”", async () => {
    const { bin, pidFile, dir } = sleeper();
    await expect(ghCommentOutlet({ bin, timeoutMs: 1000 }).post({ repoPath: dir, ticket: 1, body: "x" })).rejects.toBeInstanceOf(CommentOutcomeUnknown);
    await new Promise((r) => setTimeout(r, 200));
    expect(alive(Number(readFileSync(pidFile, "utf8").trim()))).toBe(false);
  });
});

describe("真实评论出口的失败分类（G3）：只有两种情况算“确定没发出”，其余一律结果不明", () => {
  const stub = (script: string) => {
    const dir = tempDir("gh-class-");
    const bin = join(dir, "gh");
    writeFileSync(bin, `#!/bin/sh\n${script}\n`);
    chmodSync(bin, 0o755);
    return { bin, dir };
  };
  const post = (bin: string, dir: string) => ghCommentOutlet({ bin }).post({ repoPath: dir, ticket: 1, body: "x" }).catch((e) => e);

  it("发评论命令启动后非零退出（EOF、连接重置、HTTP 错误）：都按“结果不明”——远端可能已经收下了", async () => {
    for (const err of ['Post "https://api.github.com/graphql": EOF', "read tcp 10.0.0.2:5000->140.82.112.5:443: connection reset by peer", "HTTP 502: Bad Gateway", "gh: unknown error"]) {
      const { bin, dir } = stub(`[ "$1" = auth ] && exit 0\ncat >/dev/null\necho '${err}' >&2\nexit 1`);
      const e = await post(bin, dir);
      expect(e, err).toBeInstanceOf(CommentOutcomeUnknown);
      expect(e.message).toContain(err.slice(0, 20)); // 原因带上
    }
  });

  it("确定没发出：gh 可执行文件不存在；发送前的登录检查不通过", async () => {
    const dir = tempDir();
    const missing = await post("/nonexistent/gh", dir);
    expect(missing).toBeInstanceOf(Error);
    expect(missing).not.toBeInstanceOf(CommentOutcomeUnknown);
    const { bin } = stub('echo "You are not logged into any GitHub hosts" >&2\nexit 1'); // gh auth status 退出 1
    const e = await post(bin, dir);
    expect(e).not.toBeInstanceOf(CommentOutcomeUnknown);
    expect(e.message).toContain("登录");
  });

  it("登录检查不通过时根本没有启动发评论命令", async () => {
    const dir = tempDir("gh-nolog-");
    const bin = join(dir, "gh");
    const log = join(dir, "calls.txt");
    writeFileSync(bin, `#!/bin/sh\necho "$1" >> "${log}"\n[ "$1" = auth ] && exit 1\nexit 0\n`);
    chmodSync(bin, 0o755);
    await post(bin, dir);
    expect(readFileSync(log, "utf8").trim().split("\n")).toEqual(["auth"]); // 只运行了 auth，没有 issue comment
  });
});

describe("真实出口 + gh 替身的送达（G3 的 EOF 复现）：评论已被远端收下、gh 报 EOF 退出，普通重试不会重复发", () => {
  it("第一次送达：结果不明；普通重试先查到已有评论，记为已发出，只有一条；没有主编确认不会再发", async () => {
    const dir = tempDir("gh-eof-");
    const store = join(dir, "posted.txt");
    const bin = join(dir, "gh");
    writeFileSync(
      bin,
      `#!/bin/sh\ncase "$1" in\n  auth) exit 0;;\n  issue) cat >> "${store}"; echo 'Post "https://api.github.com/graphql": EOF' >&2; exit 1;;\n  api) cat "${store}" 2>/dev/null; exit 0;;\nesac\n`,
    );
    chmodSync(bin, 0o755);
    const t = await boot({ outlet: ghCommentOutlet({ bin }) });
    await oneNote(t);
    const { body } = await t.submit();
    expect(body.delivery).toMatchObject({ delivered: false, git: { state: "done" }, comment: { state: "unknown", needsConfirm: true } });
    expect(readFileSync(store, "utf8").match(/review-desk:review=/g)).toHaveLength(1); // 远端其实收下了
    const again = await (await t.call("POST", `/api/deliveries/${body.id}/retry`)).json(); // 普通重试，没有确认
    expect(again).toMatchObject({ delivered: true, comment: { state: "done" } });
    expect(readFileSync(store, "utf8").match(/review-desk:review=/g)).toHaveLength(1); // 仍是一条
  });
});
