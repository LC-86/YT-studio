import { expect, test, type Page } from "@playwright/test";
import { join } from "node:path";
import { startServer, type RunningServer } from "../server/app.ts";
import { makeVideo, tempDir } from "../test/fixtures.ts";

const dir = tempDir();
const stateDir = join(dir, "state");
const video = makeVideo(dir, "ann.mp4", { fps: "25", seconds: 4 }); // 100 帧，320×180
let server: RunningServer;
let currentState = stateDir;

test.beforeEach(async () => {
  currentState = join(dir, `state-${Math.random().toString(36).slice(2)}`);
  server = await startServer({ stateDir: currentState, port: 0 });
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
/** 等新建的标注出现、光标进了它的文字框（创建是异步的），再返回。 */
const waitCreated = async (page: Page, count: number) => {
  await expect(page.getByTestId("annotation")).toHaveCount(count);
  await expect(page.getByTestId("annotation-text").last()).toBeFocused();
};
const paused = (page: Page) => page.evaluate(() => (document.querySelector("video") as HTMLVideoElement).paused);
const draftOf = async (page: Page) => {
  const sha = await page.getByTestId("sha256").innerText();
  return (await (await fetch(`${server.url}/api/videos/${sha}/draft`)).json()).annotations as any[];
};
const dragOnStage = async (page: Page, from: [number, number], to: [number, number]) => {
  const box = (await page.getByTestId("overlay").boundingBox())!;
  await page.mouse.move(box.x + box.width * from[0], box.y + box.height * from[1]);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * ((from[0] + to[0]) / 2), box.y + box.height * ((from[1] + to[1]) / 2), { steps: 3 });
  await page.mouse.move(box.x + box.width * to[0], box.y + box.height * to[1], { steps: 3 });
  await page.mouse.up();
};

test("播放中按 N：视频暂停，在当前帧新建标注，光标进入文字框，默认本期修改", async ({ page }) => {
  await openVideo(page);
  await page.keyboard.press("Space");
  await expect.poll(() => page.evaluate(() => (document.querySelector("video") as HTMLVideoElement).currentTime)).toBeGreaterThan(0.3);
  await page.keyboard.press("n");
  await expect.poll(() => paused(page)).toBe(true);
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("annotation-text")).toBeFocused();
  await expect(page.getByTestId("destination")).toHaveValue("this-episode");
  // 标注帧号 = 暂停后界面显示的帧号
  const shown = Number(await page.getByTestId("frame").innerText());
  await page.getByTestId("annotation-text").fill("这里字幕太小");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  const [a] = await draftOf(page);
  expect(a.startFrame).toBe(shown);
  expect(a.text).toBe("这里字幕太小");
  // 在文字框里敲 n/空格是打字，不触发快捷键；Esc 后快捷键恢复
  await page.getByTestId("annotation-text").pressSequentially(" n e");
  expect(await draftOf(page)).toHaveLength(1);
  await page.keyboard.press("Escape");
  await page.keyboard.press("ArrowRight");
  await expect(page.getByTestId("frame")).toHaveText(String(shown + 1));
});

test("画框：坐标按画面宽高的比例保存；不画框的标注同样保存", async ({ page }) => {
  await openVideo(page);
  for (let i = 0; i < 20; i++) await page.keyboard.press("ArrowRight");
  await dragOnStage(page, [0.25, 0.5], [0.75, 0.75]);
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("shown-rect")).toHaveCount(1);
  let [a] = await draftOf(page);
  expect(a.startFrame).toBe(20);
  expect(a.rect.x).toBeCloseTo(0.25, 1);
  expect(a.rect.y).toBeCloseTo(0.5, 1);
  expect(a.rect.w).toBeCloseTo(0.5, 1);
  expect(a.rect.h).toBeCloseTo(0.25, 1);
  // 同一帧上再拖一次：改选中这条的框，不新增
  await dragOnStage(page, [0.1, 0.1], [0.3, 0.2]);
  await expect.poll(async () => (await draftOf(page))[0].rect.x).toBeLessThan(0.15);
  expect(await draftOf(page)).toHaveLength(1);
  // 单击画面只是播放/暂停，不会新建标注
  await page.getByTestId("overlay").click({ position: { x: 30, y: 30 } });
  await expect.poll(() => paused(page)).toBe(false);
  await page.keyboard.press("Space");
  await expect.poll(() => paused(page)).toBe(true);
  expect(await draftOf(page)).toHaveLength(1);
  // 不画框
  await page.getByTestId("new-annotation").click();
  await expect(page.getByTestId("annotation")).toHaveCount(2);
  await expect.poll(async () => (await draftOf(page)).filter((x) => x.rect === null).length).toBe(1);
});

test("时间段：E 把当前帧设为终点；去向可改；时间轴点击标记跳到起点并显示框选", async ({ page }) => {
  await openVideo(page);
  for (let i = 0; i < 10; i++) await page.keyboard.press("ArrowRight");
  await dragOnStage(page, [0.2, 0.2], [0.6, 0.6]);
  await waitCreated(page, 1);
  await page.keyboard.press("Escape");
  for (let i = 0; i < 30; i++) await page.keyboard.press("ArrowRight");
  await expect(page.getByTestId("frame")).toHaveText("40");
  await page.keyboard.press("e");
  await expect.poll(async () => (await draftOf(page))[0].endFrame).toBe(40);
  await page.getByTestId("destination").selectOption("channel-rule");
  await expect.poll(async () => (await draftOf(page))[0].destination).toBe("channel-rule");
  // 第二条：时间点，后面
  for (let i = 0; i < 20; i++) await page.keyboard.press("ArrowRight");
  await page.keyboard.press("n");
  await waitCreated(page, 2);
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("marker")).toHaveCount(2);
  await expect(page.getByTestId("shown-rect")).toHaveCount(0); // 第 60 帧没有框
  // 点第一个标记：跳到第 10 帧，框选出现
  await page.getByTestId("marker").first().click();
  await expect(page.getByTestId("frame")).toHaveText("10");
  await expect(page.getByTestId("shown-rect")).toHaveCount(1);
  // 点第二个标记
  await page.getByTestId("marker").nth(1).click();
  await expect(page.getByTestId("frame")).toHaveText("60");
  // 点击标记后空格仍然控制播放
  await page.keyboard.press("Space");
  await expect.poll(() => paused(page)).toBe(false);
  await page.keyboard.press("Space");
  // 点时间轴空白处按位置跳转
  const box = (await page.getByTestId("timeline").boundingBox())!;
  await page.mouse.click(box.x + box.width * 0.9, box.y + 3);
  await expect.poll(async () => Number(await page.getByTestId("frame").innerText())).toBeGreaterThanOrEqual(88);
});

test("删除标注；3 条标注在关闭浏览器、重启服务后原样还在", async ({ page, browser }) => {
  await openVideo(page);
  for (let i = 0; i < 5; i++) await page.keyboard.press("ArrowRight");
  await page.keyboard.press("n");
  await waitCreated(page, 1);
  await page.getByTestId("annotation-text").fill("第一条");
  await page.keyboard.press("Escape");
  for (let i = 0; i < 20; i++) await page.keyboard.press("ArrowRight");
  await dragOnStage(page, [0.1, 0.2], [0.4, 0.5]);
  await waitCreated(page, 2);
  await page.getByTestId("annotation-text").last().fill("第二条带框");
  await page.getByTestId("destination").last().selectOption("channel-rule");
  await page.keyboard.press("Escape");
  for (let i = 0; i < 20; i++) await page.keyboard.press("ArrowRight");
  await page.keyboard.press("n");
  await waitCreated(page, 3);
  await page.getByTestId("annotation-text").last().fill("第三条，马上删");
  await page.keyboard.press("Escape");
  await page.getByTestId("annotation").last().getByTestId("delete").click();
  await expect(page.getByTestId("annotation")).toHaveCount(2);
  await page.keyboard.press("n");
  await waitCreated(page, 3);
  await page.getByTestId("annotation-text").last().fill("第三条");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  const before = await draftOf(page);
  expect(before).toHaveLength(3);

  // 关浏览器、重启服务（同一个状态目录）
  await page.context().close();
  await server.close();
  const reopened = await browser.newContext();
  const page2 = await reopened.newPage();
  server = await startServer({ stateDir: currentState, port: 0 });
  await openVideo(page2);
  await expect(page2.getByTestId("annotation")).toHaveCount(3);
  expect(await draftOf(page2)).toEqual(before);
  await expect(page2.getByTestId("marker")).toHaveCount(3);
  await reopened.close();
});

// 真实样片走一遍：只在设置了 REVIEW_DESK_SAMPLE 时运行。
test("v11 样片：新建、画框、时间段、时间轴跳转、重启后还在", async ({ page }) => {
  const sample = process.env.REVIEW_DESK_SAMPLE;
  test.skip(!sample, "未设置 REVIEW_DESK_SAMPLE");
  await openVideo(page, sample!);
  await expect.poll(() => page.evaluate(() => (document.querySelector("video") as HTMLVideoElement).readyState)).toBeGreaterThanOrEqual(3);
  await page.keyboard.press("Space");
  await expect.poll(() => page.evaluate(() => (document.querySelector("video") as HTMLVideoElement).currentTime)).toBeGreaterThan(2);
  await page.keyboard.press("n");
  await expect.poll(() => paused(page)).toBe(true);
  await waitCreated(page, 1);
  await page.getByTestId("annotation-text").fill("样片：第一条");
  await page.keyboard.press("Escape");
  await page.keyboard.press("ArrowRight");
  await dragOnStage(page, [0.3, 0.3], [0.6, 0.5]);
  await waitCreated(page, 2);
  await page.getByTestId("annotation-text").last().fill("样片：带框");
  await page.keyboard.press("Escape");
  for (let i = 0; i < 25; i++) await page.keyboard.press("ArrowRight");
  await page.keyboard.press("e");
  await expect.poll(async () => (await draftOf(page)).filter((a) => a.endFrame !== null).length).toBe(1);
  const before = await draftOf(page);
  console.log("sample draft", JSON.stringify(before.map((a) => ({ f: a.startFrame, e: a.endFrame, rect: a.rect }))));
  // 两条标注只差一帧，标记几乎重叠，点在上层的那个（后画的）
  await page.getByTestId("marker").last().click();
  await expect(page.getByTestId("frame")).toHaveText(String(Math.max(...before.map((a) => a.startFrame))));
  await expect(page.getByTestId("shown-rect")).toHaveCount(1);
  await page.goto(server.url); // 重新进入页面（相当于关掉再打开）
  await page.getByTestId("path-input").fill(sample!);
  await page.getByTestId("path-input").press("Enter");
  await expect(page.getByTestId("annotation")).toHaveCount(2);
  expect(await draftOf(page)).toEqual(before);
});
