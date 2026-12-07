import { expect, test } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { startServer, type RunningServer } from "../server/app.ts";
import { contextIndex, element } from "../test/context-index.ts";
import { makeVideo, tempDir } from "../test/fixtures.ts";

const dir = tempDir();
const video = makeVideo(dir, "成片.mp4", { fps: "25", seconds: 4 });
const repo = join(dir, "repo");
mkdirSync(repo);
execFileSync("git", ["init", "-q"], { cwd: repo });
const indexPath = join(dir, "context.json");
writeFileSync(
  indexPath,
  JSON.stringify(contextIndex({ elements: [element("P06-receipt", { x: 850, y: 50 }), element("P06-stop", { x: 50, y: 400 })] })),
);
let server: RunningServer;
test.beforeAll(async () => {
  server = await startServer({ stateDir: join(dir, "state"), port: 0 });
  const res = await fetch(server.url + "/api/registrations", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ videoPath: video, ticket: 3, recordDir: join(repo, "reviews"), repoPath: repo, contextIndexPath: indexPath }),
  });
  expect(res.status).toBe(201);
});
test.afterAll(async () => {
  await server.close();
});

test("标注卡片显示画面上下文，框选后改列框选里的元素；提交后写进记录，钩子显示已跳过", async ({ page }) => {
  await page.goto(server.url);
  await page.getByTestId("pending-open").click();
  await expect(page.getByTestId("frame")).toHaveText("0");
  await page.keyboard.press("n");
  const line = page.getByTestId("annotation-context");
  await expect(line).toHaveText("站点 a · 停留镜头 · 刚出现：P06-receipt、P06-stop");
  await page.getByTestId("annotation-text").fill("这张卡太靠边");
  await page.keyboard.press("Escape");

  // 在画面右上角拖一个框
  const box = (await page.locator(".overlay").boundingBox())!;
  await page.mouse.move(box.x + box.width * 0.7, box.y + box.height * 0.02);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.98, box.y + box.height * 0.4, { steps: 5 });
  await page.mouse.up();
  await expect(line).toHaveText("站点 a · 停留镜头 · 框选里：P06-receipt");

  await page.getByTestId("verdict-needs-revision").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-done")).toBeVisible();
  await expect(page.getByTestId("delivery-hook")).toContainText("③ 任务钩子");
  const record = JSON.parse(readFileSync(await page.getByTestId("record-path").innerText(), "utf8"));
  expect(record.annotations[0].context.inRect).toEqual(["P06-receipt"]);
});
