// 查审片场次租约（Agent 改期目录前先查）。只读文件系统和 Git，不需要工作台服务在运行。
import { existsSync, statSync } from "node:fs";
import { resolve } from "node:path";
import { parseArgs } from "node:util";
import { leasePath, readLease, releaseStale, repoRoot, staleReason } from "../server/lease.ts";

const USAGE = `用法：npm run lease -- status  --episode <期目录> [--repo <仓库检出>]
       npm run lease -- release --episode <期目录> [--repo <仓库检出>] --stale

  --episode  期目录（本期数据目录的上一级）
  --repo     仓库检出；不给则按期目录所在的检出
  --stale    release 只删过期租约（不提供删除有效租约的办法）

退出码：0 空闲（含租约已过期）；3 被有效持有；2 参数不对或路径有问题。`;

const fail = (message: string): never => {
  console.error(`${message}\n\n${USAGE}`);
  process.exit(2);
};

let command: string | undefined;
let values: { episode?: string; repo?: string; stale?: boolean } = {};
try {
  const parsed = parseArgs({ allowPositionals: true, strict: true, options: { episode: { type: "string" }, repo: { type: "string" }, stale: { type: "boolean" } } });
  command = parsed.positionals[0];
  values = parsed.values;
} catch (e) {
  fail((e as Error).message);
}
if (command !== "status" && command !== "release") fail("第一个参数要是 status 或 release");
if (!values.episode) fail("缺少参数：--episode");
if (command === "release" && !values.stale) fail("release 必须带 --stale（只能删过期租约）");
const episode = resolve(values.episode!);
if (!existsSync(episode) || !statSync(episode).isDirectory()) fail(`期目录不存在：${episode}`);

let path = "";
try {
  path = leasePath(values.repo ? resolve(values.repo) : repoRoot(episode), episode);
} catch (e) {
  fail((e as Error).message);
}

const lease = readLease(path);
const reason = lease ? staleReason(lease) : null;
const held = lease && !reason;
const describe = () => `持有者 ${lease!.holder}（进程 ${lease!.pid}），登记 ${lease!.registrationId}，起始 ${lease!.since}，最近续期 ${lease!.heartbeat}`;

if (command === "release") {
  if (held) {
    console.log(`租约仍然有效，没有删除：${describe()}`);
    process.exit(3);
  }
  const removed = releaseStale(path);
  console.log(removed ? `已删除过期租约（${removed}）` : "空闲，没有租约可删");
} else if (held) {
  console.log(`被占用：${describe()}`);
  process.exit(3);
} else {
  console.log(lease ? `租约已过期（${reason}），视为空闲` : "空闲");
}
