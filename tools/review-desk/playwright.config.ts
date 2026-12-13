import { defineConfig } from "@playwright/test";

// 本机无头运行，不弹窗口：headless 写死在这里，禁止 --headed/--ui/--debug，见 README。
export default defineConfig({
  testDir: "e2e",
  // 临时目录放外置盘并在结束时清理（TMPDIR 指向本次运行目录）
  globalSetup: "./e2e/global-setup.ts",
  timeout: 60_000,
  reporter: [["list"]],
  use: {
    headless: true,
    channel: process.env.YT_STUDIO_PLAYWRIGHT_CHANNEL,
    launchOptions: { args: ["--use-mock-keychain", "--autoplay-policy=no-user-gesture-required"] },
  },
});
