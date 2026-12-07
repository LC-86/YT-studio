import { existsSync, readFileSync, symlinkSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { episodeSuite, git, LINES, TYPO, WORDS } from "./support/episode.ts";

const suite = episodeSuite();
afterAll(() => suite.close());
const boot = suite.boot;

const logLines = (path: string) => readFileSync(path, "utf8").trim().split("\n").map((l) => JSON.parse(l));

describe("登记带本期数据目录", () => {
  it("登记字段带 episodeDataDir；没给时间表时默认用其中的 words.json，标注记下当前句子", async () => {
    const t = await boot();
    const r = await t.register();
    expect(r.status).toBe(201);
    expect(r.body).toMatchObject({ episodeDataDir: t.dataDir, wordTimingPath: t.wordsPath });
    const context = await t.open();
    const note = await t.call("POST", `/api/videos/${t.sha}/draft/annotations?context=${context}`, { startFrame: 10, text: "看这里" });
    expect((await note.json()).spokenSentence).toBe("You will recieve a page.");
  });

  it("数据目录在仓库外、是仓库根、经符号链接绕出去、缺 words.json 时拒绝登记", async () => {
    const t = await boot();
    symlinkSync(suite.work, join(t.repo, "outside"));
    for (const [dir, code] of [
      [suite.work, "episode_data_outside_repo"],
      [t.repo, "episode_data_outside_repo"],
      [join(t.repo, "outside"), "episode_data_outside_repo"],
      [t.episode, "episode_data_invalid"],
    ]) {
      const r = await t.register({ episodeDataDir: dir });
      expect([dir, r.body.error?.code]).toEqual([dir, code]);
    }
  });

  it("没带数据目录的登记：改动接口都是 409 edits_unavailable，episodeDataDir 为 null", async () => {
    const t = await boot();
    const r = await t.register({ episodeDataDir: undefined });
    expect(r.body).toMatchObject({ episodeDataDir: null, wordTimingPath: null });
    const context = await t.open({ episodeDataDir: undefined });
    expect((await t.write("GET", "captions", context)).body.error.code).toBe("edits_unavailable");
    expect((await t.edit(context, TYPO, "recieve", "receive")).body.error.code).toBe("edits_unavailable");
    expect((await t.write("POST", "draft/edits/discard", context)).status).toBe(409);
    expect((await t.write("POST", "lease/heartbeat", context)).status).toBe(409);
  });
});

describe("待写改动", () => {
  it("先存草稿、不动文件；captions 返回套上改动后的句子和改过的标记", async () => {
    const t = await boot();
    const context = await t.open();
    const before = t.words();
    expect((await t.edit(context, TYPO, "recieve", "receive")).status).toBe(200);
    expect((await t.edit(context, LINES, [3, 2], [2, 3])).status).toBe(200);
    expect(t.words()).toBe(before);
    expect(git(t.repo, "status", "--porcelain")).toBe("");
    const view = (await t.write("GET", "captions", context)).body.sentences;
    expect(view[0].lines.map((l: { text: string }[]) => l.map((w) => w.text))).toEqual([["You", "will"], ["receive", "a", "page."]]);
    expect(view[0]).toMatchObject({ index: 0, changed: true, textChanged: true, linesChanged: true });
    expect(view[0].lines[1][0]).toMatchObject({ pointer: TYPO, changed: true });
    expect(view[1]).toMatchObject({ index: 1, changed: false });
    expect((await t.draft()).edits).toHaveLength(2);
  });

  it("改前值不对：409 并带当前值，草稿不变", async () => {
    const t = await boot();
    const context = await t.open();
    const r = await t.edit(context, TYPO, "receeve", "receive");
    expect(r.status).toBe(409);
    expect(r.body.error).toMatchObject({ code: "edit_preimage_mismatch", details: { edits: [{ pointer: TYPO, current: "recieve" }] } });
    expect((await t.draft()).edits).toBeUndefined();
  });

  it("同一指针改两次合并成一条（before 保留最初的）；改回原值则删除", async () => {
    const t = await boot();
    const context = await t.open();
    const first = (await t.edit(context, TYPO, "recieve", "receve")).body.edit;
    await t.edit(context, TYPO, "receve", "receive"); // 页面上正显示的待写值当 before 也行
    expect((await t.draft()).edits).toEqual([{ id: first.id, kind: "caption-text", file: "words.json", pointer: TYPO, before: "recieve", after: "receive" }]);
    expect((await t.edit(context, TYPO, "recieve", "recieve")).body).toEqual({ edit: null });
    expect((await t.draft()).edits).toBeUndefined();
  });

  it("单条撤销、放弃全部；同一操作标识重放不重复应用；陈旧修订号被拒", async () => {
    const t = await boot();
    const context = await t.open();
    const body = { kind: "caption-text", pointer: TYPO, before: "recieve", after: "receive" };
    const url = `/api/videos/${t.sha}/draft/edits?context=${context}&opId=${t.opId()}&baseRevision=0`;
    expect((await t.call("PUT", url, body)).status).toBe(200);
    const replay = await t.call("PUT", url, body);
    expect(replay.status).toBe(200);
    expect(replay.headers.get("x-draft-revision")).toBe("1");
    const stale = await t.call("PUT", `/api/videos/${t.sha}/draft/edits?context=${context}&baseRevision=0`, body);
    expect((await stale.json()).error.code).toBe("stale_draft_revision");

    const id = (await t.draft()).edits[0].id;
    expect((await t.write("DELETE", `draft/edits/${id}`, context)).status).toBe(204);
    expect((await t.write("DELETE", `draft/edits/${id}`, context)).body.error.code).toBe("edit_not_found");
    await t.edit(context, TYPO, "recieve", "receive");
    expect((await t.write("POST", "draft/edits/discard", context)).status).toBe(204);
    expect((await t.draft()).edits).toBeUndefined();
  });

  it("别的页面接管编辑权后，旧页面不能再改", async () => {
    const t = await boot();
    const old = await t.open();
    await t.open();
    expect((await t.edit(old, TYPO, "recieve", "receive")).body.error.code).toBe("not_editor");
  });
});

describe("提交：改动和记录同一次提交", () => {
  it("改一个词并通过：远端同一个提交里有 3 个路径，words.json 只有那个词变了，日志多一行", async () => {
    const t = await boot();
    const context = await t.open();
    const before = t.words();
    await t.edit(context, TYPO, "recieve", "receive");
    const parent = t.remoteHead();
    const r = await t.submit(context, "approved");
    expect(r.status).toBe(201);
    expect(r.body.delivery.delivered).toBe(true);

    const head = t.remoteHead();
    expect(git(t.repo, "rev-parse", `${head}~1`)).toBe(parent);
    const record = r.body.recordPath.split("/").pop();
    expect(git(t.repo, "show", "--name-only", "--format=", head).split("\n").sort()).toEqual(
      ["episodes/ep01/data/words.json", "episodes/ep01/edits.jsonl", `episodes/ep01/reviews/${record}`],
    );
    expect(git(t.repo, "log", "-1", "--format=%s", head)).toBe("验收意见：#12 通过（0 条），直接改动 1 处");
    expect(t.words()).toBe(before.replace('"recieve"', '"receive"'));
    expect(git(t.repo, "status", "--porcelain")).toBe("");

    const edit = { by: "editor", reviewId: r.body.id, registrationId: r.body.registrationId, file: "data/words.json", kind: "caption-text", pointer: TYPO, before: "recieve", after: "receive" };
    expect(logLines(t.logPath)).toEqual([{ id: expect.any(String), at: r.body.submittedAt, ...edit }]);
    const saved = JSON.parse(readFileSync(r.body.recordPath, "utf8"));
    expect(saved.edits).toEqual([{ id: expect.any(String), ...edit }]);
    expect(t.outlet.posts[0].body).toContain("### 主编直接改动（1 处）");
    expect(t.outlet.posts[0].body).toContain("You will recieve a page.");
    expect(t.outlet.posts[0].body).toContain("改后：receive");
    expect((await t.draft()).edits).toBeUndefined();

    // 下一场：改动日志只追加
    const first = readFileSync(t.logPath, "utf8");
    const again = await t.open();
    await t.edit(again, TYPO, "receive", "get");
    expect((await t.submit(again)).status).toBe(201);
    expect(readFileSync(t.logPath, "utf8").startsWith(first)).toBe(true);
    expect(logLines(t.logPath)).toHaveLength(2);
  });

  it.each([
    ["缩进", JSON.stringify(WORDS, null, 1) + "\n", 1],
    ["紧凑", JSON.stringify(WORDS), undefined],
  ])("%s排版的 words.json：换字加重新分行后仍是原排版", async (_name, original, indent) => {
    const t = await boot({ words: original });
    const context = await t.open();
    await t.edit(context, TYPO, "recieve", "receive");
    await t.edit(context, LINES, [3, 2], [2, 2, 1]);
    expect((await t.submit(context)).status).toBe(201);
    const expected = structuredClone(WORDS);
    const all = expected.sentences[0].lines.flat();
    all[2].text = "receive";
    expected.sentences[0].lines = [all.slice(0, 2), all.slice(2, 4), all.slice(4)];
    expect(t.words()).toBe(JSON.stringify(expected, null, indent) + (original.endsWith("\n") ? "\n" : ""));
  });

  it("提交前别处改了同一个词：409 列出期望值和当前值，远端没有新提交，什么都没写，草稿保留", async () => {
    const t = await boot();
    const context = await t.open();
    await t.edit(context, TYPO, "recieve", "receive");
    const changed = t.words().replace('"recieve"', '"obtain"');
    writeFileSync(t.wordsPath, changed);
    const head = git(t.repo, "rev-parse", "HEAD");
    const r = await t.submit(context);
    expect(r.status).toBe(409);
    expect(r.body.error).toMatchObject({ code: "edit_preimage_mismatch", details: { edits: [{ pointer: TYPO, expected: "recieve", current: "obtain" }] } });
    expect(git(t.repo, "rev-parse", "HEAD")).toBe(head);
    expect(t.remoteHead()).toBe(head);
    expect(t.words()).toBe(changed);
    expect(existsSync(t.logPath)).toBe(false);
    expect(existsSync(t.recordDir)).toBe(false);
    expect((await t.draft()).edits).toHaveLength(1);
    // 以现在的值为改前值重发后可以提交
    expect((await t.edit(context, TYPO, "obtain", "receive")).status).toBe(200);
    expect((await t.submit(context)).status).toBe(201);
    expect(t.words()).toContain('"receive"');
  });

  it("没有待写改动：记录里没有 edits，只提交记录一个文件", async () => {
    const t = await boot();
    const context = await t.open();
    const r = await t.submit(context);
    expect(r.body.record).not.toHaveProperty("edits");
    expect(r.body.followUps.steps).not.toHaveProperty("edits");
    expect(git(t.repo, "show", "--name-only", "--format=%s").split("\n").filter(Boolean)).toHaveLength(2);
    expect(t.outlet.posts[0].body).not.toContain("直接改动");
  });

  it("同一版本用不带数据目录的方式提交：不写改动，改动留在草稿里", async () => {
    const t = await boot();
    const context = await t.open();
    await t.edit(context, TYPO, "recieve", "receive");
    const before = t.words();
    const other = await t.open({ ticket: 13, episodeDataDir: undefined });
    const r = await t.submit(other);
    expect(r.status).toBe(201);
    expect(r.body.record).not.toHaveProperty("edits");
    expect(t.words()).toBe(before);
    expect((await t.draft()).edits).toHaveLength(1);
  });
});

describe("写文件中途退出，重启后补写", () => {
  it.each(["edits", "edits-log"])("在 %s 处退出：重启后文件和日志写齐、不重复", async (crashAt) => {
    const t = await boot({ crashAt });
    const context = await t.open();
    const original = t.words();
    await t.edit(context, TYPO, "recieve", "receive");
    await t.edit(context, LINES, [3, 2], [2, 3]);
    expect((await t.submit(context)).status).toBe(500);
    expect(t.words() === original).toBe(crashAt === "edits");
    expect(existsSync(t.logPath)).toBe(false);

    await t.restart();
    const words = JSON.parse(t.words());
    expect(words.sentences[0].lines.map((l: { text: string }[]) => l.map((w) => w.text))).toEqual([["You", "will"], ["receive", "a", "page."]]);
    expect(logLines(t.logPath)).toHaveLength(2);
    expect((await t.draft()).edits).toBeUndefined();
    expect((await (await t.call("GET", "/api/followups")).json()).followups).toEqual([]);
    const [pending] = (await (await t.call("GET", "/api/deliveries")).json()).deliveries;
    await t.call("POST", `/api/deliveries/${pending.reviewId}/retry`, {});
    expect(git(t.repo, "show", "--name-only", "--format=", t.remoteHead()).split("\n")).toHaveLength(3);
  });

  it("重启前文件被改成了别的值：不覆盖，标进待补做并说明，不送达", async () => {
    const t = await boot({ crashAt: "edits" });
    const context = await t.open();
    await t.edit(context, TYPO, "recieve", "receive");
    await t.submit(context);
    const changed = t.words().replace('"recieve"', '"obtain"');
    writeFileSync(t.wordsPath, changed);
    const head = t.remoteHead();
    await t.restart();
    expect(t.words()).toBe(changed);
    const [follow] = (await (await t.call("GET", "/api/followups")).json()).followups;
    expect(follow.steps).toMatchObject({ edits: false, delivery: false });
    expect(follow.errors.edits).toContain("没有覆盖");
    expect(follow.errors.delivery).toContain("直接改动还没有写进文件");
    expect((await (await t.call("GET", "/api/deliveries")).json()).deliveries).toEqual([]);
    expect(t.remoteHead()).toBe(head);
  });
});
