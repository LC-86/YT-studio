// 直接改动的测试夹具：临时仓库（带一期底座格式数据）+ 本机裸仓库做远端 + 真实服务。
import { execFileSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { expect } from "vitest";
import { startServer, type RunningServer, type ServerOptions } from "../../server/app.ts";
import { FakeCommentOutlet } from "../../server/outlets.ts";
import { autoRevision, makeVideo, shasum, tempDir } from "../fixtures.ts";

export const git = (cwd: string, ...args: string[]) => execFileSync("git", args, { cwd, encoding: "utf8" }).trim();

const word = (text: string, start: number) => ({ text, start, end: start + 0.4 });

/** 两句：第一句两行（3 + 2 个词），第二句一行。 */
export const WORDS = {
  version: 1,
  sentences: [
    { start: 0, end: 2.4, lines: [[word("You", 0), word("will", 0.4), word("recieve", 0.8)], [word("a", 1.2), word("page.", 2)]] },
    { start: 2.5, end: 3.5, lines: [[word("Next", 2.5), word("one.", 3)]] },
  ],
};

export const TYPO = "/sentences/0/lines/0/2/text";
export const LINES = "/sentences/0/lines";

export function episodeSuite() {
  const work = tempDir();
  const servers: RunningServer[] = [];
  const source = makeVideo(work, "source.mp4", { fps: "25", seconds: 4 });
  let counter = 0;

  async function boot(o: { words?: string; crashAt?: string; server?: ServerOptions } = {}) {
    const n = counter++;
    const stateDir = join(work, `state-${n}`);
    const repo = join(work, `repo-${n}`);
    const bare = join(work, `remote-${n}.git`);
    const episode = join(repo, "episodes", "ep01");
    const dataDir = join(episode, "data");
    const wordsPath = join(dataDir, "words.json");
    const logPath = join(episode, "edits.jsonl");
    const recordDir = join(episode, "reviews");
    mkdirSync(dataDir, { recursive: true });
    writeFileSync(wordsPath, o.words ?? JSON.stringify(WORDS, null, 1) + "\n");
    git(repo, "init", "-q", "-b", "main");
    git(repo, "config", "user.name", "测试");
    git(repo, "config", "user.email", "t@example.com");
    git(repo, "add", ".");
    git(repo, "commit", "-q", "-m", "初始");
    execFileSync("git", ["init", "-q", "--bare", "-b", "main", bare]);
    git(repo, "remote", "add", "origin", bare);
    git(repo, "push", "-q", "-u", "origin", "main");

    const videoPath = join(work, `video-${n}.mp4`);
    copyFileSync(source, videoPath);
    const sha = shasum(videoPath);
    const outlet = new FakeCommentOutlet();
    let server: RunningServer;
    let crashAt = o.crashAt;
    const start = async () => {
      server = await startServer({
        ...o.server,
        stateDir,
        commentOutlet: outlet,
        crashPoint: (step) => {
          if (step === crashAt) throw new Error(`模拟进程在“${step}”这一步退出`);
        },
      });
      servers.push(server);
    };
    await start();
    const call = autoRevision((method, path, body) =>
      fetch(server.url + path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) }));

    const register = async (extra: Record<string, unknown> = {}) => {
      const res = await call("POST", "/api/registrations", { videoPath, ticket: 12, recordDir, repoPath: repo, episodeDataDir: dataDir, ...extra });
      return { status: res.status, body: await res.json() };
    };
    /** 登记并从待审列表打开，返回审片上下文标识（相当于开一个页面）。 */
    const open = async (extra: Record<string, unknown> = {}): Promise<string> => {
      const r = await register(extra);
      expect(r.status).toBeLessThan(300);
      const res = await call("POST", `/api/registrations/${r.body.id}/open`);
      expect(res.status).toBe(200);
      return (await res.json()).video.contextId;
    };
    const write = async (method: string, path: string, context: string, body?: unknown) => {
      const res = await call(method, `/api/videos/${sha}/${path}?context=${context}`, body);
      const text = await res.text();
      return { status: res.status, body: text ? JSON.parse(text) : null };
    };
    const edit = (context: string, pointer: string, before: unknown, after: unknown) =>
      write("PUT", "draft/edits", context, { kind: pointer.endsWith("/text") ? "caption-text" : "caption-lines", pointer, before, after });
    const draft = async () => (await call("GET", `/api/videos/${sha}/draft`)).json();
    const submit = async (context: string, verdict = "approved") => {
      const res = await call("POST", `/api/videos/${sha}/reviews`, { verdict, contextId: context });
      return { status: res.status, body: await res.json() };
    };
    const restart = async () => {
      await server.close();
      crashAt = undefined;
      await start();
    };
    const remoteHead = () => execFileSync("git", ["--git-dir", bare, "rev-parse", "main"], { encoding: "utf8" }).trim();
    const words = () => readFileSync(wordsPath, "utf8");
    return { stateDir, url: () => server.url, close: () => server.close(), work, repo, bare, episode, dataDir, wordsPath, logPath, recordDir, sha, outlet, call, register, open, write, edit, draft, submit, restart, remoteHead, words, opId: randomUUID };
  }

  const close = () => Promise.all(servers.map((s) => s.close()));
  return { boot, close, work };
}
