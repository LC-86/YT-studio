// 本机工作目录（临时文件、缓存）放哪，只在这里决定；Python 一侧是同目录的 workroot.py。见 README.md。
import {mkdirSync, mkdtempSync, rmSync, statSync} from "node:fs";
import path from "node:path";

export const DEFAULT_WORK_ROOT = "/Volumes/MySSD/80-Runtime/tmp";

/** /Volumes 下的盘是不是真的挂着：只剩一个同名空目录时，它和 /Volumes 在同一块盘上 */
const mounted = (volume: string): boolean => {
  try {
    return statSync(volume).dev !== statSync("/Volumes").dev;
  } catch {
    return false;
  }
};

/** 目录在 /Volumes/<盘名>/ 下时要求这块盘已挂载；返回绝对路径 */
export const requireDisk = (dir: string): string => {
  const full = path.resolve(dir);
  const volume = /^\/Volumes\/[^/]+/.exec(full)?.[0];
  if (volume && !mounted(volume)) {
    throw new Error(`${volume} 没有挂载：临时文件和缓存不写内置盘。请先挂载这块盘，或用 RAYCHUI_TMP 指定别处（要放 ${full}）`);
  }
  return full;
};

/** 本机工作目录（RAYCHUI_TMP，默认 MySSD 的 80-Runtime/tmp），不存在时建好 */
export const workRoot = (): string => {
  const set = process.env.RAYCHUI_TMP || DEFAULT_WORK_ROOT;
  if (!path.isAbsolute(set)) throw new Error(`RAYCHUI_TMP 要写绝对路径：${set}`);
  const root = requireDisk(set);
  mkdirSync(root, {recursive: true});
  return root;
};

/**
 * 在 parent（默认工作目录）下建本次运行专用的目录，并把 TMPDIR 指向它：之后的 os.tmpdir()、
 * 子进程、打包和渲染都落在这里。done() 删掉目录并还原 TMPDIR；进程退出时没调过会自动调。
 */
export const useWorkTmp = (prefix: string, parent = workRoot()): {dir: string; done: () => void} => {
  mkdirSync(parent, {recursive: true});
  const dir = mkdtempSync(path.join(parent, prefix));
  const before = process.env.TMPDIR;
  process.env.TMPDIR = dir;
  const done = () => {
    process.off("exit", done);
    // 刚结束的子进程可能还在收尾写文件：遇到 ENOTEMPTY 稍等重试
    rmSync(dir, {recursive: true, force: true, maxRetries: 5, retryDelay: 100});
    if (before === undefined) delete process.env.TMPDIR;
    else process.env.TMPDIR = before;
  };
  process.once("exit", done);
  return {dir, done};
};
