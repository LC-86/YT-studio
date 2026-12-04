import { expect, test, type Page } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, readFileSync, statSync } from "node:fs";
import { basename, join } from "node:path";
import { startServer, type RunningServer } from "../server/app.ts";
import { autoRevision, makeVideo, tempDir } from "../test/fixtures.ts";

const dir = tempDir();
const v1Source = makeVideo(dir, "v1.mp4", { fps: "25", seconds: 4 }); // 100 帧
const v2Source = makeVideo(dir, "v2.mp4", { fps: "25", seconds: 3 }); // 75 帧：比 v1 短
let server: RunningServer;
let ctx: { A: any; B: any; C: any; first: any; v2: string; recordDir: string };

const send = autoRevision((method, path, body) =>
  fetch(server.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }),
);
const post = async (path: string, body: unknown) => {
  const res = await send("POST", path, body);
  return { status: res.status, body: await res.json() };
};

/** 先对 v1 提交第一份意见（两条本期修改、一条规则建议），再为 v2 登记返修版本。 */
test.beforeEach(async () => {
  const n = Math.random().toString(36).slice(2);
  const repo = join(dir, `repo-${n}`);
  const videoDir = join(dir, `video-${n}`);
  mkdirSync(repo, { recursive: true });
  mkdirSync(videoDir, { recursive: true });
  execFileSync("git", ["init", "-q"], { cwd: repo });
  const v1 = join(videoDir, "v1.mp4");
  const v2 = join(videoDir, "v2.mp4");
  copyFileSync(v1Source, v1);
  copyFileSync(v2Source, v2);
  const recordDir = join(repo, "episodes", "ep01", "reviews");
  server = await startServer({ stateDir: join(dir, `state-${n}`), port: 0 });
  const reg1 = (await post("/api/registrations", { videoPath: v1, ticket: 22, recordDir, repoPath: repo })).body;
  const opened1 = (await post(`/api/registrations/${reg1.id}/open`, {})).body;
  const note = async (body: object) => (await post(`/api/videos/${reg1.sha256}/draft/annotations`, body)).body;
  const A = await note({ startFrame: 10, text: "字幕太小", rect: { x: 0.1, y: 0.1, w: 0.4, h: 0.3 } });
  const B = await note({ startFrame: 90, text: "结尾黑屏" });
  const C = await note({ startFrame: 20, text: "以后统一配色", destination: "channel-rule" });
  const first = (await post(`/api/videos/${reg1.sha256}/reviews`, { verdict: "needs-revision", contextId: opened1.video.contextId })).body;
  const reg2 = await post("/api/registrations", {
    videoPath: v2,
    ticket: 22,
    recordDir,
    repoPath: repo,
    previousRecordPaths: [first.recordPath],
    responses: { [A.id]: "已放大到 48 号", [B.id]: "补了结尾画面" },
  });
  expect(reg2.status).toBe(201);
  ctx = { A, B, C, first, v2, recordDir };
});
test.afterEach(async () => {
  await server.close();
});

const openRecheck = async (page: Page) => {
  await page.goto(server.url);
  // 列表里有两条登记（v1 已提交不在待审里），只有返修版本待审
  await expect(page.getByTestId("pending-item")).toHaveCount(1);
  await page.getByTestId("pending-open").click();
  await expect(page.getByTestId("frame")).toHaveText("0");
  await expect(page.getByTestId("recheck-panel")).toBeVisible();
};
const item = (page: Page, n: number) => page.getByTestId("recheck-item").nth(n);

test("对照列表：只列本期修改，显示旧文字和回应；旧标注和旧框选不自动出现在新版本上", async ({ page }) => {
  await openRecheck(page);
  await expect(page.getByTestId("recheck-item")).toHaveCount(2);
  await expect(item(page, 0).getByTestId("recheck-old-text")).toHaveText("字幕太小");
  await expect(item(page, 0).getByTestId("recheck-response")).toContainText("已放大到 48 号");
  await expect(item(page, 1).getByTestId("recheck-old-text")).toHaveText("结尾黑屏");
  await expect(page.getByText("以后统一配色")).toHaveCount(0); // 频道规则建议不在列表
  await expect(page.getByTestId("annotation")).toHaveCount(0);
  await expect(page.getByTestId("shown-rect")).toHaveCount(0);
});

test("点击旧标注跳到新版本的同一帧；新版本更短时跳到最后一帧；旧框选不画上去", async ({ page }) => {
  await openRecheck(page);
  await item(page, 0).getByTestId("recheck-jump").click();
  await expect(page.getByTestId("frame")).toHaveText("10");
  await expect(page.getByTestId("shown-rect")).toHaveCount(0); // 旧标注 A 有框选，但不会画到新版本上
  await item(page, 1).getByTestId("recheck-jump").click(); // 旧位置是第 90 帧，新版本只有 75 帧
  await expect(page.getByTestId("frame")).toHaveText("74");
});

test("逐条标记；没标完不能提交；仍有问题的带入一条本期修改标注，可改写文字但不能改去向或单独删除", async ({ page }) => {
  await openRecheck(page);
  await expect(page.getByTestId("submit")).toBeDisabled();
  await expect(page.getByTestId("unchecked-blocked")).toContainText("2 条");
  await item(page, 0).getByTestId("recheck-resolved").click();
  await expect(item(page, 0).getByTestId("recheck-resolved")).toHaveAttribute("aria-pressed", "true");
  await page.getByTestId("verdict-needs-revision").check();
  await expect(page.getByTestId("unchecked-blocked")).toContainText("1 条");
  await expect(page.getByTestId("submit")).toBeDisabled(); // 还剩一条没标
  await item(page, 1).getByTestId("recheck-unresolved").click();
  // 带入：旧文字、旧帧号（新版本只有 75 帧，取最后一帧 74），去向锁定，没有删除键
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("annotation-text")).toHaveValue("结尾黑屏");
  await expect(page.getByTestId("annotation-time")).toContainText("帧 74");
  await expect(page.getByTestId("carried-badge")).toBeVisible();
  await expect(page.getByTestId("destination")).toBeDisabled();
  await expect(page.getByTestId("delete")).toHaveCount(0);
  // 有一条仍有问题：不能选通过
  await expect(page.getByTestId("verdict-approved")).toBeDisabled();
  // 可以改写文字
  await page.getByTestId("annotation-text").fill("结尾还是黑屏，且少了一秒");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  // 全部标完：提交按钮可用
  await expect(page.getByTestId("unchecked-blocked")).toHaveCount(0);
  await expect(page.getByTestId("submit")).toBeEnabled();
});

test("核对结果是草稿：离开页面重新进入后还在；改标为已解决后带入的标注随之移除，可选通过并提交", async ({ page }) => {
  await openRecheck(page);
  await item(page, 0).getByTestId("recheck-resolved").click();
  await item(page, 1).getByTestId("recheck-unresolved").click();
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  await openRecheck(page); // 重新 goto 进入
  await expect(item(page, 0).getByTestId("recheck-resolved")).toHaveAttribute("aria-pressed", "true");
  await expect(item(page, 1).getByTestId("recheck-unresolved")).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await item(page, 1).getByTestId("recheck-resolved").click();
  await expect(page.getByTestId("annotation")).toHaveCount(0);
  await expect(page.getByTestId("verdict-approved")).toBeEnabled();
  await page.getByTestId("verdict-approved").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  const record = JSON.parse(readFileSync(await page.getByTestId("record-path").innerText(), "utf8"));
  expect(record).toMatchObject({ verdict: "approved", previousReviewId: ctx.first.id, annotations: [] });
  expect(record.recheck.map((r: any) => [r.annotationId, r.result, r.response])).toEqual([
    [ctx.A.id, "resolved", "已放大到 48 号"],
    [ctx.B.id, "resolved", "补了结尾画面"],
  ]);
});

test("仍有问题的提交为需返修：新记录里带入的标注写明来自哪条旧标注", async ({ page }) => {
  await openRecheck(page);
  await item(page, 0).getByTestId("recheck-unresolved").click();
  await item(page, 1).getByTestId("recheck-resolved").click();
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  const record = JSON.parse(readFileSync(await page.getByTestId("record-path").innerText(), "utf8"));
  expect(record.verdict).toBe("needs-revision");
  expect(record.annotations).toHaveLength(1);
  expect(record.annotations[0]).toMatchObject({ carriedFrom: ctx.A.id, text: "字幕太小", startFrame: 10, rect: null });
  await expect(page.getByTestId("recheck-resolved").first()).toBeDisabled(); // 提交后只读
});

test("C13：带入标注的锁定只在有效的复审里生效：手动重开同一视频后，带入的标注可以改去向、删除", async ({ page }) => {
  await openRecheck(page);
  await item(page, 0).getByTestId("recheck-unresolved").click();
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("delete")).toHaveCount(0); // 复审有效：锁定
  await expect(page.getByTestId("destination")).toBeDisabled();
  // 手动选片重开同一个视频：复审不再有效
  await page.goto(server.url);
  await page.getByTestId("path-input").fill(ctx.v2);
  await page.getByTestId("path-input").press("Enter");
  await expect(page.getByTestId("frame")).toHaveText("0");
  await expect(page.getByTestId("recheck-panel")).toHaveCount(0);
  await expect(page.getByTestId("annotation")).toHaveCount(1); // 草稿里的带入标注还在
  await expect(page.getByTestId("destination")).toBeEnabled();
  await page.getByTestId("destination").selectOption("channel-rule");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  await page.getByTestId("delete").click();
  await expect(page.getByTestId("annotation")).toHaveCount(0);
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  const sha = await page.getByTestId("sha256").innerText();
  expect((await (await fetch(`${server.url}/api/videos/${sha}/draft`)).json()).annotations).toEqual([]);
});

test("F5：手动重开删掉带入标注，再回到原返修登记：带入标注被补回，提交的记录仍含它", async ({ page }) => {
  await openRecheck(page);
  await item(page, 0).getByTestId("recheck-unresolved").click();
  await item(page, 1).getByTestId("recheck-resolved").click();
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  // 手动选片重开同一个视频，把带入标注删掉
  await page.goto(server.url);
  await page.getByTestId("path-input").fill(ctx.v2);
  await page.getByTestId("path-input").press("Enter");
  await expect(page.getByTestId("frame")).toHaveText("0");
  await page.getByTestId("delete").click();
  await expect(page.getByTestId("annotation")).toHaveCount(0);
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  // 回到原返修登记：服务端补回不变量
  await openRecheck(page);
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("annotation-text")).toHaveValue("字幕太小");
  await expect(page.getByTestId("delete")).toHaveCount(0); // 复审有效：照旧锁定
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  const record = JSON.parse(readFileSync(await page.getByTestId("record-path").innerText(), "utf8"));
  expect(record.annotations).toHaveLength(1);
  expect(record.annotations[0]).toMatchObject({ carriedFrom: ctx.A.id, destination: "this-episode" });
});

// 真实样片：首审需返修 → 返修登记 → 复审，完整走一遍。只在设置了 REVIEW_DESK_SAMPLE 时运行。
// 返修版本用 ffmpeg 对样片裁掉最后 12 帧再重新封装得到（校验值不同，比原片短，让“跳到最后一帧”真实发生）。
test("v11 样片：首审需返修 → 返修登记 → 复审", async ({ page }) => {
  const sample = process.env.REVIEW_DESK_SAMPLE;
  test.skip(!sample, "未设置 REVIEW_DESK_SAMPLE");
  test.setTimeout(180_000); // 要对整条样片数帧并重新编码
  const work = join(dir, "v11");
  mkdirSync(work, { recursive: true });
  const repo = join(work, "repo");
  mkdirSync(repo, { recursive: true });
  execFileSync("git", ["init", "-q"], { cwd: repo });
  const recordDir = join(repo, "episodes", "ep-v11", "reviews");
  const v1 = join(work, basename(sample!));
  copyFileSync(sample!, v1);
  const probe = (file: string) =>
    JSON.parse(execFileSync("ffprobe", ["-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries", "stream=nb_read_frames,r_frame_rate", "-of", "json", file], { encoding: "utf8" })).streams[0];
  const frames = Number(probe(v1).nb_read_frames);
  const [num, den] = probe(v1).r_frame_rate.split("/").map(Number);
  const fps = num / den;
  const v2 = join(work, "v11-fix.mp4");
  // 只保留前 (frames-12) 帧的画面和对应时长的声音，重新编码，得到比原片短几帧的返修版本
  execFileSync("ffmpeg", ["-v", "error", "-y", "-i", v1, "-t", String((frames - 12) / fps), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", v2]);
  const frames2 = Number(probe(v2).nb_read_frames); // 返修版本的实际帧数
  expect(frames2).toBeLessThan(frames);

  // 首审：对 v1 登记，在浏览器里打标注并提交（走真实界面）
  const reg1 = (await post("/api/registrations", { videoPath: v1, ticket: 22, recordDir, repoPath: repo })).body;
  await page.goto(server.url);
  // 上面 beforeEach 也登记了别的版本，这里按文件名挑 v11
  await page.getByTestId("pending-item").filter({ hasText: basename(v1) }).getByTestId("pending-open").click();
  await expect(page.getByTestId("frame")).toHaveText("0");
  const addNote = async (count: number, text: string) => {
    await page.keyboard.press("n");
    await expect(page.getByTestId("annotation")).toHaveCount(count);
    await expect(page.getByTestId("annotation-text").last()).toBeFocused();
    await page.getByTestId("annotation-text").last().fill(text);
    await page.keyboard.press("Escape");
  };
  for (let i = 0; i < 30; i++) await page.keyboard.press("ArrowRight");
  await addNote(1, "样片首审：字幕遮住了图");
  // 第二条放在最后一帧：返修版本比原片短 12 帧，旧位置超出新版本，复审时要跳到新版本的最后一帧
  const bar = (await page.getByTestId("timeline").boundingBox())!;
  await page.getByTestId("timeline").click({ position: { x: bar.width - 1, y: bar.height / 2 } });
  await expect(async () => expect(Number(await page.getByTestId("frame").innerText())).toBeGreaterThan(frames2 - 1)).toPass(); // 浏览器停在末尾附近（可能差一两帧），总之超出返修版本的长度
  await addNote(2, "样片首审：结尾画面太快切走");
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  const firstPath = await page.getByTestId("record-path").innerText();
  const firstRecord = JSON.parse(readFileSync(firstPath, "utf8"));
  expect(firstRecord.annotations).toHaveLength(2);
  expect(statSync(firstPath).isFile()).toBe(true);

  // 返修登记：回应文件按标注 id 写
  const responses = Object.fromEntries(firstRecord.annotations.map((a: any, i: number) => [a.id, i === 0 ? "已把字幕移到画面下方" : "已延长结尾画面"]));
  const reg2 = await post("/api/registrations", { videoPath: v2, ticket: 22, recordDir, repoPath: repo, previousRecordPaths: [firstPath], responses });
  expect(reg2.status, JSON.stringify(reg2.body)).toBe(201);
  expect(reg1.id).not.toBe(reg2.body.id);

  // 复审
  await page.goto(server.url);
  await page.getByTestId("pending-item").filter({ hasText: "v11-fix.mp4" }).getByTestId("pending-open").click();
  await expect(page.getByTestId("recheck-item")).toHaveCount(2);
  await expect(item(page, 0).getByTestId("recheck-response")).toContainText("已把字幕移到画面下方");
  await item(page, 0).getByTestId("recheck-jump").click();
  await expect(page.getByTestId("frame")).toHaveText(String(firstRecord.annotations[0].startFrame));
  await item(page, 1).getByTestId("recheck-jump").click();
  await expect(page.getByTestId("frame")).toHaveText(String(frames2 - 1)); // 新版本的最后一帧
  await expect(page.getByTestId("submit")).toBeDisabled();
  await item(page, 0).getByTestId("recheck-resolved").click();
  await item(page, 1).getByTestId("recheck-unresolved").click();
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await page.getByTestId("annotation-text").fill("样片复审：结尾仍然切得太快");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("verdict-approved")).toBeDisabled();
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  const second = JSON.parse(readFileSync(await page.getByTestId("record-path").innerText(), "utf8"));
  console.log("sample recheck record", JSON.stringify(second, null, 2));
  expect(second.previousReviewId).toBe(firstRecord.id);
  expect(second.annotations[0]).toMatchObject({ carriedFrom: firstRecord.annotations[1].id, startFrame: frames2 - 1 });
});
