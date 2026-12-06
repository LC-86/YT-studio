import { defineConfig } from "@playwright/test";

// 本机无头运行，不弹窗口：headless 写死在这里，禁止 --headed/--ui/--debug，见 README。
export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  reporter: [["list"]],
  use: { headless: true, launchOptions: { args: ["--autoplay-policy=no-user-gesture-required"] } },
});
