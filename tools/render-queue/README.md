# 本机整片渲染排队

各工作区共用 `/Volumes/MySSD/80-Runtime/render-queue/`。工作盘挂载后才能运行。

| 命令（前缀 `tools/render-queue/render-queue`） | 用途 |
| --- | --- |
| `run [--label 名] [--out 路径] -- 命令 [参数…]` | 排到后执行原命令，沿用退出码。等待消息写到标准错误。同一绝对输出路径已有活票时退出码为 3。 |
| `hold --label 名 --out 路径 --frames 数 --cwd 目录 --cmd '原命令'` | 给渲染入口调用。短段返回 `LIGHT`，整片轮到后返回 `GRANTED 编号 并发数`，持锁到标准输入关闭。通过标准输入的 `progress 50` 更新进度。 |
| `status [--json]` | 查看在渲、等待、队列外、中断和最近五条完成记录。连续 10 分钟进度没变标「疑似卡死」，超过 45 分钟标「超时」。 |
| `audit` | 数队列内外整片进程、列工作区接入情况。有队列外整片时退出码为 1。 |
| `bump 编号` | 把等待票提到队首。 |
| `rerun 编号` / `rerun --interrupted` | 按登记的命令和目录重提一条，或在后台按原登记顺序逐条重提所有中断任务。 |

超过 1800 帧的任务要排队，整片默认并发 8，可用 `RAYCHUI_RENDER_CONCURRENCY` 设置。每 5 秒尝试放行，等待时每分钟报告一次前面还有几条。`run` 把票号放入子命令环境，内部再次调用 `run` 或 `hold` 会沿用持锁票。

进程扫描会检查 `scripts/render.ts`、`scripts/previz.ts`、`scripts/short.ts make` 和 `remotion render`。没指定 `--frames` 或指定范围超过门槛时算整片。未识别为短渲染、已运行三分钟的 Remotion 浏览器主进程也算整片。活票的申请者进程及其子孙归队列托管；它的祖先只是启动外壳（如 `npm exec`），不算渲染。还在运行的队列外整片会挡住放行，工具等它自己结束。

| 运行文件 | 内容 |
| --- | --- |
| `slot.lock` | 整片槽位文件锁 |
| `registry.lock` | 登记和状态更新用的短时文件锁 |
| `tickets/` | 由申请工具进程握锁的活票 |
| `light/` | 短渲染申请者进程标记 |
| `current.json` | 当前在渲任务和进度 |
| `journal.jsonl` | 登记、开渲和结果等历史事件 |
| `logs/` | 后台恢复任务的日志 |

重启后，系统会释放文件锁。先用 `status` 查看「中断」，再决定是否用 `rerun` 从原目录重新执行。失败任务由调用方修正后再提交。

测试用 `RENDER_QUEUE_DIR` 指向已有上级目录下的临时状态目录，可用 `RENDER_QUEUE_HEAVY_FRAMES` 调门槛。`RENDER_QUEUE_PS_FIXTURE` 可以在临时目录下替代真实进程扫描。
