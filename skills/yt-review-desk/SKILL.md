---
name: yt-review-desk
description: YT-studio 审片工作台操作卡。登记待审版本（定调小样、成片、返修版）、读主编验收意见、撤销未审登记、删工作区前检查时用。
---

# yt-review-desk：审片工作台

主编只在审片工作台验收。完整参数、记录字段、复审规则见 `docs/agents/review-desk.md`；实现细节见 `tools/review-desk/README.md`。命令都在 `tools/review-desk/` 下运行，新工作区先 `npm install`（否则 `tsx: command not found`）。

## 登记待审版本

1. 确认服务在跑（主编 Mac 上 `npm start`，默认 `http://127.0.0.1:5174`；换端口用 `REVIEW_DESK_URL` 或 `--server`）。服务没跑时退出码 2，什么都不登记。
2. 成片须是 H.264 + AAC 恒定帧率 MP4（底座渲出的就是）。
3. 生成画面上下文索引（可选，推荐）：`cd channels/raychui/stage && npm run review-context -- --data <数据目录> --out <临时目录>/context.json`。
4. 登记：

```bash
npm run register -- --video <成片绝对路径> --ticket <票号> \
  --record-dir <工作区>/channels/raychui/episodes/<期名>/reviews --repo <工作区根> \
  [--word-timing <words.json>] [--episode-data <期目录>/data] [--context-index <context.json>]
```

**票号从哪来**：每期开期时在 `LC-86/YT-studio` 开 1 个 GitHub Issue（`docs/agents/issue-tracker.md`），Issue 编号就是票号，写进期目录 README 的「**审片票号**：#<号>」一行；本期小样、整片、返修都用这一个号。登记前先读 README 这一行，没有就先开 Issue 写上再登记，不临时编号。

成功时第一行是 `登记标识：reg-<票号>-<校验值前 12 位>`。给主编只说一句：**打开工作台**（定调小样就说「看本期定调小样」）。

## 读意见

- 记录落在 `--record-dir`：`review-<校验值前 12 位>-<意见 id>.json`，以文件为准，不解析票下评论。
- 同一版本可能有多份，按 `submittedAt` 从早到晚全部处理：`jq -s 'sort_by(.submittedAt) | map({id, verdict, n: (.annotations|length)})' <record-dir>/review-<前12位>-*.json`。
- `verdict`：`approved` 通过 / `needs-revision` 需返修。`destination`：`this-episode` 本期改 / `channel-rule` 记进《规则修改建议.md》，收库时交主编。
- 「发布包：」「Shorts：」开头的标注分别交发布包和 Shorts。

## 返修登记

写回应文件（键是上一份记录的标注 `id`，值是一句话：改了什么或为什么没改），登记时加 `--previous-record <上一份记录>`（多份就重复这个参数）和 `--responses <回应.json>`。新版内容必须和上一版不同。

## 撤销未审登记

登错版本、主编还没审时：`npm run withdraw -- <完整登记标识>`，重复撤销安全；已有审片意见的登记不能撤销。

## 状态目录与删工作区前检查

- 状态（登记、草稿、送达、截图）在 `REVIEW_DESK_STATE_DIR`，默认 `/Volumes/MySSD/80-Runtime/review-desk`，不在任何工作区里；MySSD 没挂载时服务起不来。
- 意见记录会提交到**登记时 `--repo` 那个工作区的当前分支**。删工作区或分支前：先查本期还有没有待审登记（首页待审列表或 `GET /api/registrations?status=all`），有就等主编审完或先撤销；再确认 `reviews/` 下的记录已推送并合进主分支。
