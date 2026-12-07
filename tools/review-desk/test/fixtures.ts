import { execFileSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

export function tempDir(prefix = "review-desk-"): string {
  return mkdtempSync(join(tmpdir(), prefix));
}

/** 用 ffmpeg 现场生成几秒钟的小视频（画面带递增时间码，声音为正弦波）。 */
export function makeVideo(
  dir: string,
  name: string,
  opts: { fps?: string; seconds?: number; vcodec?: string; acodec?: string | null } = {},
): string {
  const { fps = "25", seconds = 2, vcodec = "libx264", acodec = "aac" } = opts;
  const out = join(dir, name);
  const args = ["-v", "error", "-y", "-f", "lavfi", "-i", `testsrc2=size=320x180:rate=${fps}:duration=${seconds}`];
  if (acodec) args.push("-f", "lavfi", "-i", `sine=frequency=440:duration=${seconds}`);
  args.push("-c:v", vcodec);
  if (vcodec === "libx264") args.push("-pix_fmt", "yuv420p");
  if (acodec) args.push("-c:a", acodec, "-shortest");
  else args.push("-an");
  args.push(out);
  execFileSync("ffmpeg", args);
  return out;
}

/**
 * 可变帧率的 H.264 + AAC MP4：先 25 帧每秒走 1 秒，之后每 5 帧只留 1 帧（时间戳不均匀），按帧时间戳播放。
 * 平均帧率和逐帧时间对不上，按“帧号 / 帧率”定位会错位。
 */
export function makeVfrVideo(dir: string, name: string): string {
  const out = join(dir, name);
  execFileSync("ffmpeg", [
    "-v", "error", "-y",
    "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=25:duration=4",
    "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
    "-vf", "select='lt(n,25)+not(mod(n,5))'", "-fps_mode", "vfr",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out,
  ]);
  return out;
}

export function shasum(file: string): string {
  return execFileSync("shasum", ["-a", "256", file], { encoding: "utf8" }).split(" ")[0];
}

export type Caller = (method: string, path: string, body?: unknown) => Promise<Response>;

/**
 * 模拟“始终看到最新草稿的页面”：写草稿的请求（新建/修改/删除标注、直接改动、核对结果）自动带上当前草稿修订号 baseRevision，
 * 提交自动带上 draftRevision。要测修订号规则（陈旧、缺少）的测试不用它，自己拼请求。
 */
export function autoRevision(call: Caller): Caller {
  /** 每个版本最近一次打开得到的审片上下文（编辑权在它手里）：模拟“最后打开的那个页面在写”。 */
  const editors = new Map<string, string>();
  const current = async (sha: string): Promise<number | null> => {
    const res = await call("GET", `/api/videos/${sha}/draft`);
    return res.ok ? ((await res.json()) as { revision: number }).revision : null;
  };
  return async (method, path, body) => {
    if (method === "POST" && (path === "/api/videos/open" || /^\/api\/registrations\/[\w-]+\/open$/.test(path))) {
      const res = await call(method, path, body);
      if (res.ok) {
        const j = (await res.clone().json()) as { sha256?: string; contextId?: string; video?: { sha256: string; contextId: string } };
        const v = j.video ?? (j as { sha256: string; contextId: string });
        if (v?.sha256 && v.contextId) editors.set(v.sha256, v.contextId);
      }
      return res;
    }
    const sha = /^\/api\/videos\/([0-9a-f]{64})\//.exec(path)?.[1];
    if (sha && method !== "GET" && /\/(draft\/annotations|draft\/edits|recheck\/)/.test(path) && !path.includes("context=") && editors.has(sha))
      path += `${path.includes("?") ? "&" : "?"}context=${editors.get(sha)}`;
    if (sha && method !== "GET" && /\/(draft\/annotations|draft\/edits|recheck\/)/.test(path) && !path.includes("baseRevision=")) {
      const rev = await current(sha);
      if (rev !== null) path += `${path.includes("?") ? "&" : "?"}baseRevision=${rev}`;
    }
    if (sha && method !== "GET" && /\/(draft\/annotations|draft\/edits|recheck\/)/.test(path) && !path.includes("opId=")) path += `${path.includes("?") ? "&" : "?"}opId=${randomUUID()}`;
    if (sha && method === "POST" && /\/reviews$/.test(path) && typeof body === "object" && body !== null && !("draftRevision" in body)) {
      const rev = await current(sha);
      if (rev !== null) body = { ...body, draftRevision: rev };
    }
    return call(method, path, body);
  };
}
