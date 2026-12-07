import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, realpathSync, renameSync, rmSync, rmdirSync, statSync, writeFileSync } from "node:fs";
import { dirname, isAbsolute, join, relative, resolve, sep } from "node:path";
import { MediaError } from "./media.ts";

/**
 * 审片场次租约：主编对某一期有待写改动时占住它，Agent 往期目录写东西前先查。
 * 放在 Git 公共目录里（同一仓库的所有 worktree 都看得到），不在工作区，不会让 git status 变脏。
 */
export interface Lease {
  holder: "review-desk";
  pid: number;
  contextId: string;
  registrationId: string;
  since: string;
  heartbeat: string;
}

export const LEASE_TTL_MS = 15 * 60_000;

const git = (cwd: string, ...args: string[]) => execFileSync("git", ["-C", cwd, ...args], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();

export const repoRoot = (dir: string): string => realpathSync(git(dir, "rev-parse", "--show-toplevel"));

/** 某一期的租约文件。episodeDir 必须在 repoPath 这个检出里。 */
export function leasePath(repoPath: string, episodeDir: string): string {
  const root = repoRoot(repoPath);
  const common = git(root, "rev-parse", "--git-common-dir");
  const rel = relative(root, realpathSync(episodeDir));
  if (isAbsolute(rel) || rel.split(sep)[0] === "..") throw new Error(`期目录不在仓库检出之内：${episodeDir} 不在 ${root} 里`);
  const name = rel === "" ? "__root__" : rel.split(sep).join("__"); // 期目录就是仓库根时没有相对路径
  return join(resolve(root, common), "review-desk", "leases", `${name}.json`);
}

export function readLease(path: string): Lease | null {
  try {
    const l = JSON.parse(readFileSync(path, "utf8")) as Lease;
    return Number.isInteger(l.pid) && typeof l.heartbeat === "string" ? l : null;
  } catch {
    return null; // 没有，或损坏：视为没有
  }
}

const alive = (pid: number) => {
  try {
    process.kill(pid, 0);
    return true;
  } catch (e) {
    return (e as NodeJS.ErrnoException).code === "EPERM";
  }
};

/** 过期原因；仍有效为 null。 */
export function staleReason(l: Lease, now = Date.now()): string | null {
  if (!alive(l.pid)) return `持有进程 ${l.pid} 已经不在`;
  const age = now - Date.parse(l.heartbeat);
  if (!(age <= LEASE_TTL_MS)) return `最后一次续期是 ${l.heartbeat}，超过 15 分钟`;
  return null;
}

const pause = (ms: number) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);

/** 读改写租约文件时互斥（多个进程可能同时动手）：原子创建一个门目录。 */
function exclusively<T>(path: string, fn: () => T): T {
  mkdirSync(dirname(path), { recursive: true });
  const guard = `${path}.guard`;
  for (let attempt = 0; ; attempt++) {
    try {
      mkdirSync(guard);
      break;
    } catch (e) {
      if ((e as NodeJS.ErrnoException).code !== "EEXIST" || attempt >= 200) throw e;
      if (existsSync(guard) && Date.now() - (statSync(guard, { throwIfNoEntry: false })?.mtimeMs ?? Date.now()) > 10_000) rmSync(guard, { recursive: true, force: true }); // 中途退出留下的
      pause(10);
    }
  }
  try {
    return fn();
  } finally {
    rmdirSync(guard);
  }
}

/** 同一服务进程里同一条登记的页面共用一份草稿，算同一个持有方。 */
const ours = (l: Lease, registrationId: string) => l.pid === process.pid && l.registrationId === registrationId;

/**
 * 取得或续期租约。没有、过期 → 新建；本进程里同一登记持有（含主编刷新页面后的新上下文）→ 换成这个上下文、续期，since 不变；
 * 别的登记或别的进程有效持有 → 409 lease_held。
 */
export function acquireLease(path: string, who: { contextId: string; registrationId: string }): Lease {
  return exclusively(path, () => {
    const now = new Date().toISOString();
    const old = readLease(path);
    const mine = !!old && ours(old, who.registrationId);
    if (old && !mine && !staleReason(old))
      throw new MediaError("lease_held", `这一期正在另一处被修改（登记 ${old.registrationId}，进程 ${old.pid}，从 ${old.since} 起）。请先在那边提交或放弃改动`, 409, {
        lease: old,
      });
    const next: Lease = { holder: "review-desk", pid: process.pid, ...who, since: mine ? old!.since : now, heartbeat: now };
    const tmp = `${path}.${process.pid}.tmp`;
    writeFileSync(tmp, JSON.stringify(next, null, 2) + "\n");
    renameSync(tmp, path);
    return next;
  });
}

/** 释放自己持有的租约；别人持有的不动。 */
export function releaseLease(path: string, registrationId: string): void {
  if (!existsSync(path)) return;
  exclusively(path, () => {
    const old = readLease(path);
    if (old && ours(old, registrationId)) rmSync(path, { force: true });
  });
}

/** 只删过期租约（命令行用）。返回删掉的原因；没有租约返回 null；仍有效则抛错。 */
export function releaseStale(path: string): string | null {
  if (!existsSync(path)) return null;
  return exclusively(path, () => {
    const old = readLease(path);
    const reason = old ? staleReason(old) : "租约文件损坏";
    if (!reason) throw new MediaError("lease_held", `租约仍然有效（登记 ${old!.registrationId}，进程 ${old!.pid}），没有删除`, 409);
    rmSync(path, { force: true });
    return reason;
  });
}
