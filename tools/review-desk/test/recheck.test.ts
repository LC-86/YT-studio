import { execFile, execFileSync } from "node:child_process";
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";
import { chmodSync, copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { autoRevision, makeVideo, shasum, tempDir } from "./fixtures.ts";

const work = tempDir("review-desk-recheck-");
const servers: RunningServer[] = [];
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});
let counter = 0;
const v1Source = makeVideo(work, "v1.mp4", { fps: "25", seconds: 4 }); // 100 帧
const v2Source = makeVideo(work, "v2.mp4", { fps: "25", seconds: 3 }); // 75 帧：比 v1 短
const v3Source = makeVideo(work, "v3.mp4", { fps: "25", seconds: 5 }); // 125 帧

/** 一个测试自己的状态目录、仓库检出；先把 v1 审完并提交（两条本期修改、一条频道规则建议），再登记返修版本。 */
async function boot() {
  const n = counter++;
  const stateDir = join(work, `state-${n}`);
  const repo = join(work, `repo-${n}`);
  mkdirSync(repo, { recursive: true });
  execFileSync("git", ["init", "-q"], { cwd: repo });
  const recordDir = join(repo, "episodes", "ep01", "reviews");
  const dir = join(work, `video-${n}`);
  mkdirSync(dir, { recursive: true });
  const v1 = join(dir, "v1.mp4");
  const v2 = join(dir, "v2.mp4");
  copyFileSync(v1Source, v1);
  copyFileSync(v2Source, v2);
  let s = await startServer({ stateDir, port: 0 });
  servers.push(s);
  const call = autoRevision((method, path, body) =>
    fetch(s.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));
  const json = async (method: string, path: string, body?: unknown) => {
    const res = await call(method, path, body);
    return { status: res.status, body: res.status === 204 ? null : await res.json() };
  };
  const restart = async () => {
    await s.close();
    s = await startServer({ stateDir, port: 0 });
    servers.push(s);
  };
  const register = (videoPath: string, over: Record<string, unknown> = {}) =>
    json("POST", "/api/registrations", { videoPath, ticket: 22, recordDir, repoPath: repo, ...over });
  const cur = { contextId: "" }; // 最近一次打开视频得到的审片上下文：复审、提交都要带它
  const openReg = async (regId: string) => {
    const res = await call("POST", `/api/registrations/${regId}/open`);
    const body = await res.json();
    if (res.status === 200) cur.contextId = body.video.contextId;
    return { status: res.status, body };
  };
  const openManual = async (path: string) => {
    const res = await json("POST", "/api/videos/open", { path });
    cur.contextId = res.body.contextId;
    return res;
  };
  const open = async (videoPath: string) => {
    const reg = (await register(videoPath)).body;
    await openReg(reg.id);
    return reg;
  };

  // ---- 第一份意见（对 v1）----
  await open(v1);
  const sha1 = shasum(v1);
  const note = (sha: string, body: object) => call("POST", `/api/videos/${sha}/draft/annotations`, body).then((r) => r.json());
  const A = await note(sha1, { startFrame: 10, text: "字幕太小", rect: { x: 0.1, y: 0.1, w: 0.3, h: 0.2 } });
  const B = await note(sha1, { startFrame: 90, endFrame: 95, text: "结尾黑屏" });
  const C = await note(sha1, { startFrame: 20, text: "以后统一配色", destination: "channel-rule" });
  const first = await (await call("POST", `/api/videos/${sha1}/reviews`, { verdict: "needs-revision", contextId: cur.contextId })).json();
  const previousRecordPath: string = first.recordPath; // 上一份意见的记录文件路径（测试里的变量名）

  const sha2 = shasum(v2);
  const revise = (over: Record<string, unknown> = {}) =>
    register(v2, { previousRecordPaths: [previousRecordPath], responses: { [A.id]: "已放大到 48 号", [B.id]: "补了结尾画面" }, ...over });
  return { url: () => s.url, call, json, restart, register, revise, open, openReg, openManual, cur, stateDir, repo, recordDir, dir, v1, v2, sha1, sha2, A, B, C, first, previousRecordPath, note };
}

describe("返修登记：对上一份意见逐条回应", () => {
  it("每条本期修改都有回应：登记成功，保存上一份意见的标识、回应和复审需要的旧标注内容", async () => {
    const t = await boot();
    const res = await t.revise();
    expect(res.status).toBe(201);
    expect(res.body.previousReviewId).toBe(t.first.id);
    expect(res.body.responses).toEqual(
      expect.arrayContaining([
        { annotationId: t.A.id, text: "已放大到 48 号" },
        { annotationId: t.B.id, text: "补了结尾画面" },
      ]),
    );
    // 复审只列本期修改，带旧文字、旧帧号和回应
    expect(res.body.recheckItems).toEqual([
      expect.objectContaining({ annotationId: t.A.id, text: "字幕太小", startFrame: 10, response: "已放大到 48 号" }),
      expect.objectContaining({ annotationId: t.B.id, text: "结尾黑屏", startFrame: 90, response: "补了结尾画面" }),
    ]);
    const listed = (await t.json("GET", "/api/registrations")).body.registrations;
    expect(listed.find((r: any) => r.sha256 === t.sha2).previousReviewId).toBe(t.first.id);
  });

  it("缺任何一条回应：登记被拒，指出缺的标注 id 和原文字，什么都不登记", async () => {
    const t = await boot();
    const res = await t.revise({ responses: { [t.A.id]: "已放大" } });
    expect(res.status).toBe(422);
    expect(res.body.error.code).toBe("responses_missing");
    expect(res.body.error.details.missing).toEqual([{ annotationId: t.B.id, text: "结尾黑屏" }]);
    expect(res.body.error.message).toContain("结尾黑屏");
    const none = await t.revise({ responses: {} });
    expect(none.body.error.details.missing.map((m: any) => m.annotationId).sort()).toEqual([t.A.id, t.B.id].sort());
    const noField = await t.revise({ responses: undefined });
    expect(noField.body.error.code).toBe("responses_missing");
    const listed = (await t.json("GET", "/api/registrations")).body.registrations;
    expect(listed.filter((r: any) => r.sha256 === t.sha2)).toHaveLength(0);
  });

  it("频道规则建议不要求回应；写了回应也照存，但复审列表不列它", async () => {
    const t = await boot();
    const withRule = await t.revise({ responses: { [t.A.id]: "a", [t.B.id]: "b", [t.C.id]: "规则会记入建议" } });
    expect(withRule.status).toBe(201);
    expect(withRule.body.responses).toContainEqual({ annotationId: t.C.id, text: "规则会记入建议" });
    expect(withRule.body.recheckItems.map((i: any) => i.annotationId)).toEqual([t.A.id, t.B.id]);
  });

  it("上一份意见没有本期修改：不需要回应即可登记为返修版本", async () => {
    const t = await boot();
    // 另做一份只有频道规则建议的意见（对 v2 审，通过），再对 v3 做返修登记
    const reg = await t.open(t.v2);
    const R = await t.note(t.sha2, { startFrame: 3, text: "只是规则建议", destination: "channel-rule" });
    const ok = await (await t.call("POST", `/api/videos/${t.sha2}/reviews`, { verdict: "approved", contextId: t.cur.contextId })).json();
    expect(reg.sha256).toBe(t.sha2);
    const v3 = join(t.dir, "v3.mp4");
    copyFileSync(v3Source, v3);
    const res = await t.register(v3, { previousRecordPaths: [ok.recordPath] });
    expect(res.status).toBe(201);
    expect(res.body.previousReviewId).toBe(ok.id);
    expect(res.body.recheckItems).toEqual([]);
    expect(R.id).toBeTruthy();
  });

  it("回应文字为空（或全是空白、不是字符串）：被拒并指出是哪条", async () => {
    const t = await boot();
    for (const text of ["", "   ", 5]) {
      const res = await t.revise({ responses: { [t.A.id]: text, [t.B.id]: "好" } });
      expect(res.status, String(text)).toBe(422);
      expect(res.body.error.code).toBe("response_empty");
      expect(res.body.error.details.annotationIds).toEqual([t.A.id]);
    }
  });

  it("回应里有上一份意见中不存在的标注 id：被拒", async () => {
    const t = await boot();
    const res = await t.revise({ responses: { [t.A.id]: "a", [t.B.id]: "b", "not-a-real-id": "x" } });
    expect(res.status).toBe(422);
    expect(res.body.error.code).toBe("response_unknown_annotation");
    expect(res.body.error.details.annotationIds).toEqual(["not-a-real-id"]);
  });

  it("记录文件读不到、不是合法 JSON、不是验收意见记录：被拒并说明原因", async () => {
    const t = await boot();
    const bad = join(t.dir, "bad.json");
    writeFileSync(bad, "{不是 json");
    const notRecord = join(t.dir, "not-record.json");
    writeFileSync(notRecord, JSON.stringify({ hello: "world" }));
    const noAnn = join(t.dir, "no-ann.json");
    writeFileSync(noAnn, JSON.stringify({ id: "x", sha256: t.sha1, annotations: [{ id: "a" }] })); // 标注缺字段
    for (const p of [join(t.dir, "没有这个文件.json"), bad, notRecord, noAnn, t.dir]) {
      const res = await t.revise({ previousRecordPaths: [p] });
      expect(res.status, p).toBe(422);
      expect(res.body.error.code).toBe("previous_record_invalid");
    }
    expect((await t.revise({ previousRecordPaths: ["relative.json"] })).body.error.code).toBe("path_not_absolute");
    const noResp = await t.register(t.v2, { responses: { a: "b" } }); // 有回应没有记录路径
    expect(noResp.status).toBe(400);
  });

  it("新版本和上一份意见的版本相同（校验值一样）：被拒，没有新版本可审", async () => {
    const t = await boot();
    const same = join(t.dir, "copy-of-v1.mp4");
    copyFileSync(t.v1, same);
    const res = await t.register(same, { previousRecordPaths: [t.previousRecordPath], responses: { [t.A.id]: "a", [t.B.id]: "b" } });
    expect(res.status).toBe(409);
    expect(res.body.error.code).toBe("same_version_as_previous");
  });

  it("旧标注内容和回应已存进登记：之后记录文件被删掉，重启服务后复审列表仍在", async () => {
    const t = await boot();
    const reg = (await t.revise()).body;
    chmodSync(t.previousRecordPath, 0o644);
    rmSync(t.previousRecordPath);
    expect(existsSync(t.previousRecordPath)).toBe(false);
    await t.restart();
    const open = await t.openReg(reg.id);
    expect(open.status).toBe(200);
    const view = (await t.json("GET", `/api/videos/${t.sha2}/recheck?context=${t.cur.contextId}`)).body;
    expect(view.items.map((i: any) => [i.annotationId, i.text, i.response])).toEqual([
      [t.A.id, "字幕太小", "已放大到 48 号"],
      [t.B.id, "结尾黑屏", "补了结尾画面"],
    ]);
  });

  it("不再接受直接传 previousReviewId（上一份意见只能由记录文件确定）", async () => {
    const t = await boot();
    const res = await t.register(t.v2, { previousReviewId: t.first.id });
    expect(res.status).toBe(400);
  });
});

describe("同一版本有多份意见的返修登记（C14）", () => {
  /** v1 已有第一份意见（A、B 本期修改，C 规则建议）；再补充提交第二份（D 本期修改，E 规则建议）。 */
  async function twoReviews() {
    const t = await boot();
    const D = await t.note(t.sha1, { startFrame: 40, text: "中段音乐太响" });
    const E = await t.note(t.sha1, { startFrame: 41, text: "以后音量统一", destination: "channel-rule" });
    const second = await (await t.call("POST", `/api/videos/${t.sha1}/reviews`, { verdict: "needs-revision", contextId: t.cur.contextId })).json();
    return { t, D, E, second, all: { [t.A.id]: "已放大到 48 号", [t.B.id]: "补了结尾画面", [D.id]: "音乐降了 6dB" } };
  }

  it("--previous-record 可给多份：回应要覆盖全部记录里的本期修改；记录标识按提交先后全记下，previousReviewId 是最新一份", async () => {
    const { t, D, second, all } = await twoReviews();
    const res = await t.register(t.v2, { previousRecordPaths: [second.recordPath, t.previousRecordPath], responses: all }); // 给的顺序不重要
    expect(res.status).toBe(201);
    expect(res.body.previousReviewIds).toEqual([t.first.id, second.id]); // 按提交先后
    expect(res.body.previousReviewId).toBe(second.id); // 最新一份（兼容旧字段）
    expect(res.body.recheckItems.map((i: any) => i.annotationId)).toEqual([t.A.id, t.B.id, D.id]);
    expect(res.body.responses).toHaveLength(3);
  });

  it("缺任何一份记录里的回应：被拒，指出缺哪条", async () => {
    const { t, D, second, all } = await twoReviews();
    const { [D.id]: _omit, ...partial } = all;
    const res = await t.register(t.v2, { previousRecordPaths: [t.previousRecordPath, second.recordPath], responses: partial });
    expect(res.status).toBe(422);
    expect(res.body.error.code).toBe("responses_missing");
    expect(res.body.error.details.missing).toEqual([{ annotationId: D.id, text: "中段音乐太响" }]);
  });

  it("所有给出的记录必须是同一版本：不同校验值被拒", async () => {
    const { t, second, all } = await twoReviews();
    // 另一个版本（v3）手动审一份，得到校验值不同的记录
    const v3 = join(t.dir, "v3.mp4");
    copyFileSync(v3Source, v3);
    await t.openManual(v3);
    const other = await (await t.call("POST", `/api/videos/${shasum(v3)}/reviews`, { verdict: "approved", contextId: t.cur.contextId })).json();
    const res = await t.register(t.v2, { previousRecordPaths: [second.recordPath, other.recordPath], responses: all });
    expect(res.status).toBe(422);
    expect(res.body.error.code).toBe("previous_records_mixed_versions");
  });

  it("服务端知道该登记还有未被包含的已提交意见：拒绝并列出缺的记录", async () => {
    const { t, second, all } = await twoReviews();
    const res = await t.register(t.v2, { previousRecordPaths: [second.recordPath], responses: all }); // 漏了第一份
    expect(res.status).toBe(409);
    expect(res.body.error.code).toBe("previous_records_incomplete");
    expect(res.body.error.details.missing).toEqual([{ reviewId: t.first.id, recordPath: t.previousRecordPath }]);
    expect(res.body.error.message).toContain(t.first.id);
    // 补上就行
    expect((await t.register(t.v2, { previousRecordPaths: [second.recordPath, t.previousRecordPath], responses: all })).status).toBe(201);
  });

  it("同一份记录给两次只算一份；复审列表列出全部，每条都要核对，核对完才能提交；新记录写全部上一份意见的标识", async () => {
    const { t, D, second, all } = await twoReviews();
    const reg = (await t.register(t.v2, { previousRecordPaths: [t.previousRecordPath, second.recordPath, t.previousRecordPath], responses: all })).body;
    expect(reg.previousReviewIds).toEqual([t.first.id, second.id]);
    expect(reg.recheckItems).toHaveLength(3);
    await t.openReg(reg.id);
    const q = `?context=${t.cur.contextId}`;
    const view = (await t.json("GET", `/api/videos/${t.sha2}/recheck${q}`)).body;
    expect(view).toMatchObject({ active: true, previousReviewId: second.id, previousReviewIds: [t.first.id, second.id] });
    expect(view.items.map((i: any) => i.annotationId)).toEqual([t.A.id, t.B.id, D.id]);
    const submit = (verdict: string) => t.json("POST", `/api/videos/${t.sha2}/reviews`, { verdict, contextId: t.cur.contextId });
    expect((await submit("approved")).body.error.code).toBe("recheck_incomplete");
    for (const id of [t.A.id, t.B.id, D.id]) await t.json("PUT", `/api/videos/${t.sha2}/recheck/${id}${q}`, { result: "resolved" });
    const ok = await submit("approved");
    expect(ok.status).toBe(201);
    const record = JSON.parse(readFileSync(ok.body.recordPath, "utf8"));
    expect(record).toMatchObject({ previousReviewId: second.id, previousReviewIds: [t.first.id, second.id] });
    expect(record.recheck.map((r: any) => r.annotationId)).toEqual([t.A.id, t.B.id, D.id]);
  });

  it("只有一份上一份意见时：previousReviewIds 是只含它的数组，和 previousReviewId 一致", async () => {
    const t = await boot();
    const res = await t.revise();
    expect(res.body.previousReviewIds).toEqual([t.first.id]);
    expect(res.body.previousReviewId).toBe(t.first.id);
  });

  it("旧写法 previousRecordPath（单个路径）不再接受：提示改用 previousRecordPaths；previousRecordPaths 必须是非空数组", async () => {
    const t = await boot();
    const old = await t.register(t.v2, { previousRecordPath: t.previousRecordPath, responses: { [t.A.id]: "a", [t.B.id]: "b" } });
    expect(old.status).toBe(400);
    expect(old.body.error.message).toContain("previousRecordPaths");
    for (const bad of ["x", [], [1]]) expect((await t.register(t.v2, { previousRecordPaths: bad })).status, JSON.stringify(bad)).toBe(400);
  });
});

/** 登记 v2 返修版本并从列表进入，复审的起点。 */
async function reviewing() {
  const t = await boot();
  const reg = (await t.revise()).body;
  const opened = await t.openReg(reg.id);
  expect(opened.status).toBe(200);
  const view = async () => (await t.json("GET", `/api/videos/${t.sha2}/recheck?context=${t.cur.contextId}`)).body;
  const mark = (id: string, result: unknown) => t.json("PUT", `/api/videos/${t.sha2}/recheck/${id}?context=${t.cur.contextId}`, { result });
  const draft = async () => (await t.json("GET", `/api/videos/${t.sha2}/draft`)).body;
  const submit = (verdict: unknown) => t.json("POST", `/api/videos/${t.sha2}/reviews`, { verdict, contextId: t.cur.contextId });
  return { ...t, reg, view, mark, draft, submit };
}

describe("复审：对照列表", () => {
  it("列出上一份意见里的本期修改：旧文字、回应、旧帧号和要跳到的帧；还没有核对结果", async () => {
    const t = await reviewing();
    const v = await t.view();
    expect(v).toMatchObject({ active: true, previousReviewId: t.first.id });
    expect(v.items).toHaveLength(2); // 频道规则建议不在
    expect(v.items[0]).toMatchObject({ annotationId: t.A.id, text: "字幕太小", response: "已放大到 48 号", startFrame: 10, jumpFrame: 10, result: null });
    // 新版本（75 帧）比旧标注的位置（第 90 帧）短：跳到最后一帧
    expect(v.items[1]).toMatchObject({ annotationId: t.B.id, startFrame: 90, jumpFrame: 74, result: null });
  });

  it("旧标注不自动成为新版本的标注，旧框选也不带过来", async () => {
    const t = await reviewing();
    expect((await t.draft()).annotations).toEqual([]);
    expect(JSON.stringify(await t.view())).not.toContain('"rect"');
  });

  it("非返修的登记、手动选片没有复审", async () => {
    const t = await boot();
    const reg = await t.open(t.v2); // 没带上一份意见的登记
    expect((await t.json("GET", `/api/videos/${reg.sha256}/recheck?context=${t.cur.contextId}`)).body).toMatchObject({ active: false, items: [] });
    const r = await t.revise(); // 再登记成返修版本，但手动选片打开同一文件
    expect(r.status).toBe(200);
    await t.openManual(t.v2);
    const ctxQ = `?context=${t.cur.contextId}`;
    expect((await t.json("GET", `/api/videos/${t.sha2}/recheck${ctxQ}`)).body.active).toBe(false);
    expect((await t.json("PUT", `/api/videos/${t.sha2}/recheck/${t.A.id}${ctxQ}`, { result: "resolved" })).status).toBe(409);
    await t.note(t.sha2, { startFrame: 1, text: "随便", destination: "channel-rule" });
    expect((await t.json("POST", `/api/videos/${t.sha2}/reviews`, { verdict: "approved", contextId: t.cur.contextId })).status).toBe(201);
  });
});

describe("复审：逐条核对与带入的标注", () => {
  it("核对结果是草稿，自动保存；服务重启后还在", async () => {
    const t = await reviewing();
    expect((await t.mark(t.A.id, "resolved")).status).toBe(200);
    await t.restart();
    const v = await t.view();
    expect(v.items.map((i: any) => i.result)).toEqual(["resolved", null]);
  });

  it("标为仍有问题：草稿里出现一条本期修改标注——旧文字、旧帧号、无框选、记下来自哪条；超出新版本长度取最后一帧", async () => {
    const t = await reviewing();
    await t.mark(t.A.id, "unresolved");
    await t.mark(t.B.id, "unresolved");
    const { annotations } = await t.draft();
    expect(annotations).toHaveLength(2);
    const a = annotations.find((x: any) => x.carriedFrom === t.A.id);
    const b = annotations.find((x: any) => x.carriedFrom === t.B.id);
    expect(a).toMatchObject({ text: "字幕太小", startFrame: 10, endFrame: null, rect: null, destination: "this-episode" });
    expect(b).toMatchObject({ text: "结尾黑屏", startFrame: 74, endFrame: null, rect: null, destination: "this-episode" });
    // 重复标记不会重复带入
    await t.mark(t.A.id, "unresolved");
    expect((await t.draft()).annotations).toHaveLength(2);
    expect((await t.view()).items.map((i: any) => i.result)).toEqual(["unresolved", "unresolved"]);
  });

  it("带入的标注可以改写文字和位置，但不能改成频道规则建议，也不能单独删除", async () => {
    const t = await reviewing();
    await t.mark(t.A.id, "unresolved");
    const a = (await t.draft()).annotations[0];
    const base = `/api/videos/${t.sha2}/draft/annotations/${a.id}?context=${t.cur.contextId}`;
    const ok = await t.json("PATCH", base, { text: "字幕还是小，改到 60 号", startFrame: 12, rect: { x: 0.2, y: 0.2, w: 0.2, h: 0.2 } });
    expect(ok.status).toBe(200);
    expect(ok.body).toMatchObject({ text: "字幕还是小，改到 60 号", startFrame: 12, carriedFrom: t.A.id });
    expect((await t.json("PATCH", base, { destination: "channel-rule" })).status).toBe(409);
    expect((await t.json("PATCH", base, { destination: "this-episode" })).status).toBe(200);
    expect((await t.json("DELETE", base)).status).toBe(409);
    expect((await t.draft()).annotations).toHaveLength(1);
    // 改写之后再标一次仍有问题：不重复，保留主编改写的内容
    await t.mark(t.A.id, "unresolved");
    const after = (await t.draft()).annotations;
    expect(after).toHaveLength(1);
    expect(after[0].text).toBe("字幕还是小，改到 60 号");
    // 改标为已解决：带入的标注随之移除
    await t.mark(t.A.id, "resolved");
    expect((await t.draft()).annotations).toEqual([]);
  });

  it("带入标注的锁定只在有效的复审上下文里生效：手动重开同一视频后，带入的标注可以像普通标注一样改去向、删除", async () => {
    const t = await reviewing();
    await t.mark(t.A.id, "unresolved");
    await t.mark(t.B.id, "unresolved");
    const [a, b] = (await t.draft()).annotations;
    await t.openManual(t.v2); // 手动重开同一个视频：复审不再有效
    const manual = `?context=${t.cur.contextId}`;
    expect((await t.view()).active).toBe(false);
    expect((await t.json("PATCH", `/api/videos/${t.sha2}/draft/annotations/${a.id}${manual}`, { destination: "channel-rule" })).status).toBe(200);
    expect((await t.json("DELETE", `/api/videos/${t.sha2}/draft/annotations/${b.id}${manual}`)).status).toBe(204);
    expect((await t.draft()).annotations).toHaveLength(1);
  });

  it("复审不再有效（同一版本重新登记成非返修登记）：带入的标注不再被锁定", async () => {
    const t = await reviewing();
    await t.mark(t.A.id, "unresolved");
    const a = (await t.draft()).annotations[0];
    const base = `/api/videos/${t.sha2}/draft/annotations/${a.id}?context=${t.cur.contextId}`;
    expect((await t.json("DELETE", base)).status).toBe(409); // 复审有效时锁着
    const re = await t.register(t.v2); // 同一版本、同一张票重新登记，不带上一份意见：复审作废
    expect(re.status).toBe(200);
    expect(re.body.previousReviewId).toBeNull();
    expect((await t.json("DELETE", base)).status).toBe(204);
  });

  it("带入的标注的口播句子按新版本的时间表重新填，不沿用旧句子", async () => {
    const t = await boot();
    const words = join(t.dir, "words.json");
    // 新版本第 10 帧中点 0.42 秒：时间表里这时在说“新版本的句子。”
    writeFileSync(words, JSON.stringify({ words: [{ text: "新版本的句子。", start: 0.1, end: 1.0 }] }));
    const reg = (await t.revise({ wordTimingPath: words })).body;
    await t.openReg(reg.id);
    await t.json("PUT", `/api/videos/${t.sha2}/recheck/${t.A.id}?context=${t.cur.contextId}`, { result: "unresolved" });
    const a = (await t.json("GET", `/api/videos/${t.sha2}/draft`)).body.annotations[0];
    expect(a.spokenSentence).toBe("新版本的句子。");
  });

  it("核对请求不对：没有这条旧标注 404；结果不是已解决/仍有问题 400；频道规则建议那条不在核对范围", async () => {
    const t = await reviewing();
    expect((await t.mark("nope", "resolved")).status).toBe(404);
    expect((await t.mark(t.C.id, "resolved")).status).toBe(404);
    expect((await t.mark(t.A.id, "maybe")).status).toBe(400);
    expect((await t.mark(t.A.id, undefined)).status).toBe(400);
  });

  it("清除核对结果（result 传 null）：回到未核对，带入的标注移除", async () => {
    const t = await reviewing();
    await t.mark(t.A.id, "unresolved");
    await t.mark(t.A.id, null);
    expect((await t.view()).items[0].result).toBeNull();
    expect((await t.draft()).annotations).toEqual([]);
  });
});

describe("复审不变量：仍有问题的旧标注必有对应的本期修改带入标注（F5）", () => {
  /** 在返修登记里把 A 标为仍有问题（带入一条），再手动重开同一视频并用 act 改带入标注，然后回到原返修登记。 */
  async function manualThenBack(act: (t: Awaited<ReturnType<typeof reviewing>>, carried: any, q: string) => Promise<void>) {
    const t = await reviewing();
    await t.mark(t.A.id, "unresolved");
    const carried = (await t.draft()).annotations[0];
    const registeredCtx = t.cur.contextId;
    await t.openManual(t.v2);
    await act(t, carried, `?context=${t.cur.contextId}`);
    return { t, carried, registeredCtx };
  }
  const del = (t: any, id: string, q: string) => t.json("DELETE", `/api/videos/${t.sha2}/draft/annotations/${id}${q}`);
  const patch = (t: any, id: string, q: string, body: object) => t.json("PATCH", `/api/videos/${t.sha2}/draft/annotations/${id}${q}`, body);

  it("A1：同一复审上下文在两次改登记之间删除带入标注，恢复返修登记后提交被拒", async () => {
    const t = await reviewing();
    expect((await t.mark(t.A.id, "unresolved")).status).toBe(200);
    expect((await t.mark(t.B.id, "resolved")).status).toBe(200);
    const [carried] = (await t.draft()).annotations;
    expect(carried).toMatchObject({ carriedFrom: t.A.id, destination: "this-episode" });

    const plain = await t.register(t.v2);
    expect(plain.status).toBe(200);
    expect(plain.body).toMatchObject({ id: t.reg.id, recheckItems: [] });
    expect((await del(t, carried.id, `?context=${t.cur.contextId}`)).status).toBe(204);
    const restored = await t.revise();
    expect(restored.status).toBe(200);
    expect(restored.body.id).toBe(t.reg.id);
    expect((await t.view()).items[0]).toMatchObject({ annotationId: t.A.id, result: "unresolved", carriedAnnotationId: null });
    expect((await t.draft()).annotations).toEqual([]);

    const before = readdirSync(t.recordDir).sort();
    const sub = await t.submit("needs-revision");
    expect(sub.status).toBe(409);
    expect(sub.body.error).toMatchObject({
      code: "carried_annotation_missing",
      details: { items: [{ annotationId: t.A.id, text: "字幕太小", startFrame: 10 }] },
    });
    expect(sub.body.error.message).toContain("字幕太小");
    expect(readdirSync(t.recordDir).sort()).toEqual(before);
  });

  it("手动删除带入标注 → 回到原返修登记：带入标注已补回 → 提交的记录含它 → 用它登记下一版，复审列表仍有这一条", async () => {
    const { t } = await manualThenBack(async (t, carried, q) => {
      expect((await del(t, carried.id, q)).status).toBe(204);
      expect((await t.draft()).annotations).toEqual([]); // 手动模式下确实可以删（C13 不变）
    });
    const reg = (await t.json("GET", "/api/registrations")).body.registrations.find((r: any) => r.sha256 === t.sha2);
    await t.openReg(reg.id); // 回到有效的复审：服务端补回不变量
    const restored = (await t.draft()).annotations;
    expect(restored).toHaveLength(1);
    expect(restored[0]).toMatchObject({ carriedFrom: t.A.id, text: "字幕太小", startFrame: 10, endFrame: null, rect: null, destination: "this-episode" });
    expect((await t.view()).items.find((i: any) => i.annotationId === t.A.id)).toMatchObject({ result: "unresolved", carriedAnnotationId: restored[0].id });
    // 补回的标注在有效复审里照旧被锁定
    expect((await t.json("DELETE", `/api/videos/${t.sha2}/draft/annotations/${restored[0].id}?context=${t.cur.contextId}`)).status).toBe(409);
    await t.mark(t.B.id, "resolved");
    const sub = await t.submit("needs-revision");
    expect(sub.status).toBe(201);
    const record = JSON.parse(readFileSync(sub.body.recordPath, "utf8"));
    expect(record.annotations).toHaveLength(1);
    expect(record.annotations[0]).toMatchObject({ carriedFrom: t.A.id, destination: "this-episode" });
    expect(record.recheck.find((r: any) => r.annotationId === t.A.id).result).toBe("unresolved");
    // 用这份记录登记下一版：复审列表里仍有这一条（要求对它写回应）
    const v3 = join(t.dir, "v3.mp4");
    copyFileSync(v3Source, v3);
    const noResp = await t.register(v3, { previousRecordPaths: [sub.body.recordPath] });
    expect(noResp.status).toBe(422);
    expect(noResp.body.error.code).toBe("responses_missing");
    const next = await t.register(v3, { previousRecordPaths: [sub.body.recordPath], responses: { [record.annotations[0].id]: "已修" } });
    expect(next.status).toBe(201);
    expect(next.body.recheckItems.map((i: any) => i.annotationId)).toEqual([record.annotations[0].id]);
  });

  it("手动把带入标注的去向改成频道规则建议 → 回到原返修登记：去向被改回本期修改，主编改写的文字保留", async () => {
    const { t } = await manualThenBack(async (t, carried, q) => {
      const r = await patch(t, carried.id, q, { destination: "channel-rule", text: "手动改写的文字", startFrame: 12 });
      expect(r.status).toBe(200);
    });
    const reg = (await t.json("GET", "/api/registrations")).body.registrations.find((r: any) => r.sha256 === t.sha2);
    await t.openReg(reg.id);
    const a = (await t.draft()).annotations;
    expect(a).toHaveLength(1);
    expect(a[0]).toMatchObject({ carriedFrom: t.A.id, destination: "this-episode", text: "手动改写的文字", startFrame: 12 });
    await t.mark(t.B.id, "resolved");
    const sub = await t.submit("needs-revision");
    expect(sub.status).toBe(201);
    expect(JSON.parse(readFileSync(sub.body.recordPath, "utf8")).annotations[0].destination).toBe("this-episode");
  });

  it("手动接管后，原登记页面不能核对也不能提交（not_editor）；点“在这里继续编辑”重新取得编辑权时带入标注被补回，再提交成功", async () => {
    const { t, registeredCtx } = await manualThenBack(async (t, carried, q) => {
      expect((await del(t, carried.id, q)).status).toBe(204);
    });
    t.cur.contextId = registeredCtx; // 页面还在登记上下文里（没有重新打开）
    const markRes = await t.mark(t.B.id, "resolved");
    expect(markRes.status).toBe(409);
    expect(markRes.body.error.code).toBe("not_editor");
    const before = readdirSync(t.recordDir).length;
    const rejected = await t.json("POST", `/api/videos/${t.sha2}/reviews`, { verdict: "needs-revision", contextId: registeredCtx });
    expect(rejected.status).toBe(409);
    expect(rejected.body.error.code).toBe("not_editor");
    expect(readdirSync(t.recordDir).length).toBe(before); // 没写任何记录
    expect((await t.call("POST", `/api/videos/${t.sha2}/edit`, { contextId: registeredCtx })).status).toBe(200);
    const restored = (await t.draft()).annotations;
    expect(restored).toHaveLength(1); // 取得编辑权时守住不变量：带入标注补回
    expect(restored[0]).toMatchObject({ carriedFrom: t.A.id, destination: "this-episode" });
    await t.mark(t.B.id, "resolved");
    expect((await t.submit("needs-revision")).status).toBe(201);
  });

  it("相邻路径：已标为已解决的不会被补回；没有“仍有问题”时进入复审不改草稿（修订号不变）", async () => {
    const t = await reviewing();
    await t.mark(t.A.id, "unresolved");
    await t.mark(t.A.id, "resolved"); // 正当地解除：带入标注随之移除
    const rev = (await t.draft()).revision;
    const reg = (await t.json("GET", "/api/registrations")).body.registrations.find((r: any) => r.sha256 === t.sha2);
    await t.openReg(reg.id);
    const d = await t.draft();
    expect(d.annotations).toEqual([]);
    expect(d.revision).toBe(rev);
  });

  it("相邻路径：手动模式下把带入标注当普通标注提交（手动上下文没有复审）：照常成功，之后回到登记，核对结果已随草稿清空、需重新核对", async () => {
    const { t } = await manualThenBack(async () => {});
    const manualSub = await t.json("POST", `/api/videos/${t.sha2}/reviews`, { verdict: "needs-revision", contextId: t.cur.contextId });
    expect(manualSub.status).toBe(201);
    const reg = (await t.json("GET", "/api/registrations")).body.registrations.find((r: any) => r.sha256 === t.sha2);
    await t.openReg(reg.id);
    const v = await t.view();
    expect(v.items.map((i: any) => i.result)).toEqual([null, null]);
    expect((await t.draft()).annotations).toEqual([]); // 没有“仍有问题”，也就不需要带入
  });
});

describe("复审：提交规则（服务端强制）", () => {
  it("没有全部标完不能提交，指出还没标的旧标注；什么都不写", async () => {
    const t = await reviewing();
    for (const verdict of ["approved", "needs-revision"]) {
      const res = await t.submit(verdict);
      expect(res.status).toBe(409);
      expect(res.body.error.code).toBe("recheck_incomplete");
      expect(res.body.error.details.items.map((i: any) => i.annotationId)).toEqual([t.A.id, t.B.id]);
    }
    await t.mark(t.A.id, "resolved");
    const res = await t.submit("approved");
    expect(res.body.error.code).toBe("recheck_incomplete");
    expect(res.body.error.details.items.map((i: any) => i.annotationId)).toEqual([t.B.id]);
    expect(existsSync(t.recordDir) ? readdirSyncSafe(t.recordDir).length : 0).toBe(1); // 只有第一份意见的记录
  });

  it("全部已解决且没有新增本期修改：可以选通过；记录写明上一份意见和每条旧标注的核对结果和回应", async () => {
    const t = await reviewing();
    await t.mark(t.A.id, "resolved");
    await t.mark(t.B.id, "resolved");
    const res = await t.submit("approved");
    expect(res.status).toBe(201);
    const record = JSON.parse(readFileSync(res.body.recordPath, "utf8"));
    expect(record).toMatchObject({ formatVersion: 1, verdict: "approved", sha256: t.sha2, ticket: 22, previousReviewId: t.first.id, annotations: [] });
    expect(record.recheck).toEqual([
      { annotationId: t.A.id, text: "字幕太小", startFrame: 10, response: "已放大到 48 号", result: "resolved" },
      { annotationId: t.B.id, text: "结尾黑屏", startFrame: 90, response: "补了结尾画面", result: "resolved" },
    ]);
    // 草稿（含核对结果）提交后清空
    expect((await t.view()).items.map((i: any) => i.result)).toEqual([null, null]);
  });

  it("有一条仍有问题：不能选通过；选需返修可以，带入的标注进新记录并写明来自哪条旧标注", async () => {
    const t = await reviewing();
    await t.mark(t.A.id, "resolved");
    await t.mark(t.B.id, "unresolved");
    const denied = await t.submit("approved");
    expect(denied.status).toBe(409);
    expect(denied.body.error.code).toBe("cannot_approve_with_fixes");
    const res = await t.submit("needs-revision");
    expect(res.status).toBe(201);
    const record = JSON.parse(readFileSync(res.body.recordPath, "utf8"));
    expect(record.verdict).toBe("needs-revision");
    expect(record.annotations).toHaveLength(1);
    expect(record.annotations[0]).toMatchObject({ text: "结尾黑屏", startFrame: 74, rect: null, destination: "this-episode", carriedFrom: t.B.id });
    expect(record.recheck.map((r: any) => [r.annotationId, r.result])).toEqual([[t.A.id, "resolved"], [t.B.id, "unresolved"]]);
  });

  it("全部已解决但主编新增了本期修改：不能选通过；新增的标注没有 carriedFrom", async () => {
    const t = await reviewing();
    await t.mark(t.A.id, "resolved");
    await t.mark(t.B.id, "resolved");
    await t.note(t.sha2, { startFrame: 30, text: "新问题" });
    expect((await t.submit("approved")).body.error.code).toBe("cannot_approve_with_fixes");
    const res = await t.submit("needs-revision");
    const record = JSON.parse(readFileSync(res.body.recordPath, "utf8"));
    expect(record.annotations).toHaveLength(1);
    expect(record.annotations[0].carriedFrom).toBeNull();
  });

  it("全部已解决，只新增频道规则建议：可以通过", async () => {
    const t = await reviewing();
    await t.mark(t.A.id, "resolved");
    await t.mark(t.B.id, "resolved");
    await t.note(t.sha2, { startFrame: 30, text: "规则建议", destination: "channel-rule" });
    expect((await t.submit("approved")).status).toBe(201);
  });

  it("上一份意见没有本期修改：复审列表为空，不需要核对即可提交；记录里 recheck 为空列表", async () => {
    const t = await boot();
    await t.open(t.v2);
    await t.note(t.sha2, { startFrame: 3, text: "规则", destination: "channel-rule" });
    const ok = await (await t.call("POST", `/api/videos/${t.sha2}/reviews`, { verdict: "approved", contextId: t.cur.contextId })).json();
    const v3 = join(t.dir, "v3.mp4");
    copyFileSync(v3Source, v3);
    const reg = (await t.register(v3, { previousRecordPaths: [ok.recordPath] })).body;
    await t.openReg(reg.id);
    const sha3 = shasum(v3);
    expect((await t.json("GET", `/api/videos/${sha3}/recheck?context=${t.cur.contextId}`)).body).toMatchObject({ active: true, items: [] });
    const res = await t.json("POST", `/api/videos/${sha3}/reviews`, { verdict: "approved", contextId: t.cur.contextId });
    expect(res.status).toBe(201);
    const record = JSON.parse(readFileSync(res.body.recordPath, "utf8"));
    expect(record).toMatchObject({ previousReviewId: ok.id, recheck: [] });
  });

  it("非复审的记录里这些字段为空：previousReviewId 为 null，recheck 为空列表，标注的 carriedFrom 为 null", async () => {
    const t = await boot();
    expect(JSON.parse(readFileSync(t.previousRecordPath, "utf8"))).toMatchObject({ previousReviewId: null, recheck: [] });
    for (const a of JSON.parse(readFileSync(t.previousRecordPath, "utf8")).annotations) expect(a.carriedFrom).toBeNull();
  });
});

import { readdirSync } from "node:fs";
const readdirSyncSafe = (d: string) => readdirSync(d).filter((f) => f.endsWith(".json"));

describe("返修登记命令", () => {
  const root = join(dirname(fileURLToPath(import.meta.url)), "..");
  const run = async (args: string[], url: string) => {
    try {
      const { stdout, stderr } = await promisify(execFile)(join(root, "node_modules", ".bin", "tsx"), [join(root, "cli", "register.ts"), ...args], {
        encoding: "utf8",
        env: { ...process.env, REVIEW_DESK_URL: url },
      });
      return { status: 0, stdout, stderr };
    } catch (e) {
      const x = e as { code: number; stdout: string; stderr: string };
      return { status: x.code, stdout: x.stdout, stderr: x.stderr };
    }
  };

  it("--previous-record 可以重复给多份：同一版本的多份意见一起登记", async () => {
    const t = await boot();
    const D = await t.note(t.sha1, { startFrame: 40, text: "中段音乐太响" });
    const second = await (await t.call("POST", `/api/videos/${t.sha1}/reviews`, { verdict: "needs-revision", contextId: t.cur.contextId })).json();
    const responses = join(t.dir, "responses-all.json");
    writeFileSync(responses, JSON.stringify({ [t.A.id]: "a", [t.B.id]: "b", [D.id]: "d" }));
    const common = ["--video", t.v2, "--ticket", "22", "--record-dir", t.recordDir, "--repo", t.repo, "--responses", responses];
    const onlyLatest = await run([...common, "--previous-record", second.recordPath], t.url());
    expect(onlyLatest.status).toBe(1);
    expect(onlyLatest.stderr).toContain("previous_records_incomplete");
    expect(onlyLatest.stderr).toContain(t.first.id);
    const both = await run([...common, "--previous-record", t.previousRecordPath, "--previous-record", second.recordPath], t.url());
    expect(both.status, both.stderr).toBe(0);
    expect(both.stdout).toContain("2 份");
    expect((await t.json("GET", "/api/registrations")).body.registrations.find((r: any) => r.sha256 === t.sha2).previousReviewIds).toEqual([t.first.id, second.id]);
  });

  it("--previous-record 加 --responses：缺回应退出码 1 并列出缺哪条；齐全退出码 0", async () => {
    const t = await boot();
    const base = t.url();
    const common = ["--video", t.v2, "--ticket", "22", "--record-dir", t.recordDir, "--repo", t.repo, "--previous-record", t.previousRecordPath];
    const partial = join(t.dir, "partial.json");
    writeFileSync(partial, JSON.stringify({ [t.A.id]: "已放大" }));
    const rejected = await run([...common, "--responses", partial], base);
    expect(rejected.status).toBe(1);
    expect(rejected.stderr).toContain(t.B.id);
    expect(rejected.stderr).toContain("结尾黑屏");
    const full = join(t.dir, "responses.json");
    writeFileSync(full, JSON.stringify({ [t.A.id]: "已放大", [t.B.id]: "补了结尾" }));
    const ok = await run([...common, "--responses", full], base);
    expect(ok.status, ok.stderr).toBe(0);
    expect(ok.stdout).toContain("返修版本");
    expect((await t.json("GET", "/api/registrations")).body.registrations.find((r: any) => r.sha256 === t.sha2).previousReviewId).toBe(t.first.id);
    expect((await run([...common, "--responses", join(t.dir, "不存在.json")], base)).status).toBe(2);
    expect((await run(["--video", t.v2, "--ticket", "22", "--record-dir", t.recordDir, "--repo", t.repo, "--responses", full], base)).status).toBe(2);
  });
});
