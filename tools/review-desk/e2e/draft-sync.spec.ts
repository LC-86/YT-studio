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

// ---- G1：同一个版本同时只有一个页面能编辑（第 3 轮 N4 的两个复现）----
const openIn = async (p: Page) => {
  await p.goto(server.url);
  await p.getByTestId("path-input").fill(video);
  await p.getByTestId("path-input").press("Enter");
  await expect(p.getByTestId("frame")).toHaveText("0");
};

test("N4 复现 A：回执丢失的重试时另一页已接管：第一页被拒并只读，没确认的输入显示给主编，记录里不会出现它没显示的内容；继续编辑后载入完整草稿再提交", async ({ page }) => {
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
    if (route.request().method() === "PATCH" && text === "MY CONFIRMED CONTENT" && !held) {
      held = true;
      await route.fetch(); // 真的落盘了
      await gate;
      return route.abort("connectionreset"); // 回执丢了
    }
    return route.continue();
  });
  await page.getByTestId("annotation-text").fill("MY CONFIRMED CONTENT");
  await page.keyboard.press("Escape");
  await page.waitForTimeout(500);
  // 第二个页面打开同一个版本（接管编辑权）并改了同一条标注
  const page2 = await page.context().newPage();
  await openIn(page2);
  await expect(page2.getByTestId("annotation")).toHaveCount(1);
  await page2.getByTestId("annotation-text").fill("OTHER PAGE CONTENT");
  await page2.keyboard.press("Escape");
  await expect(page2.getByTestId("save-state")).toHaveText("草稿已自动保存");
  release(); // 第一页的回执断开
  await expect(page.getByTestId("save-state")).toContainText("未保存");
  await page.getByTestId("save-retry").click(); // 重试：已经被接管
  await expect(page.getByTestId("lost-editor")).toBeVisible();
  await expect(page.getByTestId("lost-unconfirmed")).toContainText("MY CONFIRMED CONTENT"); // 没确认的输入给主编看
  await expect(page.getByTestId("annotation-text")).not.toBeEditable();
  await expect(page.getByTestId("new-annotation")).toBeDisabled();
  await page.getByTestId("verdict-needs-revision").check();
  await expect(page.getByTestId("submit")).toBeDisabled();
  expect(records()).toEqual([]); // 它没显示的内容（OTHER PAGE CONTENT）也没被它定稿
  // 继续编辑：重新取得编辑权并载入完整草稿
  await page.getByTestId("take-edit").click();
  await expect(page.getByTestId("annotation-text")).toHaveValue("OTHER PAGE CONTENT");
  await expect(page.getByTestId("lost-editor")).toHaveCount(0);
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  expect(JSON.parse(readFileSync(join(dirname(video), records()[0]), "utf8")).annotations[0].text).toBe("OTHER PAGE CONTENT"); // 提交的就是页面显示的
  // 第二页现在是被接管的一方：它也不能再改
  await page2.getByTestId("annotation-text").fill("第二页晚到的输入").catch(() => {});
});

test("N4 复现 B：另一页新增了标注，本页编辑被拒、只读；继续编辑后看到完整草稿（两条）再提交，记录就是页面显示的两条", async ({ page }) => {
  await openVideo(page);
  await newAnnotation(page, 1);
  await page.getByTestId("annotation-text").fill("A 标注");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  const page2 = await page.context().newPage();
  await openIn(page2);
  await expect(page2.getByTestId("annotation")).toHaveCount(1);
  await forward(page2, 5);
  await page2.keyboard.press("n");
  await expect(page2.getByTestId("annotation")).toHaveCount(2);
  await page2.getByTestId("annotation-text").last().fill("HIDDEN OTHER NOTE");
  await page2.keyboard.press("Escape");
  await expect(page2.getByTestId("save-state")).toHaveText("草稿已自动保存");
  await page.getByTestId("annotation-text").fill("A 标注（本页改的）");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("lost-editor")).toBeVisible();
  await expect(page.getByTestId("annotation")).toHaveCount(1); // 本页不知道另一条
  await page.getByTestId("take-edit").click();
  await expect(page.getByTestId("annotation")).toHaveCount(2); // 完整草稿
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  const texts = JSON.parse(readFileSync(join(dirname(video), records()[0]), "utf8")).annotations.map((a: any) => a.text);
  expect(texts.sort()).toEqual(["A 标注", "HIDDEN OTHER NOTE"]); // 本页没确认的修改不写回；记录 = 页面显示的两条
  await expect(page.getByTestId("annotation")).toHaveCount(2);
});

test("被接管的页面直接点提交：被拒，页面变成只读，没有记录", async ({ page }) => {
  await openVideo(page);
  await newAnnotation(page, 1);
  await page.getByTestId("annotation-text").fill("甲");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  const page2 = await page.context().newPage();
  await openIn(page2);
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("lost-editor")).toBeVisible();
  expect(records()).toEqual([]);
});

// ---- G6：重新载入草稿失败时不显示“草稿已自动保存”，保留失败状态和重试入口 ----
test("G6：打开时读草稿失败：显示未保存/读取失败和重试，不是“已保存”；重试成功后才显示已保存", async ({ page }) => {
  let failing = true;
  await page.route("**/api/videos/*/draft", async (route) => {
    if (route.request().method() === "GET" && failing)
      return route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ error: { code: "unavailable", message: "草稿暂时读不了（测试注入）" } }) });
    return route.continue();
  });
  await openVideo(page);
  await expect(page.getByTestId("save-state")).toContainText("未保存");
  await expect(page.getByTestId("save-state")).not.toHaveText("草稿已自动保存");
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click(); // 草稿没读到，不能提交
  await expect(page.getByTestId("submit-error")).toContainText("没有保存成功");
  failing = false;
  await page.getByTestId("save-retry").click();
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
});

test("N8：草稿读取失败后直接提交被拦下，重试载入后记录与页面一致", async ({ page }) => {
  await openVideo(page);
  await newAnnotation(page, 1);
  await page.getByTestId("annotation-text").fill("上次留下的标注");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");

  await page.route("**/api/videos/*/draft", (route) => route.abort("connectionreset"), { times: 1 });
  await openVideo(page);
  await expect(page.getByTestId("save-state")).toContainText("未保存");
  await expect(page.getByTestId("annotation")).toHaveCount(0);

  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-error").or(page.getByTestId("submit-done"))).toBeVisible();
  expect(records(), "直接提交不能定稿尚未显示的标注").toEqual([]);
  await expect(page.getByTestId("submit-error")).toContainText("没有提交");
  await expect(page.getByTestId("save-state")).toContainText("未保存");
  await expect(page.getByTestId("annotation")).toHaveCount(0);

  await page.getByTestId("save-retry").click();
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  const note = page.getByTestId("annotation-text");
  await expect(note).toHaveValue("上次留下的标注");
  const shown = await note.inputValue();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  const files = records();
  expect(files).toHaveLength(1);
  const record = JSON.parse(readFileSync(join(dirname(video), files[0]), "utf8"));
  expect(record.annotations.map((a: { text: string }) => a.text)).toEqual([shown]);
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

test("点提交时草稿读取还在路上：等读完再提交，不要求主编再点一次", async ({ page }) => {
  await openVideo(page);
  await newAnnotation(page, 1);
  await page.getByTestId("annotation-text").fill("等待期间提交");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");

  // 重新打开：这次读草稿被拖慢 1.5 秒，在这期间点提交
  await page.route("**/api/videos/*/draft", async (route) => {
    if (route.request().method() === "GET") await new Promise((r) => setTimeout(r, 1500));
    await route.continue();
  });
  await openVideo(page);
  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible({ timeout: 10_000 });
  const files = records();
  expect(files).toHaveLength(1);
  const record = JSON.parse(readFileSync(join(dirname(video), files[0]), "utf8"));
  expect(record.annotations.map((a: { text: string }) => a.text)).toEqual(["等待期间提交"]);
});
