import { acquireStateLock } from "../../server/lock.ts";

// 测试辅助进程：到指定时刻一起去抢状态目录的锁，抢到打印 won，没抢到打印 lost；抢到后占着锁等一会儿再退出。
const [stateDir, startAt] = [process.argv[2], Number(process.argv[3])];
while (Date.now() < startAt) {
  // 忙等到统一的起跑时刻，让几个进程尽量同时动手
}
try {
  const lock = await acquireStateLock(stateDir);
  console.log("won");
  // 一直占着锁，直到测试那边关掉标准输入（说明所有进程都已有结果）：机器忙、进程启动有先后时，赢家也不会提前放锁
  process.stdin.resume();
  await new Promise((r) => process.stdin.on("end", r));
  lock.release();
} catch {
  console.log("lost");
}
