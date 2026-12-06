// 测试用：在另一个进程里用同一个状态目录启动服务（和 `npm start` 一样，被拒就打印原因、非零退出）。
import { startServer } from "../../server/app.ts";

try {
  const s = await startServer({ stateDir: process.argv[2], port: Number(process.argv[3] ?? 0) });
  console.log(`started ${s.url}`);
  await s.close();
} catch (e) {
  console.error((e as Error).message);
  process.exit(1);
}
