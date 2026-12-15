import {mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {ensureBrowser, openBrowser, renderMedia} from "@remotion/renderer";
import {afterEach, beforeEach, describe, expect, it, vi} from "vitest";
import {remotionBrowserOptions} from "../scripts/lib/browser-options";
import {browserPath} from "../scripts/lib/raf-probe";
import {renderSegments, type SegmentJob} from "../scripts/lib/segments";

vi.mock("@remotion/renderer", () => ({
  ensureBrowser: vi.fn(), openBrowser: vi.fn(), renderMedia: vi.fn(),
  makeCancelSignal: () => ({cancel: vi.fn()}),
}));

const shell = "headless-shell";
const executable = process.execPath;

beforeEach(() => {
  vi.stubEnv("RAYCHUI_RAF_BROWSER", undefined);
  vi.stubEnv("REMOTION_BROWSER_EXECUTABLE", `  ${executable}  `);
  vi.mocked(ensureBrowser).mockResolvedValue({type: "local-puppeteer-browser", path: "default"});
});

afterEach(() => {
  vi.unstubAllEnvs();
  vi.clearAllMocks();
});

describe("渲染与停帧探针共用浏览器", () => {
  it("固定路径去掉两头空格，交给 Remotion 免下载", async () => {
    const options = {chromeMode: shell, browserExecutable: executable};
    expect(remotionBrowserOptions(shell)).toStrictEqual(options);
    vi.mocked(ensureBrowser).mockResolvedValue({type: "user-defined-path", path: executable});
    expect(await browserPath(shell)).toBe(executable);
    expect(ensureBrowser).toHaveBeenCalledWith(options);
  });

  it.each([undefined, "", "   ", path.join(executable, "missing"), tmpdir()])("无效路径 %s 不覆盖默认值", async (value) => {
    vi.stubEnv("REMOTION_BROWSER_EXECUTABLE", value);
    expect(remotionBrowserOptions(shell)).toStrictEqual({chromeMode: shell});
    expect(await browserPath(shell)).toBe("default");
    expect(ensureBrowser).toHaveBeenCalledWith({chromeMode: shell});
  });

  it("完整版 Chrome 绝不用 headless shell", async () => {
    const chromeMode = "chrome-for-testing";
    expect(remotionBrowserOptions(chromeMode)).toStrictEqual({chromeMode});
    expect(await browserPath(chromeMode)).toBe("default");
    expect(ensureBrowser).toHaveBeenCalledWith({chromeMode});
  });

  it("探针专用的测试浏览器仍优先", async () => {
    vi.stubEnv("RAYCHUI_RAF_BROWSER", "test-browser");
    expect(await browserPath(shell)).toBe("test-browser");
    expect(ensureBrowser).not.toHaveBeenCalled();
  });

  it("分段打开浏览器和渲媒体都传固定路径", async () => {
    const tmp = mkdtempSync(path.join(tmpdir(), "browser-options-"));
    vi.stubEnv("RAYCHUI_RENDER_SEGMENTS_DIR", path.join(tmp, "segments"));
    const browserOptions: SegmentJob["browserOptions"] = {chromeMode: shell, browserExecutable: executable};
    // 到 renderMedia 即停，不启动真浏览器或转码。
    vi.mocked(renderMedia).mockRejectedValueOnce(new Error("停止试渲"));
    try {
      await expect(renderSegments({
        browserOptions, composition: {} as SegmentJob["composition"], inputProps: {}, frames: [0, 1], concurrency: 1,
        serveUrl: tmp, assetsDir: tmp, publicDir: tmp, out: "out.mp4", tmpOut: "tmp.mp4",
        slot: {
          concurrency: 1, progress: vi.fn(), release: vi.fn(), yieldSlot: vi.fn(),
          pausable: vi.fn(), segments: vi.fn(), pauseRequested: vi.fn(), onPauseNow: vi.fn(),
        },
        onProgress: vi.fn(), log: vi.fn(),
      })).rejects.toThrow("停止试渲");
      expect(openBrowser).toHaveBeenCalledWith("chrome", browserOptions);
      expect(renderMedia).toHaveBeenCalledWith(expect.objectContaining(browserOptions));
    } finally {
      rmSync(tmp, {recursive: true, force: true});
    }
  });
});
