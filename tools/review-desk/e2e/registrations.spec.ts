import { expect, test, type Page } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { startServer, type RunningServer } from "../server/app.ts";
import { makeVideo, tempDir } from "../test/fixtures.ts";

const dir = tempDir();
const source = makeVideo(dir, "source.mp4", { fps: "25", seconds: 4 }); // 100 帧
let server: RunningServer;
let stateDir = "";
let repo = "";
let videoDir = "";
let video = "";
let recordDir = "";

test.beforeEach(async () => {
  const n = Math.random().toString(36).slice(2);
  stateDir = join(dir, `state-${n}`);
  repo = join(dir, `repo-${n}`);
  videoDir = join(dir, `video-${n}`);
  mkdirSync(repo, { recursive: true });
  mkdirSync(videoDir, { recursive: true });
  execFileSync("git", ["init", "-q"], { cwd: repo });
  video = join(videoDir, "成片.mp4");
  copyFileSync(source, video);
  recordDir = join(repo, "episodes", "ep01", "reviews");
  server = await startServer({ stateDir, port: 0 });
});
test.afterEach(async () => {
  await server.close();
});

const register = (ticket: number, over: Record<string, unknown> = {}) =>
  fetch(server.url + "/api/registrations", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ videoPath: video, ticket, recordDir, repoPath: repo, ...over }),
  });

const annotate = async (page: Page, text: string) => {
  await page.keyboard.press("n");
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("annotation-text").last()).toBeFocused();
  await page.getByTestId("annotation-text").last().fill(text);
  await page.keyboard.press("Escape");
};

test("首页待审列表：没有登记时有提示；登记后出现并显示验收票号；手动选片入口仍在", async ({ page }) => {
  await page.goto(server.url);
  await expect(page.getByTestId("pending-empty")).toBeVisible();
  await expect(page.getByTestId("path-input")).toBeVisible();
  expect((await register(19)).status).toBe(201);
  await page.goto(server.url);
  await expect(page.getByTestId("pending-item")).toHaveCount(1);
  await expect(page.getByTestId("pending-ticket")).toHaveText("验收票 #19");
  await expect(page.getByTestId("path-input")).toBeVisible();
  await expect(page.getByTestId("pick-file")).toHaveCount(1);
});

test("声音面板可以解码试听，收起后画审帧位置不变", async ({ page }) => {
  const audioCompareHtmlPath = join(videoDir, "compare.html");
  mkdirSync(join(videoDir, "clips"));
  execFileSync("ffmpeg", ["-v", "error", "-i", video, "-vn", "-t", "2", join(videoDir, "clips/one.wav")]);
  writeFileSync(audioCompareHtmlPath, '<audio controls muted src="clips/one.wav"></audio>');
  expect((await register(19, { audioCompareHtmlPath })).status).toBe(201);
  await page.goto(server.url);
  await page.getByTestId("pending-open").click();
  await expect(page.getByTestId("frame")).toHaveText("0");
  await page.keyboard.press("ArrowRight");
  await expect(page.getByTestId("frame")).toHaveText("1");
  await page.getByRole("button", { name: "声音对比页" }).click();
  const audio = page.frameLocator('iframe[title="声音对比页"]').locator("audio");
  await audio.evaluate((el: HTMLAudioElement) => el.play());
  await expect.poll(() => audio.evaluate((el: HTMLAudioElement) => el.currentTime)).toBeGreaterThan(0);
  await page.getByRole("button", { name: "收起声音对比页" }).click();
  await expect(page.locator("iframe")).toHaveCount(0);
  await expect(page.getByTestId("frame")).toHaveText("1");
});

test("从列表进入审片，提交后记录在登记的记录目录且带票号，该版本从列表消失", async ({ page }) => {
  await register(19);
  await page.goto(server.url);
  await page.getByTestId("pending-open").click();
  await expect(page.getByTestId("frame")).toHaveText("0");
  await expect(page.getByTestId("current-ticket")).toContainText("#19");
  // 播放控制与手动选片相同：逐帧前进 10 次，帧号增加 10
  for (let i = 0; i < 10; i++) await page.keyboard.press("ArrowRight");
  await expect(page.getByTestId("frame")).toHaveText("10");
  await annotate(page, "从列表进入写的");
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  const recordPath = await page.getByTestId("record-path").innerText();
  expect(dirname(recordPath)).toBe(recordDir);
  const record = JSON.parse(readFileSync(recordPath, "utf8"));
  expect(record.ticket).toBe(19);
  expect(readdirSync(recordDir)).toEqual([`review-${record.sha256.slice(0, 12)}-${record.id}.json`]);
  expect(existsSync(join(stateDir, "screenshots", record.id, record.annotations[0].screenshot))).toBe(true);
  // 提交后不再显示为待审（当前页和重新打开首页都是）
  await expect(page.getByTestId("pending-item")).toHaveCount(0);
  await page.goto(server.url);
  await expect(page.getByTestId("pending-empty")).toBeVisible();
});

test("服务重启后待审列表还在，仍可从列表进入", async ({ page }) => {
  await register(19);
  await server.close();
  server = await startServer({ stateDir, port: 0 });
  await page.goto(server.url);
  await expect(page.getByTestId("pending-ticket")).toHaveText("验收票 #19");
  await page.getByTestId("pending-open").click();
  await expect(page.getByTestId("frame")).toHaveText("0");
});

test("手动选片：记录仍在视频旁边，不带验收票号，不影响待审列表", async ({ page }) => {
  await register(19);
  await page.goto(server.url);
  await page.getByTestId("path-input").fill(video);
  await page.getByTestId("path-input").press("Enter");
  await expect(page.getByTestId("frame")).toHaveText("0");
  await expect(page.getByTestId("current-ticket")).toHaveCount(0);
  await annotate(page, "手动选片");
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  const recordPath = await page.getByTestId("record-path").innerText();
  expect(dirname(recordPath)).toBe(videoDir);
  expect(JSON.parse(readFileSync(recordPath, "utf8"))).not.toHaveProperty("ticket");
  await expect(page.getByTestId("pending-item")).toHaveCount(1);
});
