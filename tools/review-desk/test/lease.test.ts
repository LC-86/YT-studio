import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { afterAll, describe, expect, it } from "vitest";
import { episodeSuite, git, TYPO } from "./support/episode.ts";

const suite = episodeSuite();
afterAll(() => suite.close());
const boot = suite.boot;
type T = Awaited<ReturnType<typeof boot>>;

const root = fileURLToPath(new URL("..", import.meta.url));
const cli = (...args: string[]) => {
  const r = spawnSync(join(root, "node_modules/.bin/tsx"), ["cli/lease.ts", ...args], { cwd: root, encoding: "utf8" });
  return { code: r.status, out: r.stdout.trim() };
};
const status = (t: T, repo = t.repo, episode = t.episode) => cli("status", "--episode", episode, "--repo", repo);

// 租约文件的位置和内容是对 Agent 公开的约定
const leaseFile = (t: T) => join(t.repo, ".git", "review-desk", "leases", "episodes__ep01.json");
const readLease = (t: T) => JSON.parse(readFileSync(leaseFile(t), "utf8"));
const plant = (t: T, over: object) => {
  const now = new Date().toISOString();
  mkdirSync(dirname(leaseFile(t)), { recursive: true });
  writeFileSync(leaseFile(t), JSON.stringify({ holder: "review-desk", pid: process.pid, contextId: "ctx-other", registrationId: "reg-99-x", since: now, heartbeat: now, ...over }));
};
const deadPid = () => Number(execFileSync(process.execPath, ["-e", "process.stdout.write(String(process.pid))"], { encoding: "utf8" }));
const registrationId = async (t: T) => (await t.register()).body.id;

describe("审片场次租约", () => {
  it("第一条待写改动取得；放弃或清空即释放；不弄脏工作区", async () => {
    const t = await boot();
    const context = await t.open();
    expect(existsSync(leaseFile(t))).toBe(false);
    await t.edit(context, TYPO, "recieve", "receive");
    expect(readLease(t)).toMatchObject({ holder: "review-desk", pid: process.pid, contextId: context, registrationId: await registrationId(t) });
    expect(git(t.repo, "status", "--porcelain")).toBe("");
    await t.write("POST", "draft/edits/discard", context);
    expect(existsSync(leaseFile(t))).toBe(false);

    await t.edit(context, TYPO, "recieve", "receive");
    await t.edit(context, TYPO, "recieve", "recieve"); // 改回原值，清空
    expect(existsSync(leaseFile(t))).toBe(false);
  });

  it("提交成功后释放", async () => {
    const t = await boot();
    const context = await t.open();
    await t.edit(context, TYPO, "recieve", "receive");
    expect(existsSync(leaseFile(t))).toBe(true);
    expect((await t.submit(context)).status).toBe(201);
    expect(existsSync(leaseFile(t))).toBe(false);
  });

  it("同一登记刷新页面：新上下文接过旧租约，since 不变", async () => {
    const t = await boot();
    const first = await t.open();
    await t.edit(first, TYPO, "recieve", "receive");
    const since = readLease(t).since;
    const second = await t.open();
    expect((await t.edit(second, "/sentences/1/lines/0/0/text", "Next", "Last")).status).toBe(200);
    expect(readLease(t)).toMatchObject({ contextId: second, since });
    expect((await t.write("POST", "draft/edits/discard", second)).status).toBe(204);
    expect(existsSync(leaseFile(t))).toBe(false);
  });

  it.each([
    ["另一条登记", async () => ({ registrationId: "reg-99-x", pid: process.pid })],
    ["另一个进程（即使登记相同）", async (t: T) => ({ registrationId: await registrationId(t), pid: process.ppid })],
  ])("被%s有效持有：409 lease_held，草稿和租约都不变", async (_name, holder) => {
    const t = await boot();
    const context = await t.open();
    plant(t, await holder(t));
    const before = readFileSync(leaseFile(t), "utf8");
    const r = await t.edit(context, TYPO, "recieve", "receive");
    expect(r.status).toBe(409);
    expect(r.body.error.code).toBe("lease_held");
    expect((await t.draft()).edits).toBeUndefined();
    expect(readFileSync(leaseFile(t), "utf8")).toBe(before);
  });

  it.each([
    ["持有进程已不在", () => ({ pid: deadPid() })],
    ["超过 15 分钟没续期", () => ({ heartbeat: new Date(Date.now() - 16 * 60_000).toISOString() })],
  ])("过期（%s）的租约可以直接接管", async (_name, over) => {
    const t = await boot();
    const context = await t.open();
    plant(t, over());
    expect((await t.edit(context, TYPO, "recieve", "receive")).status).toBe(200);
    expect(readLease(t)).toMatchObject({ contextId: context, pid: process.pid });
  });

  it("续期：有待写改动才更新 heartbeat；没有改动时不占租约", async () => {
    const t = await boot();
    const context = await t.open();
    expect((await t.write("POST", "lease/heartbeat", context)).body).toEqual({ held: false });
    expect(existsSync(leaseFile(t))).toBe(false);
    await t.edit(context, TYPO, "recieve", "receive");
    const old = { ...readLease(t), heartbeat: new Date(Date.now() - 5 * 60_000).toISOString() };
    writeFileSync(leaseFile(t), JSON.stringify(old));
    const r = await t.write("POST", "lease/heartbeat", context);
    expect(r.body.held).toBe(true);
    expect(readLease(t).heartbeat > old.heartbeat).toBe(true);
    await t.open(); // 别的页面接管编辑权后，旧页面不能续期
    expect((await t.write("POST", "lease/heartbeat", context)).body.error.code).toBe("not_editor");
  });
});

describe("npm run lease", () => {
  it("空闲 0；被有效持有 3 并打印持有者；过期 0；同一仓库的另一个 worktree 也看得到", async () => {
    const t = await boot();
    expect(status(t)).toEqual({ code: 0, out: "空闲" });

    const context = await t.open();
    await t.edit(context, TYPO, "recieve", "receive");
    const held = status(t);
    expect(held.code).toBe(3);
    expect(held.out).toContain(await registrationId(t));
    expect(held.out).toContain(readLease(t).since);

    const tree = `${t.repo}-tree`;
    git(t.repo, "worktree", "add", "-q", tree, "-b", "agent");
    expect(status(t, tree, join(tree, "episodes", "ep01")).code).toBe(3);
    expect(cli("release", "--episode", t.episode, "--stale").code).toBe(3); // 有效租约不删
    expect(existsSync(leaseFile(t))).toBe(true);

    plant(t, { pid: deadPid() });
    const stale = status(t);
    expect(stale.code).toBe(0);
    expect(stale.out).toMatch(/^租约已过期（.+），视为空闲$/);
    expect(cli("release", "--episode", t.episode, "--stale").code).toBe(0);
    expect(existsSync(leaseFile(t))).toBe(false);
    expect(cli("release", "--episode", t.episode).code).toBe(2);
  }, 60_000); // 起 7 次命令行进程，机器忙时远超默认的 5 秒
});
