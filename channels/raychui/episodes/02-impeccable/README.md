# 02-impeccable · 怎样做出没有 AI 味的设计

RayChui 第二期的期目录。按[频道章程](../../频道章程.md)“存储与目录”安置：文字和数据在这里，进 Git；整轨、预演片等大文件在大文件库 `$RAYCHUI_MEDIA_ROOT/episodes/02-impeccable/`，登记在本目录的 `media.sha256`。

**改编自**　选题目录 `sources/GaryChen-怎麼樣做出沒有AI味的設計-impeccable深度解析-QuQ2FOznK18/`（主检出内，留本机，放原片、逐字稿和第 01 步的截帧）。成片的口播、字幕和屏显不出现源视频创作者的名字（见[频道档案](../../频道档案.md)“署名与禁用词”）。画面一律按稿件生成示意，不用原片截图、不录屏，屏显标 “Illustration · recreated from a public test”（频道档案“演示与画面来源”）。

**审片票号**：#85（审片工作台 `--ticket 85`，小样 `sample-p18-p22/` 和整片共用）

**状态**（2026-12-09）：

- 第 02–05 步做完：主编 2026-12-07 验收英文稿；整轨旁白已录，人声沿用频道现行处理链（第 3 版）。
- 第 06 步首次排做完：全片画布与路线（占位块）、占位预演、[《素材单.md》](素材单.md)。
- 第 07 步全部素材做完（试跑）：112 个占位块的写法片段和 142 个素材文件，见[《素材交接.md》](素材交接.md)。
- 第 08 步整片制作做完（试跑）：占位块全部换成素材，8 处纸飞机，镜头整轨重排（推近读卡），音效，成片第 1 版，见[《整片制作记录.md》](整片制作记录.md)。
- 第 09 步 v1 全片独立检查：退回，清单 8 项，见[《成片检查记录.md》](成片检查记录.md)。
- 第 08 步返修第 1 轮做完：按退回清单逐项改（补尾帧、字幕不压内容、跟走不急甩、读完卡再走、读图留白看全、退步看得见、起飞在画内、角标和地址栏），成片第 2 版，见《整片制作记录》第 9 节。下一步是第 09 步复检。
- 卡 09（2026-12-09）：照全片分镜（`storyboard/`）把画面和音效整个重做，口播和字幕不动，成片第 5 版 `full-v5/`，由 `scripts/build09.py` 一条命令生成源数据，见《整片制作记录》第 12 节。之后按协调者定的 A 改了两处数据（换图淡入、首帧），`data/` 已领先成片 v5、待重渲（成片对应 `full-v5/data/`）；分镜层面没通过的检查清单在第 12.7 节，交分镜修改卡。下一步是主编验收。
- 卡 09b/09c（2026-12-10）：按 12.7 改分镜和取景、留白段换成真内容，见第 13、14 节。
- 卡 09d（2026-12-10）：整片重渲成片第 6 版 `full-v6/`（默认浏览器模式、并发 4、一次渲完），规格、响度、规则 1–5、深色、留白、首帧、字幕闪烁、P18–P22 通过；规则 7（字幕压内容 77 段）和小炸碰边（4,262 帧，多数是纸飞机）不通过，要改取景，见《整片制作记录》第 15 节。

## 期目录

| 文件 | 出自 | 内容 |
|---|---|---|
| [原片内容清单.md](原片内容清单.md) | 第 01 步 | 原片逐段内容与可用性 |
| [改稿选材清单.md](改稿选材清单.md) | 第 02 步 | 选什么、改什么、要示意的画面内容 |
| [改编提纲.md](改编提纲.md) | 第 03 步 | 章节、首见与回访的短名 |
| [中英对照审稿.md](中英对照审稿.md) | 第 04 步 | 65 个短段的中英对照和每段的画面信息（读到、读图时间、回访） |
| [英文配音稿.txt](英文配音稿.txt) | 第 04 步 | 定稿，与 `source/script.txt` 相同 |
| [本期讲述提示.md](本期讲述提示.md)、[旁白时间表.md](旁白时间表.md)、[逐词抽查.md](逐词抽查.md)、[整期旁白交付说明.md](整期旁白交付说明.md)、[对齐质量报告/](对齐质量报告/)、[录音/](录音/) | 第 05 步 | 整轨录制、对齐和核对；`录音/` 是重现用脚本（里面的路径仍指第 05 步的工作目录） |
| [旁白音质诊断报告.md](旁白音质诊断报告.md) | 第 05 步之后 | 听感诊断；主编选定沿用频道现行处理链 |
| [source/](source/) | 第 06 步起，第 08 步重出 | 画布源数据：`layout.src.json`（站点、素材，显现时刻绑在词上）、`route.src.json`（小炸路线、纸飞机、镜头段表、音频、音效、结束语）、`script.txt`（配音稿）。第 08 步起两份 `.src.json` 由 `scripts/build08.py` 生成（输入是第 07 步交付时 Git 里的源数据和《素材写法片段.json》），改法见下 |
| [data/](data/) | 第 06 步编译，第 08 步重编 | 本期数据 `layout.json`、`route.json`、`words.json`（正文 2,441 词加结束语 33 词）。`layout.json`、`route.json` 由 `source/` 编译，**不手改**；`words.json` 是逐词时间表正本（第 05 步对齐），分块用 `anchors recaption` 整理过（见《素材单》第 4 节） |
| [素材单.md](素材单.md) | 第 06 步 | 短段底账、站点表、三类素材、交接 |
| [素材交接.md](素材交接.md) | 第 07 步 | 每个占位块的屏显英文、文件或写法片段、性质与来源；交第 08 步 |
| [素材写法片段.json](素材写法片段.json) | 第 07 步 | 112 段写法片段，第 08 步照抄进 `source/layout.src.json` 换掉同 id 的占位块 |
| [scripts/](scripts/) | 第 07、08 步 | 第 07 步素材生成脚本：贴片和叠加层（`make07_assets.py`）、写法片段和便签纸（`build07_snippets.py`）、自检总览（`overview07.py`）、交接表（`handoff07.py`）。第 08 步：生成正式源数据（`build08.py`，调用镜头规划 `camera08.py`、音效方案 `sfx08.py`、字幕胶带位置 `tapes08.ts`），成片抽帧总览（`overview08.py`）；返修复核（`recheck08.py`，只读数据复算退回项 2–7） |
| [sound/](sound/) | 第 08 步 | 成片音轨：`mix.py`（人声第 3 版处理链 + 路线里的音效 + 母带 −14 LUFS，换进渲出的视频）、`soundlib.py`（共用函数，照第一期 `sound/mix.py`）、`sfx_plan.json`（音效方案说明，已写进路线） |
| [plane/make](plane/make) | 第 08 步 | 重出纸飞机道具（前后两层）并登记进 `media.sha256` |
| [整片制作记录.md](整片制作记录.md) | 第 08 步 | 成片位置和 SHA、数据目录、站点锚点改动、底座改动、自检结果、要检查人重点看的时段 |
| `media.sha256` | 登记 | 本期大文件清单 |

## 大文件库 `episodes/02-impeccable/`

| 位置 | 内容 |
|---|---|
| `narration/full.wav` | 最终整轨旁白（14:21.644） |
| `narration/picks.json`、`narration/synth-copy.txt` | 第 05 步选条记录、合成副本 |
| `previz/previz.mp4` | 第 06 步占位预演（全长，含结束语），报告 `previz.report.md`、`previz.report.json` 同目录 |
| `assets/` | 第 07 步素材：贴片、叠加层、便签纸、印章，`info.json` 记尺寸 |
| `assets-check/` | 第 07 步自检总览 `07-总览.html`（每站拼图、底座静帧） |
| `assets/plane/` | 第 08 步纸飞机道具（`back.png`、`front.png`，`plane/make` 重出） |
| `full-v1/` | 第 08 步成片第 1 版 `02-impeccable-full-p01-p65-v1.mp4`、渲染用数据拷贝 `data/`、抽帧总览 `overview/` |
| `full-v2/` | 第 08 步返修第 1 轮成片第 2 版 `02-impeccable-full-p01-p65-v2.mp4`、渲染用数据拷贝 `data/` |
| `full-v5/` | 卡 09 照全片分镜重做的成片第 5 版 `02-impeccable-full-p01-p65-v5.mp4`、渲染用数据拷贝 `data/` |
| `full-v6/` | 卡 09d 重渲的成片第 6 版 `02-impeccable-full-p01-p65-v6.mp4`、渲染用数据拷贝 `data/` |
| `assets-v5/` | 卡 08 新素材和新音效；卡 09 的序列帧拷贝 `<素材>/seq-<组>/NN.png` |

核对大文件：

```sh
cd "$RAYCHUI_MEDIA_ROOT" && shasum -a 256 -c /绝对路径/channels/raychui/episodes/02-impeccable/media.sha256
```

## 改画面、重编译、重出预演

第 08 步起，`source/` 的两份 `.src.json` 由脚本生成：改素材摆放、纸飞机、镜头规划或音效，改 `scripts/build08.py`（及它调用的脚本）后重跑，它会写回 `source/` 和 `data/`：

```sh
cd channels/raychui/episodes/02-impeccable
RAYCHUI_MEDIA_ROOT=… uv run --quiet --with numpy python -I scripts/build08.py   # 约 15 秒；--no-write 只出到临时目录看报告
```

也可以直接改 `source/` 再按下面编译，但之后再跑 `build08.py` 会覆盖手改。`data/` 是编译产物。命令都在 `channels/raychui/stage/` 下运行，格式见底座 [docs/source-format.md](../../stage/docs/source-format.md)。

```sh
cd channels/raychui/stage
E=../episodes/02-impeccable; D=/Volumes/MySSD/80-Runtime/tmp/<本次目录>
npm run anchors -- compile --episode $E --out $D/data --report $D/report   # data/words.json 已含结束语字幕，不用再跑 outro
npm run validate -- --data $D/data --assets "$RAYCHUI_MEDIA_ROOT"
cp $D/data/layout.json $D/data/route.json $E/data/
npm run anchors -- check --episode $E && npm run anchors -- check --episode $E --shift 10
npm run previz -- --data $E/data --assets "$RAYCHUI_MEDIA_ROOT" --manifest $E/media.sha256 --out <输出>/previz.mp4
```

硬规则检查：`channels/raychui/checks/check rules --data $E/data --report <临时目录>`。

字幕排版检查：`npm run captions -- --data $E/data`（超过 3 行、胶带出画、一句拆块留尾巴都会报；快检里每一期都跑）。
