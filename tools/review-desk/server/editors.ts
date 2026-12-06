import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { MediaError } from "./media.ts";

/**
 * 编辑权：草稿按视频校验值唯一，所以“谁能改它”也按校验值：每个版本记一个当前编辑上下文（审片上下文标识）。
 * 打开视频（手动或从列表）即取得编辑权，后开的接管；草稿写、复审核对写、提交都必须来自当前编辑上下文，
 * 否则 409 not_editor，什么都不改。这样同一份草稿任何时候只有一个页面在写，“页面显示的就是服务端草稿”
 * 不需要靠合并或二选一来保证。持久化在状态目录，服务重启后仍有效。
 */
export class Editors {
  private file: string;
  constructor(private stateDir: string) {
    this.file = join(stateDir, "editors.json");
  }

  private read(): Record<string, string> {
    if (!existsSync(this.file)) return {};
    try {
      return JSON.parse(readFileSync(this.file, "utf8"));
    } catch {
      return {};
    }
  }

  holder(sha: string): string | null {
    return this.read()[sha] ?? null;
  }

  acquire(sha: string, contextId: string): void {
    const map = this.read();
    if (map[sha] === contextId) return;
    map[sha] = contextId;
    mkdirSync(this.stateDir, { recursive: true });
    const tmp = `${this.file}.${process.pid}.tmp`;
    writeFileSync(tmp, JSON.stringify(map, null, 2) + "\n");
    renameSync(tmp, this.file);
  }

  /** 不是当前编辑上下文就抛 409 not_editor。 */
  check(sha: string, contextId: string): void {
    if (this.holder(sha) !== contextId)
      throw new MediaError("not_editor", "这个版本已在另一个页面打开，这一页不能再改草稿或提交。要在这一页继续编辑，请点“在这里继续编辑”（会重新载入完整草稿）", 409);
  }
}
