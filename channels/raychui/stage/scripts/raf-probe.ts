// 单独跑停帧探针：npm run raf-probe。退出码 0 正常，1 停帧或浏览器起不来。
import {useWorkTmp} from "../../../../tools/workdir/work-root";
import {probeProblem, probeRaf} from "./lib/raf-probe";

const main = async () => {
  const tmp = useWorkTmp("raychui-raf-");
  try {
    const r = await probeRaf();
    console.log(`${r.verdict}：2 秒窗口内 ${r.frames} 帧（够 10 帧即停；含启动共 ${r.seconds.toFixed(1)} 秒）`);
    const problem = probeProblem(r);
    if (problem) {
      console.error(problem);
      process.exitCode = 1;
    }
  } finally {
    tmp.done();
  }
};

main().catch((err) => {
  console.error(err instanceof Error ? err.message : err);
  process.exit(1);
});
