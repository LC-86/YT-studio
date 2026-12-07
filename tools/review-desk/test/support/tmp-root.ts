import { readdirSync, rmSync } from "node:fs";
import { join } from "node:path";
import { useWorkTmp, workRoot } from "../../../workdir/work-root.ts";

/**
 * 测试的临时目录统一放到本机工作目录（RAYCHUI_TMP，默认在外置盘）下，不写电脑内置盘；测试结束整体删除。
 * 做法：测试开始前建一个本次运行专用的目录，并把 TMPDIR 指向它——测试代码里的 os.tmpdir()
 * （夹具 tempDir、仓库出口的临时索引、gh 替身目录、浏览器的临时文件）都落在这里，工作进程继承该环境变量。
 * 所在的盘没挂载就直接报错停下，不回落到内置盘。
 */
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
  const root = join(workRoot(), "review-desk-tests");
  // 顺手清掉上次被强行中断、进程已不在的运行目录
  let names: string[] = [];
  try {
    names = readdirSync(root);
  } catch {
    // 还没建过
  }
  for (const name of names) {
    const pid = Number(/^run-(\d+)-/.exec(name)?.[1]);
    if (pid && !pidAlive(pid)) rmSync(join(root, name), { recursive: true, force: true });
  }
  return useWorkTmp(`run-${process.pid}-`, root).done;
}
