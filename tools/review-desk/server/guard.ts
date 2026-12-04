import type { IncomingMessage } from "node:http";
import { MediaError } from "./media.ts";

/**
 * 请求防护：本服务只给本机网页和登记命令用，但浏览器里别的网站也能向 127.0.0.1 发请求。
 * - Host 必须是本机回环地址加本服务端口（防 DNS 重绑定）；
 * - 带 Origin 的请求，Origin 必须与本服务同源（登记命令行不带 Origin，照常可用）；
 * - 写请求（非 GET/HEAD）只收 Content-Type: application/json（挡住不经预检的 text/plain、表单提交）。
 */
const LOOPBACK = new Set(["127.0.0.1", "localhost", "[::1]"]);

export function guardRequest(req: IncomingMessage, port: number): void {
  const host = (req.headers.host ?? "").toLowerCase();
  const m = /^(\[::1\]|[^:]+)(?::(\d+))?$/.exec(host);
  if (!m || !LOOPBACK.has(m[1]) || Number(m[2]) !== port)
    throw new MediaError("forbidden_host", `审片工作台只接受发往 127.0.0.1:${port}（或 localhost:${port}）的请求`, 403);

  const origin = req.headers.origin;
  if (origin !== undefined && origin.toLowerCase() !== `http://${host}`)
    throw new MediaError("forbidden_origin", "不接受来自其他网站的请求", 403);

  const method = req.method ?? "GET";
  if (method !== "GET" && method !== "HEAD") {
    const type = (req.headers["content-type"] ?? "").split(";")[0].trim().toLowerCase();
    if (type !== "application/json") throw new MediaError("unsupported_content_type", "写接口只接受 Content-Type: application/json", 415);
  }
}
