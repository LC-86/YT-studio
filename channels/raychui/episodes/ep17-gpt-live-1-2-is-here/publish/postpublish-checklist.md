# 第 17 期公开后收尾清单（待 Leo 授权，未执行任何写入）

- 视频：GWIRYc-SoLs（@raychuiai / UCcOq1sHODAc4UTiGGc8_5hw）
- 现状：私密，定时 2026-12-21 23:00（北京时间）自动公开；飞轮状态 SCHEDULED。
- Studio：https://studio.youtube.com/video/GWIRYc-SoLs/edit
- 前提：以下每一项都要等视频**确认已公开**后才执行。现有网关会核对公开状态，未公开会拒绝。

## 1. 加入播放列表

| 建议 | 播放列表 | ID | 理由 |
|---|---|---|---|
| **推荐** | Claude Code & Codex Tips（往期描述里也出现过旧名 "AI Coding Workflows from Top Builders"） | `PLWlAJQfJHHRQ` | 第 15、16 期同列表；第 16 期同为 OpenAI / GPT 主题 |
| 备选 | 第 14 期所在列表（名称未核实） | `PLTNDxc7H9mEk` | 仅当 Leo 想按「Agent / 工作流」归类时用 |

- 未验证：播放列表当前名称以 Studio 为准。仓库里同一个 ID 出现过两个名字，可能改过名。

## 2. A/B 测试备选（标题 + 封面）

当前线上是 A 套（AI 默认）：标题「GPT-Live 1.2 Can Watch and Cut In: 3 Ways It Fails」+ thumb-a.png（`43eef6847871`）。

| 套 | 标题 | 字符数 | 封面路径（媒体库） | SHA-256 前 12 位 | 封面字 / 底图路线 |
|---|---|---|---|---|---|
| B | GPT-Live 1.2 Says Hold On: 2 Questions Before Video | 51 | `/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media/episodes/ep17-gpt-live-1-2-is-here/publish/thumb-b.png` | `e3bf6762a42e` | HOLD ON, / FLIP IT；Antigravity |
| C | GPT-Live 1.2 Isn't ChatGPT With Eyes. It's Timing | 49 | `/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media/episodes/ep17-gpt-live-1-2-is-here/publish/thumb-c.png` | `90c1f1234df0` | NOT EYES. TIMING；Codex |

- 对比图：`/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media/episodes/ep17-gpt-live-1-2-is-here/publish/covers/abc.png`
- 封面原料与提示词：`/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media/episodes/ep17-gpt-live-1-2-is-here/publish/covers/src/`

## 3. 片尾推荐视频

- 建议：第 16 期 `2XIidwMZlsM`（GPT-6.3 post-training，同为 OpenAI 模型主题）。
- 注意：第 16 期定时 2026-12-20 23:00 公开，早于本期一天。设置片尾前须**先确认它已公开**，私密视频不能作为片尾元素。
- 片尾画面：小炸跳出结束语区间为 579.4–593.0 秒。片尾元素放在右侧，避开左侧点赞、分享、收藏、订阅按钮。
- 说明：现有 postpublish 网关只开放「加播放列表」和「发顶层评论」两种写入，不含片尾元素。片尾需在 Studio 手动设置，或请小螃蟹另开权限。

## 4. 英文置顶评论原文

```
GPT-Live 1.2 can watch through your camera and cut in mid-sentence. If you try it, what would you point it at first: fixing something at home, a workout, a recipe, or your screen? And would you want it to interrupt you, or wait until you finish talking?
```

- SHA-256（按 postpublish.md 规则：CRLF 换 LF、去首尾空白、UTF-8）：`9cc9fa5b8c55db4b06576d2bcb9707de51213ae2ba157900b514a98def70ec28`
- 文件：`channels/raychui/episodes/ep17-gpt-live-1-2-is-here/publish/pinned-comment.txt`
- 说明：网关只能以 @raychuiai 发**顶层评论**，不支持置顶。置顶需在 Studio 手动点。

## 5. 授权后需要补的配置（供小螃蟹或执行人照填，本清单不改）

`tools/youtube-upload/postpublish_allow.json` 追加一条：

```json
{
  "episode": 17,
  "video_id": "GWIRYc-SoLs",
  "actions": ["playlistItems.insert", "commentThreads.insert"],
  "playlist_id": "PLWlAJQfJHHRQ",
  "comment_sha256": "9cc9fa5b8c55db4b06576d2bcb9707de51213ae2ba157900b514a98def70ec28"
}
```

`tools/youtube-upload/postpublish_comments.json` 以 `GWIRYc-SoLs` 为键，存入上面的评论正文。之后按 `tools/youtube-upload/postpublish.md` 的步骤逐项单独执行，保留返回的条目 ID。两种操作都不是幂等的，结果不明时先核实，不要重跑。

## 请 Leo 勾选

- [ ] 播放列表：PLWlAJQfJHHRQ（推荐）/ PLTNDxc7H9mEk / 不加
- [ ] A/B 测试：开 A/B / A/B/C / 不开
- [ ] 片尾推荐：2XIidwMZlsM（第 16 期公开后）/ 其他 / 不设
- [ ] 评论：按原文发 / 改稿 / 不发；是否在 Studio 手动置顶
