import {defineConfig} from "vitest/config";

export default defineConfig({
  test: {
    // 临时文件放 MySSD、跑完清理，见 test/global-tmp.ts
    globalSetup: ["./test/global-tmp.ts"],
  },
});
