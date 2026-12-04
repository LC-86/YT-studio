import { expect, test } from "@playwright/test";
import { join } from "node:path";
import { startServer, type RunningServer } from "../server/app.ts";
import { FakeFilePicker } from "../server/pickers.ts";
import { makeVideo, tempDir } from "../test/fixtures.ts";

let server: RunningServer;
let video: string;

test.beforeAll(async () => {
  const dir = tempDir();
  video = makeVideo(dir, "e2e.mp4", { fps: "25", seconds: 4 });
  const picker = new FakeFilePicker(); // 文件选择对话框用假的：绝不弹窗
  picker.next = video;
  server = await startServer({ stateDir: join(dir, "state"), port: 0, filePicker: picker });
});
test.afterAll(async () => {
  await server.close();
});

/** 浏览器真正呈现出来的帧号（取自 requestVideoFrameCallback 的 mediaTime）。 */
const presentedFrame = (page: import("@playwright/test").Page, fps: number) =>
  page.evaluate(
    (fps) =>
      new Promise<number>((resolve) => {
        const v = document.querySelector("video")!;
        (v as any).requestVideoFrameCallback((_now: number, meta: { mediaTime: number }) => resolve(Math.round(meta.mediaTime * fps)));
        // 触发一次重绘，保证回调一定会来
        v.currentTime = v.currentTime;
      }),
    fps,
  );

test("逐帧前进 10 次，帧号正好增加 10，且与浏览器呈现的画面帧一致", async ({ page }) => {
  await page.goto(server.url);
  await page.getByTestId("path-input").fill(video);
  await page.getByTestId("path-input").press("Enter");
  await expect(page.getByTestId("frame")).toHaveText("0");
  await expect(page.getByTestId("fps")).toContainText("25 fps");

  const start = Number(await page.getByTestId("frame").innerText());
  for (let i = 0; i < 10; i++) await page.keyboard.press("ArrowRight");
  await expect(page.getByTestId("frame")).toHaveText(String(start + 10));
  // 等 seek 完成后，画面真实停在第 10 帧，秒与帧号按帧率一致
  await expect.poll(() => page.evaluate(() => (document.querySelector("video") as HTMLVideoElement).seeking)).toBe(false);
  expect(await presentedFrame(page, 25)).toBe(start + 10);
  await expect(page.getByTestId("seconds")).toHaveText("0.400");

  // 后退也精确
  for (let i = 0; i < 4; i++) await page.keyboard.press("ArrowLeft");
  await expect(page.getByTestId("frame")).toHaveText("6");
  await expect(page.getByTestId("seconds")).toHaveText("0.240");
});

test("空格播放暂停，速度可选 0.5–2，选文件按钮可用", async ({ page }) => {
  await page.goto(server.url);
  await page.getByTestId("pick-file").click();
  await expect(page.getByTestId("frame")).toHaveText("0");
  await page.getByTestId("speed").selectOption("2");
  expect(await page.evaluate(() => (document.querySelector("video") as HTMLVideoElement).playbackRate)).toBe(2);
  await page.keyboard.press("Space");
  await expect.poll(() => page.evaluate(() => !(document.querySelector("video") as HTMLVideoElement).paused)).toBe(true);
  await page.keyboard.press("Space");
  await expect.poll(() => page.evaluate(() => (document.querySelector("video") as HTMLVideoElement).paused)).toBe(true);
});

test("不是 H.264 + AAC 的视频，界面给出原因", async ({ page }) => {
  const bad = makeVideo(tempDir(), "bad.mp4", { vcodec: "mpeg4" });
  await page.goto(server.url);
  await page.getByTestId("path-input").fill(bad);
  await page.getByTestId("path-input").press("Enter");
  await expect(page.getByTestId("error")).toContainText("mpeg4");
  await expect(page.getByTestId("error")).toContainText("H.264");
  await expect(page.getByTestId("video")).toHaveCount(0);
});

// 真实样片检查：只在设置了 REVIEW_DESK_SAMPLE（容器内的样片路径）时运行，样片不进仓库。
test("真实样片能播放、逐帧前进，并显示校验值", async ({ page }) => {
  const sample = process.env.REVIEW_DESK_SAMPLE;
  test.skip(!sample, "未设置 REVIEW_DESK_SAMPLE");
  await page.goto(server.url);
  await page.getByTestId("path-input").fill(sample!);
  await page.getByTestId("path-input").press("Enter");
  await expect(page.getByTestId("sha256")).toHaveText(/^[0-9a-f]{64}$/);
  console.log("sha256", await page.getByTestId("sha256").innerText());
  console.log("fps", await page.getByTestId("fps").innerText(), "duration", await page.getByTestId("duration").innerText());
  await expect.poll(() => page.evaluate(() => (document.querySelector("video") as HTMLVideoElement).readyState)).toBeGreaterThanOrEqual(3);
  for (let i = 0; i < 10; i++) await page.keyboard.press("ArrowRight");
  await expect(page.getByTestId("frame")).toHaveText("10");
  await page.keyboard.press("Space");
  await expect.poll(() => page.evaluate(() => (document.querySelector("video") as HTMLVideoElement).currentTime)).toBeGreaterThan(1);
  await page.keyboard.press("Space");
  const t = await page.evaluate(() => {
    const v = document.querySelector("video") as HTMLVideoElement;
    return { t: v.currentTime, muted: v.muted, hasAudio: (v as any).webkitAudioDecodedByteCount, err: v.error?.code ?? null };
  });
  console.log("playback", JSON.stringify(t));
  expect(t.err).toBeNull();
});
