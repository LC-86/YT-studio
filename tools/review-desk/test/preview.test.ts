import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { execPreviewOutlet, FakePreviewOutlet, type PreviewOutlet } from "../server/preview.ts";
import { makeVideo } from "./fixtures.ts";
import { episodeSuite, TYPO } from "./support/episode.ts";

const suite = episodeSuite();
afterAll(() => suite.close());
const sample = makeVideo(suite.work, "preview-sample.mp4", { seconds: 1 });

const ARGV = ["render", "--data", "{dataDir}", "--frames", "{fromFrame}-{toFrame}", "--out", "{out}"];
type Booted = Awaited<ReturnType<typeof suite.boot>>;

const configure = (t: Booted, preview: unknown = { cwd: ".", argv: ARGV, padFrames: 30 }) =>
  writeFileSync(join(t.repo, ".review-desk.json"), JSON.stringify({ version: 1, preview }));

async function setup(outlet: PreviewOutlet = new FakePreviewOutlet(sample), opts: { timeoutMs?: number; preview?: unknown } = {}) {
  const t = await suite.boot({ server: { previewOutlet: outlet, previewTimeoutMs: opts.timeoutMs } });
  configure(t, opts.preview);
  const context = await t.open();
  const start = (sentenceIndex: unknown = 0) => t.write("POST", "previews", context, { sentenceIndex });
  const status = async (id: string) => (await t.call("GET", `/api/videos/${t.sha}/previews/${id}`)).json();
  const stream = (id: string) => t.call("GET", `/api/videos/${t.sha}/previews/${id}/stream`);
  const finished = async (id: string) => {
    await expect.poll(async () => (await status(id)).state, { timeout: 15_000 }).not.toBe("running");
    return status(id);
  };
  return { t, context, start, status, stream, finished };
}

const flag = (argv: string[], name: string) => argv[argv.indexOf(name) + 1];

describe("改后预览（假出口）", () => {
  it("按 .review-desk.json 代入占位符；数据是套上待写改动的拷贝，原件不动；渲好能取到 MP4", async () => {
    const fake = new FakePreviewOutlet(sample);
    let rendered = "";
    const outlet: PreviewOutlet = {
      run: (a) => {
        rendered = readFileSync(join(flag(a.argv, "--data"), "words.json"), "utf8");
        return fake.run(a);
      },
    };
    const p = await setup(outlet);
    const original = p.t.words();
    await p.t.edit(p.context, TYPO, "recieve", "receive");
    const r = await p.start(0);
    expect(r.status).toBe(202);
    expect(await p.finished(r.body.previewId)).toMatchObject({ state: "done" });

    const { argv, cwd, out } = fake.runs[0];
    expect(cwd).toBe(p.t.repo);
    expect(flag(argv, "--out")).toBe(out);
    expect(flag(argv, "--data")).not.toBe(p.t.dataDir);
    expect(flag(argv, "--frames")).toBe("0-90"); // 25 fps：0–2.4 秒，前后各 30 帧，起点不小于 0
    expect(rendered).toBe(original.replace('"recieve"', '"receive"'));
    expect(p.t.words()).toBe(original);
    const mp4 = await p.stream(r.body.previewId);
    expect(mp4.status).toBe(200);
    expect(Buffer.from(await mp4.arrayBuffer()).equals(readFileSync(sample))).toBe(true);

    // 终点不超过最后一帧（4 秒 25 帧每秒 = 100 帧）
    await p.finished((await p.start(1)).body.previewId);
    expect(flag(fake.runs[1].argv, "--frames")).toBe("32-99");
  });

  it("同一时刻只跑一个；后点的替换还没开始的那个", async () => {
    const fake = new FakePreviewOutlet(sample);
    fake.hang = true;
    const p = await setup(fake);
    const a = (await p.start()).body.previewId;
    const b = (await p.start()).body.previewId;
    const c = (await p.start()).body.previewId;
    expect(await p.status(a)).toMatchObject({ state: "running" });
    expect(await p.status(b)).toMatchObject({ state: "failed", message: expect.stringContaining("后点的预览") });
    expect(await p.status(c)).toMatchObject({ state: "running", message: expect.stringContaining("排队") });
    expect(fake.runs).toHaveLength(1);
    expect((await p.stream(c)).status).toBe(409);
    fake.hang = false;
    fake.release();
    expect(await p.finished(a)).toMatchObject({ state: "done" });
    expect(await p.finished(c)).toMatchObject({ state: "done" });
    expect(fake.runs).toHaveLength(2);
  });

  it("渲染失败、超时：状态是 failed 并说明原因，之后的预览照常；改动和提交不受影响", async () => {
    const fake = new FakePreviewOutlet(sample);
    fake.failNext = 1;
    const p = await setup(fake, { timeoutMs: 500 });
    expect(await p.finished((await p.start()).body.previewId)).toMatchObject({ state: "failed", message: "模拟的渲染失败" });
    fake.hang = true;
    expect(await p.finished((await p.start()).body.previewId)).toMatchObject({ state: "failed", message: expect.stringContaining("超时") });
    fake.hang = false;
    expect(await p.finished((await p.start()).body.previewId)).toMatchObject({ state: "done" });
    await p.t.edit(p.context, TYPO, "recieve", "receive");
    expect((await p.t.submit(p.context)).status).toBe(201);
  });

  it("缺环境变量：说明缺哪个，不起渲染；设了就代入", async () => {
    const fake = new FakePreviewOutlet(sample);
    const p = await setup(fake, { preview: { argv: ["render", "{env:REVIEW_DESK_TEST_ASSETS}"] } });
    expect(await p.finished((await p.start()).body.previewId)).toMatchObject({ state: "failed", message: expect.stringContaining("REVIEW_DESK_TEST_ASSETS") });
    expect(fake.runs).toHaveLength(0);
    process.env.REVIEW_DESK_TEST_ASSETS = "/素材 根";
    try {
      await p.finished((await p.start()).body.previewId);
      expect(fake.runs[0].argv).toEqual(["render", "/素材 根"]);
    } finally {
      delete process.env.REVIEW_DESK_TEST_ASSETS;
    }
  });

  it("没有配置文件或没有 preview：查询说明不可用，发起预览 409", async () => {
    const p = await setup();
    const available = async () => (await p.t.write("GET", "previews", p.context)).body;
    expect(await available()).toEqual({ available: true, reason: null });
    writeFileSync(join(p.t.repo, ".review-desk.json"), JSON.stringify({ version: 1 }));
    expect(await available()).toEqual({ available: false, reason: "这个仓库没有配置预览命令" });
    expect((await p.start()).body.error).toMatchObject({ code: "preview_unavailable", message: "这个仓库没有配置预览命令" });
  });

  it("拒绝：句子下标不对、改前值对不上、版本不能直接改", async () => {
    const p = await setup();
    expect((await p.start(9)).status).toBe(400);
    expect((await p.start("0")).status).toBe(400);
    await p.t.edit(p.context, TYPO, "recieve", "receive");
    writeFileSync(p.t.wordsPath, p.t.words().replace('"recieve"', '"received"'));
    expect((await p.start()).body.error.code).toBe("edit_preimage_mismatch");
    const plain = await p.t.open({ episodeDataDir: undefined });
    expect((await p.t.write("POST", "previews", plain, { sentenceIndex: 0 })).body.error.code).toBe("edits_unavailable");
  });

  it("预览文件只留最近 5 个；服务重启时清空", async () => {
    const p = await setup();
    const ids: string[] = [];
    for (let i = 0; i < 6; i++) {
      ids.push((await p.start()).body.previewId);
      await p.finished(ids[i]);
    }
    const dir = join(p.t.stateDir, "previews");
    expect(readdirSync(dir).sort()).toEqual(ids.slice(1).sort());
    expect((await p.t.call("GET", `/api/videos/${p.t.sha}/previews/${ids[0]}`)).status).toBe(404);
    await p.t.restart();
    expect(readdirSync(dir)).toEqual([]);
  });
});

describe("真实出口（跑本机小脚本）", () => {
  const script = (code: string) => ({ argv: [process.execPath, "-e", code, "{out}"] });

  it("不过 shell 地按 argv 执行；退出码非 0 时带上命令的输出", async () => {
    const ok = await setup(execPreviewOutlet(), { preview: script("require('fs').writeFileSync(process.argv[1], '$HOME; echo')") });
    const id = (await ok.start()).body.previewId;
    expect(await ok.finished(id)).toMatchObject({ state: "done" });
    expect(await (await ok.stream(id)).text()).toBe("$HOME; echo");

    const bad = await setup(execPreviewOutlet(), { preview: script("console.error('素材找不到'); process.exit(3)") });
    expect(await bad.finished((await bad.start()).body.previewId)).toMatchObject({ state: "failed", message: expect.stringMatching(/退出码 3.*素材找不到/s) });
  });

  it("超时连子进程一起结束", async () => {
    const pidFile = join(suite.work, "grandchild.pid");
    const code = `const c = require('child_process').spawn(process.execPath, ['-e', 'setTimeout(() => {}, 60000)'], { stdio: 'inherit' }); require('fs').writeFileSync(${JSON.stringify(pidFile)}, String(c.pid)); setTimeout(() => {}, 60000)`;
    const p = await setup(execPreviewOutlet(), { timeoutMs: 5000, preview: script(code) });
    expect(await p.finished((await p.start()).body.previewId)).toMatchObject({ state: "failed", message: expect.stringContaining("超时") });
    const pid = Number(readFileSync(pidFile, "utf8"));
    const alive = () => {
      try {
        return process.kill(pid, 0);
      } catch {
        return false;
      }
    };
    await expect.poll(alive, { timeout: 5000 }).toBe(false);
  }, 30_000);
});
