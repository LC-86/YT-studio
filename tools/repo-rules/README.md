# 仓库规矩检查

运行 `tools/repo-rules/check`。用 `--root <目录>` 可以检查另一棵目录。通过时退出码为 0，发现违规时逐条输出 `文件:行号: 违反了什么 → 怎么改`，退出码为 1。

- 扫描 TypeScript、JavaScript、Shell、Python、`package.json` 和有执行权限的文本文件。查找 Playwright 命令中的 `--headed`、`--ui`、`--debug`，以及源码里的 `page.pause(` 和 `headless: false`。命令识别覆盖同一行和反斜杠续行里的字面参数。跳过 Markdown、注释、依赖和根目录的素材库 `samples/`。
- 在 `tools/*/` 和 `channels/raychui/*/` 中找 `test_*.py`、`*.test.ts`、`*.test.mjs`、`*.spec.ts`。每个带测试的工具目录都要在 `tools/ci.sh` 的代码里出现。频道工具可使用脚本里已有的 `$RAY/` 路径。
- 核对 `tools/ci.sh` 的每个 `--exclude`。相对路径以测试组中 `cd` 到的目录为准，默认以仓库根目录为准。

禁用写法的例外写在 `allow.json`。每条都有 `file`（相对仓库根目录的文件路径）、`text`（命中行内的固定片段）和 `why`（放行理由）。

Python 测试样例里的字面参数可用同行的 `# repo-rules: fixture --headed 理由` 放行。标记只放行该行写明的参数，也支持 `--ui` 和 `--debug`。

`python3 -B -m unittest discover -s tools/repo-rules` 会在 `tools/workdir` 提供的临时目录里现造样例，结束后删除。

内容分支（分支末段以 `ep` 开头）禁止修改 `tools/` 和频道的 `stage/`、`checks/`、`zig/`、`parts/`。必要的应急修改可在该次检查或提交时设置 `YT_ALLOW_CONTENT_TOOL_CHANGES=1`。
