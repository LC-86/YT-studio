# 仓内 studio-b

这是原制作线的副本。`docs/contracts.md`、playbooks 与 prompts 保留原版样例；其中的独立仓与旧运行目录仅为历史说明，**不要按旧绝对路径执行**。

- 入口 `tools/studio-b/bin/studio-b` 由 uv 运行，需 Python 3.11+、PyYAML 和 Pillow。默认运行根为 `$FLYWHEEL_ROOT/studio-b`（即 `/Volumes/MySSD/80-Runtime/flywheel/studio-b`），可用 `STUDIO_B_ROOT` 改至数据盘其他独立目录，不允许接管旧库或外圈库。仓库和期工作区父目录可分别用 `STUDIO_B_REPO`、`STUDIO_B_TREES` 指定。`status` 只读本副本，默认第 14–16 期拒绝所有写命令。指定 `YT_CHANNEL_CONFIG` 后按[频道配置](../channel/README.md)保护名单拦截，并直接用 `paths.episodes_dir/<slug>/data`；普通目录不用 `.git`，不允许执行工作区清理。
- 小样和成片照常双审。关口 2、3 事项放行用 `gate <slug> 3 approve --policy item --item <N>`，打回改用 `reject` 并加 `--note`。这是制作关口，不是飞轮人工审片或外发授权。
- 机器批准用 `gate <slug> 3 approve --policy machine --report <path> --input-sha <sha256>`。报告必须位于本期当前 `runs/<slug>/v<revision>/`，JSON 必含 `episode_slug`、整数 `revision`、`gate: 3`、`verdict: "pass"`、`input_sha`。传入值、报告值、最新已完成整片实算 SHA-256 和 `full-review.json` 必须一致。关口 2 换成 `2` 并核对 `sample.mp4`。关口 3 只生成待确认清单。
- `bin/test` 在临时根跑离线用例。真实剪报、渲染、清理工作区均不是测试步骤。与外圈协作见 [飞轮流程卡边界](../flywheel/README.md)。
