import { existsSync, realpathSync } from "node:fs";
import { dirname, isAbsolute, join, relative, resolve, sep } from "node:path";

/** 路径里已存在的最深一层先取真实路径（防符号链接绕出去），再接上还不存在的部分。 */
function realpathLoose(p: string): string {
  const rest: string[] = [];
  let cur = p;
  while (!existsSync(cur)) {
    rest.unshift(cur.slice(dirname(cur).length + 1));
    cur = dirname(cur);
  }
  return join(realpathSync(cur), ...rest);
}

/**
 * 每个目标都必须在仓库检出之内，且路径任意一段都不能是 .git（任意层级的 .git、大小写不论）。
 * 字面路径和真实路径（解开符号链接）各查一次；不通过就抛 fail() 给的错。
 */
export function checkInsideRepo(targets: string[], repoPath: string, fail: () => Error): void {
  const ok = (root: string, target: string) => {
    const rel = relative(root, target);
    return (rel === "" || (!rel.startsWith("..") && !isAbsolute(rel))) && !rel.split(sep).some((seg) => seg.toLowerCase() === ".git");
  };
  for (const t of targets) {
    if (!ok(resolve(repoPath), resolve(t))) throw fail();
    if (!ok(realpathSync(repoPath), realpathLoose(t))) throw fail();
  }
}
