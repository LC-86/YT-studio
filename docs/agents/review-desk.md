# 审片工作台：Agent 说明

主编只验收成片，验收意见经审片工作台记录。本说明面向交付成片的 Agent 和返修 Agent；术语（标注、去向、验收意见、结论、提交、待审版本、回应）见根目录 `GLOSSARY.md`。命令都在仓库的 `tools/review-desk/` 下运行；服务接口、状态目录、浏览器检查等实现细节见 `tools/review-desk/README.md`。

## 1. 交付成片：登记待审版本

成片渲染完成、自检通过后登记，然后告诉主编：**打开工作台**。主编不用自己找文件。

登记前确认工作台服务在运行（主编的 Mac 上 `npm start`）。服务没运行时命令退出码为 2，什么都不会登记。

- **命令连哪个地址**：默认 `http://127.0.0.1:5174`（工作台默认地址）。服务换了端口（启动时加了 `--port=N`）或不在本机时，设环境变量 `REVIEW_DESK_URL=http://127.0.0.1:<端口>`，或给命令加 `--server <地址>`。
- **新检出的 worktree 先装依赖**：在 `tools/review-desk` 下运行 `npm install`，否则命令报 `tsx: command not found`。

```bash
cd tools/review-desk
npm run register -- \
  --video /abs/path/ep01-final-v1.mp4 \
  --ticket 12 \
  --record-dir /abs/path/to/checkout/episodes/ep01/reviews \
  --repo /abs/path/to/checkout \
  [--word-timing /abs/path/words.json] \
  [--episode-data /abs/path/to/checkout/episodes/ep01/data] \
  [--context-index /abs/path/context.json]
```

成功时标准输出第一行是 `登记标识：reg-12-<校验值前 12 位>`，退出码 0。

| 参数 | 含义 |
|---|---|
| `--video` | 成片 MP4 的路径。必须是 H.264 视频加 AAC 音频的**固定帧率** MP4（Remotion 导出就是固定帧率） |
| `--ticket` | 验收票号，`12` 或 `#12` 都行。主编的结论和意见摘要会发到这张票 |
| `--record-dir` | 验收意见记录写到哪个目录，必须在 `--repo` 之内，按本期目录放（如 `episodes/ep01/reviews`）。目录不存在时登记不创建，提交时才创建 |
| `--repo` | 记录要提交到的 Git 仓库检出，即你当前工作的 worktree 根目录。记录会提交到**该检出的当前分支** |
| `--word-timing` | 逐词时间表路径，可不填。填了，主编看片时视频旁显示正在说的句子，标注也记下该句 |
| `--episode-data` | 本期数据目录（里面有底座格式的 `words.json`），可不填，必须在 `--repo` 之内且不是仓库根。填了才开放主编直接改动（见第 6 节）；没给 `--word-timing` 时时间表就用其中的 `words.json` |
| `--context-index` | 上下文索引文件，可不填。填了，每条标注自动附上那一刻画面里有什么（记录里的 `context`）。登记时读一次并拷走，之后原文件可以删 |

**生成上下文索引**（用渲这支成片的那份数据；索引放临时目录即可，不用提交）：

```bash
cd channels/raychui/stage   # 先 npm ci
npm run review-context -- --data <数据目录> --out <索引.json>
```

数据改过、重渲出新版本时要重新生成。索引不合格时登记被拒（`context_index_invalid`）。

- 一个版本由视频文件内容的校验值标识。同一视频内容、同一张票重复登记，只更新原登记。
- 常见拒绝（退出码 1，错误信息写明原因，什么都不登记）：视频文件不存在；视频不是 H.264 + AAC 的固定帧率 MP4（含没有音轨、可变帧率，可变帧率的原因是工作台按“帧号 / 帧率”定位，只对固定帧率成立）；`--repo` 不是 Git 仓库；`--record-dir` 不在 `--repo` 之内（`..` 和符号链接绕出去的也拒，路径里任意一段是 `.git` 也拒）；票号不是正整数。路径参数写相对路径时，按当前目录转成绝对路径。
- 登记之后，主编在首页待审列表里看到这个版本；提交后它从列表消失。

## 2. 读验收意见记录

主编提交后，记录是一个 JSON 文件，落在登记的 `--record-dir` 里：`review-<校验值前 12 位>-<意见 id>.json`，只读。验收票下也会有一条评论，是它的可读版本；**以记录文件为准**，不要解析评论。

记录由工作台直接提交到你登记的检出的当前分支并推送，文件已经在 `--record-dir` 里，不需要 `git pull`。

同一版本可以有多份记录（主编补充提交过）。读取这个版本的全部记录，按 `submittedAt` 从早到晚，每份都要处理：

```bash
# 列出这个版本的全部记录，按 submittedAt 从早到晚排好，看每份的结论和条数
jq -s 'sort_by(.submittedAt) | map({id, submittedAt, verdict, annotations: (.annotations | length)})' \
  <record-dir>/review-<校验值前 12 位>-*.json
```

记录字段：

| 字段 | 含义 |
|---|---|
| `id` | 这份意见的标识 |
| `sha256` | 被审版本的校验值，对应 `--video` 文件内容 |
| `fps`、`duration`、`frameCount` | 帧率、时长（秒）、总帧数 |
| `verdict` | `approved`（通过）或 `needs-revision`（需返修）。收库判断以 `approved` 为依据 |
| `submittedAt` | 提交时间，ISO 格式 |
| `openedAt` | 主编这一轮第一次打开这个版本的时间，ISO 格式；同一版本补充提交时，从上次提交之后的第一次打开算。只有从待审列表进入的记录才有，旧记录没有。`submittedAt − openedAt` 是主编看这一版花的时间上限（中途离开也算在内），`tools/fasttrack-timing` 用它算主编用时（快轨已于 2026-12-10 停用） |
| `ticket`、`registrationId` | 验收票号、登记标识 |
| `annotations[]` | 全部标注，按起点帧排序（见下） |
| `previousReviewId`、`previousReviewIds[]`、`recheck[]` | 复审才有，见第 3 节；首审为 `null`、`[]` 和 `[]` |
| `edits[]` | 主编直接改动，见第 6 节；没有改动时没有这个字段 |

`annotations[]` 每条：

| 字段 | 含义 |
|---|---|
| `id` | 标注标识。返修时回应文件用它做键 |
| `startFrame`、`startSeconds` | 起点帧号和秒。**帧号为准**，秒是按帧率换算的 |
| `endFrame`、`endSeconds` | 终点；时间点标注为 `null`，时间段标注是起止两个时刻 |
| `rect` | 画面上框出的区域 `{x, y, w, h}`，是画面宽高的 0–1 比例，与分辨率无关；没框选为 `null` |
| `text` | 主编写的意见 |
| `destination` | 去向：`this-episode`（本期修改）或 `channel-rule`（频道规则建议） |
| `spokenSentence` | 起点所在的口播句子原文；没有逐词时间表或该时刻没有口播为 `null` |
| `carriedFrom` | 复审时由上次「仍有问题」带入的标注，值是旧标注 id；其余为 `null` |
| `screenshot` | 该标注起点帧的截图文件名，截图只在主编本机，不在仓库里 |
| `context` | 起点帧那一刻画面里有什么（见下）；登记没带 `--context-index`、或手动选片时为 `null`，旧记录没有这个字段 |

`context` 各项（取起点帧画面中点的时刻）：

| 字段 | 含义 |
|---|---|
| `station` | 画面框里的元素归属最多的站点 id；没有可归属的元素为 `null`。站点区域重叠时可能和 `npm run where` 报的不同 |
| `camera` | 所在镜头段 `{index, kind, from, to}`，`kind` 为 `hold`（停留）或 `move`（运动） |
| `zigAction` | 小炸正在做的动作 `{action, facing, from, to}`；没有为 `null` |
| `visible` | 出现时间窗盖住该时刻且在画面框里的元素 id，按出现时刻从晚到早，最多 40 个 |
| `recent` | `visible` 里 5 秒内刚出现的 `{id, appearedAt, secondsAgo}`，最多 8 个 |
| `inRect` | 框选里大概是哪些元素 id；没有框选为 `[]` |
| `elementPaths` | `recent` 和 `inRect` 里每个 id 在 `layout.json` 里的位置（部件内部的元素指到部件本身） |

`inRect` 是按元素左上角和已知宽高估的（不渲染、不量文字大小），定位以 `elementPaths` 为起点再核对。元素的出现时间只看它自己的 `show`：没写 `show` 的子元素（如贴片的投影）会被算作一直在，哪怕它的父级还没出现。

读出一份记录里的全部标注、只取需要处理的两类：

```bash
jq '.annotations[] | {id, startFrame, startSeconds, rect, spokenSentence, text, destination}' review-<…>.json
# 本期要改的
jq '.annotations[] | select(.destination=="this-episode")' review-<…>.json
# 频道规则建议（收库 Agent 集中取出，整理成规则修改建议交主编）
jq '.annotations[] | select(.destination=="channel-rule")' review-<…>.json
```

- 结论是 `needs-revision`：逐条处理 `this-episode` 的标注，进入第 3 节。
- 结论是 `approved`：本期没有要改的标注，仍可能带有 `channel-rule` 的建议。工作台**不关闭验收票**，其余验收标准由你核对完再关票。

## 3. 返修：登记带回应的版本

返修后渲染出新版本（内容必须与上一版不同），登记时带上：上一份验收意见的记录文件，以及对其中每条 `destination` 为 `this-episode` 的标注写的回应。

1. 写回应文件，JSON 对象，键是上一份记录里的标注 `id`，值是一句话：改了什么，或为什么没改。

```json
{
  "19eeb899-021d-45f2-9d1f-af5f383a3196": "已把字幕放大到 48 号并移到画面下方",
  "412dbe54-d992-4c4e-9784-9f0d02f02d17": "结尾画面延长了 2 秒"
}
```

2. 登记，在第 1 节的参数后加两个：

```bash
npm run register -- \
  --video /abs/path/ep01-final-v2.mp4 --ticket 12 \
  --record-dir /abs/path/to/checkout/episodes/ep01/reviews --repo /abs/path/to/checkout \
  --previous-record /abs/path/to/checkout/episodes/ep01/reviews/review-<校验值前 12 位>-<意见 id>.json \
  --responses /abs/path/responses.json
```

- `--previous-record`：上一份验收意见的记录文件。**同一版本有多份记录（主编补充提交过）时，把它们全部给出，重复这个参数**：

```bash
npm run register -- … \
  --previous-record /abs/…/reviews/review-<校验值前 12 位>-<第一份意见 id>.json \
  --previous-record /abs/…/reviews/review-<校验值前 12 位>-<第二份意见 id>.json \
  --responses /abs/path/responses.json
```

  工作台不会把前面的意见累计进最新一份（每份意见只含当时那次提交的标注），所以每份都要给：回应文件要覆盖**所有给出的记录里**每条 `this-episode` 标注；主编复审时这些旧标注全部列出来逐条核对。给出的记录必须是同一版本（校验值相同）；若工作台已知该登记还有没给全的已提交意见，登记被拒并列出缺哪几份。
- 去向为 `channel-rule` 的标注不要求回应。上一份意见没有本期修改标注时，不带 `--responses` 即可。
- **缺回应时登记被拒**（退出码 1），错误信息列出缺的标注 id 和原文字，什么都不登记；补齐后重新登记。其余拒绝：给出的记录不是同一版本（`previous_records_mixed_versions`）；漏了该登记已提交的意见（`previous_records_incomplete`，错误信息列出缺的记录）；回应为空（`response_empty`）；回应里有上一份意见中不存在的标注 id（`response_unknown_annotation`）；记录文件读不到或不像验收意见记录（`previous_record_invalid`）；新视频和上一份意见审的是同一个版本，校验值相同（`same_version_as_previous`）。
- 登记成功后，主编复审时逐条看到你的回应，标「已解决」或「仍有问题」；仍有问题的标注自动进入新一份意见，而且这一点由工作台守住：每条“仍有问题”的旧标注，新记录里一定有一条对应的本期修改标注（`carriedFrom` 指向它），所以你用这份记录登记下一版时，它一定在复审列表里、需要你写回应。复审的记录里 `previousReviewIds` 是全部上一份意见的标识（按提交先后，`previousReviewId` 是其中最新一份），`recheck[]` 每条是 `{annotationId, text, startFrame, response, result}`，`result` 为 `resolved` 或 `unresolved`；验收票评论里有「上次意见的核对」一节，写明已解决几条、仍有问题几条。

## 4. 送达：提交之后发生什么

主编提交后，工作台自动做两步：① 只把这一个记录文件（有直接改动时连同 `words.json` 和 `edits.jsonl`，见第 6 节）做成一次 Git 提交，推送到登记检出的**当前分支**的同名远端分支；② 到验收票下发评论。

- 推送的是**整个当前分支**：该分支上本地已有、还没推送的提交会一起上去。登记前把不想公开的本地提交留在别的分支上。
- 工作台**不关闭验收票**，也不判断其余验收标准。
- **送达目标固定**：工作台第一次送达时把“当前分支和远端”记下来，之后重试只推这个目标。登记的检出在重试前必须还在这个分支上（切走了会按未送达处理并说明原因，切回去再重试即可）；推送完工作台还会再查一次远端，确认这个分支真的包含记录提交才算推送成功。
- 评论带一个隐藏标记（含意见标识）。发评论超时、被终止或回执丢了，结果不明（评论可能已经发出）：工作台重试前先查票下有没有带标记的评论，查到就记为已发出；**查不到也不会自动再发**（超时的发送可能迟到完成），界面显示“上次发评论结果不明，验收票下暂未查到”，由主编确认后才再发一次。所以这个机制保证“没确认不会重复发”，不保证“一定恰好一条”；同一张票下偶尔多一条重复评论时，以记录文件为准。只有“确定没发出”（`gh` 不存在、发送前登录检查不通过）的失败可以直接重试；发评论命令一旦启动，任何非正常结束（非零退出、网络中断、超时）都按结果不明处理。
- 失败（断网、推送被拒、评论失败）算**未送达**：记录文件仍在主编本机的 `--record-dir`，意见不丢。主编在工作台首页点重试即可；推送被拒（你的分支落后远端）时工作台不会自动合并，你先把分支同步好再让主编重试。工作台先持久化一条“预备提交”日志、再落盘记录；日志写不出来则整个提交失败、什么都没落盘。记录落盘之后的其他步骤（清草稿、移出待审、截图、记下待送达）失败或服务中途退出也不会丢：工作台启动时会补做（日志在记录不在的，说明这次提交没有发生，会清掉），没做完的在首页“待补做”里。没收到记录和评论时，先问主编首页有没有未送达或待补做的意见。

### 任务钩子

启动工作台时设环境变量 `REVIEW_DESK_TASK_HOOK` 为一个可执行文件的绝对路径（只从启动服务的环境读，不从请求、登记或仓库文件读）。登记版本的意见推送和评论都成功后，工作台运行：

```
<钩子> <记录文件绝对路径> <验收票号> <结论：approved | needs-revision>
```

- 不过 shell，工作目录是登记的检出，限时 30 秒；退出码 0 算成功，其余（含超时、启动不了）算失败。提交请求会等钩子跑完才返回，耗时的事让钩子自己放到后台。
- 结果记在送达状态的 `hook: {state, error}`：`done` / `failed` / `skipped`（没设环境变量）。失败的意见留在首页“未送达 / 待补做”列表里，点重试只补跑没成功的步骤。钩子成败不改变“已送达”的含义。
- 进程恰好在钩子跑完、结果还没记下时退出，重试会再跑一次：钩子要能重复执行（可按记录文件名去重）。

## 5. 主编：启动工作台

```bash
cd tools/review-desk
npm install   # 第一次（新检出的 worktree 也要先装，否则 tsx: command not found）
npm start     # 在浏览器打开 http://127.0.0.1:5174
```

启动选项：`REVIEW_DESK_TASK_HOOK`（任务钩子，见第 4 节）；`--no-open`（或 `REVIEW_DESK_NO_OPEN=1`）不自动打开浏览器；`--port=N`（或 `REVIEW_DESK_PORT`）换端口——换了端口后，Agent 登记要用 `REVIEW_DESK_URL` 或 `--server` 指到新地址；`REVIEW_DESK_STATE_DIR` 指定本机状态目录（草稿、登记、送达状态都在里面，默认 `~/.review-desk`）。完整说明见 `tools/review-desk/README.md` 的「启动」。

**只能有一个工作台在用一个状态目录**：已经启动着，再 `npm start`（哪怕换了端口）会被拒绝并打印已在运行的进程和地址，不会改动任何状态；直接用已在运行的那个即可。进程异常退出留下的锁，下次启动会自动接管。

同一个版本同时只有一个页面能编辑：主编在第二个页面（或手动选片）打开同一个版本，会接管编辑权，第一个页面变成只读，点“在这里继续编辑”才能拿回来（会重新载入完整草稿）。

登记带了 `--episode-data` 的版本，主编能在页面上直接改字幕的错字和分行（视频下方“改字幕”或按 `C`），并“预览这一句”；提交意见时改动写进 `words.json`（见第 6 节）。要用预览，`npm start` 前设好仓库根 `.review-desk.json` 里 `{env:…}` 用到的环境变量（如 `RAYCHUI_MEDIA_ROOT`），检出的渲染目录里先 `npm ci`。

首页是待审版本列表，点「审片」进入；也可以点「选择本机 MP4…」（macOS 文件选择对话框）或粘贴绝对路径手动选片，手动选片的记录存在视频旁边，不做 Git 提交、不发评论。空格播放暂停，`N` 在当前帧新建标注。本机需要 `ffmpeg`，并已登录 GitHub（`gh auth login`），否则评论发不出去。操作细节见 `tools/review-desk/README.md`。

## 6. 主编直接改动

登记带了 `--episode-data` 的版本，主编可以直接改字幕里一个词的文字，或把一句字幕重新分行（网页界面由后续工作提供，服务端接口见 `tools/review-desk/README.md`「直接改动与写回」）。改动在主编提交时才写进文件，和记录在**同一次 Git 提交**里：

- `<数据目录>/words.json`：直接改好的正本。
- `<期目录>/edits.jsonl`（期目录是数据目录的上一级）：只追加，一行一条 `{id, at, by, reviewId, registrationId, file, kind, pointer, before, after}`，`file` 相对期目录。
- 记录里的 `edits[]`：同样的列表，不含 `at`。

`kind` 为 `caption-text`（`before`/`after` 是文字）或 `caption-lines`（是每行词数）。`caption-text` 的 `pointer` 按**那次提交之前**的分行定位；同一次提交又重新分行时，按那条 `caption-lines` 的 `before` 换算成句内第几个词。

返修时：

1. 动手前读 `edits.jsonl`。`by` 为 `editor` 的指针指向的值**不得覆盖**（重新生成 `words.json` 时要把它们带过去）；确实要改，在回应里写明改了什么、为什么。
2. 往期目录写任何东西（`data/`、`source/`、`edits.jsonl`）之前先查租约：

```bash
cd tools/review-desk
npm run lease -- status --episode /abs/path/to/checkout/episodes/ep01   # 退出码 0 空闲；3 主编正在改，打印持有者，先别动
```

租约过期（工作台进程不在，或超过 15 分钟没续期）视为空闲。没有强制释放有效租约的命令。
