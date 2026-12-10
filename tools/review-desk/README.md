# 审片工作台（review-desk）

主编边看成片边标注、提交验收意见的本机工具：Node 本机服务 + React 网页。流程层工具，不含任何频道专属内容。规格见 GitHub Issue #15。

- 给 Agent 的操作说明（登记待审版本、读记录、返修回应）在 `docs/agents/review-desk.md`；术语见仓库根目录 `GLOSSARY.md`。本文件讲使用方式背后的行为、接口和实现。
- 目录：[启动](#启动) · [主编的使用](#主编的使用) · [登记待审版本](#登记待审版本) · [提交验收意见](#提交验收意见) · [提交后自动送达](#提交后自动送达) · [返修登记与复审](#返修登记与复审) · [直接改动与写回](#直接改动与写回) · [口播句子与逐词时间表](#口播句子与逐词时间表) · [画面上下文与任务钩子](#画面上下文与任务钩子) · [接口汇总](#接口汇总) · [测试](#测试) · [选型与目录](#选型与目录)

## 启动

```bash
cd tools/review-desk
npm install        # 第一次
npm start          # 构建网页（首次）、启动服务并在浏览器打开 http://127.0.0.1:5174
```

可选：`--no-open`（或 `REVIEW_DESK_NO_OPEN=1`）不自动打开浏览器；`--port=N` / `REVIEW_DESK_PORT`；`REVIEW_DESK_STATE_DIR` 指定本机状态目录（默认 `/Volumes/MySSD/80-Runtime/review-desk`，MySSD 未挂载时启动报错；测试指向临时目录）。需要本机有 `ffmpeg`/`ffprobe`。网页源码改动后运行 `npm run build`。

首页可按版本撤销待审登记，命令行为 `npm run withdraw -- <完整登记标识>`。撤销后可在 `GET /api/registrations?status=all` 中查到 withdrawn 状态；重复撤销安全。已有审片意见的登记不能撤销。

**状态目录独占**（`server/lock.ts`）：服务启动的第一件事，在任何恢复、清理、监听之前，对状态目录取得独占锁——原子创建 `<状态目录>/server.lock`（记进程号和地址）。锁被存活进程持有时（哪怕端口不同，只要用同一个状态目录），后来的服务打印“已有审片工作台在运行（进程号、地址）”并以非零码退出，**不改动状态目录里的任何东西**（否则它会把前一个服务正在进行的提交日志当成遗留清掉）；持有者已不存在的陈旧锁（含写了一半的损坏锁文件）自动接管；进程号被无关进程占用的也算陈旧（对照该进程的启动时间和锁里记的启动时间，晚得多就不是同一个工作台），多个进程同时接管同一把陈旧锁时，靠原子创建的 `server.lock.takeover` 目录保证只有一个删锁，其余的重新判断后被拒；正常关闭（含 Ctrl-C）时释放，启动中途失败（如端口被占）也释放。因此状态目录在启动时就会被创建，里面只有 `server.lock`，用到状态时才有别的文件。

本机状态目录里存：登记（`registrations/`）、已提交状态（`registration-status/`）、草稿（`drafts/`）、送达状态（`delivery/`）、审片上下文（`contexts/`）、登记带来的上下文索引拷贝（`context-index/`）、落盘后的后续步骤（`submissions/`）、时间表对应关系（`transcripts.json`）、截图（`screenshots/`）。都不在任何仓库检出里。

**请求防护**：服务只监听 `127.0.0.1`，但浏览器里别的网站也能向它发请求，所以每个请求都先过 `server/guard.ts`：Host 必须是 `127.0.0.1`、`localhost` 或 `[::1]` 加本服务端口（否则 403 `forbidden_host`）；带 `Origin` 的请求其 Origin 必须与本服务同源（否则 403 `forbidden_origin`）；写请求（非 GET/HEAD）只收 `Content-Type: application/json`（否则 415 `unsupported_content_type`）。登记命令不带 Origin、发 JSON，照常可用；自己写脚本调接口时记得带 `content-type: application/json`（即使没有请求体）。

## 主编的使用

首页是待审版本列表（显示验收票号），点「审片」进入。也可以点「选择本机 MP4…」：由本机服务调起 macOS 原生文件选择对话框（`osascript`），拿到绝对路径后按路径打开（和粘贴绝对路径是同一条路，记录因此落在视频旁边）；取消对话框什么都不发生。手动选片的记录不进仓库、不发评论（见[提交验收意见](#提交验收意见)）。文件选择是可替换的出口（`server/pickers.ts`）：测试和默认启动用没有对话框的版本，**只有 `npm start` 才传真实的 macOS 对话框**，测试里绝不弹窗；对话框本身只能在真机上手动验证。只接受 **H.264 + AAC 的固定帧率 MP4**，否则界面说明原因。可变帧率视频（逐帧时间不均匀）在打开和登记时就被拒绝（422 `variable_frame_rate`）：工作台按“帧号 / 帧率”定位（跳帧、截图、记录里的秒），可变帧率上会错位；Remotion 导出是固定帧率。判据在 `server/media.ts` 的 `isConstantFrameRate`：用整数时间戳和流的时间基换算每帧的实际时刻，与按有理帧率（`num/den`）直接乘出的期望时刻比较（以第一帧为起点），每帧偏差不能超过**十分之一帧**（明显小于半帧，不随时间基放大）。时间基粗到无法在这个容差内证明固定帧率时（例如 24 fps 配 1/25 的时间基）拒绝而不是放行；刻度恰好等于帧间隔的固定帧率（25 fps 配 1/25）偏差为 0，照常通过；另核对包数与流声明的帧数一致。期望值不累计任何舍入后的帧间隔，所以十分钟、一小时的合法固定帧率视频都不会产生不存在的漂移；真正的可变帧率、丢帧、中途换帧率偏差会很快超过四分之一帧。测试覆盖 10 分钟 60 / 30000-1001 / 25 / 24000-1001 帧每秒（极小分辨率，放临时目录）、整体起始偏移、120 帧每秒、B 帧重排、粗时间基（1/25）的固定帧率正例和丢帧反例。

**播放**：空格播放/暂停；`→` 或 `.` 前进一帧；`←` 或 `,` 后退一帧；速度 0.5–2×。时间显示为「帧号 · 秒」，秒 = 帧号 / 帧率。

**标注**：

- `N`：视频暂停，在当前帧新建标注并把光标放进文字框；`Esc` 离开文字框，回到播放器快捷键。
- 在画面上拖动画框：当前选中的标注就在这一帧时给它画（或重画）框，否则在当前帧新建带框标注。单击画面只是播放/暂停。
- `E`：把当前帧设为选中标注的终点（时间点变时间段）；也可点「设终点」。`S`：把当前帧设为选中标注的起点；也可点标注上的「把起点设为当前帧」。起点必须早于终点，否则服务端拒绝（400，提示“起点必须早于终点…”），界面提示并恢复成服务端的内容。
- 去向：本期修改（默认，橙色）/ 频道规则建议（蓝色）。时间轴上每条标注一个标记，时间段另有色条；点标记跳到起点、选中并显示框选。
- 每次改动自动保存（文字停顿 0.4 秒后保存，失焦立即保存）；保存状态显示在新建按钮旁：**“草稿已自动保存”只在当前全部改动确认落盘后才显示**；保存中显示“保存中…”；保存失败（没连上、服务出错）显示“未保存：原因”并**保留页面上的输入内容**，可点「重试保存」，继续编辑也会自动重试。服务端按规则拒绝的改动（如起点晚于终点、草稿在别处被改过）作废，界面提示并重新读取服务端草稿。
- **保存顺序与修订号**：页面所有草稿读写经 `web/src/draftSync.ts` 的一个队列，一次只发一个请求、按顺序，所以先发的旧保存不会晚到盖掉新文字。草稿带**修订号**（`draft.revision`，每次写入加 1，提交清空草稿后也不回到 0），写请求带上它基于的修订号（`?baseRevision=N`），对不上就是陈旧写入，服务端拒绝（409 `stale_draft_revision`）；缺少是 400 `base_revision_required`。每个写响应的头 `x-draft-revision` 给出写入后的修订号。
- **操作标识（`opId`）与回执丢失**：每个草稿写请求还带一个客户端生成的 `?opId=`（8–64 位字母数字或连字符，缺少 400 `op_id_required`）。服务端把最近 100 个已应用的操作标识连同当时的结果和草稿一起落盘；操作标识绑定**操作签名**（方法、目标、载荷，不含基于的修订号）：同标识、同签名才是重放；同标识但内容、目标或方法不同，409 `op_id_reused`，什么都不改。同一个操作重放时**不重复应用、不检查修订号**，直接返回当时的结果和**当前**修订号。所以“已写成功但回执丢了”的重试得到成功而不是 409。网页保存失败（没连上、5xx）时，那个请求原样（同一个 opId、同样内容）留在队列最前面重试，已发出过的请求不再和后来的编辑合并；新建、删除、核对结果同理。
- **同一个版本同时只有一个页面能编辑**（`server/editors.ts`）：草稿按校验值唯一，所以编辑权也按校验值——服务端为每个版本记一个“当前编辑上下文”（审片上下文标识），持久化在 `<状态目录>/editors.json`，重启后仍有效。**打开视频（手动或从列表）即取得编辑权，后开的接管**（同一版本、同一登记再开一次也接管）。所有草稿写、复审核对写、提交都必须来自当前编辑上下文：写草稿的请求必须带 `?context=`（缺少 400 `context_required`），不是当前编辑上下文一律 409 `not_editor`，什么都不改（先于修订号和操作标识判断）。页面收到 `not_editor`（或草稿修订对不上）后**整体变只读**，提示“这个版本已在另一个页面打开”，没确认的输入原样显示在提示里给主编看、**不自动写回**，并有“在这里继续编辑”按钮：点了才 `POST /api/videos/:sha256/edit {contextId}` 重新取得编辑权（复审上下文取得时服务端同时补回被手动模式删掉的带入标注），**重新载入完整草稿**后才能编辑和提交。取得或载入失败则保留失败状态，可再点。没有合并、覆盖、二选一：单一编辑者下，页面显示的就是它载入或自己确认写入的完整草稿，提交时不会出现它没显示的内容。读草稿失败同样不显示“草稿已自动保存”，保留“未保存”和重试入口。

**改字幕**（只有登记带了本期数据目录 `--episode-data`、从待审列表进入的版本有）：

- 视频下方「口播」栏点“改字幕”或按 `C`（视频暂停），显示当前这句：每个词一个小块，点词改字，回车确认、`Esc` 取消。两行之间有“上移一个词 / 下移一个词”，行尾“拆成新行”（这一行最后一个词另起一行，最多 3 行），行首“并入上一行”。
- 改过的词和句有标记，句旁“还原这一句”。右侧「直接改动（N）」逐条列改前 → 改后，可单条“撤销”或“放弃全部改动”；刷新页面后还在。
- 改动先存草稿，**提交意见时**才写进 `words.json`（和记录同一次 Git 提交）；提交面板写着“将直接改动 N 处”。见[直接改动与写回](#直接改动与写回)。
- 文件在别处被改过时，该处提示“这里已被改成 X，你要改成 Y 吗”：确认则以 X 为改前值重记，取消则丢弃这条。提示“这一期正在另一处被修改”时，先到那边提交或放弃。有待写改动时页面每 60 秒续一次租约。
- 手动选片、没带数据目录的版本没有“改字幕”；页面失去编辑权、提交期间只读。

**预览这一句**：改字幕面板里点“预览这一句”，右侧小播放器「改后预览（未提交）」显示已等待秒数，渲好后循环播放改后的这一句（带声音）。热启动十几到几十秒，第一次要取用动作库，可能 4–5 分钟。预览不替换待审视频；失败不影响改动和提交。仓库没有 `.review-desk.json` 或其中没有 `preview` 时按钮置灰。

预览怎么跑（`server/preview.ts`）：

- 命令来自**登记检出根**的 `.review-desk.json`（`preview.cwd` 相对仓库根、`preview.argv`、`preview.padFrames`），按 argv 执行、不过 shell；占位符 `{dataDir}`、`{fromFrame}`、`{toFrame}`、`{out}`、`{env:名字}` 只做字面替换，`{env:名字}` 取工作台进程的环境变量，缺了这次预览失败并说明缺哪个。所以 `npm start` 之前要设好 `RAYCHUI_MEDIA_ROOT`。网页请求里只有句子下标。
- 数据目录拷到 `<预览目录>/pv-…/data/`，套上当前全部待写改动，原件不动。帧范围 = `floor(句 start × fps) − padFrames` 到 `ceil(句 end × fps) + padFrames`，fps 和总帧数取待审视频的，两头夹在片子范围内。
- 预览目录默认 `/Volumes/MySSD/80-Runtime/tmp/review-desk-preview/`（`REVIEW_DESK_PREVIEW_DIR` 可改）；所在的盘没挂载时报错，不写内置盘。只留最近 5 个，服务启动时清空。
- 同一时刻只渲一个，再点只替换还没开始的那个；限时 15 分钟，超时或关服务时连渲染子进程一起结束。
- 出口可替换：`startServer` 默认是假出口（预览目录在状态目录里），只有 `npm start` 传真实出口。

**键盘与载入顺序**：打开视频后输入框要失焦，否则空格和方向键被吞。打开视频时网页读草稿，新建标注要等读取处理完才发出（否则慢到的草稿读取会盖掉刚新建的标注，这是 `e2e/submit.spec.ts` 里当时随机失败的那一项的根因）。

## 登记待审版本

交付成片的 Agent 用一条命令登记；登记命令只是本机服务 `POST /api/registrations` 的薄封装，规则全在服务端。**服务必须在运行**（`npm start`），否则命令提示先启动服务并以退出码 2 结束，不会自己写任何状态文件。

```bash
cd tools/review-desk
npm run register -- \
  --video /abs/path/ep01-final-v2.mp4 \
  --ticket 19 \
  --record-dir /abs/path/to/checkout/episodes/ep01/reviews \
  --repo /abs/path/to/checkout \
  [--word-timing /abs/path/words.json] [--episode-data /abs/path/to/checkout/episodes/ep01/data] [--server http://127.0.0.1:5174]
# 成功：标准输出第一行  登记标识：reg-19-3f2a9c1b7d44   退出码 0
```

- 退出码：0 成功；1 被拒（打印原因：视频不存在 / 不是 H.264 + AAC 的固定帧率 MP4 / 仓库检出不是 Git 仓库 / 记录目录不在仓库检出之内 / 票号不对）；2 参数不对或服务没有运行。
- 同一个版本（同校验值）重复登记同一张验收票：更新原登记，标识不变，不出现两条；登记到另一张票则是另一条登记。已提交的版本重新登记同一张票，仍不再算待审。
- 记录目录必须在仓库检出之内：符号链接和 `..` 绕出去的拒，**路径任意一段是 `.git`（任意层级、大小写不论）也拒**；字面路径和真实路径（解开符号链接）各查一次。目录不存在时登记不创建，提交时才创建；**提交时在写入前、建目录后各再查一次真实路径**（登记之后目录可能被换成指向仓库外或 `.git` 的符号链接），不通过就 400 `record_dir_outside_repo`、什么都不写。
- 登记存在 `<状态目录>/registrations/<标识>.json`，“已提交”存在 `<状态目录>/registration-status/<标识>.json`，都不在任何仓库检出里，也不写回记录。重启服务后待审列表还在。
- 登记字段：`id`、`sha256`、`videoPath`、`ticket`（整数）、`recordDir`、`repoPath`、`wordTimingPath`（可为 `null`；登记时交给逐词时间表读取，视频旁显示当前句子、标注带 `spokenSentence`；没带则不显示）、`episodeDataDir`（本期数据目录，可为 `null`；见[直接改动与写回](#直接改动与写回)）、`previousReviewId`、`previousReviewIds`、`responses`、`recheckItems`（非返修登记依次为 `null`、`[]`、`[]`、`[]`，返修登记见[返修登记与复审](#返修登记与复审)）、`registeredAt`、`updatedAt`。
- 从列表进入的版本，提交时记录写进登记的记录目录，记录多 `ticket` 和 `registrationId` 两个字段；**截图存到 `<状态目录>/screenshots/<意见 id>/`，不放进仓库检出**。提交后该版本从待审列表消失。
- 从列表进入后重启服务：不用重新打开，草稿、播放照常（按校验值找回视频文件），提交带着打开时拿到的审片上下文标识，仍写进登记的记录目录（见[审片上下文](#审片上下文)）。登记带的时间表路径在打开时交给 `Transcripts.set`（`server/app.ts` 的 `ctx.openRegistered`）。

## 审片上下文

提交去哪里**不按视频校验值去猜**：同一个视频内容可以被手动打开，也可以登记到好几张验收票。所以每次打开视频（`POST /api/videos/open`、`POST /api/registrations/:id/open`）服务端都生成一个**审片上下文**，返回它的标识 `contextId`，记下是“手动”还是某条登记（`<状态目录>/contexts/<标识>.json`，含校验值、种类、登记标识、打开用的视频路径，重启后仍然有效）。

- 提交 `POST /api/videos/:sha256/reviews` 必须带 `contextId`；提交目的地只由它决定：手动 → 记录在**这次打开的视频文件旁边**、不做 Git 提交、不发评论，登记仍是待审；登记 → 写进该登记的记录目录并送达。同一视频登记到两张票时，各自的页面提交到各自的票。
- 不带 `contextId`：400 `bad_request`；找不到（状态目录里没有）：409 `review_context_not_found`；属于另一个版本：409 `review_context_mismatch`；绑定的登记没有了：409 `registration_not_found`——都不会写任何东西，界面提示重新打开视频。
- 复审对照 `GET/PUT /api/videos/:sha256/recheck…` 带 `?context=<contextId>`：只有登记上下文且该登记是返修版本才有复审。
- 草稿仍按校验值唯一，不受上下文影响；播放（`GET …/stream`）和草稿接口在服务重启后按最近一次打开该版本的上下文里记的路径找回视频文件，但**不决定**提交去哪里。
- 网页每次打开视频都拿到新的上下文并重建整页状态（草稿、时间表、复审都重新读取）。

## 视频文件变化检测

视频文件可能在审片期间被覆盖（重新渲染到同一路径）。打开时 `server/registry.ts` 记下文件大小和修改时间；**每次取流和提交前**比对：没变直接放行（取流要便宜）；变了就重新算校验值，仍相同（如只是 `touch`）则放行，否则 409 `video_changed`，提示“视频文件已变化…请重新打开这个视频”，**拒绝继续播放和提交**，绝不以旧校验值记录新内容。落盘后、截图前也核对一次：文件变了，截图记为失败（`screenshotErrors`），不拿新画面冒充旧版本的截图。网页在视频读取失败时把服务端的原因显示在视频下方。重新打开同一路径得到的是新内容的新版本（新校验值、新上下文）。

## 提交验收意见

- 右侧「提交验收意见」：先选结论（通过 / 需返修），再点提交。存在“本期修改”标注时“通过”不可选（服务端同样拒绝）；每条标注必须有文字，否则提交被拒并指出是哪几条。
- **提交即冻结**：点提交起界面进入只读（不能新增、修改、删除标注，结论不能再改），直到响应返回；提交失败（保存失败、被服务端拒绝）则解除冻结。点提交时须持有编辑权，且页面已载入完整草稿。取编辑权或载入尚未完成时会提示等待，失败时保留“未保存”的原因和「重试保存」入口。重试后先确认页面上的草稿，再提交。提交前网页先发出所有没发的改动并**确认全部落盘**，保存失败就不提交（界面提示“草稿没有保存成功，没有提交”，输入内容保留）。提交请求带网页所见的草稿修订号 `draftRevision`，与服务端当前的不一致就拒绝（409 `draft_revision_mismatch`，不写任何东西），缺少是 400。
- 提交成功后界面显示记录文件的完整路径，这份意见只读，**展示的标注以返回的记录为准**；「对这个版本再提交一份」回到空草稿，第一份不变。
- 记录和截图存放位置：从待审列表进入的，写进登记的记录目录，截图在状态目录（见上节）；手动选片（粘贴路径或经「选择本机 MP4…」）的视频，存在视频文件旁边。**手动选片不做 Git 提交，也不发评论。**
- 文件名：`review-<校验值前 12 位>-<意见 id>.json`，截图 `review-<校验值前 12 位>-<意见 id>-<序号>.png`。意见 id 是 UUID，每份唯一，写在记录的 `id` 字段里；复审用它指向上一份意见。记录落盘后文件设为只读，不覆盖写入；“未送达”等状态必须另存（状态目录），不能写回记录。
- 记录字段（`formatVersion: 1`）：`formatVersion`、`id`、`sha256`、`fps`、`duration`、`frameCount`、`verdict`（`approved` / `needs-revision`）、`submittedAt`（ISO 时间）、`annotations[]`（按起点帧排序：`id`、`startFrame`、`startSeconds`、`endFrame`、`endSeconds`、`rect`、`text`、`destination`、`spokenSentence`、`carriedFrom`、`screenshot` 截图文件名）、`previousReviewId`、`previousReviewIds`、`recheck`（后三项和 `carriedFrom` 见[返修登记与复审](#返修登记与复审)）；从列表进入的另有 `ticket`、`registrationId` 和 `openedAt`（主编这一轮第一次打开这个版本的时间：这个登记上次提交之后的最早一次打开；手动选片的记录没有）。新增字段不必升 `formatVersion`。截图取标注起点帧。
- **先日志、后记录、再后续步骤**（`server/submissions.ts`）：提交先校验并预先定好意见标识、记录路径和记录内容（`prepareReview`，不写文件），然后**先**把“预备提交”日志持久写进 `<状态目录>/submissions/<意见 id>.json`（含预先定好的标识、记录路径、审片上下文、每一步是否做完），**再**落盘记录（`commitReview`）。日志写不出来则整个提交失败（500），记录目录里没有新记录、草稿不动；记录没能落盘就撤销日志。因此“记录在而日志不在”不可能出现。启动时扫描日志：**日志在、记录也在 → 续做没做完的步骤；日志在、记录不在 → 这次提交没有发生，清掉日志，草稿不动**（记录不在的日志也不会出现在待补做列表里）。记录落盘后才依次做：清草稿（只在草稿仍是提交时的那一版才清）→ 移出待审 → 记下待送达（登记版本）→ 截图。每一步幂等、失败只记下原因、不影响别的步骤；**进程在任何一步退出，服务启动时扫描没做完的并补做**（不做网络送达）。没做完的出现在首页“未送达 / 待补做”列表里，点重试补做（`GET /api/followups`、`POST /api/followups/:意见id/retry`）；提交响应里的 `followUps` 说明哪些步骤没做完及原因。截图失败只影响截图，不回滚记录、不影响送达：接口返回 `screenshotErrors`，界面说明哪些图没生成（截图目录建不出来、视频文件没了都算截图失败）。
- 标注字段（草稿接口同）：`id`、`startFrame`/`startSeconds`、`endFrame`/`endSeconds`（时间点为 `null`）、`rect`（`{x,y,w,h}`，占画面宽高的 0–1 比例，或 `null`）、`text`、`destination`（`this-episode` / `channel-rule`）、`spokenSentence`（服务端填入，见[口播句子](#口播句子与逐词时间表)）、`context`（画面上下文，只读，见[画面上下文与任务钩子](#画面上下文与任务钩子)）、`createdAt`、`updatedAt`。帧号为准，秒由服务端按帧率换算。

## 提交后自动送达

从待审列表进入的审片，提交（记录落盘）之后自动做两步，各自记状态，状态存 `<状态目录>/delivery/<意见 id>.json`（不写回记录）：

1. **Git 提交并推送**：只把记录文件这一个路径做成一次提交（提交说明如「验收意见：#12 需返修（3 条）」），推送到登记指定检出的**当前分支在远端的同名分支**，远端没有就创建。提交用临时索引加 `commit-tree` 生成，真实索引里已暂存的内容、工作区里未暂存和未跟踪的内容原样保留；不运行提交钩子；需要本机 Git 身份。远端：分支配置的远端，否则 `origin`，否则唯一的远端。注意：推送的是整个分支，分支上本地早就有、还没推送的提交会一起推上去。绝不强推，不自动合并或变基；分离头指针、没有远端、推送被拒（分支落后，界面显示远端给的拒绝原因）都算未送达。**送达目标固定**：第一次成功解析时把目标分支和远端记进送达状态，重试只推这个目标；当前检出不在该分支上（切走了、分离头指针）就按未送达处理并说明原因（`branch_changed`），不会把别的分支的推送当成这份意见送达；分支被变基、原提交已不在分支上时，按记录文件重新确认它在分支里（已在就不产生新提交）。**推送后验证**：推送命令成功之后再查远端（fetch 地址）这个分支确实包含记录提交，对不上（如 `pushurl` 指向别处）算未送达（`push_unverified`），不发评论。
2. **发评论**：到验收票下发一条评论。正文由 `buildCommentBody`（`server/comment.ts`，纯函数）生成：结论、版本校验值前 12 位、按去向分组的条数、逐条时间码/帧号/口播句子/文字、记录文件相对路径和所在提交号；**复审的记录另含一节「上次意见的核对」**：逐条列出旧意见文字、Agent 的回应、核对结果（已解决 / 仍有问题），并写明已解决几条、仍有问题几条。非复审的记录正文不变。第 1 步没成功时不做第 2 步。工作台不关闭验收票。**评论的结局和重试**：评论正文末尾带一个含意见标识的隐藏标记 `<!-- review-desk:review=<意见 id> -->`；评论出口有只读操作 `findComment`（查这张票下有没有带某标记的评论，真实出口用 `gh api --paginate repos/{owner}/{repo}/issues/<票号>/comments`）。一次发送的结局分两类：**确定没发出**只有两种：`gh` 可执行文件不存在；发送前的登录检查（`gh auth status`）不通过——都发生在发评论命令启动之前，状态“未成功”，可以直接重试；发评论命令**一旦启动**，任何非正常结束（非零退出、EOF / 连接重置 / HTTP 错误、被终止、超时、回执丢失）都不能证明远端没有收下，一律**结果不明** → 评论可能已经发出，状态“结果不明”。结果不明之后重试**先查**票下有没有带标记的评论：查到就记为已发出；**查不到也不自动再发**（超时的发送可能迟到完成），界面显示“上次发评论结果不明，验收票下暂未查到”，由主编点“确认再发一次”（`POST /api/deliveries/:意见id/retry` 带 `{"confirmResend": true}`；确认时仍先查一遍）才重发；查询本身失败则保持结果不明、不重发。**超时必须终止底层发送**：出口接口的 `post` 带取消信号，真实出口超时或被取消时杀掉 `gh` 子进程，假出口也遵守；同一份意见任何时候至多一个在途的发送，上一个没结束（成功、失败或被终止）之前不发起下一个（超时终止后最多再等一小会儿；出口不守规矩、发送仍在途时，重试只提示“上一次发评论还没有结束”，不并发再发）。这不是无条件的幂等：对结果不明的发送，保证的是“不会在没确认的情况下重复发”，不是“一定恰好一条”（主编确认再发时若评论恰好在此刻迟到出现，仍可能出现两条）。 评论发到哪个仓库由登记的检出决定：在该检出目录里运行 `gh issue comment <票号> --body-file -`。

- 同一个版本同一时刻只处理一次提交：另一个同时到达的提交被拒 409 `submit_in_progress`（不会各写一份记录）。
- 提交接口 `POST /api/videos/:sha256/reviews` 记录落盘即 201；送达在响应前同步做（每一步默认限时 45 秒），响应里多 `delivery`（手动选片为 `null`）。超时或失败只算未送达，不使提交失败，标注和记录都不丢。登记版本在“记下待送达”这一步（`Delivery.create`）之后才做送达（`Delivery.deliver`）；手动选片没有这两步。
- `delivery`：`{reviewId, ticket, verdict, annotationCount, recordPath, relPath, delivered, git:{state, error, code, commit, branch, remote}, comment:{state, error}}`。`state` 为 `done`/`failed`/`pending`/`waiting`（评论在等推送成功）。`git.code`：`detached_head`/`no_remote`/`ambiguous_remote`/`branch_changed`/`commit_failed`/`push_rejected`/`push_failed`/`push_unverified`。
- 重试：`POST /api/deliveries/:意见id/retry`，幂等，只补做没成功的步骤（推送成功、评论失败时只发评论，不产生第二次提交；两步都成功后另有任务钩子这第三步，见[画面上下文与任务钩子](#画面上下文与任务钩子)；全部成功时什么都不做）。`GET /api/deliveries`（只列未送达的和钩子没成功的，`?status=all` 含已送达）、`GET /api/deliveries/:意见id`。
- 界面：提交完成面板显示“已送达/未送达”、两步各自的状态和原因、重试按钮；首页（没有打开视频时）列出所有未送达的意见，服务重启后仍在，可重试。手动选片的提交只说明没有 Git 提交和评论。登记的仓库若是空 `git init`（没有远端），会显示未送达，属正常。
- GitHub 登录：服务启动时检查一次，`GET /api/github/status` 每次查询都重新检查（运行一次 `gh auth status --active --hostname github.com`，只看 github.com 上当前使用的账号；本机另有失效账号不会误报未登录）；未登录时首页显示提醒。未登录不影响标注、落盘和 Git 推送，只会让评论这一步未送达（登录后重试）。
- 评论出口可替换（`server/outlets.ts`）：`startServer` 默认用假出口 `FakeCommentOutlet`（记录要发的内容，可模拟失败、卡住、未登录），**只有 `npm start`（`server/main.ts`）才传真实的 `ghCommentOutlet()`**。测试和浏览器检查绝不碰真实 GitHub；真实 `gh` 和真实远端推送从未在自动测试里运行过。

## 返修登记与复审

Agent 返修后重新渲染出新版本，登记时要指明“这是哪一份验收意见的返修版本”，并对上一份意见里每条**本期修改**写一句回应（改了什么，或为什么没改）。

```bash
cd tools/review-desk
npm run register -- \
  --video /abs/path/ep01-final-v3.mp4 --ticket 22 \
  --record-dir /abs/path/to/checkout/episodes/ep01/reviews --repo /abs/path/to/checkout \
  --previous-record /abs/path/to/checkout/episodes/ep01/reviews/review-3f2a9c1b7d44-<意见id>.json \
  --responses /abs/path/responses.json
```

- `--previous-record`：上一份验收意见的记录文件（Agent 从仓库里读到的那份）。**同一版本有多份意见（主编补充提交过）时重复给**：`--previous-record a.json --previous-record b.json`（HTTP 字段是数组 `previousRecordPaths`）。所有给出的记录必须是同一版本（同校验值，否则 422 `previous_records_mixed_versions`）；重复给的同一份只算一份；回应必须覆盖**全部**记录里的本期修改；复审列表列出全部。若服务端状态里知道该登记还有未被包含的已提交意见（按记录里的登记标识，查 `registration-status` 里该登记的已提交意见），拒绝并列出缺的记录（409 `previous_records_incomplete`，`error.details.missing` 是 `[{reviewId, recordPath}]`）。服务端读它们，取其中的意见标识和标注做校验，并把复审要用的旧标注内容连同回应**存进登记**（状态目录），之后记录文件被移走或删掉也不影响复审。不要直接传意见标识（传了会被拒）。
- `--responses`：回应文件，JSON 对象，键是上一份意见里的**标注 id**（记录里 `annotations[].id`），值是回应文字：

```json
{
  "19eeb899-021d-45f2-9d1f-af5f383a3196": "已把字幕放大到 48 号并移到画面下方",
  "412dbe54-d992-4c4e-9784-9f0d02f02d17": "结尾画面延长了 2 秒"
}
```

- 去向为频道规则建议的标注不要求回应；写了也照存，但复审列表只列本期修改。上一份意见没有本期修改标注时，不带 `--responses` 即可登记。
- 被拒（退出码 1，标准错误里写明原因；HTTP 返回 `error.code`）：`previous_record_invalid`（记录文件读不到、不是合法 JSON 或不像验收意见记录，422）；`responses_missing`（缺回应，422，`error.details.missing` 列出缺的 `{annotationId, text}`，消息里也列出标注 id 和原文字）；`response_empty`（回应为空，`details.annotationIds`）；`response_unknown_annotation`（回应里有上一份意见中不存在的标注 id）；`same_version_as_previous`（新版本和上一份意见审的是同一个版本，校验值相同，409）；`previous_records_mixed_versions`（给出的记录不是同一版本，422）；`previous_records_incomplete`（漏了该登记已提交的意见，409）。拒绝时什么都不登记。
- 同一版本、同一张票重复登记会更新原登记：返修信息以最后一次登记为准。
- `POST /api/registrations` 的返修字段：`previousRecordPaths`（绝对路径数组，非空；旧的单数写法 `previousRecordPath` 已去掉，传了 400）、`responses`（对象 `{标注 id: 回应}`）；返回的登记多出 `previousReviewId`（多份时是提交时间最晚的一份）、`previousReviewIds`（全部，按提交先后）、`responses`（`[{annotationId, text}]`）、`recheckItems`（`[{annotationId, text, startFrame, startSeconds, endFrame, response}]`，只含本期修改）。

**复审（主编）**：从待审列表进入返修版本后，右侧出现“复审：对照上一份意见”。复审只对从待审列表进入的返修版本生效，手动选片没有。

- 每条旧的本期修改显示旧文字和 Agent 的回应；点击帧号跳到新版本的**同一帧号**，新版本比旧位置短时跳到最后一帧。旧标注的框选不画到新版本上，旧标注也不自动成为新版本的标注，不做两版并排。
- 每条标「已解决」或「仍有问题」，结果是草稿，自动保存，重启后还在。**全部标完才能提交**（服务端拒绝没标完的提交：`recheck_incomplete`，409，`details.items` 列出没标的旧标注）。
- 标为仍有问题：草稿里自动出现一条**本期修改**标注：文字沿用旧文字、帧号沿用旧帧号（超出新版本长度取最后一帧；旧终点仍在新版本内才保留）、不带框选，记下来自哪条旧标注（`carriedFrom`），口播句子按新版本的时间表重新填。主编可以改写它的文字、位置、框选，但**不能把去向改成频道规则建议（409 `carried_annotation_locked`），也不能单独删除它（409 `carried_annotation_cannot_delete`）**；改标为「已解决」（或清除核对结果）时它随之移除。**这个锁定只在有效的复审上下文里生效**（请求带 `?context=<contextId>`，且是从待审列表进入的返修版本、那条旧标注仍在对照里）；手动选片重开同一视频、或登记已不是返修版本时，带入的标注和普通标注一样可以改去向、删除。
- **复审不变量**：每条结果为“仍有问题”的旧标注，草稿里必须有一条对应的、去向为本期修改的带入标注。手动选片下带入标注可以自由删除和修改（见下），所以**取得有效复审的编辑权时**（从待审列表打开返修登记，或在返修页面点“在这里继续编辑”）服务端核对并补回——缺的按原带入规则补（旧文字、旧位置、不带框选），去向被改掉的改回本期修改，主编改写过的文字和位置保留，没有要补的不写草稿。提交时服务端再核对一次。若缺对应的本期修改标注（例如同一页面保有编辑权期间，登记经过两次更新又变回返修），返回 409 `carried_annotation_missing`，`details.items` 列出涉及的旧标注 `{annotationId, text, startFrame}`。重新从待审列表打开这个版本即可补回，再确认草稿后提交。
- 因此只要有一条仍有问题，结论只能是需返修；全部已解决且没有新增本期修改时可以选通过（可带频道规则建议）。

| 接口 | 说明 |
|---|---|
| `GET /api/videos/:sha256/recheck?context=<contextId>` | `{active, previousReviewId, previousReviewIds, items:[{annotationId, text, startFrame, startSeconds, endFrame, response, jumpFrame, result, carriedAnnotationId}]}`；`result` 为 `null` / `resolved` / `unresolved`；非返修版本（含手动选片）`active:false` |
| `PUT /api/videos/:sha256/recheck/:annotationId?context=<contextId>&baseRevision=N&opId=<标识>` `{result}` | `resolved` / `unresolved` / `null`（清除）；400 `invalid_result`；404 `recheck_item_not_found`；409 `not_a_recheck` |

**记录里的复审字段**（非复审的记录里为空）：`previousReviewId`（上一份意见的标识，多份时是最新一份，非复审为 `null`）；`previousReviewIds`（全部上一份意见的标识，按提交先后，非复审为 `[]`）；`recheck`（对每条旧的本期修改的核对条目 `{annotationId, text, startFrame, response, result}`，`result` 为 `resolved` / `unresolved`，非复审为 `[]`）；每条标注的 `carriedFrom`（带入时是旧标注 id，其余为 `null`）。

示例（首审需返修 → 返修登记 → 复审，结论需返修）：

```json
{
  "formatVersion": 1, "verdict": "needs-revision", "ticket": 22, "previousReviewId": "3e7e4324-fe5a-415b-890a-b7f74b605b3e",
  "annotations": [ { "startFrame": 2267, "text": "样片复审：结尾仍然切得太快", "destination": "this-episode", "carriedFrom": "412dbe54-d992-4c4e-9784-9f0d02f02d17", "rect": null } ],
  "recheck": [
    { "annotationId": "19eeb899-…", "text": "样片首审：字幕遮住了图", "startFrame": 30, "response": "已把字幕移到画面下方", "result": "resolved" },
    { "annotationId": "412dbe54-…", "text": "样片首审：结尾画面太快切走", "startFrame": 2277, "response": "已延长结尾画面", "result": "unresolved" }
  ]
}
```

## 直接改动与写回

主编除了写意见，还可以直接改“本期数据”里的值。现在只有两种：字幕里一个词的文字（`caption-text`）和同一句字幕的分行（`caption-lines`）。**本节只是服务端和接口，网页界面还没有。**

**开关**：登记时带 `--episode-data <数据目录>`（绝对路径）。数据目录里要有底座格式的 `words.json`（见[口播句子与逐词时间表](#口播句子与逐词时间表)），它的上一级是“期目录”。数据目录必须在 `--repo` 之内、不能是仓库根、路径里不能有 `.git`、`words.json` 和 `edits.jsonl` 不能经符号链接指到仓库外（400 `episode_data_outside_repo`；`words.json` 缺失或格式不对 422 `episode_data_invalid`）。没带 `--word-timing` 时时间表默认就是 `<数据目录>/words.json`。**不带这个参数时一切照旧**，改动接口一律 409 `edits_unavailable`（手动选片同样）。

**待写改动**：先存进草稿（`draft.edits`，另记它们属于哪个数据目录 `draft.editsDataDir`），不碰任何文件。每条 `{id, kind, file:"words.json", pointer, before, after}`：

| 种类 | `pointer` | `before` / `after` | 规则 |
|---|---|---|---|
| `caption-text` | `/sentences/句/lines/行/词/text` | 字符串 | `after` 非空、不含换行、首尾无空白 |
| `caption-lines` | `/sentences/句/lines` | 每行词数，如 `[5,4]` | 总和相等且等于该句词数；`after` 1–3 行、每行至少 1 个词 |

- 下标从 0 起。**词指针按文件当前的分行定位**，不是套上待写分行之后的；`captions` 接口给每个词带着它的指针。同一次提交里两种改动并存时，先换字、再重新分行，所以提交之后这一句的行内下标会变。
- 新建时 `before` 必须等于文件当前值，否则 409 `edit_preimage_mismatch`（`error.details.edits` 里带 `current`；指针指不到东西时为 `null`）。
- 同一指针再改合并成一条（`before` 保留最初的，`after` 取最新的；请求里的 `before` 给文件当前值或页面上正显示的待写值都可以）；改回原值则这条删除。
- 同一个版本登记到不带数据目录（或另一个数据目录）的地方时，在那边提交不会带走这些改动，它们留在草稿里；在那边新建改动会被拒（409 `edits_unavailable`），`discard` 可清掉。

**提交**（`POST /api/videos/:sha256/reviews`，请求不变）：

1. 逐条重新核对改前值。任一不等 → 409 `edit_preimage_mismatch`（`details.edits` 列每条的 `pointer`、`expected`、`current`），**什么都不写**，草稿保留。
2. 预备提交日志记下要写的文件和每条改动，记录落盘（记录多一个 `edits` 字段），随即原子写 `words.json`（只替换被改的那几段原文，缩进、数字写法等其余字节不动）、向 `<期目录>/edits.jsonl` 追加每条一行：`{id, at, by:"editor", reviewId, registrationId, file:"data/words.json"（相对期目录）, kind, pointer, before, after}`。
3. 送达时记录、`words.json`、`edits.jsonl` 在**同一次** Git 提交里（临时索引、不碰别的暂存内容、不跑钩子），提交说明后面加“，直接改动 N 处”，评论多一节「主编直接改动」。提交的是这两个数据文件当时的全部内容。
4. 中途退出：启动时照日志补写（文件还是改前值就写，已是改后值就跳过）。两者都不是（别处改过）则**不覆盖**，这份意见留在“待补做”里并说明原因，也不记待送达；改动内容在记录的 `edits` 里。

“通过”结论可以带直接改动。没有待写改动时，记录、提交、评论和没有这个功能时一样。

**审片场次租约**：文件 `<git 公共目录>/review-desk/leases/<期目录相对仓库根的路径，/ 换成 __>.json`（期目录就是仓库根时文件名是 `__root__.json`），内容 `{holder:"review-desk", pid, contextId, registrationId, since, heartbeat}`。同一仓库的所有 worktree 看到同一份，不在工作区里。

- 第一条待写改动取得；提交成功、`discard`、改动清空时释放。页面每 60 秒调 `lease/heartbeat` 续期。
- 过期 = 持有进程不在，或 `heartbeat` 超过 15 分钟；过期租约可直接接管，草稿里的改动不受影响。
- 同一服务进程里**同一条登记**的新页面（主编刷新、重开）直接接过租约，`since` 不变；别的登记或别的进程有效持有时 409 `lease_held`。
- 查询：`npm run lease -- status --episode <期目录> [--repo <检出>]`（空闲退出码 0；被有效持有 3；过期 0 并说明）。`npm run lease -- release --episode <期目录> --stale` 只删过期租约，没有删有效租约的命令。路径给绝对路径。

## 口播句子与逐词时间表

- 视频下方的「口播」栏显示当前画面所在时刻正在说的句子，播放和逐帧都随之更新；句子之间的静音为空白，句中的词间停顿仍显示该句。**没有时间表时整栏不显示**，其余功能不受影响。
- 指定时间表：登记时的 `--word-timing`；手动选片时，打开视频前在「可选：逐词时间表的绝对路径」里填路径（选文件和按路径打开都会带上）；**每次打开都以这次的选择为准**：填了就用这次的（换了路径就换），没填这次就没有时间表、不显示这一栏——不沿用这个版本上次记的路径；从待审列表打开时用登记里的路径，登记没带就没有。网页每次打开都重新读时间表，显示的句子和之后标注记下的句子一致。
- 文件不存在或无法解析：界面在视频下方提示原因，按没有时间表处理，不阻止审片。
- 新建标注时，**服务端**按起始帧画面中点的时刻 `(帧号+0.5)/帧率` 填入所在句子原文（`spokenSentence`）；修改起始帧时随之更新；该时刻没有口播、没有时间表、时间表有问题时为 `null`。客户端不能自己写这个字段。标注一旦记下句子，之后改动时间表不会回改已有标注。提交后的记录里每条标注都有 `spokenSentence`。
- 归并成句：词以 `. ? ! 。？！ …` 结尾（后面可跟引号或右括号）即句末；逗号、破折号不断句；最后没有标点的词自成一句。句子原文是词按空格连接。起止取第一个词的起、最后一个词的止，区间为 起 ≤ t < 止。

**临时时间表格式（待 #8 定稿后替换）**：

```json
{ "words": [ { "text": "Hello", "start": 0.4, "end": 0.8 }, { "text": "there.", "start": 0.8, "end": 1.2 } ] }
```

逐词：文字、起、止，单位秒，按起始时间排序，至少一个词。**这是临时格式，不是 #8 的正式格式。** 读取与“词归并成句”都在 `server/transcript.ts`，其余代码只依赖它输出的句子列表 `{text, start, end}`（类型和取句判断在 `shared/sentences.ts`）；也认**底座格式** `{"version":1,"sentences":[{"start","end","lines":[[{"text","start","end"},…],…]}]}`：一句一条字幕，`lines` 是分行；句子直接用文件里的句，不再按标点归并（这个格式只有 `server/transcript.ts` 和 `server/captions.ts` 认）。样例：`transcripts/lab-notes-v11.words.json` 对应 v11 样片，词与时间取自样片工程 `src/data/captions.ts`（faster-whisper 对齐的逐词时间，共 105 词，归并成 8 句）。

服务端唯一入口是 `server/transcripts.ts` 的 `Transcripts`：`pathFor(sha)` 取路径，`set(sha, path|null)` 指定或清除，`view(sha)` 读出句子或问题说明，`sentenceTextAt(sha, 秒)` 取句子原文。对应关系存在 `<状态目录>/transcripts.json`，重启后仍在。手动选片、`PUT` 接口、登记待审版本都经 `set`；每次打开都会调用一次（没指定时传 `null`，即清除）。

## 画面上下文与任务钩子

**上下文索引**：登记带 `--context-index <文件>`（HTTP 字段 `contextIndexPath`）。工作台只认这个通用 JSON（字段见 `server/frame-context.ts` 的 `ContextIndex`），不认频道数据；频道层用 `npm run review-context` 生成。登记时检查 `version` 和必需字段，不合格 422 `context_index_invalid`；内容拷进 `<状态目录>/context-index/<登记标识>.json`。以最后一次登记为准：重新登记没带索引就删掉拷贝。

**标注的 `context`**：服务端按起始帧画面中点的时刻和框选算（纯函数 `frameContext`），字段含义见 `docs/agents/review-desk.md`。不存进草稿，草稿接口返回时按当前编辑上下文绑定的登记现算，客户端写的同名字段被忽略；提交时按提交的审片上下文绑定的登记算好写进记录。没有索引（含手动选片）为 `null`。标注卡片下方只读显示一行“站点 · 镜头 · 刚出现 / 框选里”，评论正文每条标注后也加一行；没有上下文时评论正文不变。

**任务钩子**：见 `docs/agents/review-desk.md`「任务钩子」。出口接口 `TaskHook`（`server/outlets.ts`），`startServer` 缺省没有钩子，只有 `npm start` 按 `REVIEW_DESK_TASK_HOOK` 传真实的 `execTaskHook`。送达视图多一项 `hook: {state, error}`（还没运行时 `waiting`）；`GET /api/deliveries` 默认列出未送达的，以及已送达但钩子失败或没跑完的。加这项之前的送达记录视为 `skipped`，不补跑。

## 接口汇总

视频（主测试接缝：测试起真实服务、现场生成小视频）：

| 接口 | 说明 |
|---|---|
| `POST /api/videos/open` `{path, transcriptPath?}` | 探查并校验，返回 `contextId`（审片上下文，见上节）和 `sha256 / fps / fpsRational / duration / frameCount / width / height / vcodec / acodec`；不合格返回 `422 {error:{code,message}}`。时间表有问题也照常打开 |
| `POST /api/videos/pick` | 由本机服务调起文件选择对话框，返回 `{path}`（取消为 `{path:null}`）；对话框已开着时 409 `picker_busy`；没有对话框的启动方式 501 `picker_unavailable`。之后用 `open` 按路径打开 |
| `GET /api/videos/:sha256/stream` | 视频流，支持 Range |
| `GET /api/videos/:sha256/transcript` | `{status:"none"|"ok"|"error", path, sentences:[{text,start,end}], message?}`；文件改动后下次读取用新内容 |
| `PUT /api/videos/:sha256/transcript` `{path}` | 改指；`null` 清除；非绝对路径 400 |

草稿：

| 接口 | 说明 |
|---|---|
| `POST /api/videos/:sha256/edit` `{contextId}` | 重新取得这个版本的编辑权（页面被别的页面接管后点“在这里继续编辑”）；复审上下文取得时服务端同时补回被手动模式删掉的带入标注。之后页面要重新读完整草稿 |
| `GET /api/videos/:sha256/draft` | 草稿 `{sha256, revision, fps, frameCount, annotations}`（响应头 `x-draft-revision` 同）；没写过则为空列表；既没打开过也没有草稿则 404 |
| `POST /api/videos/:sha256/draft/annotations?baseRevision=N&context=<contextId>&opId=<标识>` | 新建，`{startFrame, endFrame?, rect?, text?, destination?}`，201 |
| `PATCH …/annotations/:id?baseRevision=N&context=<contextId>&opId=<标识>` | 修改出现的字段，`endFrame`/`rect` 传 `null` 清除；带入标注的锁定见[返修登记与复审](#返修登记与复审) |
| `DELETE …/annotations/:id?baseRevision=N&context=<contextId>&opId=<标识>` | 删除，204。写草稿的请求都要带 `baseRevision`、`context` 和 `opId`（见上；缺 `context` 为 400 `context_required`，不是当前编辑上下文为 409 `not_editor`），写响应头 `x-draft-revision` 是写入后的修订号 |

登记：

| 接口 | 说明 |
|---|---|
| `POST /api/registrations` `{videoPath, ticket, recordDir, repoPath, wordTimingPath?, episodeDataDir?, contextIndexPath?, previousRecordPaths?, responses?}` | 新登记 201、更新原登记 200，返回登记（另含 `status`、`submittedReviewIds`、`videoMissing`）。400 `invalid_ticket` / `path_not_absolute` / `record_dir_outside_repo` / `episode_data_outside_repo`；422 `episode_data_invalid`；返修登记的拒绝见上节；422 `file_not_found` / 编码类错误 / `not_a_git_repo` / `context_index_invalid` |
| `GET /api/registrations[?status=all]` | `{registrations}`，默认只含待审，按更新时间从新到旧 |
| `POST /api/registrations/:id/open` | 从列表进入：打开登记的视频并生成绑定该登记的审片上下文，返回 `{video, registration}`（`video` 含 `contextId`）。404 `registration_not_found`；409 `video_changed`（文件内容和登记时不一致） |

提交与送达：

| 接口 | 说明 |
|---|---|
| `POST /api/videos/:sha256/reviews` `{verdict, contextId, draftRevision}` | 提交，201 返回 `{id, verdict, submittedAt, recordPath, recordDir, screenshotDir, record, screenshotErrors, delivery, followUps}`。400 `invalid_verdict`（没选或取值不对）/ `annotation_text_empty`；409 `cannot_approve_with_fixes` / `recheck_incomplete` / `carried_annotation_missing`；400 `bad_request`（没带 `contextId`）、409 `review_context_not_found` / `review_context_mismatch`（见[审片上下文](#审片上下文)）、409 `draft_revision_mismatch`、400 `bad_request`（没带 `draftRevision`）；409 `edit_preimage_mismatch`（见[直接改动与写回](#直接改动与写回)）；`error.details.annotations` 列出相关标注 `{id, startFrame, startSeconds}`。成功后草稿清空 |
| `PUT/PATCH/DELETE /api/videos/:sha256/reviews/:id` | 一律 405：提交后的意见不能改 |
| `GET /api/deliveries`、`GET /api/deliveries/:意见id`、`POST /api/deliveries/:意见id/retry` | 见[提交后自动送达](#提交后自动送达) |
| `GET /api/followups`、`POST /api/followups/:意见id/retry` | 落盘后没做完的后续步骤：列出、补做（见[提交验收意见](#提交验收意见)） |
| `GET /api/github/status` | GitHub 登录状态 |

直接改动（只有登记带了 `episodeDataDir` 的上下文可用，否则 409 `edits_unavailable`；写接口的 `context`、`baseRevision`、`opId` 和编辑权规则同草稿写接口；规则见[直接改动与写回](#直接改动与写回)）：

| 接口 | 说明 |
|---|---|
| `GET /api/videos/:sha256/captions?context=` | `{revision, sentences:[{index, start, end, pointer, lines:[[{text, start, end, pointer, changed}]], textChanged, linesChanged, changed}], edits, otherEdits}`，句子套上了待写改动；`edits` 是这个数据目录的待写改动，`otherEdits` 是草稿里属于别的数据目录的条数 |
| `PUT /api/videos/:sha256/draft/edits?context=&baseRevision=&opId=` `{kind, pointer, before, after}` | 按指针新建或合并，200 `{edit}`（改回原值时 `edit` 为 `null`）。400 `invalid_edit`；409 `edit_preimage_mismatch` / `lease_held` |
| `DELETE /api/videos/:sha256/draft/edits/:id?context=&baseRevision=&opId=` | 撤销一条，204；404 `edit_not_found` |
| `POST /api/videos/:sha256/draft/edits/discard?context=&baseRevision=&opId=` | 放弃本场全部改动并释放租约，204 |
| `POST /api/videos/:sha256/lease/heartbeat?context=` | 续期：`{held:true, heartbeat}`；没有待写改动为 `{held:false}`。409 `not_editor` / `lease_held` |

改后预览（同样只有带 `episodeDataDir` 的上下文能发起）：

| 接口 | 说明 |
|---|---|
| `GET /api/videos/:sha256/previews?context=` | `{available, reason}`：登记检出根有没有可用的预览命令 |
| `POST /api/videos/:sha256/previews?context=` `{sentenceIndex}` | 202 `{previewId}`。409 `not_editor` / `edits_unavailable` / `preview_unavailable` / `edit_preimage_mismatch`；400 `bad_request`；503 `preview_dir_unavailable` |
| `GET /api/videos/:sha256/previews/:id` | `{state:"running"|"done"|"failed", message?, elapsedSeconds}`（排队中也是 `running`）；404 `preview_not_found` |
| `GET /api/videos/:sha256/previews/:id/stream` | 渲好的 MP4，支持 Range；没渲好 409 `preview_not_ready` |

复审接口见[返修登记与复审](#返修登记与复审)。

## 测试

- `npm test`：vitest（含 `guard` 请求防护、`picker` 文件选择出口、`contexts` 审片上下文、`draft-revision` 草稿修订号与操作标识、`editor` 单一编辑者、`lock` 状态目录独占、`video-change` 视频文件变化、`edits` 直接改动与写回、`lease` 审片场次租约、`captions` 字幕格式与改动校验、`preview` 改后预览的排队与命令代入、`record-dir` 记录目录边界、`media` 固定帧率、`sentences` 取句判断），起真实服务，现场用 ffmpeg 生成小视频，真实运行 ffprobe 与 `shasum -a 256` 对照；Git 用临时仓库加本机裸仓库做远端；评论走假出口。直接在本机运行。
- 故障注入（只给测试）：`startServer({ crashPoint })` 在记录落盘后的每个后续步骤开始前调用，抛错就中断整个流程，相当于进程在这一步退出，之后用同一状态目录重启服务检查恢复；评论出口的假实现可模拟失败、卡住、回执丢失（`loseReceiptNext`）、查询失败（`findFails`）。
- `npm run typecheck`
- **测试的临时文件在外置盘**：`npm test` 和 `npm run test:e2e` 开始前在本机工作目录（`RAYCHUI_TMP`，默认 `/Volumes/MySSD/80-Runtime/tmp`，见 `tools/workdir/README.md`）下建 `review-desk-tests/run-<进程号>-xxxx/` 并把 `TMPDIR` 指向它（`test/support/tmp-root.ts`，vitest 的 `globalSetup` 和 Playwright 的 `globalSetup` 共用），测试里的所有临时目录都落在这里，结束时整个目录删除；上次被强行中断留下的（进程已不在）下次启动时顺手清掉。外置盘没挂载直接报错，不回落写内置盘。
- 浏览器检查（Playwright，如逐帧前进 10 次帧号正好增加 10）在本机**无头**运行，不弹窗口、不抢鼠标键盘：无头模式写死在 `playwright.config.ts`，禁止 `--headed`、`--ui`、`--debug` 和 `page.pause()`（`tools/repo-rules/check` 检查）。需要本机有 ffmpeg 和 git。

  ```bash
  npx playwright install --only-shell chromium   # 第一次；浏览器装在 PLAYWRIGHT_BROWSERS_PATH
  npm run test:e2e
  ```

  检查样片：样片不进仓库，加环境变量 `REVIEW_DESK_SAMPLE=<样片绝对路径>`；口播句子检查再加 `REVIEW_DESK_SAMPLE_TRANSCRIPT=<时间表绝对路径>`。
- 整个仓库的快检和全量命令在仓库根目录的 `.local-ci.json`，什么时候跑哪个见仓库根目录 `AGENTS.md` 的「检查」。
- 浏览器检查的注意事项：新建标注是异步的，先等标注出现、光标进文字框再按键；`page.reload()` 对视频流不稳，用重新 `goto`。`transcript.spec.ts`“指定了时间表：视频旁显示当前句子”在高并发下失败过一次，未复现。

## 选型与目录

Vitest（与 Vite 共用配置）、Vite 打包网页、tsx 直接运行服务端 TypeScript、Playwright 做浏览器检查（1.64.0）。服务端只用 Node 内置 `http`，没有 Web 框架。

`server/`：`app.ts`（HTTP 服务入口与静态网页）、`routes/`（`videos`、`registrations`、`transcripts`、`drafts`、`recheck`、`reviews`、`deliveries`、`edits` 路由）、`http.ts`（响应与 Range 流）、`contexts.ts`（审片上下文：手动/登记，持久化）、`editors.ts`（每个版本的当前编辑上下文）、`registry.ts`（已打开的视频；`videos` 是校验值到路径的内存映射）、`registrations.ts`（待审版本登记的校验与持久化）、`submissions.ts`（记录落盘后的后续步骤：持久状态、补做、启动恢复）、`delivery.ts`（送达：状态、重试、GitHub 登录状态）、`repo-outlet.ts`（仓库出口：只提交指定的几个路径并推送）、`captions.ts`（底座字幕格式的读、校验、套改动、写回）、`edits.ts`（待写改动的规则与落盘）、`lease.ts`（审片场次租约）、`repo-bounds.ts`（路径必须在仓库检出之内）、`outlets.ts`（评论出口：真实 gh 与假的；任务钩子出口）、`comment.ts`（评论正文与提交说明，纯函数）、`drafts.ts`（标注规则与草稿存储，含复审核对结果，原子写盘）、`recheck.ts`（读上一份意见的记录、核对回应、提交前的复审规则）、`frame-context.ts`（上下文索引的检查和画面上下文计算，纯函数）、`transcript.ts`（逐词时间表读取与归并成句）、`transcripts.ts`（版本到时间表路径的对应）、`reviews.ts`（提交：规则检查、记录原子落盘；截图函数；记录目录作为参数传入）、`media.ts`（媒体探查：ffprobe、SHA-256、按帧号截图）、`main.ts`（启动入口）、`guard.ts`（请求防护）、`pickers.ts`（文件选择出口：真实 osascript 与假的）；`shared/sentences.ts`：句子类型和“某一时刻在说哪一句”的判断（起 ≤ t < 止），不依赖文件系统，服务端（标注记下句子）和网页（显示当前句）共用，边界规则只在这里；`cli/register.ts`：登记命令；`cli/lease.ts`：查租约；`web/src/`：网页（`draftSync.ts` 草稿同步队列（单一编辑者下的失败处理：保留重试 / 失去编辑权只读 / 拒绝作废），`PendingList.tsx` 首页待审列表，`SubmitPanel` 提交面板，`frames.ts` 帧号/秒换算，`Timeline.tsx`、`AnnotationPanel.tsx`、`drafts.ts` 接口客户端）；`test/`：接口测试；`e2e/`：浏览器检查（`frame-step`、`annotations`、`submit`、`transcript`、`registrations`、`delivery`、`recheck`、`draft-sync`、`video-change`、`context`；`draft-sync` 在浏览器里给请求注入延迟或失败，复现保存乱序、保存失败、提交等待期编辑等只有浏览器里才有的时序问题）。

实现备忘：

- 帧数取视频轨帧数（音轨可能比画面长）。网页逐帧跳转落在帧中间 `(n+0.5)/fps`；ffmpeg 按帧截图用 `-ss (n-0.25)/fps`（第 0 帧用 0）。两者用途不同，不要混。
- 工作台的全部规则写在服务端，网页只管呈现和操作。

## 改后预览：实测

给“改字幕后重渲那一句”用的数字和命令。命令模板在仓库根目录的 `.review-desk.json`（占位符：`{dataDir}`、`{fromFrame}`、`{toFrame}`、`{out}`、`{env:名字}`；按 argv 执行，不过 shell）。审片台的“预览这一句”按它运行（见[主编的使用](#主编的使用)）。

**结论**

- 热启动只渲一句：**11–26 秒**。
- 冷启动（小炸动作库还没取用过）：**4–5 分钟**（246–292 秒），其中动作库取用占 232–267 秒。
- 片段**带声音**（AAC 48 kHz 立体声），不用另外合成。和整轨 `full-final-paced.wav` 同一时间范围对比，3 句的偏移都是 0 ms（相关系数 ≥ 0.999，比前 3 秒）。

**测量条件**：2026-12-07，Apple M4 Max（16 核，48 GB），仓库和素材在外置盘；第一期数据拷到临时目录；1920×1080、60 fps，渲染并发用默认值。测量时机器上还有别的任务，1 分钟负载约 14–57（开跑时记录），空闲时的耗时没有测。

| 句子 | 遍次 | 帧范围（帧数） | 校验（含 npm 启动） | 小炸取用 | 打包 | 渲染 | 总墙钟 |
|---|---|---|---|---|---|---|---|
| 片头（5.12–10.10 秒） | 第 1 遍（冷） | 277–636（360） | 3.3 | 236.0 | 11.4 | 9.5 | **260.5** |
| 片头 | 第 2 遍（热） | 277–636（360） | 1.2 | 0.0 | 2.2 | 7.3 | **11.0** |
| 中段（299.78–304.40 秒） | 第 1 遍（冷） | 17956–18294（339） | 0.7 | 231.6 | 2.6 | 10.9 | **246.0** |
| 中段 | 第 2 遍（热） | 17956–18294（339） | 1.2 | 0.0 | 1.8 | 10.8 | **14.0** |
| 三行长句（375.46–381.75 秒） | 第 1 遍（冷） | 22497–22935（439） | 0.9 | 267.0 | 5.8 | 17.9 | **291.8** |
| 三行长句 | 第 2 遍（热） | 22497–22935（439） | 1.4 | 0.0 | 3.0 | 21.0 | **25.8** |

单位是秒；分步时间按命令输出行的到达时刻算。

- 每句用单独的 `--zig-cache` 目录，所以三句的第 1 遍都是冷的；上表命令带 `--manifest ../episodes/01-page-three/media.sha256`。
- 第一期没有三行字幕（168 句最多两行），“三行长句”是在临时副本里把最长的一句改排成三行。
- 按 `.review-desk.json` 的 argv（不带 `--manifest`、用默认缓存目录）另跑中段那句：冷 275.9 秒，热 13.3 秒，退出码都是 0。把一个词里的 `o` 改成 `0` 后渲出的画面字幕跟着变了。

**推荐的 argv**（即 `.review-desk.json` 现在的内容），工作目录 `channels/raychui/stage`：

```bash
npm run -s render -- --data {dataDir} --assets {env:RAYCHUI_MEDIA_ROOT} --frames {fromFrame}-{toFrame} --out {out}
```

没带 `--manifest`：它是某一期专用的路径，占位符里没有；底座、部件库、音效库的清单照样核对。没带并发数。

**调用方要处理的**

- 帧范围 = `floor(句子 start × 60) − padFrames` 到 `ceil(句子 end × 60) + padFrames`，**两头要截到片子范围内**（不小于 0，不超过 `floor(片长 × 60) − 1`）。第一期第一句算出来是 −30，`--frames -30-326` 会直接报错退出（`Option '--frames' argument is ambiguous`）。超过片尾的情况没有实跑。
- 小炸取用结果缓存在发起渲染的那个检出的 `channels/raychui/stage/.work/zig/`。只改字幕不会让缓存失效；换了检出、改了路线的小炸部分或动作库，下一次又是 4–5 分钟。调用方的超时要放得下冷启动，界面要能显示在等什么。
- 前提：`channels/raychui/stage/` 里已 `npm ci`；设了 `RAYCHUI_MEDIA_ROOT`；能运行 `uv`（动作库取用）。`npm ci` 后第一次渲染还要联网下载约 140 MB 的无头浏览器（本次单独下载用了 84 秒，没算进上表）。
- 进度打印在标准输出；成败看退出码。
