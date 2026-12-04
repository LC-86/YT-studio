import { defineConfig } from "@playwright/test";

// 浏览器检查必须经 ai-test 在 Docker/虚拟机里运行，见 README。
export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  reporter: [["list"]],
  use: { headless: true, launchOptions: { args: ["--autoplay-policy=no-user-gesture-required"] } },
});
