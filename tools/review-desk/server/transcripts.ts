import { existsSync, mkdirSync, readFileSync, renameSync, statSync, writeFileSync } from "node:fs";
import { isAbsolute, join } from "node:path";
import { MediaError } from "./media.ts";
import { readSentences, sentenceAt, TranscriptError, type Sentence } from "./transcript.ts";

export type TranscriptView =
  | { status: "none"; path: null; sentences: [] }
  | { status: "ok"; path: string; sentences: Sentence[] }
  | { status: "error"; path: string; sentences: []; message: string };

/**
 * 版本 → 逐词时间表路径：服务端唯一的入口。
 * 手动选片时指定的时间表、以及（#19 接线后）登记里带的时间表，都经 set 写入。
 * 对应关系存在状态目录 transcripts.json，重启后仍在。
 */
export class Transcripts {
  private file: string;
  private cache = new Map<string, { key: string; sentences: Sentence[] }>();
  constructor(private stateDir: string) {
    this.file = join(stateDir, "transcripts.json");
  }

  private read(): Record<string, string> {
    if (!existsSync(this.file)) return {};
    try {
      return JSON.parse(readFileSync(this.file, "utf8"));
    } catch {
      return {};
    }
  }

  /** 这个版本的时间表路径；没有指定则为 null。 */
  pathFor(sha: string): string | null {
    return this.read()[sha] ?? null;
  }

  /** 指定（或用 null 清除）这个版本的时间表路径。 */
  set(sha: string, path: unknown): void {
    if (path !== null && (typeof path !== "string" || !isAbsolute(path))) throw new MediaError("bad_request", "时间表路径必须是绝对路径", 400);
    const map = this.read();
    if (path === null) delete map[sha];
    else map[sha] = path as string;
    mkdirSync(this.stateDir, { recursive: true });
    const tmp = `${this.file}.${process.pid}.tmp`;
    writeFileSync(tmp, JSON.stringify(map, null, 2));
    renameSync(tmp, this.file);
  }

  /** 读出这个版本的句子；文件有问题时给出原因而不是抛错，调用方按没有时间表处理。 */
  view(sha: string): TranscriptView {
    const path = this.pathFor(sha);
    if (!path) return { status: "none", path: null, sentences: [] };
    try {
      const st = statSync(path, { throwIfNoEntry: false });
      const key = st ? `${st.mtimeMs}:${st.size}` : "missing";
      let hit = this.cache.get(path);
      if (!hit || hit.key !== key) {
        hit = { key, sentences: readSentences(path) };
        this.cache.set(path, hit);
      }
      return { status: "ok", path, sentences: hit.sentences };
    } catch (e) {
      if (e instanceof TranscriptError) return { status: "error", path, sentences: [], message: e.message };
      throw e;
    }
  }

  /** 某一时刻的口播句子原文；没有时间表、时间表有问题或该时刻没有口播都是 null。 */
  sentenceTextAt(sha: string, seconds: number): string | null {
    return sentenceAt(this.view(sha).sentences, seconds)?.text ?? null;
  }
}
