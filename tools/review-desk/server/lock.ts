import { mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";

/**
 * 状态目录独占锁：服务启动的第一件事，在任何恢复、清理、监听之前。
 * 状态目录里的恢复日志、草稿、编辑权都假定只有一个服务在用；第二个服务（哪怕端口不同）会把前一个正在进行的事务当成遗留清掉。
 * 锁是原子创建的 `<状态目录>/server.lock`（写入进程号和地址）。持有者存活：后来的拒绝启动，不动状态目录里的任何东西；
 * 持有者已不存在（陈旧锁、写了一半的损坏锁）：接管。正常关闭时释放。
 */
export class StateLockedError extends Error {
  code = "state_dir_locked";
}

interface LockInfo {
  pid: number;
  startedAt: string;
  url: string | null;
}

const alive = (pid: number) => {
  try {
    process.kill(pid, 0);
    return true;
  } catch (e) {
    return (e as NodeJS.ErrnoException).code === "EPERM"; // 存在但不是我们的进程，也算存活
  }
};

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

export interface StateLock {
  /** 服务开始监听后记下地址，后来者被拒时能告诉用户去哪里找它。 */
  setUrl(url: string): void;
  release(): void;
}

export async function acquireStateLock(stateDir: string): Promise<StateLock> {
  const file = join(stateDir, "server.lock");
  const info: LockInfo = { pid: process.pid, startedAt: new Date().toISOString(), url: null };
  mkdirSync(stateDir, { recursive: true });
  for (let attempt = 0; ; attempt++) {
    try {
      writeFileSync(file, JSON.stringify(info), { flag: "wx" }); // 原子创建：已存在则失败
      break;
    } catch (e) {
      if ((e as NodeJS.ErrnoException).code !== "EEXIST") throw e;
    }
    let held: LockInfo | null = null;
    for (let i = 0; i < 5 && !held; i++) {
      try {
        const parsed = JSON.parse(readFileSync(file, "utf8")) as LockInfo;
        if (Number.isInteger(parsed.pid)) held = parsed;
      } catch {
        await sleep(40); // 持有者可能刚创建、还没写完
      }
    }
    if (held && alive(held.pid))
      throw new StateLockedError(
        `已有审片工作台在运行（进程 ${held.pid}${held.url ? `，地址 ${held.url}` : ""}），它正在使用同一个状态目录 ${stateDir}。请直接用它，或先停掉它再启动；为避免破坏它正在进行的提交，这次没有启动，也没有改动状态目录。`,
      );
    if (attempt >= 3) throw new Error(`没法取得状态目录的锁：${file}`);
    rmSync(file, { force: true }); // 陈旧锁：持有者已不存在，接管（再试一次原子创建）
  }
  const write = (next: LockInfo) => {
    const tmp = `${file}.${process.pid}.tmp`;
    writeFileSync(tmp, JSON.stringify(next));
    renameSync(tmp, file);
  };
  return {
    setUrl(url) {
      info.url = url;
      write(info);
    },
    release() {
      try {
        if ((JSON.parse(readFileSync(file, "utf8")) as LockInfo).pid === process.pid) rmSync(file, { force: true });
      } catch {
        // 锁文件已经没了
      }
    },
  };
}
