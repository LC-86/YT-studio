# 审片工作台（review-desk）

主编边看成片边标注、提交验收意见的本机工具：Node 本机服务 + React 网页。流程层工具，不含任何频道专属内容。规格见 GitHub Issue #15，本目录目前实现 #16（启动、播放、逐帧）、#17（标注与自动保存的草稿）、#18（选结论并提交，生成验收意见记录）和 #21（显示口播句子并记入标注）。

## 启动

```bash
cd tools/review-desk
npm install        # 第一次
npm start          # 构建网页（首次）、启动服务并在浏览器打开 http://127.0.0.1:5174
```

可选：`--no-open`（或 `REVIEW_DESK_NO_OPEN=1`）不自动打开浏览器；`--port=N` / `REVIEW_DESK_PORT`；`REVIEW_DESK_STATE_DIR` 指定本机状态目录（默认 `~/.review-desk`，仅在需要写入时才创建；测试指向临时目录）。需要本机有 `ffmpeg`/`ffprobe`。网页源码改动后运行 `npm run build`。

## 使用

- 点「选择本机 MP4」选文件（浏览器不暴露文件路径，所以文件会复制到状态目录的 `uploads/`），或粘贴绝对路径原地打开。
- 空格：播放/暂停；`→` 或 `.`：前进一帧；`←` 或 `,`：后退一帧；速度 0.5–2×。
- 时间显示为「帧号 · 秒」，秒 = 帧号 / 帧率。只接受 H.264 + AAC 的 MP4，否则界面说明原因。

## 标注（#17）

- `N`：视频暂停，在当前帧新建标注并把光标放进文字框；`Esc` 离开文字框，回到播放器快捷键。
- 在画面上拖动画框：当前选中的标注就在这一帧时给它画（或重画）框，否则在当前帧新建带框标注。单击画面只是播放/暂停。
- `E`：把当前帧设为选中标注的终点（时间点变时间段）；也可点「设终点」。
- 去向：本期修改（默认，橙色）/ 频道规则建议（蓝色）。时间轴上每条标注一个标记，时间段另有色条；点标记跳到起点、选中并显示框选。
- 每次改动自动保存（文字停顿 0.4 秒后保存，失焦立即保存）；右下角显示保存状态。草稿按视频校验值存放在 `<状态目录>/drafts/<sha256>.json`，同一版本只有一份，换路径再打开同一内容的文件会回到这份草稿。

## 提交验收意见（#18）

- 右侧「提交验收意见」：先选结论（通过 / 需返修），再点提交。存在“本期修改”标注时“通过”不可选（服务端同样拒绝）；每条标注必须有文字，否则提交被拒并指出是哪几条。
- 提交成功后界面显示记录文件的完整路径，这份意见只读；「对这个版本再提交一份」回到空草稿，第一份不变。
- 记录和截图存放位置：按绝对路径打开的视频，存在视频文件旁边；经「选择本机 MP4」上传打开的视频没有原路径，存在 `<状态目录>/records/`。本票不做 Git 提交，也不发评论。
- 文件名：`review-<校验值前 12 位>-<意见 id>.json`，截图 `review-<校验值前 12 位>-<意见 id>-<序号>.png`。意见 id 是 UUID，每份唯一，写在记录的 `id` 字段里；#22 复审用它指向上一份意见。记录落盘后文件设为只读。
- 记录字段（`formatVersion: 1`）：`formatVersion`、`id`、`sha256`、`fps`、`duration`、`frameCount`、`verdict`（`approved` / `needs-revision`）、`submittedAt`（ISO 时间）、`annotations[]`（按起点帧排序：`id`、`startFrame`、`startSeconds`、`endFrame`、`endSeconds`、`rect`、`text`、`destination`、`spokenSentence`、`screenshot` 截图文件名）。截图取标注起点帧。
- 截图失败不回滚记录；接口返回 `screenshotErrors`，界面说明哪些图没生成。

## 口播句子与逐词时间表（#21）

- 视频下方的「口播」栏显示当前画面所在时刻正在说的句子，播放和逐帧都随之更新；句子之间的静音为空白，句中的词间停顿仍显示该句。**没有时间表时整栏不显示**，其余功能不受影响。
- 指定时间表：打开视频前在「可选：逐词时间表的绝对路径」里填路径（选文件和按路径打开都会带上）；不填则沿用这个版本已记的路径，没有就不显示。栏旁「不用时间表」可清除。
- 文件不存在或无法解析：界面在视频下方提示原因，按没有时间表处理，不阻止审片。
- 新建标注时，**服务端**按起始帧画面中点的时刻 `(帧号+0.5)/帧率` 填入所在句子原文（`spokenSentence`）；修改起始帧时随之更新；该时刻没有口播、没有时间表、时间表有问题时为 `null`。客户端不能自己写这个字段。标注一旦记下句子，之后改动时间表不会回改已有标注。提交后的记录里每条标注都有 `spokenSentence`。
- 归并成句：词以 `. ? ! 。？！ …` 结尾（后面可跟引号或右括号）即句末；逗号、破折号不断句；最后没有标点的词自成一句。句子原文是词按空格连接。起止取第一个词的起、最后一个词的止，区间为 起 ≤ t < 止。

### 临时时间表格式（待 #8 定稿后替换）

```json
{ "words": [ { "text": "Hello", "start": 0.4, "end": 0.8 }, { "text": "there.", "start": 0.8, "end": 1.2 } ] }
```

逐词：文字、起、止，单位秒，按起始时间排序，至少一个词。**这是临时格式，不是 #8 的正式格式。** 读取与“词归并成句”都在 `server/transcript.ts`，其余代码只依赖它输出的句子列表 `{text, start, end}`；格式定稿后只改这里的 `parseWords`。

样例：`transcripts/lab-notes-v11.words.json` 对应 v11 样片，词与时间取自样片工程 `src/data/captions.ts`（faster-whisper 对齐的逐词时间，共 105 词，归并成 8 句）。

### 按版本取时间表路径（给 #19 接线用）

`server/transcripts.ts` 的 `Transcripts` 是服务端唯一入口：`pathFor(sha)` 取路径，`set(sha, path|null)` 指定或清除，`view(sha)` 读出句子或问题说明，`sentenceTextAt(sha, 秒)` 取句子原文。对应关系存在 `<状态目录>/transcripts.json`，重启后仍在。手动选片、`PUT` 接口都经 `set`；登记待审版本时带的时间表路径也应调用 `set`（尚未接线，属于 #19 与集成者）。

| 接口 | 说明 |
|---|---|
| `POST /api/videos/open` 增加可选 `transcriptPath`；`POST /api/videos/upload?transcript=<绝对路径>` | 打开时同时指定时间表；文件有问题也照常打开 |
| `GET /api/videos/:sha256/transcript` | `{status:"none"|"ok"|"error", path, sentences:[{text,start,end}], message?}`；文件改动后下次读取用新内容 |
| `PUT /api/videos/:sha256/transcript` `{path}` | 改指；`null` 清除；非绝对路径 400 |

## 本机服务接口

| 接口 | 说明 |
|---|---|
| `POST /api/videos/:sha256/reviews` `{verdict}` | 提交，201 返回 `{id, verdict, submittedAt, recordPath, recordDir, record, screenshotErrors}`。400 `invalid_verdict`（没选或取值不对）/ `annotation_text_empty`；409 `cannot_approve_with_fixes`；后两者 `error.details.annotations` 列出相关标注 `{id, startFrame, startSeconds}`。成功后草稿清空 |
| `PUT/PATCH/DELETE /api/videos/:sha256/reviews/:id` | 一律 405：提交后的意见不能改 |

下面是草稿和视频接口。

标注字段：`id`、`startFrame`/`startSeconds`、`endFrame`/`endSeconds`（时间点为 `null`）、`rect`（`{x,y,w,h}`，占画面宽高的 0–1 比例，或 `null`）、`text`、`destination`（`this-episode` / `channel-rule`）、`spokenSentence`（服务端填入，见下节）、`createdAt`、`updatedAt`。帧号为准，秒由服务端按帧率换算。

| 接口 | 说明 |
|---|---|
| `GET /api/videos/:sha256/draft` | 草稿 `{sha256, fps, frameCount, annotations}`；没写过则为空列表；既没打开过也没有草稿则 404 |
| `POST /api/videos/:sha256/draft/annotations` | 新建，`{startFrame, endFrame?, rect?, text?, destination?}`，201 |
| `PATCH …/annotations/:id` | 修改出现的字段，`endFrame`/`rect` 传 `null` 清除 |
| `DELETE …/annotations/:id` | 删除，204 |

## 视频接口（主测试接缝）

| 接口 | 说明 |
|---|---|
| `POST /api/videos/open` `{path}` | 探查并校验，返回 `sha256 / fps / fpsRational / duration / frameCount / width / height / vcodec / acodec`；不合格返回 `422 {error:{code,message}}` |
| `POST /api/videos/upload?name=` | 请求体为 MP4 原始字节，其余同上 |
| `GET /api/videos/:sha256/stream` | 视频流，支持 Range |

## 测试

- `npm test`：vitest，起真实服务，现场用 ffmpeg 生成小视频，真实运行 ffprobe 与 `shasum -a 256` 对照。直接在本机运行。
- `npm run typecheck`
- 浏览器逐帧检查（Playwright）**不得在主 Mac 桌面运行**，经 `ai-test` 走 Docker：

  ```bash
  ai-test run --project tools/review-desk -- \
    'apt-get update >/dev/null 2>&1; apt-get install -y -qq ffmpeg >/dev/null 2>&1; npm ci && npm run test:e2e'
  ```

  容器里要装 ffmpeg（用来生成测试视频）。检查样片：把工具目录和样片复制到临时目录（不要放进仓库），加 `--env REVIEW_DESK_SAMPLE=/work/<样片名>.mp4`；口播句子检查再加 `--env REVIEW_DESK_SAMPLE_TRANSCRIPT=/work/<时间表>.json`。注意 `--project` 要指向含 `package.json` 的目录（工具目录的临时副本，样片放进去），否则会被路由成单元测试。

## 选型

Vitest（与 Vite 共用配置）、Vite 打包网页、tsx 直接运行服务端 TypeScript、Playwright 做浏览器检查（版本与 ai-test 的镜像一致，1.64.0）。服务端只用 Node 内置 `http`，没有 Web 框架。

## 目录

`server/`：`app.ts`（HTTP 服务入口与静态网页）、`routes/`（`videos`、`drafts`、`reviews` 三组路由）、`http.ts`（响应与 Range 流）、`registry.ts`（已打开的视频与打开方式）、`drafts.ts`（标注规则与草稿存储）、`transcript.ts`（逐词时间表读取与归并成句）、`transcripts.ts`（版本到时间表路径的对应）、`reviews.ts`（提交：规则检查、记录原子落盘、截图；记录目录作为参数传入）、`media.ts`（媒体探查：ffprobe、SHA-256、按帧号截图）、`main.ts`（启动入口）；`web/src/`：网页，`frames.ts` 为帧号/秒换算，`Timeline.tsx`、`AnnotationPanel.tsx`、`drafts.ts`（接口客户端）；`test/`：接口测试；`e2e/`：浏览器检查（`frame-step`、`annotations`、`submit`、`transcript`）。
