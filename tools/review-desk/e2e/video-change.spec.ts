import { expect, test, type Page } from "@playwright/test";
import { copyFileSync, mkdirSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { startServer, type RunningServer } from "../server/app.ts";
import { makeVideo, tempDir } from "../test/fixtures.ts";

// C6：视频文件在审片期间被覆盖（重新渲染到同一路径），界面要明确提示，提交要被拒，绝不以旧校验值记录新内容。
const dir = tempDir();
const original = makeVideo(dir, "orig.mp4", { fps: "25", seconds: 4 });
const replacement = makeVideo(dir, "repl.mp4", { fps: "25", seconds: 3 });
let server: RunningServer;
let video = "";

test.beforeEach(async () => {
  const n = Math.random().toString(36).slice(2);
  mkdirSync(join(dir, `v-${n}`), { recursive: true });
  video = join(dir, `v-${n}`, "成片.mp4");
  copyFileSync(original, video);
  server = await startServer({ stateDir: join(dir, `state-${n}`), port: 0 });
});
test.afterEach(async () => {
  await server.close();
});

const openVideo = async (page: Page) => {
  await page.goto(server.url);
  await page.getByTestId("path-input").fill(video);
  await page.getByTestId("path-input").press("Enter");
  await expect(page.getByTestId("frame")).toHaveText("0");
};

test("文件被覆盖后：重新取流提示“文件已变化，请重新打开”；提交被拒，没有记录；重新打开后是新版本", async ({ page }) => {
  await openVideo(page);
  await page.keyboard.press("n");
  await expect(page.getByTestId("annotation-text").last()).toBeFocused();
  await page.getByTestId("annotation-text").last().fill("字幕太小");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  const sha = await page.getByTestId("sha256").innerText();

  copyFileSync(replacement, video); // 重新渲染覆盖了同一路径
  // 让播放器重新取流（浏览器可能已缓存）
  await page.evaluate(() => {
    const v = document.querySelector("video") as HTMLVideoElement;
    v.src = `${v.src.split("?")[0]}?again=1`;
    v.load();
  });
  await expect(page.getByTestId("video-error")).toContainText("文件已变化");
  await expect(page.getByTestId("video-error")).toContainText("重新打开");

  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-error")).toContainText("文件已变化");
  await expect(page.getByTestId("submit-done")).toHaveCount(0);
  expect(readdirSync(dirname(video)).filter((f) => f.startsWith("review-"))).toEqual([]);

  await openVideo(page); // 重新打开：现在是新内容
  expect(await page.getByTestId("sha256").innerText()).not.toBe(sha);
  await expect(page.getByTestId("video-error")).toHaveCount(0);
  await expect(page.getByTestId("duration")).toContainText("75 帧");
});
