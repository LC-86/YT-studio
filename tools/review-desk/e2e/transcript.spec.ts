import { expect, test, type Page } from "@playwright/test";
import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { startServer, type RunningServer } from "../server/app.ts";
import { makeVideo, tempDir } from "../test/fixtures.ts";

const dir = tempDir();
const video = makeVideo(dir, "tr.mp4", { fps: "25", seconds: 4 }); // 100 帧
const good = join(dir, "good.words.json");
writeFileSync(
  good,
  JSON.stringify({
    words: [
      { text: "Hello", start: 0.4, end: 0.8 },
      { text: "there.", start: 0.8, end: 1.2 },
      { text: "Second", start: 2.0, end: 2.4 },
      { text: "one!", start: 2.6, end: 3.0 },
    ],
  }),
);
const broken = join(dir, "broken.words.json");
writeFileSync(broken, "{oops");
let server: RunningServer;

test.beforeEach(async () => {
  server = await startServer({ stateDir: join(dir, `state-${Math.random().toString(36).slice(2)}`), port: 0 });
});
test.afterEach(async () => {
  await server.close();
});

const openVideo = async (page: Page, file: string, transcript?: string) => {
  await page.goto(server.url);
  if (transcript) await page.getByTestId("transcript-input").fill(transcript);
  await page.getByTestId("path-input").fill(file);
  await page.getByTestId("path-input").press("Enter");
  await expect(page.getByTestId("frame")).toHaveText("0");
};
const forward = async (page: Page, n: number) => {
  for (let i = 0; i < n; i++) await page.keyboard.press("ArrowRight");
};

test("指定了时间表：视频旁显示当前句子，播放和逐帧时随之更新；句间为空", async ({ page }) => {
  await openVideo(page, video, good);
  await expect(page.getByTestId("sentence-box")).toBeVisible();
  await expect(page.getByTestId("sentence")).toHaveText(""); // 帧 0：还没开口
  await forward(page, 15);
  await expect(page.getByTestId("sentence")).toHaveText("Hello there.");
  await forward(page, 15); // 帧 30（1.2 秒）：第一句已结束
  await expect(page.getByTestId("sentence")).toHaveText("");
  await forward(page, 31); // 帧 61：第二句的句中停顿，仍显示第二句
  await expect(page.getByTestId("sentence")).toHaveText("Second one!");

  // 播放：从头播，句子在播放中出现
  await openVideo(page, video, good);
  await page.keyboard.press("Space");
  await expect(page.getByTestId("sentence")).toHaveText("Hello there.");
});

test("在句子里按 N 新建标注：标注里记下这句，句子由服务端填，刷新后仍在", async ({ page }) => {
  await openVideo(page, video, good);
  await forward(page, 15);
  await page.keyboard.press("n");
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("annotation-sentence")).toHaveText("口播：Hello there.");
  const sha = await page.getByTestId("sha256").innerText();
  const draft = await (await fetch(`${server.url}/api/videos/${sha}/draft`)).json();
  expect(draft.annotations[0].spokenSentence).toBe("Hello there.");
});

test("没有指定时间表：这一栏不显示，标注照常，句子为空", async ({ page }) => {
  await openVideo(page, video);
  await expect(page.getByTestId("sentence-box")).toHaveCount(0);
  await expect(page.getByTestId("transcript-error")).toHaveCount(0);
  await forward(page, 15);
  await page.keyboard.press("n");
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("annotation-sentence")).toHaveCount(0);
});

test("时间表坏掉或不存在：界面给出提示，按没有时间表处理，播放和标注不受影响", async ({ page }) => {
  for (const file of [broken, join(dir, "missing.json")]) {
    await openVideo(page, video, file);
    await expect(page.getByTestId("transcript-error")).toBeVisible();
    await expect(page.getByTestId("transcript-error")).toContainText(file === broken ? "无法解析" : "不存在");
    await expect(page.getByTestId("sentence-box")).toHaveCount(0);
    await forward(page, 3);
    await expect(page.getByTestId("frame")).toHaveText("3");
    await page.keyboard.press("n");
    await expect(page.getByTestId("annotation")).toHaveCount(1);
    await expect(page.getByTestId("annotation-sentence")).toHaveCount(0);
    await page.getByTestId("delete").click();
    await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存"); // 删除确认落盘后再离开页面，否则慢的机器上删除请求会被导航掐掉
  }
});

test("C15：重开同一视频换时间表，显示的句子和之后标注记下的句子都用这一次的；不指定就没有", async ({ page }) => {
  const other = join(dir, "other.words.json");
  writeFileSync(other, JSON.stringify({ words: [{ text: "NEW", start: 0.4, end: 0.8 }, { text: "PHRASE.", start: 0.8, end: 1.2 }] }));
  await openVideo(page, video, good);
  await forward(page, 15);
  await expect(page.getByTestId("sentence")).toHaveText("Hello there.");
  // 重开同一个视频，换了时间表
  await openVideo(page, video, other);
  await forward(page, 15);
  await expect(page.getByTestId("sentence")).toHaveText("NEW PHRASE.");
  await page.keyboard.press("n");
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("annotation-sentence")).toHaveText("口播：NEW PHRASE.");
  const sha = await page.getByTestId("sha256").innerText();
  expect((await (await fetch(`${server.url}/api/videos/${sha}/draft`)).json()).annotations[0].spokenSentence).toBe("NEW PHRASE."); // 显示的和记录的一致
  // 这次不指定：没有时间表，不沿用上次的路径
  await openVideo(page, video);
  await expect(page.getByTestId("sentence-box")).toHaveCount(0);
});

// 真实样片检查：样片和它的时间表不进仓库，由环境变量给出（容器内路径）。
test("v11 样片 + 样例时间表：播放时显示整句，按 N 记下句子", async ({ page }) => {
  const sample = process.env.REVIEW_DESK_SAMPLE;
  const words = process.env.REVIEW_DESK_SAMPLE_TRANSCRIPT;
  test.skip(!sample || !words, "未设置 REVIEW_DESK_SAMPLE / REVIEW_DESK_SAMPLE_TRANSCRIPT");
  await openVideo(page, sample!, words);
  await page.keyboard.press("Space");
  await expect(page.getByTestId("sentence")).toHaveText(/^This native Mac app took ten seconds to build — no Xcode, no hosting, and no monthly SaaS fee\.$/);
  await page.keyboard.press("n");
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("annotation-sentence")).toContainText("This native Mac app took ten seconds");
});
