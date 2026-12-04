# 审片工作台（review-desk）

主编边看成片边标注、提交验收意见的本机工具：Node 本机服务 + React 网页。流程层工具，不含任何频道专属内容。规格见 GitHub Issue #15，本目录目前实现 #16（启动、播放、逐帧）、#17（标注与自动保存的草稿）和 #18（选结论并提交，生成验收意见记录）。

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
- 记录字段（`formatVersion: 1`）：`formatVersion`、`id`、`sha256`、`fps`、`duration`、`frameCount`、`verdict`（`approved` / `needs-revision`）、`submittedAt`（ISO 时间）、`annotations[]`（按起点帧排序：`id`、`startFrame`、`startSeconds`、`endFrame`、`endSeconds`、`rect`、`text`、`destination`、`screenshot` 截图文件名）。截图取标注起点帧。
- 截图失败不回滚记录；接口返回 `screenshotErrors`，界面说明哪些图没生成。

## 本机服务接口

| 接口 | 说明 |
|---|---|
| `POST /api/videos/:sha256/reviews` `{verdict}` | 提交，201 返回 `{id, verdict, submittedAt, recordPath, recordDir, record, screenshotErrors}`。400 `invalid_verdict`（没选或取值不对）/ `annotation_text_empty`；409 `cannot_approve_with_fixes`；后两者 `error.details.annotations` 列出相关标注 `{id, startFrame, startSeconds}`。成功后草稿清空 |
| `PUT/PATCH/DELETE /api/videos/:sha256/reviews/:id` | 一律 405：提交后的意见不能改 |

下面是草稿和视频接口。

标注字段：`id`、`startFrame`/`startSeconds`、`endFrame`/`endSeconds`（时间点为 `null`）、`rect`（`{x,y,w,h}`，占画面宽高的 0–1 比例，或 `null`）、`text`、`destination`（`this-episode` / `channel-rule`）、`createdAt`、`updatedAt`。帧号为准，秒由服务端按帧率换算。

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

  容器里要装 ffmpeg（用来生成测试视频）。检查样片：把工具目录和样片复制到临时目录（不要放进仓库），加 `--env REVIEW_DESK_SAMPLE=/work/<样片名>.mp4`。

## 选型

Vitest（与 Vite 共用配置）、Vite 打包网页、tsx 直接运行服务端 TypeScript、Playwright 做浏览器检查（版本与 ai-test 的镜像一致，1.64.0）。服务端只用 Node 内置 `http`，没有 Web 框架。

## 目录

`server/`：`app.ts`（HTTP 服务入口与静态网页）、`routes/`（`videos`、`drafts`、`reviews` 三组路由）、`http.ts`（响应与 Range 流）、`registry.ts`（已打开的视频与打开方式）、`drafts.ts`（标注规则与草稿存储）、`reviews.ts`（提交：规则检查、记录原子落盘、截图；记录目录作为参数传入）、`media.ts`（媒体探查：ffprobe、SHA-256、按帧号截图）、`main.ts`（启动入口）；`web/src/`：网页，`frames.ts` 为帧号/秒换算，`Timeline.tsx`、`AnnotationPanel.tsx`、`drafts.ts`（接口客户端）；`test/`：接口测试；`e2e/`：浏览器检查（`frame-step`、`annotations`、`submit`）。
