import { expect, test, type Page } from "@playwright/test";
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { startServer, type RunningServer } from "../server/app.ts";
import { makeVideo, tempDir } from "../test/fixtures.ts";

// 草稿保存与提交的时序问题只有在浏览器里才会出现：这里在 Playwright 里给请求注入延迟或失败来复现（#15 R3、R4、R9、R12）。
const dir = tempDir();
const source = makeVideo(dir, "sync.mp4", { fps: "25", seconds: 4 }); // 100 帧
let video = ""; // 每个检查自己的副本和目录：记录落在视频旁边，互不干扰
let server: RunningServer;

test.beforeEach(async () => {
  const n = Math.random().toString(36).slice(2);
  mkdirSync(join(dir, `v-${n}`), { recursive: true });
  video = join(dir, `v-${n}`, "sync.mp4");
  copyFileSync(source, video);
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
const newAnnotation = async (page: Page, count: number) => {
  await page.keyboard.press("n");
  await expect(page.getByTestId("annotation")).toHaveCount(count);
  await expect(page.getByTestId("annotation-text").last()).toBeFocused();
};
const draftOf = async (page: Page) => {
  const sha = await page.getByTestId("sha256").innerText();
  return (await (await fetch(`${server.url}/api/videos/${sha}/draft`)).json()).annotations as any[];
};
const records = () => readdirSync(dirname(video)).filter((f) => f.startsWith("review-") && f.endsWith(".json"));
const forward = async (page: Page, n: number) => {
  for (let i = 0; i < n; i++) await page.keyboard.press("ArrowRight");
};

test("R3：先发的保存被拖慢也不会乱序，最后落盘和页面显示的都是最后一次编辑；落盘前不显示“已保存”", async ({ page }) => {
  await openVideo(page);
  await newAnnotation(page, 1);
  const arrivals: { text: string; at: number }[] = [];
  let first = true;
  await page.route("**/api/videos/*/draft/annotations/*", async (route) => {
    if (route.request().method() !== "PATCH") return route.continue();
    const text = JSON.parse(route.request().postData() ?? "{}").text;
    if (first) {
      first = false;
      await new Promise((r) => setTimeout(r, 1500)); // 第一次保存在路上慢慢走
    }
    arrivals.push({ text, at: Date.now() });
    await route.continue();
  });
  const box = page.getByTestId("annotation-text");
  await box.fill("FIRST EDIT");
  await page.waitForTimeout(700); // 停顿超过 0.4 秒：第一次保存发出，被拖慢
  await box.fill("SECOND EDIT");
  await box.blur();
  await page.waitForTimeout(300);
  // 第一次保存还没到服务端：此时绝不能显示“已保存”
  await expect(page.getByTestId("save-state")).not.toHaveText("草稿已自动保存");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存", { timeout: 10_000 });
  expect(arrivals.map((a) => a.text)).toEqual(["FIRST EDIT", "SECOND EDIT"]); // 按发出顺序到达
  await expect(box).toHaveValue("SECOND EDIT");
  expect((await draftOf(page))[0].text).toBe("SECOND EDIT");
});

test("R4：保存失败时显示未保存并保留输入；提交被阻止，不会把旧内容提交出去；重试成功后才能提交，记录是新内容", async ({ page }) => {
  await openVideo(page);
  await newAnnotation(page, 1);
  await page.getByTestId("annotation-text").fill("旧文字");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存"); // 旧文字已经落盘
  const sha = await page.getByTestId("sha256").innerText();
  let failing = true;
  await page.route("**/api/videos/*/draft/annotations/*", async (route) => {
    if (route.request().method() === "PATCH" && failing)
      return route.fulfill({ status: 500, contentType: "application/json", body: JSON.stringify({ error: { code: "internal", message: "磁盘满了（测试注入）" } }) });
    return route.continue();
  });
  await page.getByTestId("annotation-text").fill("改过的文字");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("save-state")).toContainText("磁盘满了"); // 失败原因显示出来
  await expect(page.getByTestId("annotation-text")).toHaveValue("改过的文字"); // 输入内容保留

  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-error").or(page.getByTestId("submit-done"))).toBeVisible();
  await expect(page.getByTestId("submit-done")).toHaveCount(0); // 保存失败：绝不能提交（旧代码这里提交成功，记录里是旧内容）
  expect(records()).toEqual([]); // 没有提交出任何记录
  await expect(page.getByTestId("submit-error")).toContainText("没有保存成功");
  await expect(page.getByTestId("save-state")).toContainText("未保存"); // 界面明确显示未保存
  expect((await draftOf(page))[0].text).toBe("旧文字"); // 服务端草稿仍是旧的
  await expect(page.getByTestId("annotation-text")).toHaveValue("改过的文字");
  await expect(page.getByTestId("annotation-text")).toBeEditable(); // 提交没成功：解除冻结

  failing = false;
  await page.getByTestId("save-retry").click();
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  expect((await draftOf(page))[0].text).toBe("改过的文字");
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  const files = records();
  expect(files).toHaveLength(1);
  expect(JSON.parse(readFileSync(join(dirname(video), files[0]), "utf8")).annotations[0].text).toBe("改过的文字");
  expect(sha).toHaveLength(64);
});

test("R9：点提交后界面立刻只读（不能新增、修改、删除），响应回来后展示的就是记录里的标注", async ({ page }) => {
  await openVideo(page);
  await newAnnotation(page, 1);
  await page.getByTestId("annotation-text").fill("第一条");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  let release!: () => void;
  const gate = new Promise<void>((r) => (release = r));
  await page.route("**/api/videos/*/reviews", async (route) => {
    if (route.request().method() !== "POST") return route.continue();
    await gate; // 提交响应在路上（模拟送达很慢）
    await route.continue();
  });
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit")).toHaveText("提交中…");
  // 提交在途：冻结
  await expect(page.getByTestId("annotation-text")).not.toBeEditable();
  await expect(page.getByTestId("new-annotation")).toBeDisabled();
  await expect(page.getByTestId("delete")).toHaveCount(0);
  await forward(page, 5);
  await page.keyboard.press("n"); // 想偷偷再加一条
  await page.waitForTimeout(500);
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  expect(await draftOf(page)).toHaveLength(1);
  release();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  const recordPath = await page.getByTestId("record-path").innerText();
  const record = JSON.parse(readFileSync(recordPath, "utf8"));
  expect(record.annotations).toHaveLength(1);
  await expect(page.getByTestId("annotation")).toHaveCount(record.annotations.length);
  await expect(page.getByTestId("annotation-text")).toHaveValue(record.annotations[0].text);
  expect(existsSync(recordPath)).toBe(true);
});

test("R12：把起点设为当前帧（按钮和 S 键）；起点晚于终点时服务端拒绝，界面提示并恢复", async ({ page }) => {
  await openVideo(page);
  await forward(page, 10);
  await newAnnotation(page, 1);
  await page.getByTestId("annotation-text").fill("位置标错了");
  await page.keyboard.press("Escape");
  await forward(page, 10); // 帧 20
  await page.getByTestId("set-start").click();
  await expect(page.getByTestId("annotation-time")).toContainText("帧 20");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  expect((await draftOf(page))[0]).toMatchObject({ startFrame: 20, startSeconds: 0.8 });
  // 再设终点（帧 30），然后试图把起点挪到终点之后
  await forward(page, 10);
  await page.getByTestId("set-end").click();
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  await forward(page, 5); // 帧 35
  await page.getByTestId("set-start").click();
  await expect(page.getByTestId("save-notice")).toContainText("起点必须早于终点");
  await expect(page.getByTestId("annotation-time")).toContainText("帧 20"); // 恢复成服务端的内容
  expect((await draftOf(page))[0]).toMatchObject({ startFrame: 20, endFrame: 30 });
  // 快捷键 S：回到帧 15，选中那条标注后按 S
  for (let i = 0; i < 20; i++) await page.keyboard.press("ArrowLeft");
  await expect(page.getByTestId("frame")).toHaveText("15");
  await page.getByTestId("annotation").click();
  await page.keyboard.press("Escape");
  await page.keyboard.press("s");
  await expect(page.getByTestId("annotation-time").first()).toContainText("帧 15");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  expect((await draftOf(page))[0]).toMatchObject({ startFrame: 15, endFrame: 30 });
});

// ---- 第 2 轮 N1：保存已经真正落盘、只是回执丢了（500 / 连接断开），页面随后又有更新的编辑 ----
for (const mode of ["500", "abort"] as const) {
  test(`N1：PATCH 已落盘但回执${mode === "500" ? "变成 500" : "被断开"}，之后又编辑：重试得到成功，提交的记录是最新文字`, async ({ page }) => {
    await openVideo(page);
    await newAnnotation(page, 1);
    await page.getByTestId("annotation-text").fill("BASE");
    await page.keyboard.press("Escape");
    await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
    let release!: () => void;
    const gate = new Promise<void>((r) => (release = r));
    let held = false;
    await page.route("**/api/videos/*/draft/annotations/*", async (route) => {
      const text = JSON.parse(route.request().postData() ?? "{}").text;
      if (route.request().method() === "PATCH" && text === "FIRST EDIT" && !held) {
        held = true;
        await route.fetch(); // 请求真的到了服务端并落盘（修订号已经变了）
        await gate; // 回执在路上
        return mode === "500"
          ? route.fulfill({ status: 500, contentType: "application/json", body: JSON.stringify({ error: { code: "internal", message: "回执丢了（测试注入）" } }) })
          : route.abort("connectionreset");
      }
      return route.continue();
    });
    const box = page.getByTestId("annotation-text");
    await box.fill("FIRST EDIT");
    await page.waitForTimeout(700); // 第一次保存发出并已落盘，回执被扣住
    await box.fill("SECOND EDIT"); // 回执回来之前又有更新的编辑
    await box.blur();
    await page.waitForTimeout(600);
    release(); // 回执变成 500 / 断开
    await expect(page.getByTestId("save-state")).toContainText("未保存");
    await expect(box).toHaveValue("SECOND EDIT"); // 最新输入保留
    await page.getByTestId("verdict-needs-revision").check();
    await page.getByTestId("submit").click(); // 提交前的保存重试：认出第一次已落盘，再把 SECOND EDIT 存上
    await expect(page.getByTestId("submit-done")).toBeVisible();
    const files = records();
    expect(files).toHaveLength(1);
    expect(JSON.parse(readFileSync(join(dirname(video), files[0]), "utf8")).annotations[0].text).toBe("SECOND EDIT");
    await expect(page.getByTestId("annotation-text")).toHaveValue("SECOND EDIT");
  });
}

// ---- 真正的修订冲突：别处改了同一份草稿 ----
async function conflictSetup(page: Page) {
  await openVideo(page);
  await newAnnotation(page, 1);
  await page.getByTestId("annotation-text").fill("原文");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  const sha = await page.getByTestId("sha256").innerText();
  const draft = await (await fetch(`${server.url}/api/videos/${sha}/draft`)).json();
  const other = await fetch(`${server.url}/api/videos/${sha}/draft/annotations/${draft.annotations[0].id}?baseRevision=${draft.revision}&opId=${crypto.randomUUID()}`, {
    method: "PATCH",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ text: "别处改的" }),
  }); // 另一个页面改了同一份草稿
  expect(other.status).toBe(200);
  await page.getByTestId("annotation-text").fill("我的改动");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("save-state")).toContainText("草稿在别处被改过");
  await expect(page.getByTestId("annotation-text")).toHaveValue("我的改动"); // 本地输入原样保留，不是服务端的
  await page.getByTestId("verdict-needs-revision").check();
  await expect(page.getByTestId("submit")).toBeDisabled(); // 不做选择就不能提交
  expect(records()).toEqual([]);
  return sha;
}

test("真正的修订冲突：本地输入保留、标为未保存、阻断提交；选“用我的内容覆盖”后以我的内容保存并可提交", async ({ page }) => {
  const sha = await conflictSetup(page);
  await page.getByTestId("conflict-overwrite").click();
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  expect((await (await fetch(`${server.url}/api/videos/${sha}/draft`)).json()).annotations[0].text).toBe("我的改动");
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  expect(JSON.parse(readFileSync(join(dirname(video), records()[0]), "utf8")).annotations[0].text).toBe("我的改动");
});

test("真正的修订冲突：选“放弃我的改动”后载入服务端内容并可提交", async ({ page }) => {
  await conflictSetup(page);
  await page.getByTestId("conflict-discard").click();
  await expect(page.getByTestId("annotation-text")).toHaveValue("别处改的");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  expect(JSON.parse(readFileSync(join(dirname(video), records()[0]), "utf8")).annotations[0].text).toBe("别处改的");
});

// ---- 相邻路径：新建标注的回执丢了；有改动被服务端拒绝作废后的第一次提交 ----
test("新建标注已落盘但回执断开：重试后只有一条标注（不重复、不隐形），界面和服务端一致", async ({ page }) => {
  await openVideo(page);
  let aborted = false;
  await page.route("**/api/videos/*/draft/annotations?*", async (route) => {
    if (route.request().method() === "POST" && !aborted) {
      aborted = true;
      await route.fetch(); // 已在服务端建好
      return route.abort("connectionreset");
    }
    return route.continue();
  });
  await page.keyboard.press("n");
  await expect(page.getByTestId("save-state")).toContainText("未保存");
  await expect(page.getByTestId("annotation")).toHaveCount(0); // 还没有确认，界面上没有
  await page.getByTestId("save-retry").click();
  await expect(page.getByTestId("annotation")).toHaveCount(1);
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  expect(await draftOf(page)).toHaveLength(1); // 服务端也只有这一条
});

test("有改动被服务端拒绝作废后：第一次提交被拦下提示，确认页面内容后再提交才成功", async ({ page }) => {
  await openVideo(page);
  await forward(page, 10);
  await newAnnotation(page, 1);
  await page.getByTestId("annotation-text").fill("段");
  await page.keyboard.press("Escape");
  await forward(page, 10);
  await page.getByTestId("set-end").click(); // 终点 20
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  await forward(page, 15); // 帧 35
  await page.getByTestId("set-start").click(); // 起点晚于终点：服务端拒绝，页面恢复
  await expect(page.getByTestId("save-notice")).toContainText("起点必须早于终点");
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-error")).toContainText("被服务端拒绝作废");
  expect(records()).toEqual([]);
  await page.getByTestId("submit").click(); // 确认过页面内容，再提交
  await expect(page.getByTestId("submit-done")).toBeVisible();
});
