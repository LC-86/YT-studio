import { request } from "node:http";
import { join } from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { startServer, type RunningServer } from "../server/app.ts";
import { tempDir } from "./fixtures.ts";

const work = tempDir("review-desk-guard-");
let server: RunningServer;
let port = 0;

beforeAll(async () => {
  server = await startServer({ stateDir: join(work, "state"), port: 0 });
  port = Number(new URL(server.url).port);
});
afterAll(async () => {
  await server.close();
});

/** 手写请求头（fetch 不让改 Host 和 Origin）。 */
function raw(method: string, path: string, headers: Record<string, string>, body?: string) {
  return new Promise<{ status: number; body: any }>((ok, fail) => {
    const req = request({ host: "127.0.0.1", port, method, path, headers, agent: false }, (res) => {
      const chunks: Buffer[] = [];
      res.on("data", (c) => chunks.push(c));
      res.on("end", () => {
        const text = Buffer.concat(chunks).toString("utf8");
        let json: unknown = null;
        try {
          json = JSON.parse(text);
        } catch {}
        ok({ status: res.statusCode ?? 0, body: json });
      });
    });
    req.on("error", fail);
    req.end(body);
  });
}
const json = { "content-type": "application/json" };
const listRegs = async () => (await raw("GET", "/api/registrations", { host: `127.0.0.1:${port}` })).body.registrations;

describe("请求防护：Host", () => {
  it("本机回环地址加本服务端口放行（127.0.0.1、localhost、[::1]）", async () => {
    for (const host of [`127.0.0.1:${port}`, `localhost:${port}`, `[::1]:${port}`]) {
      expect((await raw("GET", "/api/health", { host })).status).toBe(200);
    }
  });

  it("别的主机名或别的端口一律 403（防 DNS 重绑定），所有接口都一样", async () => {
    for (const host of [`evil.example:${port}`, `evil.example`, `127.0.0.1:${port + 1}`, `127.0.0.1`, `192.168.1.5:${port}`]) {
      for (const path of ["/api/health", "/api/registrations", "/"]) {
        const res = await raw("GET", path, { host });
        expect(res.status, `${host} ${path}`).toBe(403);
      }
    }
  });
});

describe("请求防护：Origin", () => {
  it("带别的站点 Origin 的请求 403，什么都不会发生", async () => {
    const regBody = JSON.stringify({ videoPath: "/nope.mp4", ticket: 1, recordDir: "/x", repoPath: "/x" });
    for (const origin of ["http://evil.example", "https://evil.example", "null", `http://evil.example:${port}`, `http://127.0.0.1:${port + 1}`, `http://localhost:${port}`]) {
      const res = await raw("POST", "/api/registrations", { host: `127.0.0.1:${port}`, origin, ...json }, regBody);
      expect(res.status, origin).toBe(403);
      expect(res.body.error.code).toBe("forbidden_origin");
    }
    expect(await listRegs()).toEqual([]);
    // 读接口也不对别的站点开放
    expect((await raw("GET", "/api/registrations", { host: `127.0.0.1:${port}`, origin: "http://evil.example" })).status).toBe(403);
  });

  it("与本服务同源的 Origin 放行；不带 Origin（登记命令行）照常可用", async () => {
    const origin = `http://127.0.0.1:${port}`;
    expect((await raw("GET", "/api/registrations", { host: `127.0.0.1:${port}`, origin })).status).toBe(200);
    expect((await raw("POST", "/api/registrations", { host: `127.0.0.1:${port}`, origin, ...json }, "{}")).status).toBe(400); // 过了防护，由业务校验拒绝
    expect((await raw("POST", "/api/registrations", { host: `127.0.0.1:${port}`, ...json }, "{}")).status).toBe(400);
  });
});

describe("请求防护：内容类型", () => {
  it("写接口只收 application/json：text/plain、表单、没有类型都 415，请求体不会被当成 JSON 执行", async () => {
    const host = `127.0.0.1:${port}`;
    const body = JSON.stringify({ videoPath: "/nope.mp4", ticket: 1, recordDir: "/x", repoPath: "/x" });
    for (const headers of [{ "content-type": "text/plain" }, { "content-type": "application/x-www-form-urlencoded" }, { "content-type": "multipart/form-data; boundary=x" }, {}] as Record<string, string>[]) {
      for (const method of ["POST", "PUT", "PATCH", "DELETE"]) {
        const res = await raw(method, "/api/registrations", { host, ...headers }, body);
        expect(res.status, `${method} ${JSON.stringify(headers)}`).toBe(415);
        expect(res.body.error.code).toBe("unsupported_content_type");
      }
    }
    // 带字符集参数的 JSON 照常
    expect((await raw("POST", "/api/registrations", { host, "content-type": "application/json; charset=utf-8" }, "{}")).status).toBe(400);
  });

  it("读接口不要求内容类型", async () => {
    expect((await raw("GET", "/api/registrations", { host: `127.0.0.1:${port}` })).status).toBe(200);
  });
});
