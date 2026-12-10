// 在命令行 scripts/render.ts 上验证渲染排队（tools/render-queue）。状态目录和进程清单都是临时的，不碰真实队列。
// 要渲染的用例需要 RAYCHUI_MEDIA_ROOT；工具缺失的用例在渲染前就退出，快检也跑。
import {type ChildProcess, spawn, spawnSync} from "node:child_process";
import {chmodSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {afterEach, beforeEach, describe, expect, it} from "vitest";
import {requestSlot} from "../scripts/lib/render-queue";
import {killRendersUnder, ROOT} from "./support";

const MEDIA = process.env.RAYCHUI_MEDIA_ROOT;
const QUEUE = path.resolve(ROOT, "../../../tools/render-queue/render-queue");
const DATA = path.join(ROOT, "fixtures/v11");

let tmp: string;
let env: NodeJS.ProcessEnv;
let children: ChildProcess[];

beforeEach(() => {
  tmp = mkdtempSync(path.join(tmpdir(), "stage-queue-"));
  // 假进程清单：本机别处正在跑的渲染不该挡住测试
  const processes = path.join(tmp, "ps.json");
  writeFileSync(processes, "[]");
  env = {...process.env, RENDER_QUEUE_DIR: path.join(tmp, "state"), RENDER_QUEUE_PS_FIXTURE: processes, RAYCHUI_TMP: tmp, RAYCHUI_RENDER_SEGMENTS_DIR: path.join(tmp, "segments")};
  delete env.RENDER_QUEUE_TICKET;
  delete env.RENDER_QUEUE_HEAVY_FRAMES;
  delete env.RAYCHUI_RENDER_CONCURRENCY;
  children = [];
});

afterEach(async () => {
  await Promise.all(
    children.map(
      (c) =>
        new Promise<void>((resolve) => {
          if (c.exitCode !== null || c.signalCode !== null) return resolve();
          c.once("exit", () => resolve());
          c.kill("SIGTERM");
        }),
    ),
  );
  // kill -9 留下的渲染浏览器不会自己退出，留着会被本机队列当成队列外渲染
  killRendersUnder(tmp);
  rmSync(tmp, {recursive: true, force: true, maxRetries: 5, retryDelay: 100});
});

const start = (command: string, args: string[]) => {
  const child = spawn(command, args, {cwd: ROOT, env, stdio: ["ignore", "pipe", "pipe"]});
  children.push(child);
  let output = "";
  child.stdout?.on("data", (d) => (output += d));
  child.stderr?.on("data", (d) => (output += d));
  const done = new Promise<number | null>((resolve) => child.once("close", resolve));
  return {child, done, output: () => output};
};

const renderArgs = (out: string, extra: string[] = []) => [
  "scripts/render.ts", "--data", DATA, "--assets", path.join(MEDIA ?? "", "reference/v11/assets"),
  "--out", out, "--frames", "0-29", ...extra,
];
/** 单个 node 进程跑 render.ts：kill -9 打到的就是渲染本身 */
const startRender = (out: string, extra: string[] = []) => start(process.execPath, ["--import", "tsx", ...renderArgs(out, extra)]);

const status = () => JSON.parse(spawnSync(QUEUE, ["status", "--json"], {env, encoding: "utf8"}).stdout);

const until = async (ready: () => unknown, why: () => string, timeoutMs = 300_000) => {
  const end = Date.now() + timeoutMs;
  while (!ready()) {
    if (Date.now() > end) throw new Error(why());
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
};

/** 用一个假任务占住整片位置，release() 放开 */
const occupy = async (extra: string[] = []) => {
  const flag = path.join(tmp, "release");
  const job = start(QUEUE, ["run", "--label", "占位", ...extra, "--", "sh", "-c", `while [ ! -e '${flag}' ]; do sleep 0.2; done`]);
  await until(() => status().current, job.output);
  return {
    release: async () => {
      writeFileSync(flag, "");
      expect(await job.done, job.output()).toBe(0);
    },
  };
};

describe("渲染排队：不需要渲染的", () => {
  it("工具缺失不渲", () => {
    const out = path.join(tmp, "out.mp4");
    const r = spawnSync("npx", ["tsx", ...renderArgs(out)], {
      cwd: ROOT, encoding: "utf8", env: {...env, RENDER_QUEUE_BIN: path.join(tmp, "没有这个工具")},
    });
    expect(r.status).toBe(1);
    expect(r.stderr).toContain("排队工具不可用");
    expect(existsSync(out)).toBe(false);
  });
});

/** 假排队工具：把每次调用的子命令和收到的输入记进 calls，hold 一律放行 */
const fakeTool = () => {
  const calls = path.join(tmp, "calls");
  const tool = path.join(tmp, "fake-queue");
  writeFileSync(tool, `#!/bin/sh\necho "$1" >> '${calls}'\nif [ "$1" = hold ]; then echo "GRANTED 1 8"; cat >> '${calls}'; fi\n`);
  chmodSync(tool, 0o755);
  return {tool, calls: () => readFileSync(calls, "utf8").split("\n").filter(Boolean)};
};

describe("渲染排队：和工具的对话", () => {
  it("一启动先登记准备中，校验数据、取小炸之前就登记", () => {
    const fake = fakeTool();
    const r = spawnSync("npx", ["tsx", "scripts/render.ts", "--data", path.join(tmp, "没有数据"), "--out", path.join(tmp, "out.mp4")], {
      cwd: ROOT, encoding: "utf8", env: {...env, RENDER_QUEUE_BIN: fake.tool},
    });
    expect(r.status).toBe(1);
    expect(fake.calls()).toEqual(["prepare"]);
  });

  it.each([[0, "done"], [1, "failed 1"]])("放开位置时回报退出码 %i", async (code, line) => {
    const fake = fakeTool();
    process.env.RENDER_QUEUE_BIN = fake.tool;
    try {
      const got = await requestSlot({frames: 5000, out: path.join(tmp, "out.mp4")}, () => {});
      if (!got.ok) throw new Error(got.message);
      await got.slot.release(code);
    } finally {
      delete process.env.RENDER_QUEUE_BIN;
    }
    expect(fake.calls()).toEqual(["hold", line]);
  });
});

describe.skipIf(!MEDIA)("渲染排队：整片", {timeout: 600_000}, () => {
  it("长的被挡", async () => {
    env.RENDER_QUEUE_HEAVY_FRAMES = "10";
    const blocker = await occupy();
    const out = path.join(tmp, "out.mp4");
    const render = startRender(out);
    await until(() => render.output().includes("排队中") || render.child.exitCode !== null, render.output);
    expect(render.output()).toContain("排队中，前面 1 条");
    expect(existsSync(out)).toBe(false);
    await blocker.release();
    expect(await render.done, render.output()).toBe(0);
    expect(existsSync(out)).toBe(true);
    expect(status().recent).toHaveLength(2);
  });

  it("短的不挡", async () => {
    const blocker = await occupy();
    const out = path.join(tmp, "out.mp4");
    const render = startRender(out);
    expect(await render.done, render.output()).toBe(0);
    expect(existsSync(out)).toBe(true);
    expect(render.output()).not.toContain("排队中");
    expect(status().current?.label).toBe("占位");
    await blocker.release();
  });

  it("并发由队列定", async () => {
    env.RENDER_QUEUE_HEAVY_FRAMES = "10";
    const render = startRender(path.join(tmp, "out.mp4"), ["--concurrency", "1"]);
    expect(await render.done, render.output()).toBe(0);
    expect(render.output()).toContain("整片渲染独占机器：并发 8（忽略 --concurrency 1）");
  });

  it("失败也放锁", async () => {
    env.RENDER_QUEUE_HEAVY_FRAMES = "10";
    const render = startRender(path.join(tmp, "out.mp4"));
    await until(() => render.output().includes("整片渲染独占机器") || render.child.exitCode !== null, render.output);
    expect(render.output()).toContain("整片渲染独占机器");
    render.child.kill("SIGKILL");
    await render.done;
    await until(() => !status().current, () => "渲染进程被杀后锁没放开", 15_000);
    const next = spawnSync(QUEUE, ["run", "--", "date"], {env, encoding: "utf8", timeout: 15_000});
    expect(next.status, next.stderr).toBe(0);
    expect(next.stderr).not.toContain("排队中");
  });

  it("没出片记失败和退出码", async () => {
    env.RENDER_QUEUE_HEAVY_FRAMES = "10";
    // 输出目录不是空的：排到位置以后才发现，报错退出
    const render = startRender(tmp, ["--sequence"]);
    expect(await render.done, render.output()).toBe(1);
    const journal = readFileSync(path.join(env.RENDER_QUEUE_DIR as string, "journal.jsonl"), "utf8").trim().split("\n").map((l) => JSON.parse(l));
    expect(journal.at(-1)).toMatchObject({event: "失败", code: 1});
  });

  it("已在队里不重复排", async () => {
    env.RENDER_QUEUE_HEAVY_FRAMES = "10";
    const out = path.join(tmp, "out.mp4");
    const render = start(QUEUE, ["run", "--", "npx", "tsx", ...renderArgs(out)]);
    expect(await render.done, render.output()).toBe(0);
    expect(existsSync(out)).toBe(true);
    expect(status().recent).toHaveLength(1);
  });

  it("同一输出已在队里时不渲", async () => {
    env.RENDER_QUEUE_HEAVY_FRAMES = "10";
    const out = path.join(tmp, "out.mp4");
    const blocker = await occupy(["--out", out]);
    const render = startRender(out);
    expect(await render.done, render.output()).toBe(1);
    expect(render.output()).toContain("输出已在排队");
    expect(existsSync(out)).toBe(false);
    await blocker.release();
  });
});
