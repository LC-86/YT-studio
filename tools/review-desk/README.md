# 审片工作台（review-desk）

主编边看成片边标注、提交验收意见的本机工具：Node 本机服务 + React 网页。流程层工具，不含任何频道专属内容。规格见 GitHub Issue #15，本目录目前实现 #16（启动、播放、逐帧）。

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

## 本机服务接口（主测试接缝）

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

`server/`：`app.ts`（HTTP 服务）、`media.ts`（媒体探查：ffprobe、SHA-256）、`main.ts`（启动入口）；`web/src/`：网页，`frames.ts` 为帧号/秒换算；`test/`：接口测试；`e2e/`：浏览器检查。
