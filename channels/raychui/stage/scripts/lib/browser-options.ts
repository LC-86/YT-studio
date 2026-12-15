import {statSync} from "node:fs";
import type {ChromeMode} from "@remotion/renderer";

/** 固定缓存只存 headless shell；没配置或缓存失效时仍由 Remotion 自己找浏览器。 */
export const remotionBrowserOptions = (chromeMode: ChromeMode) => {
  const browserExecutable = process.env.REMOTION_BROWSER_EXECUTABLE?.trim();
  if (chromeMode === "headless-shell" && browserExecutable) {
    try {
      if (statSync(browserExecutable).isFile()) return {chromeMode, browserExecutable};
    } catch {
      // 文件不存在或不可访问
    }
  }
  return {chromeMode};
};
