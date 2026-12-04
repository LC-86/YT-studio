import { expect, test, type Page } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { startServer, type RunningServer } from "../server/app.ts";
import { FakeCommentOutlet } from "../server/outlets.ts";
import { makeVideo, tempDir } from "../test/fixtures.ts";

// 只用临时仓库、本机裸仓库做远端、假的评论出口；不碰真实 GitHub。
const dir = tempDir();
const source = makeVideo(dir, "source.mp4", { fps: "25", seconds: 4 });
let server: RunningServer;
let outlet: FakeCommentOutlet;
let stateDir = "";
let repo = "";
let bare = "";
let video = "";
let videoDir = "";

const git = (cwd: string, ...args: string[]) => execFileSync("git", args, { cwd, encoding: "utf8" }).trim();

test.beforeEach(async () => {
  const n = Math.random().toString(36).slice(2);
  stateDir = join(dir, `state-${n}`);
  repo = join(dir, `repo-${n}`);
  bare = join(dir, `remote-${n}.git`);
  videoDir = join(dir, `video-${n}`);
  mkdirSync(repo, { recursive: true });
  mkdirSync(videoDir, { recursive: true });
  execFileSync("git", ["init", "-q", "-b", "main"], { cwd: repo });
  git(repo, "config", "user.name", "测试");
  git(repo, "config", "user.email", "t@example.com");
  writeFileSync(join(repo, "README.md"), "x\n");
  git(repo, "add", "."); git(repo, "commit", "-q", "-m", "初始");
  execFileSync("git", ["init", "-q", "--bare", "-b", "main", bare]);
  git(repo, "remote", "add", "origin", bare);
  git(repo, "push", "-q", "-u", "origin", "main");
  video = join(videoDir, "成片.mp4");
  copyFileSync(source, video);
  outlet = new FakeCommentOutlet();
  server = await startServer({ stateDir, port: 0, commentOutlet: outlet });
});
test.afterEach(async () => {
  await server.close();
});

const register = (ticket = 12) =>
  fetch(server.url + "/api/registrations", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ videoPath: video, ticket, recordDir: join(repo, "episodes", "ep01", "reviews"), repoPath: repo }),
  });

async function reviewAndSubmit(page: Page) {
  await register();
  await page.goto(server.url);
  await page.getByTestId("pending-open").click();
  await expect(page.getByTestId("frame")).toHaveText("0");
  await page.keyboard.press("n");
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("annotation-text").last()).toBeFocused();
  await page.getByTestId("annotation-text").last().fill("字幕遮住了图");
  await page.keyboard.press("Escape");
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
}

test("送达成功：提交后显示已送达，没有重试按钮", async ({ page }) => {
  await reviewAndSubmit(page);
  await expect(page.getByTestId("delivery-state")).toHaveText("已送达");
  await expect(page.getByTestId("delivery-retry")).toHaveCount(0);
  expect(outlet.posts).toHaveLength(1);
});

test("评论失败：显示未送达和原因，点重试后变为已送达，只发了一条评论、只有一次提交", async ({ page }) => {
  outlet.failNext = 1;
  await reviewAndSubmit(page);
  await expect(page.getByTestId("delivery-state")).toHaveText("未送达");
  await expect(page.getByTestId("delivery-git")).toHaveAttribute("data-state", "done");
  await expect(page.getByTestId("delivery-comment")).toHaveAttribute("data-state", "failed");
  await expect(page.getByTestId("delivery-comment-error")).toContainText("模拟的评论失败");
  await page.getByTestId("delivery-retry").click();
  await expect(page.getByTestId("delivery-state")).toHaveText("已送达");
  await expect(page.getByTestId("delivery-retry")).toHaveCount(0);
  expect(outlet.posts).toHaveLength(1);
  expect(git(repo, "log", "--format=%s", "--", "episodes").split("\n")).toHaveLength(1);
});

test("推送被远端拒绝：显示拒绝原因，评论还没发；同步后重试送达", async ({ page }) => {
  const other = join(dir, `other-${Math.random().toString(36).slice(2)}`);
  execFileSync("git", ["clone", "-q", bare, other]);
  git(other, "config", "user.name", "别人"); git(other, "config", "user.email", "o@example.com");
  writeFileSync(join(other, "y.txt"), "y\n");
  git(other, "add", "."); git(other, "commit", "-q", "-m", "远端新提交"); git(other, "push", "-q", "origin", "main");

  await reviewAndSubmit(page);
  await expect(page.getByTestId("delivery-state")).toHaveText("未送达");
  await expect(page.getByTestId("delivery-git-error")).toContainText("分支落后");
  await expect(page.getByTestId("delivery-git-error")).toContainText("rejected");
  await expect(page.getByTestId("delivery-comment")).toHaveAttribute("data-state", "waiting");
  expect(outlet.posts).toHaveLength(0);
  git(repo, "pull", "-q", "--rebase", "origin", "main");
  await page.getByTestId("delivery-retry").click();
  await expect(page.getByTestId("delivery-state")).toHaveText("已送达");
  expect(outlet.posts).toHaveLength(1);
});

test("服务重启、重新打开首页后，未送达的意见仍在首页，可以重试", async ({ page }) => {
  outlet.failNext = 1;
  await reviewAndSubmit(page);
  await expect(page.getByTestId("delivery-state")).toHaveText("未送达");
  await server.close();
  server = await startServer({ stateDir, port: 0, commentOutlet: outlet });
  await page.goto(server.url);
  const list = page.getByTestId("undelivered-list");
  await expect(list).toContainText("验收票 #12");
  await expect(list).toContainText("需返修");
  await list.getByTestId("delivery-retry").click();
  await expect(page.getByTestId("undelivered-list")).toHaveCount(0); // 送达后从首页消失
  expect(outlet.posts).toHaveLength(1);
});

test("GitHub 登录提醒：未登录时首页显示，已登录时不显示；未登录不影响提交与推送", async ({ page }) => {
  await page.goto(server.url);
  await expect(page.getByTestId("pending-empty")).toBeVisible();
  await expect(page.getByTestId("gh-login-warning")).toHaveCount(0);

  outlet.loggedIn = false;
  await page.goto(server.url);
  await expect(page.getByTestId("gh-login-warning")).toContainText("没有登录 GitHub");
  await reviewAndSubmit(page);
  await expect(page.getByTestId("delivery-git")).toHaveAttribute("data-state", "done");
  await expect(page.getByTestId("delivery-comment")).toHaveAttribute("data-state", "failed");
  expect(git(repo, "rev-parse", "HEAD")).toBe(execFileSync("git", ["--git-dir", bare, "rev-parse", "main"], { encoding: "utf8" }).trim());
});

test("手动选片：提交后说明没有 Git 提交和评论，没有重试按钮", async ({ page }) => {
  await page.goto(server.url);
  await page.getByTestId("path-input").fill(video);
  await page.getByTestId("path-input").press("Enter");
  await expect(page.getByTestId("frame")).toHaveText("0");
  await page.keyboard.press("n");
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("annotation-text").last()).toBeFocused();
  await page.getByTestId("annotation-text").last().fill("临时想法");
  await page.keyboard.press("Escape");
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("no-delivery")).toBeVisible();
  await expect(page.getByTestId("delivery")).toHaveCount(0);
  expect(outlet.posts).toHaveLength(0);
});

test("C5：落盘后某个后续步骤失败：提交成功面板提示待补做；首页待补做列表里有它，修好后点重试补做", async ({ page }) => {
  mkdirSync(stateDir, { recursive: true });
  writeFileSync(join(stateDir, "registration-status"), "挡住目录的普通文件"); // “移出待审”这一步会失败
  await reviewAndSubmit(page);
  await expect(page.getByTestId("submit-done")).toBeVisible(); // 记录已保存，提交是成功的
  await expect(page.getByTestId("followup")).toBeVisible();
  await expect(page.getByTestId("followup-step")).toHaveText(/移出待审列表：未完成/);
  // 回到首页（重新进入）：待补做列表里仍有它
  await page.goto(server.url);
  await expect(page.getByTestId("followup")).toHaveCount(1);
  rmSync(join(stateDir, "registration-status"));
  await page.getByTestId("followup-retry").click();
  await expect(page.getByTestId("followup")).toHaveCount(0);
  await expect(page.getByTestId("pending-item")).toHaveCount(0); // 补做后已移出待审
});

test("C5：落盘后进程退出：重启服务后，这份意见出现在首页未送达列表里，可以重试送达", async ({ page }) => {
  await server.close();
  server = await startServer({
    stateDir,
    port: 0,
    commentOutlet: outlet,
    crashPoint: (step) => {
      if (step === "draft") throw new Error("模拟进程在落盘后退出");
    },
  });
  await register();
  await page.goto(server.url);
  await page.getByTestId("pending-open").click();
  await expect(page.getByTestId("frame")).toHaveText("0");
  await page.keyboard.press("n");
  await expect(page.getByTestId("annotation-text").last()).toBeFocused();
  await page.getByTestId("annotation-text").last().fill("字幕遮住了图");
  await page.keyboard.press("Escape");
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-error")).toBeVisible(); // 进程“退出”：这次请求失败
  await server.close();
  server = await startServer({ stateDir, port: 0, commentOutlet: outlet }); // 重启
  await page.goto(server.url);
  await expect(page.getByTestId("undelivered-list")).toBeVisible();
  await expect(page.getByTestId("delivery-state")).toHaveText("未送达");
  await page.getByTestId("delivery-retry").click();
  await expect(page.getByTestId("undelivered-list")).toHaveCount(0);
  expect(outlet.posts).toHaveLength(1);
});

test("F3：发评论超时、结果不明：界面显示结果不明；普通重试只查不发；确认再发一次后只有一条评论", async ({ page }) => {
  await server.close();
  server = await startServer({ stateDir, port: 0, commentOutlet: outlet, deliveryTimeoutMs: 1500 });
  outlet.hang = true;
  await reviewAndSubmit(page);
  await expect(page.getByTestId("delivery-state")).toHaveText("未送达");
  await expect(page.getByTestId("delivery-comment")).toHaveAttribute("data-state", "unknown");
  await expect(page.getByTestId("delivery-comment")).toContainText("结果不明");
  outlet.hang = false;
  await page.getByTestId("delivery-retry").click(); // 只查，查不到不重发
  await expect(page.getByTestId("delivery-comment-error")).toContainText("暂未查到");
  expect(outlet.posts).toHaveLength(0);
  await page.getByTestId("delivery-confirm-resend").click();
  await expect(page.getByTestId("delivery-state")).toHaveText("已送达");
  expect(outlet.posts).toHaveLength(1);
});
