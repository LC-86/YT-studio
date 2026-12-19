# 频道配置 v1

在工具仓根目录运行。`tools/channel/channel show --json` 输出完整可编辑样例，回落提醒只写 stderr。选择顺序为 `--channel-config`、`YT_CHANNEL_CONFIG`、旧版内置值。外置文件缺失、重复 JSON 键、契约或字段不符均退出 2，不回落。Python 调用 `channel_config.load_channel(path)`；Node 的 `channel_config.mjs` 导出 `loadChannel(path)`，复用同一校验器，需本机 Python 3。

```sh
tools/channel/channel validate /path/to/channel.json --json
export YT_CHANNEL_CONFIG=/path/to/channel.json
tools/flywheel/flywheel describe --json
```

[契约](channel.schema.json)中的路径相对配置文件所在目录，或填绝对路径。`paths.theme_dir` 是含 `zig/`、`thumbnail/`、`shorts-cover/` 的主题数据目录。`engine.stage`、`engine.checks_profile` 是受信任的引擎名，`raychui` 与内容仓 v1 的 `handbook-onetake` / `raychui.v1` 都指向当前工具仓的同一套引擎。`tool.contract` 接受 `1` 或 `yt-studio.channel.v1`，保护项的 `videoId` 和 `video_id` 只能二选一。`postpublish.allow` 和 `comments` 是两个 JSON 文件的路径，不构成发片授权。`RAYCHUI_MEDIA_ROOT` 优先于配置；`FLYWHEEL_ROOT`、`STUDIO_B_ROOT`、`YOUTUBE_SECRET_DIR`、`RAYCHUI_TMP` 仍可用于隔离测试。切换前先核对这些覆盖项。

外置配置使用 `paths.episodes_dir/<slug>/data`，不要求 `.git`，不可经过软链。旧版默认仍走 `STUDIO_B_TREES/<slug>/channels/raychui/episodes/<slug>/data`。现有 `inputs.json` 绝对路径优先；不要用 worktree 清理命令删除内容目录。

## 核对和变更安全基线

每个飞轮库独立建基线，首次启用前要人工核对文件、频道身份和实际数据库根。`status` 也会为显式配置建基线，`--dry-run` 不建库；不要用另一个空库代替已钉住的库。既有数据库的期号下限约束不迁移。新增保护项随正常打开入库，删期、换视频、删别名返回 19；改频道锁返回 18。独立上传也会复核已有基线。只有在 Leo 明确批准变更后，核对 `validate` 返回的原文件 SHA-256 并执行：

```sh
tools/flywheel/flywheel channel-config accept --by Leo --sha <sha64> --item <事项号> --note '<原因>' --json
```

基线和只追加审计行同事务更新，时间固定北京时间，不接受模拟时钟。此命令不发消息、不修改 YouTube。安全钉防的是**同一数据库**下配置被改，不替代对数据库本身、配置来源、凭据与授权清单的访问控制。
