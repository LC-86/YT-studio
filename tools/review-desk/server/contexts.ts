import { randomUUID } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, readdirSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";

/**
 * 审片上下文：每次打开视频（手动，或从待审列表）服务端生成一个，记下“手动”或“登记 id”。
 * 之后的提交必须带这个标识，**提交的目的地只由它决定**，不按视频校验值去猜（同一个视频可能登记到几张票，
 * 也可能被手动打开）。上下文存在状态目录，服务重启后仍然有效；找不到上下文就拒绝提交并要求重新打开。
 */
export interface ReviewContext {
  id: string;
  sha256: string;
  kind: "manual" | "registered";
  /** kind 为 registered 时的登记标识。 */
  registrationId: string | null;
  /** 这次打开用的视频文件路径（手动：记录就存在它旁边；重启后也靠它找回文件）。 */
  videoPath: string;
  openedAt: string;
}

export class ReviewContexts {
  private dir: string;
  constructor(stateDir: string) {
    this.dir = join(stateDir, "contexts");
  }

  create(input: Omit<ReviewContext, "id" | "openedAt">): ReviewContext {
    const context: ReviewContext = { id: `ctx-${randomUUID()}`, openedAt: new Date().toISOString(), ...input };
    mkdirSync(this.dir, { recursive: true });
    const file = join(this.dir, `${context.id}.json`);
    writeFileSync(`${file}.${process.pid}.tmp`, JSON.stringify(context, null, 2) + "\n");
    renameSync(`${file}.${process.pid}.tmp`, file);
    return context;
  }

  get(id: unknown): ReviewContext | null {
    if (typeof id !== "string" || !/^ctx-[\w-]+$/.test(id)) return null;
    const file = join(this.dir, `${id}.json`);
    return existsSync(file) ? (JSON.parse(readFileSync(file, "utf8")) as ReviewContext) : null;
  }

  /**
   * 这一轮审片第一次打开的时间：这个登记的这个版本，晚于 after（上次提交的时间；没提交过为 null）的最早一次打开。
   * 写进验收意见记录的 openedAt，用来算主编看这一版花了多久。
   */
  firstOpenedAt(registrationId: string, sha: string, after: string | null): string | null {
    if (!existsSync(this.dir)) return null;
    let first: string | null = null;
    for (const f of readdirSync(this.dir)) {
      if (!f.endsWith(".json")) continue;
      const c = JSON.parse(readFileSync(join(this.dir, f), "utf8")) as ReviewContext;
      if (c.registrationId !== registrationId || c.sha256 !== sha) continue;
      if (after && c.openedAt <= after) continue;
      if (!first || c.openedAt < first) first = c.openedAt;
    }
    return first;
  }

  /** 某个版本最近一次打开的上下文：只用来找回视频文件（播放、草稿），不决定提交去哪里。 */
  latestForSha(sha: string): ReviewContext | null {
    if (!existsSync(this.dir)) return null;
    let best: ReviewContext | null = null;
    for (const f of readdirSync(this.dir)) {
      if (!f.endsWith(".json")) continue;
      const c = JSON.parse(readFileSync(join(this.dir, f), "utf8")) as ReviewContext;
      if (c.sha256 === sha && (!best || c.openedAt > best.openedAt)) best = c;
    }
    return best;
  }
}
