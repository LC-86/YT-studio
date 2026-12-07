import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { FakeCommentOutlet } from "../server/outlets.ts";
import { contextIndex, element } from "./context-index.ts";
import { autoRevision, makeVideo, shasum, tempDir } from "./fixtures.ts";

const work = tempDir();
const servers: RunningServer[] = [];
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});
const source = makeVideo(work, "source.mp4", { fps: "25", seconds: 4 });
let counter = 0;

/** 画面框 1000×500；early 一直在左边，card 从 1 秒起在右边。 */
const index = contextIndex({
  elements: [element("early", { x: 100, y: 100 }), element("card", { x: 800, y: 100, appear: [[1, null]] })],
  zig: [{ action: "slap", facing: "left", from: 1, to: 2 }],
});
const RIGHT = { x: 0.7, y: 0, w: 0.3, h: 0.5 };

async function boot(o: { index?: unknown } = { index }) {
  const dir = join(work, `case-${counter++}`);
  const repo = join(dir, "repo");
  mkdirSync(repo, { recursive: true });
  execFileSync("git", ["init", "-q"], { cwd: repo });
  const videoPath = join(dir, "成片.mp4");
  copyFileSync(source, videoPath);
  const indexPath = join(dir, "context.json");
  if (o.index !== undefined) writeFileSync(indexPath, typeof o.index === "string" ? o.index : JSON.stringify(o.index));
  const stateDir = join(dir, "state");
  const outlet = new FakeCommentOutlet();
  const server = await startServer({ stateDir, port: 0, commentOutlet: outlet });
  servers.push(server);
  const call = autoRevision((method, path, body) =>
    fetch(server.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));
  const sha = shasum(videoPath);
  const register = (over: Record<string, unknown> = {}) =>
    call("POST", "/api/registrations", { videoPath, ticket: 7, recordDir: join(repo, "reviews"), repoPath: repo, contextIndexPath: o.index === undefined ? undefined : indexPath, ...over });
  let contextId = "";
  const open = async (over: Record<string, unknown> = {}) => {
    const reg = await (await register(over)).json();
    contextId = (await (await call("POST", `/api/registrations/${reg.id}/open`)).json()).video.contextId;
    return reg;
  };
  const openManual = async () => {
    contextId = (await (await call("POST", "/api/videos/open", { path: videoPath })).json()).contextId;
  };
  const create = async (body: object) => (await call("POST", `/api/videos/${sha}/draft/annotations`, body)).json();
  const patch = async (id: string, body: object) => (await call("PATCH", `/api/videos/${sha}/draft/annotations/${id}`, body)).json();
  const draft = async () => (await (await call("GET", `/api/videos/${sha}/draft`)).json()).annotations;
  const submit = async () => (await call("POST", `/api/videos/${sha}/reviews`, { verdict: "needs-revision", contextId })).json();
  return { register, open, openManual, create, patch, draft, submit, outlet, indexPath, stateDir };
}

describe("登记带上下文索引", () => {
  it("索引不合格拒绝登记（422 context_index_invalid），什么都不登记", async () => {
    for (const bad of ["不是 JSON", JSON.stringify({ ...index, version: 2 }), undefined]) {
      const t = await boot({ index: bad ?? "x" });
      if (bad === undefined) rmSync(t.indexPath);
      const res = await t.register();
      expect(res.status).toBe(422);
      expect((await res.json()).error.code).toBe("context_index_invalid");
    }
  });

  it("登记结果带 contextIndexPath，没带为 null", async () => {
    const t = await boot();
    expect((await (await t.register()).json()).contextIndexPath).toBe(t.indexPath);
    expect((await (await t.register({ contextIndexPath: null })).json()).contextIndexPath).toBeNull();
  });

  it("标注带只读的画面上下文；改起点帧或框选时跟着变；客户端写的 context 不算数", async () => {
    const t = await boot();
    await t.open();
    rmSync(t.indexPath); // 登记时已经拷走：原文件删了不影响
    const a = await t.create({ startFrame: 0, text: "看这里", context: { station: "假的" } });
    expect(a.context).toMatchObject({ station: "a", visible: ["early"], inRect: [], zigAction: null });
    const moved = await t.patch(a.id, { startFrame: 30 });
    expect(moved.context).toMatchObject({ visible: ["card", "early"], recent: [{ id: "card", appearedAt: 1 }, { id: "early" }], zigAction: { action: "slap" } });
    const boxed = await t.patch(a.id, { rect: RIGHT, context: null });
    expect(boxed.context.inRect).toEqual(["card"]);
    expect((await t.draft())[0].context).toEqual(boxed.context);
  });

  it("取起点帧画面中点的时刻", async () => {
    const edge = contextIndex({ elements: [element("half", { x: 1, y: 1, appear: [[1.02, null]] })] });
    const t = await boot({ index: edge });
    await t.open();
    // 25 fps：第 25 帧的中点是 1.02 秒
    expect((await t.create({ startFrame: 25 })).context.visible).toEqual(["half"]);
    expect((await t.create({ startFrame: 24 })).context.visible).toEqual([]);
  });

  it("记录里每条标注有 context，评论正文在这条后面加一行", async () => {
    const t = await boot();
    await t.open();
    await t.create({ startFrame: 30, rect: RIGHT, text: "这张卡太小" });
    await t.create({ startFrame: 60, text: "节奏慢" });
    const { record, id } = await t.submit();
    expect(Object.keys(record.annotations[0].context).sort()).toEqual(["camera", "elementPaths", "inRect", "recent", "station", "visible", "zigAction"]);
    expect(record.annotations[0].context.elementPaths.card).toBe("layout.json › card");
    const onDisk = JSON.parse(readFileSync(join(work, `case-${counter - 1}`, "repo", "reviews", `review-${record.sha256.slice(0, 12)}-${id}.json`), "utf8"));
    expect(onDisk.annotations).toEqual(record.annotations);
    // 这个仓库没有远端，送达停在推送；评论正文用纯函数核对
    const { buildCommentBody } = await import("../server/comment.ts");
    const body = buildCommentBody({ record, relPath: "reviews/r.json", commit: "0".repeat(40) });
    expect(body).toContain("   - 意见：这张卡太小\n   - 画面：站点 `a` · 停留镜头 · 框选里：`card`\n");
    expect(body).toContain("   - 意见：节奏慢\n   - 画面：站点 `a` · 停留镜头 · 刚出现：`card`、`early`\n");
  });

  it("不带索引登记、手动选片：context 为 null，评论正文没有画面一行", async () => {
    const t = await boot({});
    await t.open();
    const a = await t.create({ startFrame: 30, rect: RIGHT, text: "没有索引" });
    expect(a.context).toBeNull();
    const { record } = await t.submit();
    expect(record.annotations[0].context).toBeNull();
    const { buildCommentBody } = await import("../server/comment.ts");
    const args = { relPath: "r.json", commit: "0".repeat(40) };
    const { context: _c, ...legacy } = record.annotations[0];
    expect(buildCommentBody({ record, ...args })).toBe(buildCommentBody({ record: { ...record, annotations: [legacy] }, ...args }));
    expect(buildCommentBody({ record, ...args })).not.toContain("画面：");

    const manual = await boot();
    await manual.open();
    await manual.create({ startFrame: 30, text: "先从列表写的" });
    await manual.openManual(); // 改为手动选片接着审：提交目的地没有索引
    expect((await manual.draft())[0].context).toBeNull();
    expect((await manual.submit()).record.annotations[0].context).toBeNull();
  });
});
