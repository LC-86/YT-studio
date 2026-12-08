// 测试的临时文件不放内置盘（主编规定，#14）：整轮测试共用本机工作目录（RAYCHUI_TMP）下的一个目录，跑完删掉。
// 测试开始前把 TMPDIR 指过去：测试里的 os.tmpdir()、测试调起的渲染命令、动作库取用都跟着它走。
// 工作目录所在的盘没挂载时报错停下，不退回内置盘。
import {useWorkTmp} from "../../../../tools/workdir/work-root";

export default function setup(): () => void {
  const tmp = useWorkTmp("raychui-stage-test-");
  // macOS 的 Headless Shell 偶尔停止派发动画帧，Remotion 会一直等根组件。
  const useChromeForTesting = process.platform === "darwin" && process.env.RAYCHUI_RENDER_CHROME_MODE === undefined;
  if (useChromeForTesting) process.env.RAYCHUI_RENDER_CHROME_MODE = "chrome-for-testing";
  return () => {
    if (useChromeForTesting) delete process.env.RAYCHUI_RENDER_CHROME_MODE;
    tmp.done();
  };
}
