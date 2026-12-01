# Issue tracker

事项和规格记录在 `LC-86/YT-studio` 的 GitHub Issues。使用 `gh` 查看、创建和更新，发布多行正文时使用 `--body-file`。

- 查看事项用 `gh issue view <编号>`，按状态或标签筛选用 `gh issue list`。
- 获得发布授权后，用 `gh issue create` 发布规格或任务。
- 用 GitHub 子事项关联父子任务，用 GitHub 原生依赖记录阻塞关系。功能不可用时，在父事项任务列表和子事项正文中记录关联。
- `/wayfinder` 用带 `wayfinder:map` 标签的事项记录计划，子事项记录具体任务。优先领取未分配且无未关闭阻塞项的任务，解决后更新事项和计划记录。

**PRs as a request surface: no.**
