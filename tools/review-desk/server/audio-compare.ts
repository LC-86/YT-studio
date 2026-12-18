import { closeSync, constants, fstatSync, openSync, realpathSync, statSync } from "node:fs";
import type { IncomingMessage, ServerResponse } from "node:http";
import { basename, dirname, isAbsolute, join, resolve, sep } from "node:path";
import { workRoot } from "../../workdir/work-root.ts";
import { streamFile } from "./http.ts";
import { MediaError } from "./media.ts";

const deny = () => new MediaError("invalid_audio_path", "声音对比页或音频不在允许的运行态目录内", 403);
const missing = () => new MediaError("audio_not_found", "试听文件不存在", 404);

function checkedStat(path: string) {
  try {
    if (realpathSync.native(path) !== path) throw deny();
    const st = statSync(path);
    if (!st.isFile() || st.nlink !== 1) throw deny();
    return st;
  } catch (err) {
    if (err instanceof MediaError) throw err;
    throw missing();
  }
}

/** 登记、每次访问都复核，包括登记后换掉页面目录或 clips 的情况。 */
export function checkAudioPage(path: unknown): string {
  const roots = [workRoot(), "/Volumes/MySSD/80-Runtime/studio-b/runs", "/Volumes/MySSD/80-Runtime/review-desk/audio-compare"];
  if (typeof path !== "string" || !isAbsolute(path) || resolve(path) !== path || basename(path) !== "compare.html" ||
      !roots.some(root => path.startsWith(root + sep))) throw deny();
  checkedStat(path);
  return path;
}

export function serveAudio(req: IncomingMessage, res: ServerResponse, page: string, file: string) {
  const html = file === "compare.html";
  if (!html && !/^clips\/[a-zA-Z0-9_-][a-zA-Z0-9_.-]*\.(wav|mp3)$/.test(file)) throw missing();
  const path = join(dirname(checkAudioPage(page)), file);
  const before = checkedStat(path);
  let fd: number | undefined;
  try {
    fd = openSync(path, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
    const st = fstatSync(fd);
    if (st.dev !== before.dev || st.ino !== before.ino || realpathSync.native(path) !== path) throw deny();
  } catch {
    if (fd !== undefined) closeSync(fd);
    throw deny();
  }
  res.setHeader("cache-control", "no-store");
  res.setHeader("x-content-type-options", "nosniff");
  // 直接打开 HTML 也隔离权限；只允许 audio_compare.py 的固定播放器互斥脚本。
  if (html) res.setHeader("content-security-policy", "sandbox allow-scripts; default-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'self'; media-src 'self'; style-src 'unsafe-inline'; script-src 'sha256-MSoKNBLxN/8a4bosrfSn28hHcqdidpisN0JuM1h9jKY='");
  streamFile(req, res, path, html ? "text/html; charset=utf-8" : file.endsWith(".wav") ? "audio/wav" : "audio/mpeg", fd);
}
