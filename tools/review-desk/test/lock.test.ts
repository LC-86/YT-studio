import { spawn, spawnSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { afterAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { autoRevision, makeVideo, shasum, tempDir } from "./fixtures.ts";

// G2：状态目录独占。服务启动的第一件事是对状态目录取得独占锁（在任何恢复、清理、监听之前）；
// 已有存活的工作台在用同一个状态目录时，后来的明确拒绝、不修改状态目录里的任何东西。
const work = tempDir("review-desk-lock-");
const servers: RunningServer[] = [];
afterAll(async () => {
  await Promise.all(servers.map((s) => s.close()));
});
let n = 0;
const source = makeVideo(work, "source.mp4", { fps: "25", seconds: 4 });
const here = dirname(fileURLToPath(import.meta.url));
const tsx = join(here, "..", "node_modules", ".bin", "tsx");

/** 目录下全部文件的“路径 + 大小 + 修改时间”，用来断言没被改动。 */
function snapshot(dir: string): string[] {
  const out: string[] = [];
  const walk = (d: string) => {
    for (const f of readdirSync(d).sort()) {
      const p = join(d, f);
      const st = statSync(p);
      if (st.isDirectory()) walk(p);
      else out.push(`${p}|${st.size}|${st.mtimeMs}`);
    }
  };
  walk(dir);
  return out;
}

describe("状态目录独占（G2）", () => {
  it("N5 复现：A 把提交停在“预备日志已写、记录未写”，B 用同一状态目录（不同端口）启动被拒；A 的日志原样，A 的提交正常完成", async () => {
    const i = n++;
    const stateDir = join(work, `state-${i}`);
    const videoDir = join(work, `video-${i}`);
    mkdirSync(videoDir, { recursive: true });
    const videoPath = join(videoDir, "成片.mp4");
    copyFileSync(source, videoPath);
    let release!: () => void;
    const gate = new Promise<void>((r) => (release = r));
    const a = await startServer({ stateDir, port: 0, crashPoint: async (step) => void (step === "record" && (await gate)) });
    servers.push(a);
    const call = autoRevision((method, path, body) =>
      fetch(a.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));
    const ctxId = (await (await call("POST", "/api/videos/open", { path: videoPath })).json()).contextId as string;
    const sha = shasum(videoPath);
    await call("POST", `/api/videos/${sha}/draft/annotations`, { startFrame: 5, text: "甲" });
    const submit = call("POST", `/api/videos/${sha}/reviews`, { verdict: "needs-revision", contextId: ctxId });
    await new Promise((r) => setTimeout(r, 300));
    const journals = join(stateDir, "submissions");
    expect(readdirSync(journals).filter((f) => f.endsWith(".json"))).toHaveLength(1); // 预备日志在，记录还没写
    const before = snapshot(stateDir);

    const err = await startServer({ stateDir, port: 0 }).catch((e) => e);
    expect(err).toBeInstanceOf(Error);
    expect(err.code).toBe("state_dir_locked");
    expect(err.message).toContain("已有审片工作台在运行");
    expect(err.message).toContain(a.url); // 能得知地址就写出来
    expect(err.message).toContain(String(process.pid));
    expect(snapshot(stateDir)).toEqual(before); // 状态目录里什么都没动

    release();
    const res = await submit;
    expect(res.status).toBe(201);
    expect(readdirSync(videoDir).filter((f) => f.endsWith(".json"))).toHaveLength(1);
    expect((await (await call("GET", "/api/followups")).json()).followups).toEqual([]);
  });

  it("另一个进程（和 npm start 一样）用同一状态目录启动：打印原因、非零退出、状态目录不变", async () => {
    const stateDir = join(work, `state-${n++}`);
    const a = await startServer({ stateDir, port: 0 });
    servers.push(a);
    const before = snapshot(stateDir);
    const r = spawnSync(tsx, [join(here, "support", "start-server.ts"), stateDir, "0"], { encoding: "utf8" });
    expect(r.status).toBe(1);
    expect(r.stderr).toContain("已有审片工作台在运行");
    expect(snapshot(stateDir)).toEqual(before);
  });

  it("同一端口同一状态目录也先被锁拒绝（而不是先动状态、再因端口冲突退出）", async () => {
    const stateDir = join(work, `state-${n++}`);
    const a = await startServer({ stateDir, port: 0 });
    servers.push(a);
    const port = Number(new URL(a.url).port);
    const before = snapshot(stateDir);
    const err = await startServer({ stateDir, port }).catch((e) => e);
    expect(err.code).toBe("state_dir_locked");
    expect(snapshot(stateDir)).toEqual(before);
  });

  it("关闭时释放：重启照常；启动失败（端口被占）也会释放锁", async () => {
    const stateDir = join(work, `state-${n++}`);
    const a = await startServer({ stateDir, port: 0 });
    expect(existsSync(join(stateDir, "server.lock"))).toBe(true);
    await a.close();
    expect(existsSync(join(stateDir, "server.lock"))).toBe(false);
    const b = await startServer({ stateDir, port: 0 });
    servers.push(b);
    const other = join(work, `state-${n++}`);
    const err = await startServer({ stateDir: other, port: Number(new URL(b.url).port) }).catch((e) => e);
    expect((err as NodeJS.ErrnoException).code).toBe("EADDRINUSE");
    expect(existsSync(join(other, "server.lock"))).toBe(false); // 没占着锁
  });

  it("持有者已不存在的陈旧锁可以接管（也包括写了一半的损坏锁文件）", async () => {
    const dead = spawnSync(process.execPath, ["-e", "process.stdout.write(String(process.pid))"], { encoding: "utf8" });
    const stateDir = join(work, `state-${n++}`);
    mkdirSync(stateDir, { recursive: true });
    writeFileSync(join(stateDir, "server.lock"), JSON.stringify({ pid: Number(dead.stdout), startedAt: "2020-01-01T00:00:00Z", url: "http://127.0.0.1:1" }));
    const a = await startServer({ stateDir, port: 0 });
    servers.push(a);
    expect(JSON.parse(readFileSync(join(stateDir, "server.lock"), "utf8")).pid).toBe(process.pid);
    await a.close();
    writeFileSync(join(stateDir, "server.lock"), "{损坏");
    const b = await startServer({ stateDir, port: 0 });
    servers.push(b);
    expect(JSON.parse(readFileSync(join(stateDir, "server.lock"), "utf8")).pid).toBe(process.pid);
  });
  it("进程号被无关进程占用的陈旧锁：按启动时间认出它不是写锁的工作台，直接接管，不拒绝启动", async () => {
    const unrelated = spawn("sleep", ["30"]); // 活着的无关进程，占着“旧工作台”的进程号
    try {
      const stateDir = join(work, `state-${n++}`);
      mkdirSync(stateDir, { recursive: true });
      // 锁记的是很久以前启动的工作台；这个进程是刚刚才启动的
      writeFileSync(join(stateDir, "server.lock"), JSON.stringify({ pid: unrelated.pid, startedAt: "2020-01-01T00:00:00Z", url: null }));
      const a = await startServer({ stateDir, port: 0 });
      servers.push(a);
      expect(JSON.parse(readFileSync(join(stateDir, "server.lock"), "utf8")).pid).toBe(process.pid);
    } finally {
      unrelated.kill();
    }
  });

  it("两个进程同时接管同一把陈旧锁：每一轮只有一个拿到，另一个被拒", async () => {
    const dead = spawnSync(process.execPath, ["-e", "process.stdout.write(String(process.pid))"], { encoding: "utf8" });
    const rounds = Array.from({ length: 3 }, () => {
      const stateDir = join(work, `state-${n++}`);
      mkdirSync(stateDir, { recursive: true });
      writeFileSync(join(stateDir, "server.lock"), JSON.stringify({ pid: Number(dead.stdout), startedAt: "2020-01-01T00:00:00Z", url: null }));
      return stateDir;
    });
    const startAt = Date.now() + 3000; // 给 tsx 启动留够时间，之后所有进程同时起跑
    const children: ReturnType<typeof spawn>[] = [];
    const run = (stateDir: string) =>
      new Promise<string>((resolve) => {
        const child = spawn(tsx, [join(here, "support", "take-lock.ts"), stateDir, String(startAt)]);
        children.push(child);
        let out = "";
        child.stdout.on("data", (d) => {
          out += d;
          if (out.includes("\n")) resolve(out.trim()); // 有结果了（赢家此后继续占着锁）
        });
        child.on("close", () => resolve(out.trim()));
      });
    const results = await Promise.all(rounds.flatMap((dir) => [run(dir), run(dir)]));
    for (const c of children) c.stdin?.end(); // 全部有结果后才让赢家退出
    for (let i = 0; i < rounds.length; i++) expect([results[2 * i], results[2 * i + 1]].sort(), `第 ${i} 轮`).toEqual(["lost", "won"]);
  }, 30_000);
});
