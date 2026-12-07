import { expect, test, type Page } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { startServer, type RunningServer } from "../server/app.ts";
import { FakePreviewOutlet } from "../server/preview.ts";
import { makeVideo, tempDir } from "../test/fixtures.ts";

const dir = tempDir();
const video = makeVideo(dir, "成片.mp4", { fps: "25", seconds: 4 });
const sample = makeVideo(dir, "预览.mp4", { fps: "25", seconds: 1 });
const word = (text: string, start: number) => ({ text, start, end: start + 0.4 });
const WORDS = {
  version: 1,
  sentences: [
    { start: 0, end: 2.4, lines: [[word("You", 0), word("will", 0.4), word("recieve", 0.8)], [word("a", 1.2), word("page.", 2)]] },
    { start: 2.5, end: 3.5, lines: [[word("Next", 2.5), word("one.", 3)]] },
  ],
};

const git = (cwd: string, ...args: string[]) => execFileSync("git", args, { cwd, encoding: "utf8" }).trim();
let server: RunningServer;
let counter = 0;

/** 每个用例一个仓库、一支视频、一条登记、一个服务（互不影响）。 */
async function boot(o: { episodeData?: boolean; preview?: boolean } = {}) {
  const n = counter++;
  const repo = join(dir, `repo-${n}`);
  const dataDir = join(repo, "ep01", "data");
  const wordsPath = join(dataDir, "words.json");
  mkdirSync(dataDir, { recursive: true });
  writeFileSync(wordsPath, JSON.stringify(WORDS, null, 1) + "\n");
  if (o.preview !== false) writeFileSync(join(repo, ".review-desk.json"), JSON.stringify({ version: 1, preview: { argv: ["render", "{out}"], padFrames: 5 } }));
  git(repo, "init", "-q", "-b", "main");
  git(repo, "config", "user.name", "测试");
  git(repo, "config", "user.email", "t@example.com");
  git(repo, "add", ".");
  git(repo, "commit", "-q", "-m", "初始");
  // 送达要有地方推：本机裸仓库当远端
  const bare = join(dir, `remote-${n}.git`);
  execFileSync("git", ["init", "-q", "--bare", "-b", "main", bare]);
  git(repo, "remote", "add", "origin", bare);
  git(repo, "push", "-q", "-u", "origin", "main");
  const videoPath = join(dir, `video-${n}.mp4`);
  copyFileSync(video, videoPath);
  server = await startServer({ stateDir: join(dir, `state-${n}`), previewOutlet: new FakePreviewOutlet(sample) });
  const res = await fetch(server.url + "/api/registrations", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ videoPath, ticket: 5, recordDir: join(repo, "ep01", "reviews"), repoPath: repo, ...(o.episodeData === false ? {} : { episodeDataDir: dataDir }) }),
  });
  expect(res.status).toBe(201);
  return { repo, wordsPath, videoPath };
}
test.afterEach(async () => {
  await server.close();
});

async function open(page: Page) {
  await page.goto(server.url);
  await page.getByTestId("pending-open").click();
  await expect(page.getByTestId("sentence")).toHaveText("You will recieve a page.");
}
const lines = (page: Page) => page.getByTestId("caption-line").evaluateAll((rows) => rows.map((r) => [...r.querySelectorAll('[data-testid="caption-word"]')].map((w) => w.textContent).join(" ")));
async function retype(page: Page, from: string, to: string) {
  await page.getByTestId("caption-word").filter({ hasText: from }).click();
  await page.getByTestId("word-input").fill(to);
  await page.getByTestId("word-input").press("Enter");
}

test("改一个词、调分行、刷新仍在、撤销、预览、提交后写进 words.json", async ({ page }) => {
  const t = await boot();
  await open(page);
  await page.keyboard.press("c");
  await expect(page.getByTestId("caption-editor")).toBeVisible();

  // Esc 取消不产生改动
  await page.getByTestId("caption-word").filter({ hasText: "recieve" }).click();
  await page.getByTestId("word-input").fill("zzz");
  await page.getByTestId("word-input").press("Escape");
  await expect(page.getByTestId("edits-panel")).toContainText("直接改动（0）");

  await retype(page, "recieve", "receive");
  await expect(page.getByTestId("edits-panel")).toContainText("直接改动（1）");
  await expect(page.getByTestId("edit-change")).toHaveText("recieve → receive");
  await expect(page.getByTestId("sentence-changed")).toBeVisible();
  await expect(page.getByTestId("sentence")).toHaveText("You will receive a page.");

  await page.reload();
  await page.getByTestId("pending-open").click();
  await expect(page.getByTestId("edit-change")).toHaveText("recieve → receive");

  await page.getByTestId("edit-captions").click();
  await page.getByTestId("move-down").click();
  await expect.poll(() => lines(page)).toEqual(["You will", "receive a page."]);
  await expect(page.getByTestId("edits-panel")).toContainText("直接改动（2）");
  await expect(page.getByTestId("edit-change").nth(1)).toHaveText("You will receive / a page. → You will / receive a page.");
  await page.getByTestId("split-line").nth(1).click();
  await expect.poll(() => lines(page)).toEqual(["You will", "receive a", "page."]);
  await page.getByTestId("merge-up").nth(1).click();
  await expect.poll(() => lines(page)).toEqual(["You will", "receive a page."]);
  await page.getByTestId("move-up").click();
  await expect.poll(() => lines(page)).toEqual(["You will receive", "a page."]); // 调回原样：分行那条自动消失
  await expect(page.getByTestId("edits-panel")).toContainText("直接改动（1）");

  await page.getByTestId("edit-undo").click();
  await expect(page.getByTestId("edits-panel")).toContainText("直接改动（0）");
  await expect(page.getByTestId("sentence")).toHaveText("You will recieve a page.");

  await retype(page, "recieve", "receive");
  await page.getByTestId("move-down").click();
  await expect(page.getByTestId("edits-panel")).toContainText("直接改动（2）");
  await page.getByTestId("revert-sentence").click();
  await expect(page.getByTestId("edits-panel")).toContainText("直接改动（0）");

  await retype(page, "recieve", "receive");
  await page.getByTestId("preview-sentence").click();
  await expect(page.getByTestId("preview-pane")).toContainText("改后预览（未提交）");
  const clip = page.getByTestId("preview-video");
  await expect(clip).toBeVisible();
  await expect.poll(() => clip.evaluate((v: HTMLVideoElement) => !v.paused && v.loop && v.currentTime > 0)).toBe(true);

  await expect(page.getByTestId("submit-edits")).toContainText("将直接改动 1 处");
  expect(readFileSync(t.wordsPath, "utf8")).toContain('"recieve"'); // 提交前不动文件
  await page.getByTestId("verdict-approved").check();
  await page.getByTestId("submit").click();
  const done = page.getByTestId("submitted-edits");
  await expect(done).toContainText("直接改动 1 处");
  await expect(done).toContainText("data/words.json");
  await expect(done).toContainText("edits.jsonl");
  await expect(done).toContainText("recieve → receive");
  expect(readFileSync(t.wordsPath, "utf8")).toContain('"receive"');
  // Git 提交在送达这一步做：记录、words.json、edits.jsonl 在同一个提交里
  await expect
    .poll(() => git(t.repo, "show", "--name-only", "--format=", "HEAD"))
    .toMatch(/^ep01\/data\/words\.json\nep01\/edits\.jsonl\nep01\/reviews\/review-.*\.json$/);
  await expect(page.getByTestId("preview-pane")).toHaveCount(0);
  await expect(page.getByTestId("sentence")).toHaveText("You will receive a page.");
});

test("文件在别处被改过：提示“这里已被改成 X”，确认后以 X 为改前值重发，取消则丢弃", async ({ page }) => {
  const t = await boot();
  const external = (from: string, to: string) => writeFileSync(t.wordsPath, readFileSync(t.wordsPath, "utf8").replace(`"${from}"`, `"${to}"`));
  await open(page);
  await page.getByTestId("edit-captions").click();

  // 改的那一刻发现：页面看到的还是旧值
  await expect(page.getByTestId("caption-word").first()).toBeVisible();
  external("recieve", "received");
  await retype(page, "recieve", "receive");
  const prompt = page.getByTestId("caption-conflict");
  await expect(prompt).toContainText("这里已被改成 received，你要改成 receive 吗");
  await prompt.getByTestId("conflict-confirm").click();
  await expect(page.getByTestId("edit-change")).toHaveText("received → receive");
  await expect(prompt).toHaveCount(0);

  // 提交那一刻发现
  external("received", "Received");
  await page.getByTestId("verdict-approved").check();
  await page.getByTestId("submit").click();
  await expect(page.getByTestId("submit-error")).toBeVisible();
  await expect(prompt).toContainText("这里已被改成 Received，你要改成 receive 吗");
  await prompt.getByTestId("conflict-cancel").click();
  await expect(page.getByTestId("edits-panel")).toContainText("直接改动（0）");
  await expect(prompt).toHaveCount(0);
  expect(readFileSync(t.wordsPath, "utf8")).toContain('"Received"');
});

test("别的页面接管后本页只读，没有改字幕的入口可点", async ({ page, context }) => {
  await boot({ preview: false });
  await open(page);
  await page.getByTestId("edit-captions").click();
  await expect(page.getByTestId("preview-sentence")).toBeDisabled();
  await expect(page.getByTestId("preview-blocked")).toHaveText("这个仓库没有配置预览命令");

  const other = await context.newPage();
  await open(other);
  await retype(page, "recieve", "receive"); // 旧页面的写入被拒
  await expect(page.getByTestId("lost-editor")).toContainText("字幕改字：receive");
  await expect(page.getByTestId("caption-editor")).toHaveCount(0);
  await expect(page.getByTestId("edit-captions")).toBeDisabled();
  await expect(page.getByTestId("sentence")).toHaveText("You will recieve a page.");
});

test("没带数据目录的登记和手动选片：没有“改字幕”", async ({ page }) => {
  const t = await boot({ episodeData: false });
  await page.goto(server.url);
  await page.getByTestId("pending-open").click();
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  await expect(page.getByTestId("edit-captions")).toHaveCount(0);
  await page.keyboard.press("c");
  await expect(page.getByTestId("caption-editor")).toHaveCount(0);
  await expect(page.getByTestId("edits-panel")).toHaveCount(0);

  await page.goto(server.url);
  await page.getByTestId("transcript-input").fill(t.wordsPath);
  await page.getByTestId("path-input").fill(t.videoPath);
  await page.getByTestId("path-input").press("Enter");
  await expect(page.getByTestId("sentence")).toHaveText("You will recieve a page."); // 句子照常只读显示
  await expect(page.getByTestId("save-state")).toHaveText("草稿已自动保存");
  await expect(page.getByTestId("edit-captions")).toHaveCount(0);
  await expect(page.getByTestId("edits-panel")).toHaveCount(0);
});
