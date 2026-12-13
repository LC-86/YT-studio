import { chromium, expect, type Browser, type BrowserContext, type Page } from "@playwright/test";
import { execFile, execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { promisify } from "node:util";
import { startServer, type RunningServer } from "./server/app.ts";
import { FakeCommentOutlet } from "./server/outlets.ts";
import { FakeFilePicker } from "./server/pickers.ts";
import type { ReviewRecord } from "./server/reviews.ts";
import { makeVideo } from "./test/fixtures.ts";

const output = process.argv[2];
const work = tmpdir(); // 由 verify 用 tools/workdir 为本次运行创建，退出后删除。
const at = new Date().toISOString();
const ticket = 12;
const feedback = "字幕遮住了图，请把字幕往下移。";
const timeout = 10_000;
const check = expect.configure({ timeout });
const steps: { name: string; ok: boolean; screenshot: string | null; detail: string }[] = [];
let registration = "未登记";
let record = "未读取";
let server: RunningServer | undefined;
let browser: Browser | undefined;
let context: BrowserContext | undefined;
let page: Page | undefined;
let ok = false;
let stage = "准备材料并启动服务";

async function step(name: string, action: () => Promise<string>) {
  const current = { name, ok: false, screenshot: null as string | null, detail: "" };
  steps.push(current);
  const screenshot = `${String(steps.length).padStart(2, "0")}-${name}.png`;
  try {
    current.detail = await action();
    await page!.screenshot({ path: join(output, screenshot), timeout });
    current.screenshot = screenshot;
    current.ok = true;
  } catch (error) {
    current.detail = String(error);
    try {
      await page!.screenshot({ path: join(output, screenshot), timeout });
      current.screenshot = screenshot;
    } catch (captureError) {
      current.detail += `\n截图失败：${captureError}`;
    }
    throw error;
  }
}

function localCheckout(repo: string) {
  mkdirSync(repo);
  const git = (...args: string[]) => execFileSync("git", args, { cwd: repo });
  git("init", "-q", "-b", "main");
  git("config", "core.hooksPath", "/dev/null");
  git("config", "user.name", "审片走查");
  git("config", "user.email", "verify@example.invalid");
  git("config", "commit.gpgsign", "false");
  git("commit", "-qm", "初始提交", "--allow-empty");
  const bare = join(work, "remote.git");
  git("init", "-q", "--bare", "-b", "main", bare);
  git("remote", "add", "origin", bare);
  git("push", "-qu", "origin", "main");
}

async function walkthrough(page: Page, url: string, videoName: string) {
  const byId = (id: string) => page.getByTestId(id);
  await step("首页待审", async () => {
    await page.goto(url);
    await check(byId("pending-ticket")).toHaveText(`验收票 #${ticket}`);
    await check(byId("pending-item")).toContainText(videoName);
    return `打开首页 → 待审列表显示 ${videoName} 和验收票 #${ticket}。`;
  });
  await step("审片页", async () => {
    await byId("pending-open").click();
    await check(byId("frame")).toHaveText("0");
    return "点击「审片」 → 打开成片并显示第 0 帧。";
  });
  await step("播放与暂停", async () => {
    const video = page.locator("video");
    await check.poll(() => video.evaluate((v: HTMLVideoElement) => v.readyState)).toBeGreaterThanOrEqual(3);
    await byId("play").click();
    await check.poll(() => video.evaluate((v: HTMLVideoElement) => !v.paused && v.currentTime)).toBeTruthy();
    await byId("play").click();
    await check.poll(() => video.evaluate((v: HTMLVideoElement) => v.paused)).toBe(true);
    return `点击播放再暂停 → 停在第 ${await byId("frame").innerText()} 帧。`;
  });
  await step("新建标注", async () => {
    await page.keyboard.press("n");
    const input = byId("annotation-text");
    await check(input).toBeFocused();
    await input.fill(feedback);
    await check(byId("save-state")).toHaveText("草稿已自动保存");
    await check(byId("annotation")).toHaveCount(1);
    await page.keyboard.press("Escape");
    return `按 N 并输入意见 → 新建 1 条标注，草稿已自动保存。「${feedback}」`;
  });
  await step("画面框选", async () => {
    const overlay = byId("overlay");
    await overlay.scrollIntoViewIfNeeded();
    const box = await overlay.boundingBox();
    if (!box) throw new Error("找不到可框选的画面");
    await page.mouse.move(box.x + box.width * 0.25, box.y + box.height * 0.5);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width * 0.7, box.y + box.height * 0.75, { steps: 8 });
    await page.mouse.up();
    await check(byId("shown-rect")).toBeVisible();
    await check(byId("annotation")).toHaveCount(1);
    return "在当前帧拖出一个框 → 画面显示框选，仍是同一条标注。";
  });
  await step("提交后", async () => {
    await byId("verdict-needs-revision").check();
    await byId("submit").click();
    await check(byId("submit-done")).toBeVisible({ timeout: 25_000 });
    await check(byId("submit-done").getByRole("heading")).toHaveText("已提交：需返修");
    await check(byId("delivery-state")).toHaveText("已送达", { timeout: 15_000 });
    const saved: ReviewRecord = JSON.parse(readFileSync(await byId("record-path").innerText(), "utf8"));
    record = `${saved.verdict}，${saved.annotations.length} 条标注`;
    expect(saved.registrationId).toBe(registration);
    expect(saved.verdict).toBe("needs-revision");
    expect(saved.annotations).toHaveLength(1);
    expect(saved.annotations[0].text).toBe(feedback);
    expect(saved.annotations[0].rect).toEqual({
      x: expect.any(Number), y: expect.any(Number), w: expect.any(Number), h: expect.any(Number),
    });
    await byId("submit-done").scrollIntoViewIfNeeded();
    return "选择「需返修」并提交 → 页面显示「已提交：需返修」和「已送达」，记录包含原意见与框选。";
  });
  await step("回首页", async () => {
    await page.goto(url);
    await check(byId("pending-empty")).toBeVisible();
    await check(byId("pending-item")).toHaveCount(0);
    return "回到首页 → 待审列表为空，已提交版本移出列表。";
  });
}

try {
  process.env.GIT_CONFIG_GLOBAL = "/dev/null";
  process.env.GIT_CONFIG_NOSYSTEM = "1";
  const repo = join(work, "checkout");
  const videoName = "审片走查样片.mp4";
  const video = makeVideo(work, videoName, { seconds: 5 });
  localCheckout(repo);
  const webDir = join(work, "dist");
  execFileSync("npm", ["run", "build", "--", "--outDir", webDir], { stdio: "inherit" });
  server = await startServer({
    stateDir: join(work, "state"), port: 0, webDir,
    commentOutlet: new FakeCommentOutlet(), filePicker: new FakeFilePicker(),
  });
  const { stdout } = await promisify(execFile)("npm", ["run", "register", "--", "--server", server.url,
    "--video", video, "--ticket", String(ticket), "--repo", repo,
    "--record-dir", join(repo, "episodes", "ep01", "reviews")], { encoding: "utf8" });
  const id = stdout.match(/^登记标识：(\S+)/m)?.[1];
  if (!id) throw new Error(`登记命令没有返回标识：${stdout}`);
  registration = id;
  stage = "启动无头浏览器和录屏";
  const viewport = { width: 1280, height: 900 };
  browser = await chromium.launch({
    headless: true,
    channel: process.env.YT_STUDIO_PLAYWRIGHT_CHANNEL || (process.platform === "darwin" ? "chromium" : undefined),
    args: ["--use-mock-keychain", "--autoplay-policy=no-user-gesture-required"],
    slowMo: 120,
  });
  context = await browser.newContext({ viewport, recordVideo: { dir: work } });
  page = await context.newPage();
  page.setDefaultTimeout(timeout);
  await walkthrough(page, server.url, videoName);
  ok = true;
} catch (error) {
  if (!steps.length) steps.push({ name: stage, ok: false, screenshot: null, detail: String(error) });
  console.error(error);
} finally {
  const cleanup: [string, () => Promise<void>][] = [
    ["保存录屏", async () => {
      await context?.close();
      if (!page) return;
      const video = page.video();
      if (!video) throw new Error("没有生成录屏");
      await video.saveAs(join(output, "walkthrough.webm"));
    }],
    ["关闭浏览器", async () => { await browser?.close(); }],
    ["关闭服务", async () => { await server?.close(); }],
  ];
  for (const [name, action] of cleanup) {
    try {
      await action();
    } catch (error) {
      ok = false;
      steps.push({ name, ok: false, screenshot: null, detail: String(error) });
      console.error(error);
    }
  }
  const report = [
    "# 审片工作台走查", "", `时间：${at}`, `结果：${ok ? "通过" : "不通过"}`,
    `登记标识：${registration}`, `记录文件读出：${record}`, "", "## 步骤", "",
    ...steps.map(({ name, ok, detail, screenshot }) => {
      console.log(`${name}：${ok ? "通过" : "不通过"}`);
      return `- ${name} → ${ok ? "通过" : "不通过"}${screenshot ? `（[${screenshot}](${screenshot})）` : ""}\n\n  ${detail.trim().replaceAll("\n", "\n  ")}\n`;
    }),
    "## 没有覆盖", "", "- 真实 `gh` 评论", "- 真实远端推送", "- macOS 文件选择对话框", "",
  ];
  writeFileSync(join(output, "summary.md"), report.join("\n"));
  writeFileSync(join(output, "summary.json"), JSON.stringify({
    feature: "review-desk", at, steps: steps.map(({ name, ok, screenshot }) => ({ name, ok, screenshot })), ok,
  }, null, 2) + "\n");
  process.exitCode = ok ? 0 : 1;
}
