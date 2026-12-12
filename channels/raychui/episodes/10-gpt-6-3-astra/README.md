# 第 10 期 · GPT-6.3 Astra 声画实测解读

- **审片票号**：#169
- **栏目**：Claude Code & Codex Tips（PLWlAJQfJHHRQ）。从 Codex 的原生声画输入讲到代码用量、Persistent 和 Claude Fable 5.2 的工具路线。
- 阶段 2 交接见 [定调设计](storyboard/design-plan.md)、[旁白时间表](旁白时间表.md)、[抽查](逐词抽查.md)和[对齐报告](对齐质量报告/align-report.md)。等待定调，未渲染整片。来源按 source-creator.json 的视频 ID 在仓库根 sources/ 下查找。

## 声画交接

1. 本机设好 RAYCHUI_MEDIA_ROOT、RAYCHUI_TMP 和 YT_STUDIO_REPO。在频道 Qwen 环境按序运行 录音/make_narration.py --takes 1、录音/finalize.py、scripts/voice_master.py、scripts/ending.py。已有选条可直接复用。媒体库 episodes/10-gpt-6-3-astra/narration/ 下 full.wav 是原声，voice-master.wav 是正文母带，with-outro.wav 含固定片尾，仅供草图用。正片不得重复混入片尾。
2. 整轨 36 段，正文 614.171 秒，含片尾 627.806 秒。两版母带均为 -14.0 LUFS、-1.5 dBTP。正文 -40 dBFS 检出最长静音 1.090 秒。独立分段转写及整轨对齐未见漏句或重复。整轨有 6 个识别差异，复听可定位到 P03、16、18、25、27、32，含 Claude 的同音 Cloud。逐词抽查用波形和独立转写，未经人工逐词听审。
3. 用 Pillow 和 NumPy 环境依次运行 scripts/desk.py、scripts/kinetic.py、scripts/foley.py、scripts/build.py。前者生成基础纸件，第二个生成 v2 分层纸件和轨迹，第三个生成三种拟音。动作或画稿不变时只需重跑 build.py。逐词时间表.json 与 data/words.json 保留口播，data/captions.json 才是整片显示词。sample/data/words.json 已替换显示词。分镜 lint 读 $RAYCHUI_TMP/ep10-gate/work/words-spoken.json，保留原段号。分隔卡及其音效限小样。
4. 从频道 stage 目录以 npm run render 走队列渲染 sample/data，传大文件库、media.sha256 和临时输出。用 scripts/mix.py 依次传小样数据、渲染输出和目标 MP4。后续沿用 scripts/desk.py 的纸件和 scripts/build.py 的动作、镜头与杯阵轨迹。勿把抽段拼接写进整片。
5. 小样渲染生成动作缓存后运行 scripts/previz.py。13 站预演只看布局与行进节奏，字幕条为段意，片尾是构图草图。两位引述人物用带 Illustration 的手绘头像。交付目录为 $RAYCHUI_TMP/ep10-gate/，v2 八张图按 storyboard/keyframes.json 从小样抽取至 keyframes-v2/，另见 diag/sample-v2-1fps-grid.jpg 和 diag/sample-v2-cups-2fps.jpg。全景示意图仍在 keyframes/08-panorama-sketch.png。
