// 停帧时要立刻退出：用假浏览器（只会说 CDP，帧数恒为 0），不起真浏览器。
// 走渲染命令的用例要过数据校验，需要 RAYCHUI_MEDIA_ROOT。
import {spawnSync} from "node:child_process";
import {chmodSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {afterEach, beforeEach, describe, expect, it} from "vitest";
import {probeProblem, probeRaf} from "../scripts/lib/raf-probe";
import {ROOT} from "./support";

const MEDIA = process.env.RAYCHUI_MEDIA_ROOT;
let tmp: string;
let browser: string;
let launches: () => number[];

beforeEach(() => {
  tmp = mkdtempSync(path.join(tmpdir(), "stage-raf-"));
  const log = path.join(tmp, "launches");
  browser = path.join(tmp, "browser");
  writeFileSync(browser, `#!${process.execPath}
const fs = require("node:fs");
fs.appendFileSync(${JSON.stringify(log)}, process.pid + "\\n");
fs.writeFileSync(__dirname + "/args", JSON.stringify(process.argv.slice(2)));
let buffer = "";
fs.createReadStream(null, {fd: 3, encoding: "utf8"}).on("data", (d) => {
  const parts = (buffer + d).split("\\0");
  buffer = parts.pop();
  for (const part of parts) {
    const {id} = JSON.parse(part);
    fs.writeSync(4, JSON.stringify({id, result: {targetId: "t", sessionId: "s", result: {value: 0}}}) + "\\0");
  }
});
setInterval(() => {}, 1000);
`);
  chmodSync(browser, 0o755);
  launches = () => readFileSync(log, "utf8").split("\n").filter(Boolean).map(Number);
});

afterEach(() => {
  delete process.env.RAYCHUI_RAF_BROWSER;
  rmSync(tmp, {recursive: true, force: true});
});

const alive = (pid: number) => {
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
};

describe("停帧探针", {timeout: 60_000}, () => {
  it("不出帧判停帧；浏览器只起一次、结束后不残留", async () => {
    process.env.RAYCHUI_RAF_BROWSER = browser;
    const r = await probeRaf();
    expect(r).toMatchObject({verdict: "STALLED", frames: 0});
    const problem = probeProblem(r);
    expect(problem).toContain("本机渲染浏览器停帧（rAF 0 帧）");
    if (process.platform === "darwin") {
      expect(problem).toMatch(/主显示器状态：(已息屏|已亮屏|未知)/);
      expect(problem).toContain("请亮屏或配合 caffeinate 重试");
    }
    expect(launches()).toHaveLength(1);
    expect(JSON.parse(readFileSync(path.join(tmp, "args"), "utf8"))).toEqual(expect.arrayContaining([
      "--disable-features=UseCVDisplayLink,UseDisplayLinkBeginFrameSource",
      "--disable-gpu", "--disable-gpu-vsync", "--use-mock-keychain",
    ]));
    expect(alive(launches()[0]!)).toBe(false);
  });

  it.skipIf(!MEDIA)("渲染命令遇到停帧：不排队、不出片，记进队列日志后退出", () => {
    const state = path.join(tmp, "state");
    const out = path.join(tmp, "out.mp4");
    const r = spawnSync(
      "npx",
      ["tsx", "scripts/render.ts", "--data", path.join(ROOT, "fixtures/v11"), "--assets", path.join(MEDIA ?? "", "reference/v11/assets"), "--out", out],
      {cwd: ROOT, encoding: "utf8", env: {...process.env, RAYCHUI_RAF_BROWSER: browser, RENDER_QUEUE_DIR: state}},
    );
    expect(r.status).toBe(1);
    expect(r.stderr).toContain("本机渲染浏览器停帧");
    expect(r.stdout).not.toContain("打包底座");
    expect(existsSync(out)).toBe(false);
    expect(launches()).toHaveLength(1);
    const events = readFileSync(path.join(state, "journal.jsonl"), "utf8").trim().split("\n").map((l) => JSON.parse(l));
    expect(events.map((e) => e.event)).toEqual(["停帧"]);
  });
});
