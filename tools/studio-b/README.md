# 仓内 studio-b

这是原制作线的副本。`docs/contracts.md`、playbooks 与 prompts 保留原版样例；其中的独立仓与旧运行目录仅为历史说明，**不要按旧绝对路径执行**。

- 入口 `tools/studio-b/bin/studio-b` 由 uv 运行，需 Python 3.11+、PyYAML 和 Pillow。默认运行根为 `$FLYWHEEL_ROOT/studio-b`（即 `/Volumes/MySSD/80-Runtime/flywheel/studio-b`），可用 `STUDIO_B_ROOT` 改至数据盘其他独立目录，不允许接管旧库或外圈库。仓库和期工作区父目录可分别用 `STUDIO_B_REPO`、`STUDIO_B_TREES` 指定。`status` 只读本副本，默认第 14–16 期拒绝所有写命令。指定 `YT_CHANNEL_CONFIG` 后按[频道配置](../channel/README.md)保护名单拦截，并直接用 `paths.episodes_dir/<slug>/data`；普通目录不用 `.git`，不允许执行工作区清理。
- 关口 2 默认仍复核审片台。机器批准用 `gate <slug> 2 approve --policy machine --report <path> --input-sha <sha256>`。报告必须位于本期当前 `runs/<slug>/v<revision>/`，JSON 必含 `episode_slug`、整数 `revision`、`gate: 2`、`verdict: "pass"`、`input_sha`。传入值、报告值、本修订 `sample.mp4` 实算 SHA-256 必须一致；不查询审片台 `submitted`。不适用于第 1、3 关。
- `bin/test` 在临时根跑离线用例。真实剪报、渲染、撤销登记、清理工作区均不是测试步骤。与外圈协作见 [飞轮流程卡边界](../flywheel/README.md)。
