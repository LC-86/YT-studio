import { execFileSync } from "node:child_process";
import { linkSync, mkdirSync, readFileSync, renameSync, rmSync, rmdirSync, statSync, unlinkSync, writeFileSync } from "node:fs";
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

/**
 * 锁里记的进程号是否仍是写锁的那个工作台。进程号会被系统回收给无关进程：只看“进程存在”会把它当成工作台，
 * 导致工作台异常退出后启动被拒。这里再看该进程的启动时间——比锁里记的启动时间晚得多，说明已经是另一个进程。
 * 取不到启动时间（ps 不可用、解析失败）时保守地按“还是它”处理。
 */
const sameProcess = (held: LockInfo) => {
  try {
    const started = Date.parse(execFileSync("ps", ["-o", "lstart=", "-p", String(held.pid)], { encoding: "utf8" }).trim());
    const recorded = Date.parse(held.startedAt);
    if (Number.isNaN(started) || Number.isNaN(recorded)) return true;
    return started <= recorded + 5000;
  } catch {
    return true;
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
      // 原子创建：先把完整内容写进自己的临时文件，再硬链接成锁文件（已存在则失败）。
      // 直接 wx 写会短暂留下空文件，别的进程这时读到会当成“损坏的陈旧锁”删掉，导致两个进程都以为自己拿到了锁。
      const mine = `${file}.${process.pid}.new`;
      writeFileSync(mine, JSON.stringify(info));
      try {
        linkSync(mine, file);
      } finally {
        unlinkSync(mine);
      }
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
    if (held && alive(held.pid) && sameProcess(held))
      throw new StateLockedError(
        `已有审片工作台在运行（进程 ${held.pid}${held.url ? `，地址 ${held.url}` : ""}），它正在使用同一个状态目录 ${stateDir}。请直接用它，或先停掉它再启动（若确认该进程并不是审片工作台，可手动删除锁文件 ${file} 后再启动）；为避免破坏它正在进行的提交，这次没有启动，也没有改动状态目录。`,
      );
    if (attempt >= 60) throw new Error(`没法取得状态目录的锁：${file}`);
    // 陈旧锁：持有者已不存在，接管。多个进程同时发现同一把陈旧锁时，只能有一个去删：
    // 先原子创建接管门（目录），拿到的人重读确认锁还是原来那把才删；没拿到的等一会儿再看（那时通常已有新的持有者）。
    const guard = `${file}.takeover`;
    try {
      mkdirSync(guard);
    } catch (e) {
      if ((e as NodeJS.ErrnoException).code !== "EEXIST") throw e;
      try {
        if (Date.now() - statSync(guard).mtimeMs > 10_000) rmdirSync(guard); // 接管者中途退出留下的门
      } catch {
        // 门已经没了
      }
      await sleep(50);
      continue;
    }
    try {
      let current: LockInfo | null = null;
      try {
        current = JSON.parse(readFileSync(file, "utf8")) as LockInfo;
      } catch {
        // 没了或损坏：下面按“可以删”处理
      }
      const stillStale = !current || (held ? current.pid === held.pid && current.startedAt === held.startedAt : !Number.isInteger(current.pid));
      if (stillStale) rmSync(file, { force: true });
    } finally {
      rmdirSync(guard);
    }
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
