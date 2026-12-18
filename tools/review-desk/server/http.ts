import { closeSync, createReadStream, fstatSync, statSync } from "node:fs";
import type { IncomingMessage, ServerResponse } from "node:http";
import { MediaError } from "./media.ts";

export function sendJson(res: ServerResponse, status: number, body: unknown, headers: Record<string, string | number> = {}) {
  res.writeHead(status, { "content-type": "application/json; charset=utf-8", ...headers });
  res.end(JSON.stringify(body));
}

export function sendError(res: ServerResponse, e: MediaError) {
  sendJson(res, e.status, { error: { code: e.code, message: e.message, ...(e.details === undefined ? {} : { details: e.details }) } });
}

export async function readJson(req: IncomingMessage): Promise<Record<string, unknown>> {
  const chunks: Buffer[] = [];
  for await (const c of req) chunks.push(c as Buffer);
  try {
    return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}");
  } catch {
    throw new MediaError("bad_request", "请求体不是有效的 JSON", 400);
  }
}

export function streamVideo(req: IncomingMessage, res: ServerResponse, path: string) {
  return streamFile(req, res, path, "video/mp4");
}

/** 传入 fd 时接管其所有权，校验过的文件不再按路径二次打开。 */
export function streamFile(req: IncomingMessage, res: ServerResponse, path: string, mime: string, fd?: number) {
  const size = (fd === undefined ? statSync(path) : fstatSync(fd)).size;
  const range = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range ?? "");
  let start = 0;
  let end = size - 1;
  if (range) {
    if (range[1] === "" && range[2] !== "") {
      start = Math.max(0, size - Number(range[2]));
    } else {
      start = range[1] === "" ? 0 : Number(range[1]);
      if (range[2] !== "") end = Math.min(end, Number(range[2]));
    }
    if (start > end || start >= size) {
      if (fd !== undefined) closeSync(fd);
      res.writeHead(416, { "content-range": `bytes */${size}` });
      return res.end();
    }
    res.writeHead(206, {
      "content-type": mime,
      "accept-ranges": "bytes",
      "content-range": `bytes ${start}-${end}/${size}`,
      "content-length": end - start + 1,
    });
  } else {
    res.writeHead(200, { "content-type": mime, "accept-ranges": "bytes", "content-length": size });
  }
  if (req.method === "HEAD" || !size) {
    if (fd !== undefined) closeSync(fd);
    return res.end();
  }
  const stream = createReadStream(path, { start, end, fd });
  res.on("close", () => stream.destroy());
  stream.on("error", (err) => res.destroy(err)).pipe(res);
}
