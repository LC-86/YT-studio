import { expect, test, type Page } from "@playwright/test";
import { copyFileSync, existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import { startServer, type RunningServer } from "../server/app.ts";
import { FakeFilePicker } from "../server/pickers.ts";
import { makeVideo, tempDir } from "../test/fixtures.ts";

const dir = tempDir();
const video = makeVideo(dir, "sub.mp4", { fps: "25", seconds: 4 }); // 100 帧
let server: RunningServer;
let stateDir = "";

test.beforeEach(async () => {
  stateDir = join(dir, `state-${Math.random().toString(36).slice(2)}`);
  const picker = new FakeFilePicker(); // 文件选择对话框用假的：绝不弹窗
  picker.next = video;
  server = await startServer({ stateDir, port: 0, filePicker: picker });
});
test.afterEach(async () => {
  await server.close();
});

const openVideo = async (page: Page, file = video) => {
  await page.goto(server.url);
  await page.getByTestId("path-input").fill(file);
  await page.getByTestId("path-input").press("Enter");
  await expect(page.getByTestId("frame")).toHaveText("0");
};
/** 在当前帧新建一条标注并写上文字（可选改去向）。 */
const annotate = async (page: Page, count: number, text: string, destination?: string) => {
  await page.keyboard.press("n");
  await expect(page.getByTestId("annotation")).toHaveCount(count);
  await expect(page.getByTestId("annotation-text").last()).toBeFocused();
  await page.getByTestId("annotation-text").last().fill(text);
  if (destination) await page.getByTestId("destination").last().selectOption(destination);
  await page.keyboard.press("Escape");
};
const forward = async (page: Page, n: number) => {
  for (let i = 0; i < n; i++) await page.keyboard.press("ArrowRight");
};

test("没选结论不能提交；有本期修改时“通过”不可选；改成频道规则建议后可选", async ({ page }) => {
  await openVideo(page);
  await expect(page.getByTestId("submit")).toBeDisabled();
  await annotate(page, 1, "字幕太小");
  await expect(page.getByTestId("verdict-approved")).toBeDisabled();
  await expect(page.getByTestId("approve-blocked")).toContainText("1 条");
  await expect(page.getByTestId("submit")).toBeDisabled();
  await page.getByTestId("destination").selectOption("channel-rule");
  await expect(page.getByTestId("verdict-approved")).toBeEnabled();
  await page.getByTestId("verdict-approved").check();
  await expect(page.getByTestId("submit")).toBeEnabled();
  // 再出现一条本期修改：已选的“通过”作废
  await forward(page, 5);
  await annotate(page, 2, "再来一条");
  await expect(page.getByTestId("verdict-approved")).toBeDisabled();
  await expect(page.getByTestId("verdict-approved")).not.toBeChecked();
  await expect(page.getByTestId("submit")).toBeDisabled();
});

test("标注文字为空：提交被拒，界面指出是哪一条", async ({ page }) => {
  await openVideo(page);
  await forward(page, 12);
  await page.keyboard.press("n");
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await page.keyboard.press("Escape");
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-error")).toContainText("没有写文字");
  await expect(page.getByTestId("submit-error")).toContainText("帧 12");
  await expect(page.getByTestId("submit-done")).toHaveCount(0);
  expect(readdirSync(dirname(video)).some((f) => f.startsWith("review-sub") || f.startsWith("review-"))).toBe(false);
});

test("提交成功：显示记录完整路径；意见只读；可再提交第二份，第一份不变", async ({ page }) => {
  await openVideo(page);
  await forward(page, 10);
  await annotate(page, 1, "第一条");
  await forward(page, 10);
  await annotate(page, 2, "第二条", "channel-rule");
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  const recordPath = await page.getByTestId("record-path").innerText();
  expect(dirname(recordPath)).toBe(dirname(video)); // 按路径打开：记录在视频旁边
  expect(existsSync(recordPath)).toBe(true);
  const first = readFileSync(recordPath, "utf8");
  const record = JSON.parse(first);
  expect(record.verdict).toBe("needs-revision");
  for (const a of record.annotations) expect(existsSync(join(dirname(recordPath), a.screenshot))).toBe(true);

  // 只读：文字框、去向、删除、设终点都不可用；N 键不新建
  await expect(page.getByTestId("annotation-text").first()).toHaveAttribute("readonly", "");
  await expect(page.getByTestId("destination").first()).toBeDisabled();
  await expect(page.getByTestId("delete")).toHaveCount(0);
  await expect(page.getByTestId("set-end")).toHaveCount(0);
  await expect(page.getByTestId("new-annotation")).toBeDisabled();
  await page.keyboard.press("n");
  await expect(page.getByTestId("annotation")).toHaveCount(2);

  // 对同一版本再提交一份
  await page.getByTestId("start-another").click();
  await expect(page.getByTestId("annotation")).toHaveCount(0);
  await expect(page.getByTestId("submit-panel")).toBeVisible();
  await page.getByTestId("verdict-approved").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  const second = await page.getByTestId("record-path").innerText();
  expect(second).not.toBe(recordPath);
  expect(readFileSync(recordPath, "utf8")).toBe(first);
});

// 随机失败（当时用“经上传打开的视频”复现）的根因（产品问题）：打开视频时网页读草稿（GET）和主编按 N 新建标注（POST）是两个独立请求，
// GET 的回应如果晚于 POST 的回应到达，就会用“新建之前的空草稿”盖掉刚建好的标注。这里把 GET 的回应人为拖慢来稳定复现这个顺序。
test("打开视频后立刻按 N：慢到的草稿读取不会盖掉刚新建的标注", async ({ page }) => {
  await page.route("**/api/videos/*/draft", async (route) => {
    if (route.request().method() !== "GET") return route.continue();
    const response = await route.fetch(); // 服务端立刻读出（此时还没有标注），回应在路上慢慢到
    await new Promise((r) => setTimeout(r, 1500));
    await route.fulfill({ response });
  });
  await page.goto(server.url);
  const draftLoaded = page.waitForResponse((r) => r.request().method() === "GET" && r.url().endsWith("/draft"));
  await page.getByTestId("pick-file").click();
  await expect(page.getByTestId("frame")).toHaveText("0");
  await page.keyboard.press("n");
  await draftLoaded; // 草稿读取的回应已经到了
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("annotation-text").last()).toBeFocused();
});

test("点“选择本机 MP4”选好文件后：记录存在视频旁边，状态目录里没有 uploads 和 records", async ({ page }) => {
  await page.goto(server.url);
  await page.getByTestId("pick-file").click();
  await expect(page.getByTestId("frame")).toHaveText("0");
  await annotate(page, 1, "选文件打开的版本");
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  const recordPath = await page.getByTestId("record-path").innerText();
  expect(dirname(recordPath)).toBe(dirname(video));
  expect(statSync(recordPath).isFile()).toBe(true);
  expect(existsSync(join(stateDir, "uploads"))).toBe(false);
  expect(existsSync(join(stateDir, "records"))).toBe(false);
});

// 真实样片从选片到拿到记录：只在设置了 REVIEW_DESK_SAMPLE 时运行（样片先复制到仓库外的临时目录）。
test("v11 样片：选片、标注、选结论、提交、拿到记录和截图", async ({ page }) => {
  const sample = process.env.REVIEW_DESK_SAMPLE;
  test.skip(!sample, "未设置 REVIEW_DESK_SAMPLE");
  const copy = join(dir, basename(sample!));
  copyFileSync(sample!, copy);
  await openVideo(page, copy);
  await expect.poll(() => page.evaluate(() => (document.querySelector("video") as HTMLVideoElement).readyState)).toBeGreaterThanOrEqual(3);
  await page.keyboard.press("Space");
  await expect.poll(() => page.evaluate(() => (document.querySelector("video") as HTMLVideoElement).currentTime)).toBeGreaterThan(2);
  await annotate(page, 1, "样片：这里字幕遮住了图");
  await forward(page, 30);
  const box = (await page.getByTestId("overlay").boundingBox())!;
  await page.mouse.move(box.x + box.width * 0.3, box.y + box.height * 0.3);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.45, box.y + box.height * 0.4, { steps: 3 });
  await page.mouse.move(box.x + box.width * 0.6, box.y + box.height * 0.5, { steps: 3 });
  await page.mouse.up();
  await expect(page.getByTestId("annotation")).toHaveCount(2);
  await expect(page.getByTestId("annotation-text").last()).toBeFocused();
  await page.getByTestId("annotation-text").last().fill("样片：建议以后统一这类图的配色");
  await page.getByTestId("destination").last().selectOption("channel-rule");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("verdict-approved")).toBeDisabled();
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  // 真实样片提交要对 60 帧每秒的 1080p 视频逐条截图；整套并行重复跑时 ffmpeg 争抢 CPU，默认的 5 秒不够
  await expect(page.getByTestId("submit-done")).toBeVisible({ timeout: 30_000 });
  const recordPath = await page.getByTestId("record-path").innerText();
  expect(dirname(recordPath)).toBe(dir);
  const record = JSON.parse(readFileSync(recordPath, "utf8"));
  console.log("sample record", JSON.stringify(record, null, 2));
  expect(record.annotations).toHaveLength(2);
  expect(record.annotations[1].rect).not.toBeNull();
  for (const a of record.annotations) expect(statSync(join(dir, a.screenshot)).size).toBeGreaterThan(1000);
  await expect(page.getByTestId("screenshot-errors")).toHaveCount(0);
});
