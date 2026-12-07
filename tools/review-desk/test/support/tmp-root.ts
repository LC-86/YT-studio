import { existsSync, mkdirSync, mkdtempSync, readdirSync, rmSync } from "node:fs";
import { join } from "node:path";

/**
 * 测试的临时目录统一放到外置盘，不写电脑内置盘；测试结束整体删除。
 * 做法：测试开始前建一个本次运行专用的目录，并把 TMPDIR 指向它——测试代码里的 os.tmpdir()
 * （夹具 tempDir、仓库出口的临时索引、gh 替身目录、浏览器的临时文件）都落在这里，工作进程继承该环境变量。
 * 外置盘没挂载就直接报错停下，不回落到内置盘。
 */
const VOLUME = "/Volumes/MySSD";
const ROOT = process.env.REVIEW_DESK_TEST_TMP_ROOT ?? join(VOLUME, "80-Runtime/tmp/review-desk-tests");

const pidAlive = (pid: number) => {
  try {
    process.kill(pid, 0);
    return true;
  } catch (e) {
    return (e as NodeJS.ErrnoException).code === "EPERM";
  }
};

/** 建本次运行的临时目录并设置 TMPDIR；返回清理函数（删除本次目录）。 */
export function setupTestTmp(): () => void {
  if (!process.env.REVIEW_DESK_TEST_TMP_ROOT && !existsSync(join(VOLUME, "AGENTS.md")))
    throw new Error(`外置盘 ${VOLUME} 没有挂载，测试不会回落写到内置盘。请先挂载外置盘再运行。`);
  mkdirSync(ROOT, { recursive: true });
  // 顺手清掉上次被强行中断、进程已不在的运行目录
  for (const name of readdirSync(ROOT)) {
    const pid = Number(/^run-(\d+)-/.exec(name)?.[1]);
    if (pid && !pidAlive(pid)) rmSync(join(ROOT, name), { recursive: true, force: true });
  }
  const dir = mkdtempSync(join(ROOT, `run-${process.pid}-`));
  process.env.TMPDIR = dir;
  return () => rmSync(dir, { recursive: true, force: true });
}
