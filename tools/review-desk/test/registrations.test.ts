import { execFile, execFileSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, symlinkSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { autoRevision, makeVideo, shasum, tempDir } from "./fixtures.ts";

const work = tempDir();
const servers: RunningServer[] = [];
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});
let counter = 0;
const source = makeVideo(work, "source.mp4", { fps: "25", seconds: 4 }); // 100 帧

const git = (cwd: string, ...args: string[]) => execFileSync("git", args, { cwd, encoding: "utf8" });
function makeRepo(name: string): string {
  const repo = join(work, name);
  mkdirSync(repo, { recursive: true });
  git(repo, "init", "-q");
  return repo;
}

/** 每个测试自己的状态目录、仓库检出和视频副本。服务可以用同一个状态目录重启。 */
async function boot() {
  const n = counter++;
  const stateDir = join(work, `state-${n}`);
  const repo = makeRepo(`repo-${n}`);
  const videoDir = join(work, `video-${n}`);
  mkdirSync(videoDir, { recursive: true });
  const videoPath = join(videoDir, "成片.mp4");
  copyFileSync(source, videoPath);
  const recordDir = join(repo, "episodes", "ep01", "reviews");
  let s = await startServer({ stateDir, port: 0 });
  servers.push(s);
  const call = autoRevision((method, path, body) =>
    fetch(s.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));
  const register = (over: Record<string, unknown> = {}) =>
    call("POST", "/api/registrations", { videoPath, ticket: 19, recordDir, repoPath: repo, ...over });
  const list = async (all = false) => (await (await call("GET", `/api/registrations${all ? "?status=all" : ""}`)).json()).registrations as any[];
  const restart = async () => {
    await s.close();
    s = await startServer({ stateDir, port: 0 });
    servers.push(s);
  };
  const sha = shasum(videoPath);
  const note = (body: object) => call("POST", `/api/videos/${sha}/draft/annotations`, body).then((r) => r.json());
  let contextId = ""; // 最近一次打开视频得到的审片上下文
  const open = async (regId?: string) => {
    const res = regId ? await call("POST", `/api/registrations/${regId}/open`) : await call("POST", "/api/videos/open", { path: videoPath });
    expect(res.status).toBe(200);
    const body = await res.json();
    contextId = (regId ? body.video : body).contextId;
    return body;
  };
  const submit = (verdict: unknown) => call("POST", `/api/videos/${sha}/reviews`, { verdict, contextId });
  return { call, register, list, restart, open,  stateDir, repo, videoDir, videoPath, recordDir, sha, note, submit, url: () => s.url };
}

describe("声音对比页", () => {
  it("只读提供登记的 HTML 和音频，支持拖动、尾段、HEAD 和越界 Range", async () => {
    const t = await boot();
    const audioCompareHtmlPath = join(t.videoDir, "compare.html");
    mkdirSync(join(t.videoDir, "clips"));
    writeFileSync(audioCompareHtmlPath, "<h1>试听</h1>");
    writeFileSync(join(t.videoDir, "clips/sample.wav"), "RIFFabcdef");
    const reg = await (await t.register({ audioCompareHtmlPath })).json();
    expect(reg.audioCompareHtmlPath).toBe(audioCompareHtmlPath);
    const base = `${t.url()}/api/registrations/${reg.id}/audio-compare/`;
    const page = await fetch(base + "compare.html");
    expect(page.status).toBe(200);
    expect(page.headers.get("content-security-policy")).toContain("sandbox allow-scripts");
    expect(await page.text()).toBe("<h1>试听</h1>");
    const clip = base + "clips/sample.wav";
    const res = await fetch(clip, { headers: { range: "bytes=2-5" } });
    expect(res.status).toBe(206);
    expect(res.headers.get("content-range")).toBe("bytes 2-5/10");
    expect(res.headers.get("accept-ranges")).toBe("bytes");
    expect(res.headers.get("content-type")).toBe("audio/wav");
    expect(await res.text()).toBe("FFab");
    expect(await (await fetch(clip, { headers: { range: "bytes=-2" } })).text()).toBe("ef");
    expect((await fetch(clip, { method: "HEAD" })).headers.get("content-length")).toBe("10");
    expect((await fetch(clip, { headers: { range: "bytes=11-" } })).status).toBe(416);
    expect((await t.call("POST", `/api/registrations/${reg.id}/audio-compare/compare.html`)).status).toBe(404);
  });

  it("拒绝越界登记、穿越、未登记 ID、非音频、登记后换软链", async () => {
    const t = await boot();
    const audioCompareHtmlPath = join(t.videoDir, "compare.html");
    writeFileSync(audioCompareHtmlPath, "ok");
    for (const path of ["/etc/compare.html", `${t.videoDir}/../compare.html`, t.videoPath])
      expect((await t.register({ audioCompareHtmlPath: path })).status).toBe(403);
    const reg = await (await t.register({ audioCompareHtmlPath })).json();
    const base = `${t.url()}/api/registrations/${reg.id}/audio-compare/`;
    expect((await fetch(base.replace(reg.id, "reg-99-000000000000") + "compare.html")).status).toBe(404);
    for (const file of ["../../secret", "clips/..%2f..%2fsecret.wav", "clips/a.txt", "clips/b.html", "other.mp4"])
      expect([403, 404]).toContain((await fetch(base + file)).status);
    writeFileSync(join(t.repo, "secret.wav"), "secret");
    symlinkSync(t.repo, join(t.videoDir, "clips"));
    expect((await fetch(base + "clips/secret.wav")).status).toBe(403);
    const second = join(t.repo, "compare.html");
    symlinkSync(audioCompareHtmlPath, second);
    expect((await t.register({ audioCompareHtmlPath: second })).status).toBe(403);
    await t.register();
    expect((await fetch(base + "compare.html")).status).toBe(404);
  });
});

describe("登记待审版本", () => {
  it("撤销指定待审版本后保留历史，重试和重启仍只隐藏这一条", async () => {
    const t = await boot();
    const reg = await (await t.register()).json();
    const other = await (await t.register({ ticket: 18 })).json();
    await t.open(reg.id);
    const withdraw = () => t.call("POST", `/api/registrations/${reg.id}/withdraw`);
    expect((await withdraw()).status).toBe(200);
    expect((await withdraw()).status).toBe(200);
    expect((await t.submit("approved")).status).toBe(409);
    await t.restart();
    expect((await t.list()).map(v => v.id)).toEqual([other.id]);
    expect(await t.list(true)).toContainEqual(expect.objectContaining({ id: reg.id, status: "withdrawn" }));
    expect((await t.register()).status).toBe(409);
    expect((await t.call("POST", `/api/registrations/${reg.id}/open`)).status).toBe(409);
  });

  it("登记成功后出现在待审列表，带验收票号、校验值和登记标识", async () => {
    const t = await boot();
    const res = await t.register();
    expect(res.status).toBe(201);
    const reg = await res.json();
    expect(reg.id).toEqual(expect.any(String));
    expect(reg).toMatchObject({ ticket: 19, sha256: shasum(t.videoPath), videoPath: t.videoPath, recordDir: t.recordDir, repoPath: t.repo, wordTimingPath: null });
    const items = await t.list();
    expect(items).toHaveLength(1);
    expect(items[0]).toMatchObject({ id: reg.id, ticket: 19, status: "pending", videoMissing: false });
  });

  it("验收票号可以写成 #19 或 \"19\"，非票号被拒", async () => {
    const t = await boot();
    expect((await (await t.register({ ticket: "#19" })).json()).ticket).toBe(19);
    for (const bad of [undefined, "", "abc", 0, -3, 1.5]) {
      const res = await t.register({ ticket: bad });
      expect(res.status).toBe(400);
      expect((await res.json()).error.code).toBe("invalid_ticket");
    }
  });

  it("逐词时间表位置可以不填；填了只保存，不读取", async () => {
    const t = await boot();
    const timing = join(t.videoDir, "不存在的时间表.json");
    const reg = await (await t.register({ wordTimingPath: timing })).json();
    expect(reg.wordTimingPath).toBe(timing);
    expect((await t.register({ wordTimingPath: "relative.json" })).status).toBe(400);
  });

  it("视频文件不存在被拒并说明原因；不是绝对路径也被拒", async () => {
    const t = await boot();
    const res = await t.register({ videoPath: join(t.videoDir, "没有.mp4") });
    expect(res.status).toBe(422);
    const err = (await res.json()).error;
    expect(err.code).toBe("file_not_found");
    expect(err.message).toContain("没有.mp4");
    expect((await t.register({ videoPath: "成片.mp4" })).status).toBe(400);
    expect(await t.list()).toHaveLength(0);
  });

  it("不是 H.264 加 AAC 的 MP4 被拒", async () => {
    const t = await boot();
    const mpeg4 = makeVideo(t.videoDir, "mpeg4.mp4", { vcodec: "mpeg4" });
    const silent = makeVideo(t.videoDir, "silent.mp4", { acodec: null });
    for (const videoPath of [mpeg4, silent]) {
      const res = await t.register({ videoPath });
      expect(res.status).toBe(422);
      expect((await res.json()).error.code).toMatch(/^(unsupported_video_codec|missing_audio)$/);
    }
    expect(await t.list()).toHaveLength(0);
  });

  it("仓库检出路径不是 Git 仓库（或不存在、不是绝对路径）被拒", async () => {
    const t = await boot();
    const plain = join(work, "不是仓库");
    mkdirSync(plain, { recursive: true });
    for (const repoPath of [plain, join(work, "不存在的目录")]) {
      const res = await t.register({ repoPath, recordDir: join(repoPath, "r") });
      expect(res.status).toBe(422);
      expect((await res.json()).error.code).toBe("not_a_git_repo");
    }
    expect((await t.register({ repoPath: "repo" })).status).toBe(400);
    expect(await t.list()).toHaveLength(0);
  });

  it("记录目录必须在仓库检出之内：外面、用 .. 绕出去、符号链接绕出去都被拒；目录还不存在则可以", async () => {
    const t = await boot();
    const outside = join(work, "outside");
    mkdirSync(outside, { recursive: true });
    symlinkSync(outside, join(t.repo, "link"));
    for (const recordDir of [outside, join(t.repo, "..", "outside"), join(t.repo, "link", "sub"), t.repo + "-sibling"]) {
      const res = await t.register({ recordDir });
      expect(res.status, recordDir).toBe(400);
      expect((await res.json()).error.code).toBe("record_dir_outside_repo");
    }
    expect((await t.register({ recordDir: "reviews" })).status).toBe(400); // 相对路径不接受
    expect(existsSync(t.recordDir)).toBe(false);
    expect((await t.register()).status).toBe(201);
    expect(existsSync(t.recordDir)).toBe(false); // 登记时不创建，提交时才创建
  });

  it("同一版本重复登记同一张验收票：更新原登记，标识不变，不出现两条", async () => {
    const t = await boot();
    const first = await (await t.register()).json();
    const other = join(t.repo, "elsewhere");
    const res = await t.register({ recordDir: other });
    expect(res.status).toBe(200);
    const second = await res.json();
    expect(second.id).toBe(first.id);
    expect(second.recordDir).toBe(other);
    expect(second.registeredAt).toBe(first.registeredAt);
    const items = await t.list();
    expect(items).toHaveLength(1);
    expect(items[0].recordDir).toBe(other);
  });

  it("同一版本登记到另一张验收票是另一条登记", async () => {
    const t = await boot();
    const a = await (await t.register({ ticket: 19 })).json();
    const b = await (await t.register({ ticket: 20 })).json();
    expect(b.id).not.toBe(a.id);
    expect(await t.list()).toHaveLength(2);
  });

  it("没带上一份意见的登记：previousReviewId 为 null，回应和复审条目为空（返修登记见 recheck.test.ts）", async () => {
    const t = await boot();
    const reg = await (await t.register()).json();
    expect(reg.previousReviewId).toBeNull();
    expect(reg.responses).toEqual([]);
    expect(reg.recheckItems).toEqual([]);
  });

  it("登记信息存在状态目录，不在仓库检出里；服务重启后待审列表还在", async () => {
    const t = await boot();
    const reg = await (await t.register()).json();
    expect(readdirSync(t.repo)).toEqual([".git"]);
    expect(existsSync(join(t.stateDir, "registrations"))).toBe(true);
    await t.restart();
    const items = await t.list();
    expect(items.map((i) => i.id)).toEqual([reg.id]);
  });

  it("视频文件之后被移走：列表仍显示，标明视频找不到", async () => {
    const t = await boot();
    await t.register();
    execFileSync("mv", [t.videoPath, t.videoPath + ".moved"]);
    const items = await t.list();
    expect(items).toHaveLength(1);
    expect(items[0].videoMissing).toBe(true);
  });
});

describe("从列表进入、提交", () => {
  it("从列表进入返回版本信息；播放、标注、草稿与手动打开一样", async () => {
    const t = await boot();
    const reg = await (await t.register()).json();
    const res = await t.call("POST", `/api/registrations/${reg.id}/open`);
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body.video).toMatchObject({ sha256: t.sha, fps: 25, frameCount: 100 });
    expect(body.registration.id).toBe(reg.id);
    const stream = await fetch(t.url() + `/api/videos/${t.sha}/stream`, { headers: { range: "bytes=0-9" } });
    expect(stream.status).toBe(206);
    const a = await t.note({ startFrame: 5, text: "改" });
    expect(a.startSeconds).toBeCloseTo(0.2);
  });

  it("视频文件内容变了（校验值对不上）：拒绝进入并说明", async () => {
    const t = await boot();
    const reg = await (await t.register()).json();
    copyFileSync(makeVideo(t.videoDir, "other.mp4", { fps: "25", seconds: 3 }), t.videoPath);
    const res = await t.call("POST", `/api/registrations/${reg.id}/open`);
    expect(res.status).toBe(409);
    expect((await res.json()).error.code).toBe("video_changed");
  });

  it("没有的登记标识：404", async () => {
    const t = await boot();
    expect((await t.call("POST", "/api/registrations/nope/open")).status).toBe(404);
  });

  it("提交时记录写进登记指定的记录目录（目录不存在则创建），带验收票号；截图在状态目录，不在仓库检出", async () => {
    const t = await boot();
    const reg = await (await t.register()).json();
    await t.open(reg.id);
    await t.note({ startFrame: 10, text: "字幕太小" });
    const res = await t.submit("needs-revision");
    expect(res.status).toBe(201);
    const body = await res.json();
    expect(dirname(body.recordPath)).toBe(t.recordDir);
    const record = JSON.parse(readFileSync(body.recordPath, "utf8"));
    expect(record.ticket).toBe(19);
    expect(record.registrationId).toBe(reg.id);
    expect(record.annotations).toHaveLength(1);
    // 仓库检出里只有记录文件，没有截图
    expect(readdirSync(t.recordDir)).toEqual([`review-${t.sha.slice(0, 12)}-${record.id}.json`]);
    const shot = join(t.stateDir, "screenshots", record.id, record.annotations[0].screenshot);
    expect(existsSync(shot)).toBe(true);
    expect(body.screenshotDir).toBe(join(t.stateDir, "screenshots", record.id));
    // 提交没有碰 Git：没有提交，只有一个未跟踪目录
    expect(git(t.repo, "status", "--short", "--untracked-files=all")).toMatch(/episodes\/ep01\/reviews\/review-.*\.json/);
    expect(() => git(t.repo, "rev-parse", "HEAD")).toThrow();
  });

  it("提交后该版本不再显示为待审（状态存状态目录，重启后仍是），记录里没有这个状态", async () => {
    const t = await boot();
    const reg = await (await t.register()).json();
    await t.open(reg.id);
    const body = await (await t.submit("approved")).json();
    expect(await t.list()).toHaveLength(0);
    const all = await t.list(true);
    expect(all).toHaveLength(1);
    expect(all[0]).toMatchObject({ id: reg.id, status: "submitted" });
    expect((await t.call("POST", `/api/registrations/${reg.id}/withdraw`)).status).toBe(409);
    expect(all[0].submittedReviewIds).toEqual([body.id]);
    await t.restart();
    expect(await t.list()).toHaveLength(0);
    expect(Object.keys(JSON.parse(readFileSync(body.recordPath, "utf8")))).not.toContain("status");
  });

  it("记录里的 openedAt 是这一轮第一次打开的时间：再次打开不往后挪；补充提交从上次提交之后的第一次打开算", async () => {
    const t = await boot();
    const reg = await (await t.register()).json();
    const pause = () => new Promise((r) => setTimeout(r, 15));
    const before = Date.now();
    await t.open(reg.id);
    const afterFirstOpen = Date.now();
    await pause();
    await t.open(reg.id); // 同一轮里又打开一次（如刷新页面）
    const first = (await (await t.submit("approved")).json()).record;
    const opened = new Date(first.openedAt).getTime();
    expect(opened).toBeGreaterThanOrEqual(before);
    expect(opened).toBeLessThanOrEqual(afterFirstOpen);
    expect(JSON.parse(readFileSync(join(t.recordDir, readdirSync(t.recordDir)[0]), "utf8")).openedAt).toBe(first.openedAt);

    await pause();
    await t.open(reg.id); // 补充提交：另一轮
    const second = (await (await t.submit("approved")).json()).record;
    expect(new Date(second.openedAt).getTime()).toBeGreaterThanOrEqual(new Date(first.submittedAt).getTime());
    expect(new Date(second.openedAt).getTime()).toBeLessThanOrEqual(new Date(second.submittedAt).getTime());
  });

  it("手动选片的记录没有 openedAt", async () => {
    const t = await boot();
    await t.open();
    expect((await (await t.submit("approved")).json()).record).not.toHaveProperty("openedAt");
  });

  it("提交被拒（如没选结论）时仍是待审", async () => {
    const t = await boot();
    const reg = await (await t.register()).json();
    await t.open(reg.id);
    expect((await t.submit(undefined)).status).toBe(400);
    expect(await t.list()).toHaveLength(1);
  });

  it("服务重启后不用重新打开：直接继续标注（草稿还在）并提交到登记的记录目录", async () => {
    const t = await boot();
    const reg = await (await t.register()).json();
    await t.open(reg.id);
    await t.note({ startFrame: 3, text: "重启前写的" });
    await t.restart();
    const draft = await (await t.call("GET", `/api/videos/${t.sha}/draft`)).json();
    expect(draft.annotations.map((a: { text: string }) => a.text)).toEqual(["重启前写的"]);
    await t.note({ startFrame: 8, text: "重启后写的" });
    expect((await t.call("GET", `/api/videos/${t.sha}/stream`, undefined)).status).toBe(200);
    const res = await t.submit("needs-revision");
    expect(res.status).toBe(201);
    const body = await res.json();
    expect(dirname(body.recordPath)).toBe(t.recordDir);
    expect(JSON.parse(readFileSync(body.recordPath, "utf8")).annotations).toHaveLength(2);
    expect(await t.list()).toHaveLength(0);
  });

  it("已提交的版本重新登记同一张票：更新原登记，仍不算待审", async () => {
    const t = await boot();
    const reg = await (await t.register()).json();
    await t.open(reg.id);
    await t.submit("approved");
    const again = await (await t.register()).json();
    expect(again.id).toBe(reg.id);
    expect(await t.list()).toHaveLength(0);
  });
});

describe("登记带逐词时间表（#21 接线）", () => {
  const timing = join(work, "reg.words.json");
  writeFileSync(timing, JSON.stringify({ words: [{ text: "Hello", start: 0.4, end: 0.8 }, { text: "there.", start: 0.8, end: 1.2 }] }));

  it("登记带时间表：从列表进入后标注带句子，提交的记录里有句子，并且重启后仍然有", async () => {
    const t = await boot();
    const reg = await (await t.register({ wordTimingPath: timing })).json();
    await t.open(reg.id);
    const transcript = await (await t.call("GET", `/api/videos/${t.sha}/transcript`)).json();
    expect(transcript).toMatchObject({ status: "ok", path: timing });
    expect((await t.note({ startFrame: 15, text: "有口播" })).spokenSentence).toBe("Hello there.");
    expect((await t.note({ startFrame: 80, text: "无口播" })).spokenSentence).toBeNull();
    await t.restart();
    expect((await t.note({ startFrame: 16, text: "重启后" })).spokenSentence).toBe("Hello there.");
    const body = await (await t.submit("needs-revision")).json();
    const record = JSON.parse(readFileSync(body.recordPath, "utf8"));
    expect(record.annotations.map((a: { spokenSentence: string | null }) => a.spokenSentence)).toEqual(["Hello there.", "Hello there.", null]);
  });

  it("登记不带时间表：不显示口播栏，标注和记录里句子字段为空", async () => {
    const t = await boot();
    const reg = await (await t.register()).json();
    await t.open(reg.id);
    expect(await (await t.call("GET", `/api/videos/${t.sha}/transcript`)).json()).toMatchObject({ status: "none", sentences: [] });
    expect((await t.note({ startFrame: 15, text: "x" })).spokenSentence).toBeNull();
    const body = await (await t.submit("needs-revision")).json();
    expect(JSON.parse(readFileSync(body.recordPath, "utf8")).annotations[0].spokenSentence).toBeNull();
  });
});

describe("手动选片不受登记影响", () => {
  it("手动打开：记录仍在视频旁边，不带验收票号，不改变待审列表", async () => {
    const t = await boot();
    await t.register();
    await t.open();
    await t.note({ startFrame: 2, text: "手动" });
    const body = await (await t.submit("needs-revision")).json();
    expect(dirname(body.recordPath)).toBe(t.videoDir);
    const record = JSON.parse(readFileSync(body.recordPath, "utf8"));
    expect(record).not.toHaveProperty("ticket");
    expect(record).not.toHaveProperty("registrationId");
    expect(readdirSync(t.videoDir).some((f) => f.endsWith(".png"))).toBe(true); // 手动选片的截图仍在视频旁
    expect(await t.list()).toHaveLength(1);
    expect(existsSync(t.recordDir)).toBe(false);
  });
});

describe("登记命令", () => {
  const cli = join(dirname(fileURLToPath(import.meta.url)), "..", "cli", "register.ts");
  const tsx = join(dirname(fileURLToPath(import.meta.url)), "..", "node_modules", ".bin", "tsx");
  // 必须异步：服务和测试在同一个进程里，同步等待命令会把服务堵住
  const run = async (args: string[], url: string, command = cli) => {
    try {
      const { stdout, stderr } = await promisify(execFile)(tsx, [command, ...args], { encoding: "utf8", env: { ...process.env, REVIEW_DESK_URL: url } });
      return { status: 0, stdout, stderr };
    } catch (e) {
      const x = e as { code: number; stdout: string; stderr: string };
      return { status: x.code, stdout: x.stdout, stderr: x.stderr };
    }
  };

  it("撤销命令只接受单条登记标识，并输出成片摘要", async () => {
    const t = await boot();
    const reg = await (await t.register()).json();
    const command = join(dirname(cli), "withdraw.ts");
    for (const args of [[], ["ep01"], [reg.id, reg.id]]) {
      expect((await run(args, t.url(), command)).status).toBe(2);
    }
    expect((await t.call("POST", "/api/registrations/ep01/withdraw")).ok).toBe(false);
    expect(await t.list()).toHaveLength(1);
    const result = await run([reg.id], t.url(), command);
    expect(result.status, result.stderr).toBe(0);
    for (const value of [reg.id, reg.videoPath, reg.sha256,
      new Date(reg.registeredAt).toLocaleString("zh-CN", { timeZone: "Asia/Shanghai" })]) {
      expect(result.stdout).toContain(value);
    }
  });

  it("成功：打印登记标识，退出码 0；列表里出现；重复登记打印同一标识", async () => {
    const t = await boot();
    const args = ["--video", t.videoPath, "--ticket", "19", "--record-dir", t.recordDir, "--repo", t.repo];
    const r = await run(args, t.url());
    expect(r.status, r.stderr).toBe(0);
    const items = await t.list();
    expect(items).toHaveLength(1);
    expect(r.stdout).toContain(items[0].id);
    const again = await run([...args, "--word-timing", "/tmp/words.json"], t.url());
    expect(again.status).toBe(0);
    expect(again.stdout).toContain(items[0].id);
    expect((await t.list())[0].wordTimingPath).toBe("/tmp/words.json");
  });

  it("被拒：打印原因，非零退出，不登记", async () => {
    const t = await boot();
    const r = await run(["--video", join(t.videoDir, "没有.mp4"), "--ticket", "19", "--record-dir", t.recordDir, "--repo", t.repo], t.url());
    expect(r.status).toBe(1);
    expect(r.stderr).toContain("没有.mp4");
    expect(await t.list()).toHaveLength(0);
  });

  it("服务没在运行：明确提示先启动工作台，非零退出，状态目录里不写任何东西", async () => {
    const t = await boot();
    const dead = await startServer({ stateDir: join(work, "dead"), port: 0 });
    const url = dead.url;
    await dead.close();
    const r = await run(["--video", t.videoPath, "--ticket", "19", "--record-dir", t.recordDir, "--repo", t.repo], url);
    expect(r.status).toBe(2);
    expect(r.stderr).toContain("npm start");
    expect(readdirSync(join(work, "dead"))).toEqual([]); // 登记命令什么都没写（服务关闭后锁也已释放）
    expect(existsSync(join(t.stateDir, "registrations"))).toBe(false);
  });

  it("缺参数：提示用法，非零退出", async () => {
    const t = await boot();
    const r = await run(["--video", t.videoPath], t.url());
    expect(r.status).toBe(2);
    expect(r.stderr).toContain("--ticket");
  });
});
