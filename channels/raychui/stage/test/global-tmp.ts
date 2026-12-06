// 测试的临时文件不放内置盘（主编规定，#14）：整轮测试共用一个临时目录，放在 MySSD 的
// /Volumes/MySSD/80-Runtime/tmp 下（可用 RAYCHUI_TEST_TMP_ROOT 改），跑完删掉。
// 做法是在测试开始前把 TMPDIR 指过去：测试里的 os.tmpdir()、测试调起的渲染命令（Remotion 的打包和帧）、
// 动作库取用都跟着 TMPDIR 走。MySSD 没挂载时报错停下，不退回内置盘。
import {existsSync, mkdirSync, mkdtempSync, rmSync} from "node:fs";
import path from "node:path";

export const TEST_TMP_ROOT = process.env.RAYCHUI_TEST_TMP_ROOT ?? "/Volumes/MySSD/80-Runtime/tmp";

export default function setup(): () => void {
  if (TEST_TMP_ROOT.startsWith("/Volumes/MySSD/") && !existsSync("/Volumes/MySSD")) {
    throw new Error("MySSD 没挂载：测试的临时文件只放 MySSD（/Volumes/MySSD/80-Runtime/tmp），不写内置盘");
  }
  mkdirSync(TEST_TMP_ROOT, {recursive: true});
  const dir = mkdtempSync(path.join(TEST_TMP_ROOT, "raychui-stage-test-"));
  const before = process.env.TMPDIR;
  process.env.TMPDIR = dir;
  return () => {
    rmSync(dir, {recursive: true, force: true});
    if (before === undefined) delete process.env.TMPDIR;
    else process.env.TMPDIR = before;
  };
}
