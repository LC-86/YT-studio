// 本机工作目录（临时文件、缓存）放哪，只在这里决定；Python 一侧是同目录的 workroot.py。见 README.md。
import {existsSync, mkdirSync, mkdtempSync, realpathSync, rmSync, statSync} from "node:fs";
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

// 拒绝盘符相对路径、UNC、设备路径和指向系统盘的 junction。建目录前先查最近的已有父目录。
export const windowsRoot = (dir: string, resolveExisting: (dir: string) => string = realpathSync.native): string => {
  const valid = (p: string) => /^[a-bd-z]:[\\/]/i.test(p) && !/[<>:"|?*\x00-\x1f]/.test(p.slice(2));
  if (!valid(dir)) throw new Error(`RAYCHUI_TMP 必须是非 C: 盘绝对路径：${dir}`);
  const full = path.win32.normalize(dir);
  let parent = full;
  while (parent !== path.win32.dirname(parent) && !existsSync(parent)) parent = path.win32.dirname(parent);
  if (!valid(resolveExisting(parent))) throw new Error(`工作目录指向系统盘或无效盘：${dir}`);
  return full;
};

/** 目录在 /Volumes/<盘名>/ 下时要求这块盘已挂载；返回绝对路径 */
export const requireDisk = (dir: string): string => {
  if (process.platform === "win32") return windowsRoot(dir);
  const full = path.resolve(dir);
  const volume = /^\/Volumes\/[^/]+/.exec(full)?.[0];
  if (volume && !mounted(volume)) {
    throw new Error(`${volume} 没有挂载：临时文件和缓存不写内置盘。请先挂载这块盘，或用 RAYCHUI_TMP 指定别处（要放 ${full}）`);
  }
  return full;
};

/** 本机工作目录（RAYCHUI_TMP，默认 MySSD 的 80-Runtime/tmp），不存在时建好 */
export const workRoot = (): string => {
  const set = process.env.RAYCHUI_TMP || (process.platform === "win32" ? "" : DEFAULT_WORK_ROOT);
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
  if (process.platform === "win32") windowsRoot(parent);
  mkdirSync(parent, {recursive: true});
  const dir = mkdtempSync(path.join(parent, prefix));
  const keys = process.platform === "win32" ? ["TMPDIR", "TEMP", "TMP"] : ["TMPDIR"];
  const before = keys.map((k) => process.env[k]);
  for (const k of keys) process.env[k] = dir;
  const done = () => {
    process.off("exit", done);
    // 刚结束的子进程可能还在收尾写文件：遇到 ENOTEMPTY 稍等重试
    rmSync(dir, {recursive: true, force: true, maxRetries: 5, retryDelay: 100});
    keys.forEach((k, i) => {
      if (before[i] === undefined) delete process.env[k];
      else process.env[k] = before[i];
    });
  };
  process.once("exit", done);
  return {dir, done};
};
