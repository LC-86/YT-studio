import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { autoRevision, makeVideo, tempDir } from "./fixtures.ts";

const work = tempDir();
let counter = 0;
const servers: RunningServer[] = [];

async function boot(stateDir = join(work, `state-${counter++}`)) {
  const s = await startServer({ stateDir, port: 0 });
  servers.push(s);
  const call = autoRevision((method, path, body) =>
    fetch(s.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));
  const open = async (file: string, transcriptPath?: string) => {
    const res = await call("POST", "/api/videos/open", { path: file, ...(transcriptPath ? { transcriptPath } : {}) });
    return (await res.json()) as { sha256: string; contextId: string };
  };
  const transcript = async (sha: string) => (await call("GET", `/api/videos/${sha}/transcript`)).json();
  const annotate = async (sha: string, body: object) => (await call("POST", `/api/videos/${sha}/draft/annotations`, body)).json();
  return { s, call, open, transcript, annotate, stateDir };
}
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});

const video = makeVideo(work, "t.mp4", { fps: "25", seconds: 4 }); // 100 帧
const words = [
  { text: "Hello", start: 0.4, end: 0.8 },
  { text: "there.", start: 0.8, end: 1.2 },
  { text: "Second", start: 2.0, end: 2.4 },
  { text: "one", start: 2.6, end: 3.0 }, // 句中停顿 2.4–2.6
  { text: "here!", start: 3.0, end: 3.2 },
];
const goodFile = join(work, "good.words.json");
writeFileSync(goodFile, JSON.stringify({ words }));

describe("逐词时间表：词归并成句", () => {
  it("按句末标点（. ? ! 。？！）归并，句子带原文和起止时刻", async () => {
    const { open, transcript } = await boot();
    const { sha256 } = await open(video, goodFile);
    expect(await transcript(sha256)).toMatchObject({
      status: "ok",
      sentences: [
        { text: "Hello there.", start: 0.4, end: 1.2 },
        { text: "Second one here!", start: 2.0, end: 3.2 },
      ],
    });
  });

  it("句末标点后带引号或括号也算句末；破折号、逗号不断句；最后没有标点的词自成一句", async () => {
    const f = join(work, "punct.words.json");
    const w = [
      ["He", 0], ["said", 0.2], ["“stop.”", 0.4], ["Wait —", 1.0], ["no,", 1.3], ["really?)", 1.6], ["tail", 2.2], ["words", 2.4],
    ].map(([text, start]) => ({ text, start, end: (start as number) + 0.15 }));
    writeFileSync(f, JSON.stringify({ words: w }));
    const { open, transcript } = await boot();
    const { sha256 } = await open(video, f);
    const t = await transcript(sha256);
    expect(t.sentences.map((s: { text: string }) => s.text)).toEqual(["He said “stop.”", "Wait — no, really?)", "tail words"]);
  });

  it("v11 样片的样例时间表归并成 8 句，对应原片的 8 个整句", async () => {
    const sample = join(dirname(fileURLToPath(import.meta.url)), "..", "transcripts", "lab-notes-v11.words.json");
    const { open, transcript } = await boot();
    const { sha256 } = await open(video, sample);
    const t = await transcript(sha256);
    expect(t.status).toBe("ok");
    expect(t.sentences).toHaveLength(8);
    expect(t.sentences[0]).toEqual({
      text: "This native Mac app took ten seconds to build — no Xcode, no hosting, and no monthly SaaS fee.",
      start: 0.28,
      end: 5.62,
    });
    expect(t.sentences[7].text).toBe("Here's how it works, five real tools you can install today, and the three catches nobody's talking about.");
  });
});

describe("标注自动记下口播句子", () => {
  it("新建时按起始帧所在时刻填入；句中停顿仍属于该句；句间静音和片尾为空", async () => {
    const { open, annotate } = await boot();
    const { sha256 } = await open(video, goodFile);
    const at = async (startFrame: number) => (await annotate(sha256, { startFrame })).spokenSentence;
    expect(await at(5)).toBeNull(); // 0.2 秒：还没开口
    expect(await at(15)).toBe("Hello there."); // 0.6 秒
    expect(await at(30)).toBeNull(); // 1.2 秒：第一句已结束
    expect(await at(61)).toBe("Second one here!"); // 2.44 秒：句中停顿
    expect(await at(90)).toBeNull(); // 3.6 秒：之后没有口播
  });

  it("改动起始帧后句子随之更新；改别的字段不变；时间段标注按起点算", async () => {
    const { open, annotate, call } = await boot();
    const { sha256 } = await open(video, goodFile);
    const a = await annotate(sha256, { startFrame: 15, endFrame: 70 });
    expect(a.spokenSentence).toBe("Hello there.");
    const url = `/api/videos/${sha256}/draft/annotations/${a.id}`;
    expect((await (await call("PATCH", url, { text: "改字" })).json()).spokenSentence).toBe("Hello there.");
    expect((await (await call("PATCH", url, { startFrame: 60 })).json()).spokenSentence).toBe("Second one here!");
    expect((await (await call("PATCH", url, { startFrame: 5 })).json()).spokenSentence).toBeNull();
  });

  it("客户端不能自己填口播句子", async () => {
    const { open, annotate } = await boot();
    const { sha256 } = await open(video, goodFile);
    expect((await annotate(sha256, { startFrame: 5, spokenSentence: "伪造" })).spokenSentence).toBeNull();
  });

  it("提交后的记录里每条标注都带口播句子字段，原样保留", async () => {
    const { open, annotate, call } = await boot();
    const { sha256, contextId } = await open(video, goodFile);
    await annotate(sha256, { startFrame: 15, text: "a" });
    await annotate(sha256, { startFrame: 5, text: "b" });
    const res = await call("POST", `/api/videos/${sha256}/reviews`, { verdict: "needs-revision", contextId });
    expect(res.status).toBe(201);
    const onDisk = JSON.parse(readFileSync((await res.json()).recordPath, "utf8"));
    expect(onDisk.annotations.map((a: any) => [a.startFrame, a.spokenSentence])).toEqual([
      [5, null],
      [15, "Hello there."],
    ]);
  });
});

describe("没有时间表", () => {
  it("不显示这一栏（状态 none），标注、草稿、提交照常，口播句子字段为空", async () => {
    const { open, annotate, call, transcript } = await boot();
    const { sha256, contextId } = await open(video);
    expect(await transcript(sha256)).toEqual({ status: "none", path: null, sentences: [] });
    const a = await annotate(sha256, { startFrame: 15, text: "x" });
    expect(a.spokenSentence).toBeNull();
    expect((await (await call("GET", `/api/videos/${sha256}/draft`)).json()).annotations).toHaveLength(1);
    const res = await call("POST", `/api/videos/${sha256}/reviews`, { verdict: "needs-revision", contextId });
    expect(res.status).toBe(201);
    expect(JSON.parse(readFileSync((await res.json()).recordPath, "utf8")).annotations[0].spokenSentence).toBeNull();
  });
});

describe("时间表文件有问题", () => {
  const cases: [string, () => string][] = [
    ["不存在", () => join(work, "nope.json")],
    ["不是 JSON", () => { const f = join(work, "bad1.json"); writeFileSync(f, "{oops"); return f; }],
    ["格式不对", () => { const f = join(work, "bad2.json"); writeFileSync(f, JSON.stringify({ words: [{ text: "a", start: "x", end: 1 }] })); return f; }],
    ["词的起止颠倒", () => { const f = join(work, "bad3.json"); writeFileSync(f, JSON.stringify({ words: [{ text: "a", start: 2, end: 1 }] })); return f; }],
    ["没有任何词", () => { const f = join(work, "bad4.json"); writeFileSync(f, JSON.stringify({ words: [] })); return f; }],
  ];
  for (const [name, make] of cases) {
    it(`${name}：照常打开，状态为 error 并给出原因；标注和提交按没有时间表处理`, async () => {
      const file = make();
      const { open, annotate, call, transcript } = await boot();
      const { sha256, contextId } = await open(video, file);
      expect(sha256).toMatch(/^[0-9a-f]{64}$/);
      const t = await transcript(sha256);
      expect(t).toMatchObject({ status: "error", path: file, sentences: [] });
      expect(t.message).toContain(file.includes("nope") ? "不存在" : "时间表");
      expect((await annotate(sha256, { startFrame: 15, text: "x" })).spokenSentence).toBeNull();
      expect((await call("POST", `/api/videos/${sha256}/reviews`, { verdict: "needs-revision", contextId })).status).toBe(201);
    });
  }
});

describe("按版本取时间表路径", () => {
  it("手动指定的路径按版本记在状态目录，重启后仍在（还没重新打开也能取到）", async () => {
    const stateDir = join(work, "persist-state");
    const first = await boot(stateDir);
    const { sha256 } = await first.open(video, goodFile);
    await first.s.close();
    const second = await boot(stateDir);
    expect((await second.transcript(sha256)).status).toBe("ok");
  });

  it("每次打开都以这次的选择为准：指定了就用本次的，换另一个就换，没指定就没有（不沿用旧路径）", async () => {
    const other = join(work, "other.words.json");
    writeFileSync(other, JSON.stringify({ words: [{ text: "NEW PHRASE.", start: 0.4, end: 1.2 }] }));
    const { open, transcript, annotate } = await boot();
    const { sha256 } = await open(video, goodFile);
    expect((await annotate(sha256, { startFrame: 15 })).spokenSentence).toBe("Hello there.");
    await open(video, other); // 同一视频，换了时间表
    expect(await transcript(sha256)).toMatchObject({ status: "ok", path: other });
    expect((await annotate(sha256, { startFrame: 16 })).spokenSentence).toBe("NEW PHRASE.");
    await open(video); // 这次没指定：没有时间表
    expect(await transcript(sha256)).toEqual({ status: "none", path: null, sentences: [] });
    expect((await annotate(sha256, { startFrame: 17 })).spokenSentence).toBeNull();
  });

  it("从待审列表打开：用登记里的时间表路径，登记没带就没有（即使这个版本之前手动指定过）", async () => {
    const { open, call, transcript } = await boot();
    const repo = join(work, `reg-repo-${counter}`);
    mkdirSync(repo, { recursive: true });
    execFileSync("git", ["init", "-q"], { cwd: repo });
    const reg = async (wordTimingPath?: string) =>
      (await (await call("POST", "/api/registrations", { videoPath: video, ticket: 5, recordDir: join(repo, "r"), repoPath: repo, wordTimingPath })).json()).id as string;
    const { sha256 } = await open(video, goodFile); // 手动指定过
    expect((await transcript(sha256)).status).toBe("ok");
    await call("POST", `/api/registrations/${await reg()}/open`); // 登记没带时间表
    expect((await transcript(sha256)).status).toBe("none");
    await call("POST", `/api/registrations/${await reg(goodFile)}/open`);
    expect(await transcript(sha256)).toMatchObject({ status: "ok", path: goodFile });
  });

  it("PUT 可以改指或清除；清除后这一栏消失；路径必须是绝对路径", async () => {
    const { open, call, transcript } = await boot();
    const { sha256 } = await open(video);
    const url = `/api/videos/${sha256}/transcript`;
    expect((await call("PUT", url, { path: goodFile })).status).toBe(200);
    expect((await transcript(sha256)).status).toBe("ok");
    expect((await call("PUT", url, { path: "relative.json" })).status).toBe(400);
    expect((await call("PUT", url, { path: null })).status).toBe(200);
    expect((await transcript(sha256)).status).toBe("none");
  });

  it("时间表文件在运行中被改动后，下一次读取用新内容", async () => {
    const f = join(work, "edit.words.json");
    writeFileSync(f, JSON.stringify({ words: [{ text: "Old.", start: 0, end: 1 }] }));
    const { open, transcript } = await boot();
    const { sha256 } = await open(video, f);
    expect((await transcript(sha256)).sentences[0].text).toBe("Old.");
    writeFileSync(f, JSON.stringify({ words: [{ text: "New one.", start: 0, end: 2 }] }));
    expect((await transcript(sha256)).sentences[0].text).toBe("New one.");
  });
});
