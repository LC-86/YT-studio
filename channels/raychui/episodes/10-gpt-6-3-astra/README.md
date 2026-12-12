# 第 10 期 · GPT-6.3 Astra 声画实测解读

- **审片票号**：#169
- **栏目**：Claude Code & Codex Tips（PLWlAJQfJHHRQ）。从 Codex 的原生声画输入讲到代码用量、Persistent 和 Claude Fable 5.2 的工具路线。
- 阶段 2 交接见 [定调设计](storyboard/design-plan.md)、[旁白时间表](旁白时间表.md)、[抽查](逐词抽查.md)和[对齐报告](对齐质量报告/align-report.md)。已通过 [v2 定调](定调记录.md)，整片 v2 见 [制作记录](整片制作记录.md) 与 [逐版检查](成片检查记录.md)。来源按 source-creator.json 的视频 ID 在仓库根 sources/ 下查找。

## 声画交接

1. 本机设好 RAYCHUI_MEDIA_ROOT、RAYCHUI_TMP 和 YT_STUDIO_REPO。在频道 Qwen 环境按序运行 录音/make_narration.py --takes 1、录音/finalize.py、scripts/voice_master.py、scripts/ending.py。已有选条可直接复用。媒体库 episodes/10-gpt-6-3-astra/narration/ 下 full.wav 是原声，voice-master.wav 是正文母带，with-outro.wav 含固定片尾，仅供草图用。正片不得重复混入片尾。
2. 整轨 36 段，正文 614.171 秒，含片尾 627.806 秒。两版母带均为 -14.0 LUFS、-1.5 dBTP。正文 -40 dBFS 检出最长静音 1.090 秒。独立分段转写及整轨对齐未见漏句或重复。整轨有 6 个识别差异，复听可定位到 P03、16、18、25、27、32，含 Claude 的同音 Cloud。逐词抽查用波形和独立转写，未经人工逐词听审。
3. 用 Pillow 和 NumPy 环境依次运行 scripts/desk.py、scripts/kinetic.py、scripts/foley.py、scripts/build.py。前者生成基础纸件，第二个生成 v2 分层纸件和轨迹，第三个生成三种拟音。动作或画稿不变时只需重跑 build.py。逐词时间表.json 与 data/words.json 保留口播，data/captions.json 才是整片显示词。sample/data/words.json 已替换显示词。分镜 lint 读 $RAYCHUI_TMP/ep10-gate/work/words-spoken.json，保留原段号。分隔卡及其音效限小样。
4. 从频道 stage 目录以 npm run render 走队列渲染 sample/data，传大文件库、media.sha256 和临时输出。用 scripts/mix.py 依次传小样数据、渲染输出和目标 MP4。后续沿用 scripts/desk.py 的纸件和 scripts/build.py 的动作、镜头与杯阵轨迹。勿把抽段拼接写进整片。
5. 小样渲染生成动作缓存后运行 scripts/previz.py。13 站预演只看布局与行进节奏，字幕条为段意，片尾是构图草图。两位引述人物用带 Illustration 的手绘头像。交付目录为 $RAYCHUI_TMP/ep10-gate/，v2 八张图按 storyboard/keyframes.json 从小样抽取至 keyframes-v2/，另见 diag/sample-v2-1fps-grid.jpg 和 diag/sample-v2-cups-2fps.jpg。全景示意图仍在 keyframes/08-panorama-sketch.png。

## 阶段 3A 制作入口

正式数据目录为 `film/`，包括 13 站的 14 联画布（电话与转写共一站）、镜头、动作、声音与显示字幕。定调小样和草图用早期时钟。正片按 [执行分镜](storyboard/storyboard.json) 和 [风险时段表](成片检查记录.md) 定位。

在仓库根运行，使用带 Pillow 和 NumPy 的同一个 Python 环境。需要已配置的 RAYCHUI_TMP 和 RAYCHUI_MEDIA_ROOT、已生成的样片资产、录音及字幕。以下命令只生成数据和纯音轨。

```sh
ep=channels/raychui/episodes/10-gpt-6-3-astra
export PYTHONPATH="$PWD/$ep/scripts"
python3 "$ep/scripts/timeline.py"
python3 -c 'import previz,foley; previz.portrait(3); previz.portrait(8); foley.page_sounds()'
python3 "$ep/scripts/plates.py"
python3 "$ep/scripts/pages.py"
python3 "$ep/scripts/beats.py"
python3 "$ep/scripts/mix.py" "$ep/film" unused "$RAYCHUI_TMP/ep10-stage3a/master.wav"
tools/storyboard/storyboard lint "$ep/storyboard/storyboard.json" --script "$ep/storyboard/display.txt" --words "$ep/film/words.json"
tools/storyboard/storyboard verify "$ep/storyboard/storyboard.json" --script "$ep/storyboard/display.txt" --data "$ep/film"
tools/storyboard/storyboard verify "$ep/storyboard/storyboard.json" --script "$ep/英文配音稿.txt" --data "$RAYCHUI_TMP/ep10-stage3a/spoken"
```

- timeline 只在原轨的低电平位置重排段间空白。新正文在素材库 narration/paced.wav，正文末词止于 612.38 秒。底座 outro 已在 614.165 秒追加，含尾长 627.800 秒，不再二次追加。
- pages 调用 film 的同步轨，生成动效和清单。film 只提供复用的动作和运镜。beats 同步写草图及口播校验目录，spoken 复用 film 的布局及路线，仅用重排后的原口播词表校验 36 段。display.txt 用下划线绑定显示层的多词词组，画面上显示正常空格。
- 视频制作只认 film 和期目录 media.sha256。混音时沿用 scripts/mix.py 的 MP4 路径，用最终帧视频作第二个参数，第三个参数写新 MP4。纯音轨母带已含音效、结束语，勿与路线音效叠加。
