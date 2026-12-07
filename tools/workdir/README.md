# 本机工作目录

临时文件和缓存放哪，只在这里决定。

- 环境变量 `RAYCHUI_TMP`，不设时是 `/Volumes/MySSD/80-Runtime/tmp`。要写绝对路径。
- 指到 `/Volumes/<盘名>/` 下而这块盘没挂载时，报错停下，不退回系统临时目录。
- TypeScript 读 `work-root.ts`，Python 读 `workroot.py`。新工具要放临时文件时调这两个函数，不要自己写路径，也不要直接用系统临时目录。

| 要做什么 | TypeScript | Python |
|---|---|---|
| 取工作目录 | `workRoot()` | `work_root()` |
| 建本次运行的专用目录，并让 `TMPDIR` 指向它（退出时删掉） | `useWorkTmp(前缀)` | `use_work_tmp(前缀)` |
| 子进程的临时文件也落在工作目录 | 继承 `useWorkTmp` 设的环境变量 | `work_env()` |
| 另外指定的目录（如 `--work`），确认所在盘已挂载 | `requireDisk(目录)` | `require_disk(目录)` |
