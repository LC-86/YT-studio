# 第 11 期 · Astra 6.3 回归 Codex 实测

- **审片票号**：#172
- **栏目**：Claude Code & Codex Tips（PLWlAJQfJHHRQ）。从 Sam Altman 为 6.2 公开道歉讲起：反直觉的成本与速度账、三组 demo（3D 场景、互动沙盒、影音与 24 小时 Persistent Mode）、一个第三方的太空俯冲实测，最后验货 6.2 的三个老毛病修好没有。
- **与第 10 期区分**：第 10 期讲声画多模态考场（电话麻将声、四场推理）；本期讲“为什么开发者转回 Codex”，不复用第 10 期素材、版式与隐喻。
- **来源**：按 source-creator.json 的视频 ID 在主仓库根 `sources/` 下查找（不进 Git）。

## 阶段 1 产物

| 步 | 文件 |
|---|---|
| 01-A | [原片内容清单](原片内容清单.md) |
| 01-B | [改稿选材清单](改稿选材清单.md) |
| 01-C | [改编提纲](改编提纲.md) |
| 01-D | [中英对照审稿](中英对照审稿.md)、[英文配音稿](英文配音稿.txt)、[口播拼写映射表](口播拼写映射表.md) |
| 02-1a | [定调设计稿](storyboard/design-plan.md)、[小样逐拍](storyboard/storyboard-sample.json) |

## 阶段 2 复现

- 整轨用频道 Qwen 环境执行 `录音/make_narration.py --extra P11:3,P13:2 --force P11:2,P13:2`，再执行 `录音/finalize.py`。见 [旁白时间表](旁白时间表.md)、[抽查](逐词抽查.md)、[对齐质量](对齐质量报告/align-report.md)。
- 配置频道媒体根与临时目录，使用带 numpy、Pillow 的频道环境按顺序执行 scripts 下的 voice_master.py、ending.py、desk.py、press.py、foley.py 和 build.py。保留 data/words.json 对齐原文，data/captions.json 只做显示词转换。
- 小样数据在 sample/data。按 yt-render 传入本期 media.sha256 和频道媒体根，底座出片后执行 `scripts/mix.py sample/data 原始.mp4 小样.mp4`。逐拍 lint 的拼样词表在 `$RAYCHUI_TMP/ep11-gate/work/words-spoken.json`。草图用队列运行 scripts/previz.py，读取本期小样动作缓存。
- P08 起点 89.910 秒，分隔卡按整秒显示 01:29。小样截到 cost，整轨保留 P08 末句，B12 点头预留给整片。v3 已定调，整片使用下文的独立时轴。

### v3 剪报

v3 从本期媒体目录的 sources/ 使用四张原图，含同一条 Sam 帖的完整和正文两种裁切。脚本 press.py 装裱剪报，使用 macOS Menlo 绘制带 Illustration 标识的终端示意。执行顺序见上方。完整素材表见 [设计稿](storyboard/design-plan.md)。

### 转写复核

P11 第一条漏了一次 cheaper，改用第二条。P13 换用第二条后带稿转写为 asked，整轨仍听成 asks。P35 带稿转写只认出末句，无提示分段及整轨均识别完整。Mossmere 转写有 Mossmer、Mosmer 两种拼法，带稿一致。Opus 5.5 曾被分段识别成美元，整轨和带稿均识别为版本。GPT-6.3 Astra、Codex、Sam Altman、Artificial Analysis、Terminal-Bench、Claude Fable 5.2、Sutro Baths、Linea GT、Persistent Mode 的词序通过交叉核对。上述为自动转写证据，不能替代听审。


## 阶段 3A · 返岗工作台

- 交付数据是 [film](film/)，由 41 段原稿与频道结束语编成一条连续路线。阶段 2 小样的分隔卡不会出现在整片里。读 [执行分镜](storyboard/storyboard.json) 时以该版正文词时为准。原始语音词表仍留在 data/，原始旁白和含片尾的预演母带都保留。
- 频道媒体目录的本期 sources/ 需有 [原图表](storyboard/design-plan.md) 中的全部 13 个文件。图标由 [频道贴纸模块](../../brand/stickers.py) 生成，依赖 Pillow，读取方式为 `sticker("codex", 256)`，返回带透明边距的 RGBA 图。可选 openai、codex、claude、blender、cpp。小尺寸用两倍尺寸取图，直接摆在纸件边缘。
- 复现时先按上节生成样片数据，再使用频道 Python 环境依次运行下列命令。只构建数据和静态素材，不渲视频。最后一次运行 return_desk.py 会生成包含小样、正片、片尾和原图的 media.sha256。先前的 build.py 只负责小样，单独重跑它之后要重建整片清单。

```sh
ep=channels/raychui/episodes/11-astra-6-3-codex
py=channels/raychui/checks/.venv/bin/python
work="$RAYCHUI_TMP/ep11-stage3a"
"$py" -B "$ep/scripts/timing.py"
"$py" -B "$ep/scripts/return_desk.py"
"$py" -B "$ep/scripts/beats.py"
tools/storyboard/storyboard lint "$ep/storyboard/storyboard.json" --script "$ep/英文配音稿.txt" --words "$work/aligned.json"
tools/storyboard/storyboard verify "$ep/storyboard/storyboard.json" --data "$work/spoken" --script "$ep/英文配音稿.txt"
"$py" -B "$ep/scripts/mix.py" "$ep/film" - "$work/stage3a-master.wav"
```

- timing.py 保留字音并在 24 个工位交界处重分配安静区间。原始词时与显示词时经过同一组采样偏移。aligned.json 保存原稿读音，display.json 保存显示词。spoken/ 只用于核对分镜，布局与路线同 film/，词表换回已重排的口播，防止单位合并导致逐词错位。
- 按 [制作记录](整片制作记录.md) 核验局部窗口。混音脚本对已经处理的 paced.wav 只做摆放，对固定片尾另走频道人声链。固定片尾由底座追加，整片不另叠 with-outro.wav。
