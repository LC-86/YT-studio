import { execFile } from "node:child_process";
import { mkdtempSync, realpathSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, relative } from "node:path";

/** 仓库出口：把一份记录文件（连同它带的直接改动文件）单独做成一次 Git 提交并推送。绝不强推，不合并，不变基。 */
export class GitStepError extends Error {
  constructor(
    public code: "detached_head" | "no_remote" | "ambiguous_remote" | "branch_changed" | "commit_failed" | "push_rejected" | "push_failed" | "push_unverified",
    message: string,
  ) {
    super(message);
  }
}

const ZERO = "0000000000000000000000000000000000000000";

function git(repo: string, args: string[], opts: { env?: Record<string, string>; timeoutMs?: number } = {}): Promise<string> {
  return new Promise((ok, fail) => {
    execFile(
      "git",
      ["-C", repo, ...args],
      { encoding: "utf8", timeout: opts.timeoutMs ?? 60_000, env: { ...process.env, GIT_TERMINAL_PROMPT: "0", ...opts.env } },
      (err, stdout, stderr) => {
        if (err) fail(Object.assign(err, { stderr: stderr.trim() }));
        else ok(stdout.trim());
      },
    );
  });
}
const maybe = (repo: string, args: string[]) => git(repo, args).catch(() => null);
const detail = (e: unknown) => ((e as { stderr?: string }).stderr || (e as Error).message || "").trim();

/** 推送目标：检出当前分支，和它在远端的同名分支。分离头指针或没有远端时抛带原因的错，不做任何改动。 */
export async function resolveTarget(repo: string): Promise<{ branch: string; remote: string }> {
  const branch = await maybe(repo, ["symbolic-ref", "--short", "-q", "HEAD"]);
  if (!branch) throw new GitStepError("detached_head", "这个检出处于分离头指针状态（没有当前分支），无法推送到同名分支；请切换到一个分支后重试");
  const configured = await maybe(repo, ["config", "--get", `branch.${branch}.remote`]);
  if (configured && configured !== ".") return { branch, remote: configured };
  const remotes = (await git(repo, ["remote"])).split("\n").filter(Boolean);
  if (remotes.length === 0) throw new GitStepError("no_remote", "这个仓库检出没有配置远端，没有地方可推送；请添加远端后重试");
  if (remotes.includes("origin")) return { branch, remote: "origin" };
  if (remotes.length === 1) return { branch, remote: remotes[0] };
  throw new GitStepError("ambiguous_remote", `分支 ${branch} 没有指定远端，仓库有多个远端（${remotes.join("、")}）且没有 origin，无法确定推送到哪个`);
}

/**
 * 只把 files 这几个路径做成一次提交，接在当前分支顶端。
 * 做法：用临时索引（只含 HEAD 加这些文件）生成提交，再把这几个路径写进真实索引并移动分支；
 * 真实索引里其他已暂存的内容、工作区里未暂存和未跟踪的内容都不会被碰。不运行提交钩子。
 * 这些文件都已经和 HEAD 里一样（上次提交过）就不再产生新提交。返回提交号与第一个文件在仓库里的相对路径。
 */
export async function commitPaths(repo: string, files: string[], message: string, branch: string): Promise<{ sha: string; relPath: string }> {
  const top = realpathSync(await git(repo, ["rev-parse", "--show-toplevel"]));
  const entries: { relPath: string; blob: string }[] = [];
  for (const file of files) {
    entries.push({ relPath: relative(top, realpathSync(file)).split("\\").join("/"), blob: await git(repo, ["hash-object", "-w", "--", file]) });
  }
  const relPath = entries[0].relPath;
  const parent = await maybe(repo, ["rev-parse", "-q", "--verify", `refs/heads/${branch}^{commit}`]);
  if (parent) {
    const inHead = await Promise.all(entries.map((e) => maybe(repo, ["rev-parse", "-q", "--verify", `${parent}:${e.relPath}`])));
    if (entries.every((e, i) => inHead[i] === e.blob)) return { sha: (await lastCommitFor(repo, relPath)) ?? parent, relPath };
  }
  const tmp = mkdtempSync(join(tmpdir(), "review-desk-index-"));
  try {
    const env = { GIT_INDEX_FILE: join(tmp, "index") };
    if (parent) await git(repo, ["read-tree", parent], { env });
    const add = ["update-index", "--add", ...entries.flatMap((e) => ["--cacheinfo", `100644,${e.blob},${e.relPath}`])];
    await git(repo, add, { env });
    const tree = await git(repo, ["write-tree"], { env });
    let sha: string;
    try {
      sha = await git(repo, ["commit-tree", tree, ...(parent ? ["-p", parent] : []), "-m", message]);
    } catch (e) {
      throw new GitStepError("commit_failed", `生成 Git 提交失败：${detail(e)}`);
    }
    // 记下真实索引里这几个路径原来的样子：移动分支失败时还原（原来没有的就去掉）
    const staged = await git(repo, ["--literal-pathspecs", "ls-files", "--stage", "--full-name", "--", ...entries.map((e) => join(top, e.relPath))]);
    try {
      await git(repo, add);
    } catch (e) {
      throw new GitStepError("commit_failed", `更新索引失败（可能有别的 Git 操作正在进行）：${detail(e)}`);
    }
    try {
      await git(repo, ["update-ref", "-m", message, `refs/heads/${branch}`, sha, parent ?? ZERO]);
    } catch (e) {
      const old = new Map(
        staged.split("\n").filter(Boolean).map((line) => {
          const [mode, blob] = line.split(" ");
          return [line.slice(line.indexOf("\t") + 1), `${mode},${blob}`] as const;
        }),
      );
      for (const x of entries) {
        const was = old.get(x.relPath);
        await maybe(repo, was ? ["update-index", "--add", "--cacheinfo", `${was},${x.relPath}`] : ["update-index", "--force-remove", "--", x.relPath]);
      }
      throw new GitStepError("commit_failed", `移动分支失败（分支在提交过程中被改动？）：${detail(e)}`);
    }
    return { sha, relPath };
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
}

/** 普通推送（绝不加 --force）：当前分支 → 远端同名分支，远端没有就创建。被拒时带上远端的拒绝原因。 */
export async function pushBranch(repo: string, target: { branch: string; remote: string }, timeoutMs = 60_000): Promise<void> {
  try {
    await git(repo, ["push", target.remote, `refs/heads/${target.branch}:refs/heads/${target.branch}`], { timeoutMs });
  } catch (e) {
    const err = e as Error & { killed?: boolean };
    if (err.killed) throw new GitStepError("push_failed", "git push 超时");
    const text = detail(e);
    if (/\[(remote )?rejected\]|non-fast-forward|fetch first|stale info/.test(text)) {
      throw new GitStepError("push_rejected", `推送被远端拒绝：分支落后于远端。工作台不会自动合并，请先同步分支（如 git pull --rebase）再点重试。远端说：${text}`);
    }
    throw new GitStepError("push_failed", `git push 失败：${text}`);
  }
}

/** 检出当前所在的分支；分离头指针为 null。 */
export const currentBranch = (repo: string) => maybe(repo, ["symbolic-ref", "--short", "-q", "HEAD"]).then((s) => s || null);

/** a 是不是 b 的祖先（含相等）。任何一个对象本地没有也算“不是”。 */
export const isAncestor = (repo: string, a: string, b: string) =>
  git(repo, ["merge-base", "--is-ancestor", a, b]).then(
    () => true,
    () => false,
  );

/**
 * 推送之后验证：远端（按远端名，即 fetch 地址）的这个分支确实包含记录提交。推送命令成功不等于远端有了它
 * （例如 pushurl 指向别处），所以另查一次；对不上就抛 push_unverified，不算推送成功。
 */
export async function verifyRemoteContains(repo: string, remote: string, branch: string, commit: string, timeoutMs = 60_000): Promise<void> {
  let line: string;
  try {
    line = await git(repo, ["ls-remote", remote, `refs/heads/${branch}`], { timeoutMs });
  } catch (e) {
    throw new GitStepError("push_unverified", `推送后查询远端 ${remote} 的 ${branch} 分支失败，无法确认记录已到远端：${detail(e)}`);
  }
  const remoteTip = line.split(/\s+/)[0];
  if (remoteTip && (remoteTip === commit || (await isAncestor(repo, commit, remoteTip)))) return;
  if (remoteTip) {
    // 远端分支可能已被别人推进到本地不认识的提交：取回来再核对（只更新 FETCH_HEAD，不动工作区和本地分支）
    await git(repo, ["fetch", "--no-tags", remote, `refs/heads/${branch}`], { timeoutMs }).catch(() => null);
    if (await isAncestor(repo, commit, remoteTip)) return;
  }
  throw new GitStepError(
    "push_unverified",
    `推送命令成功了，但远端 ${remote} 的 ${branch} 分支${remoteTip ? "不包含" : "不存在，也没有"}这份记录的提交 ${commit.slice(0, 12)}；不算推送成功。请检查这个检出的远端配置（如 pushurl）后重试`,
  );
}

export const lastCommitFor = (repo: string, relPath: string) => maybe(repo, ["log", "-1", "--format=%H", "--", relPath]).then((s) => s || null);
