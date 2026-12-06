# 片尾结束语

频道规定：每期讲完后镜头拉到整张画布的全景，小炸跳到镜头前说结束语。结束语录一次、动画做一次，以后每期复用，换一期只换身后的全景。这个目录就是这一组数据。它在第一期期目录里做出来，属于本期层；第 10 步收库时按章程判断能否入库。

数据里没有任何本期内容，时间都相对结束语开头：第 0 秒小炸起跳，`voice.at`（1.3 秒）开始说话，口播说完后再留 1.5 秒。

## 文件

| 文件 | 内容 |
|---|---|
| `outro.txt` | 结束语的英文，一行。改措辞只改这里 |
| `performance.json` | 小炸怎么演（2026-12-06 起为主编通过的第 8 版预览方案：nod → present → point_buttons → press_subscribe → cheer → think → comment → wave_big，每个手势按词对准、一直做到下一个；`minGap` 允许两个手势最近相隔几秒）；身后全景虚化（`backdrop`，1080p 半径 7）；四个按钮（`buttons`：图、位置、对准的词，按钮和小炸比原来整体上移 80 像素）；起跳和落地的时刻、落在画面哪里多大、每个手势对准哪个词、提前多少秒、朝向；音效（`sfx`：哪个音、音量、跟着哪个动作、动作开始后多少秒）。手写，改表演改这里 |
| `make` | 一条命令重做：合成录音 → 选条 → 调速、去首尾静音、对齐整轨响度 → 逐词时间 → 字幕句 → `outro.json`（程序在 `make_outro.py`，合成和转写由 `tts_helper.py` 在本机 TTS 环境里执行） |
| `outro.json` | **生成**。结束语这一组数据：文字、录音（位置、开始时刻、长度、校验值）、逐词时间文件名、总长、口播说完的时刻、前景小炸（画面尺寸、重画倍数、表演、关键帧）、音效（`sfx`，时间相对结束语开头） |
| `words.json` | **生成**。逐词时间，画布底座 `words.json` 格式，时间相对录音开头；分成 3 条字幕胶带 |
| `media.sha256` | **生成**。录音的校验值（章程清单格式），合并进期目录 `media.sha256` 时照抄这一行 |
| `录音记录.md` | **生成**。这次合成的种子和温度、几条的比较和选条、调速、响度、逐词时间的抽查结果、字幕胶带和表演时刻 |

大文件库：`$RAYCHUI_MEDIA_ROOT/episodes/01-page-three/outro/outro.wav`（24 kHz、24 位、单声道 PCM，同本期整轨；响度对齐整轨末尾 4 句，-20.4 LUFS）。

## 改文字、重录、重渲

1. 改 `outro.txt`（仍是一行）。
2. 重做录音和数据：

   ```bash
   export RAYCHUI_MEDIA_ROOT=/Volumes/MySSD/10-Projects/apps/YT-studio/samples/raychui/channel-media
   channels/raychui/episodes/01-page-three/outro/make
   ```

   约 1 分钟。需要 `uv`、`ffmpeg`，以及本机 Qwen3-TTS 运行环境和模型（只读调用，位置和规矩见期目录《本期讲述提示》“#8 重录”）。默认合成 4 条，按 #8 的取种规则，选转写与定稿逐词一致、语速最接近每分钟 178 词的那条；想换一条用 `--take <k>`，多合成几条用 `--takes <n>`。几条合成和转写缓存在系统临时目录（按文字和设置的指纹），同样的输入重跑不重新合成，结果逐字节相同。
3. 看 `录音记录.md`：选了哪条、语速、响度、抽查偏差，以及每个手势落在哪一刻。手势要对准的词改没了（例如不再说 comments），`make` 会报出来，照着改 `performance.json`。请主编试听新录音。
4. 重新接到本期、重渲（见下）。期目录的 `media.sha256` 里结束语那一行换成新的 `media.sha256`。

只改表演（手势提前量、落点、朝向、音效）时改完 `performance.json` 跑 `make --perform-only`：沿用 `outro.json` 里的录音和 `words.json`，只重算表演和音效，重写 `outro.json` 和 `录音记录.md` 的“小炸的表演”一节，不调 TTS，几秒钟。

## 音效

结束语自带音效，和表演一起写在 `performance.json` 的 `sfx` 里，每条跟着一个动作：`{"src", "volume", "action", "offset"}`，时刻 = 这个动作第一次开始 + `offset`。音都取频道已有的 v11 音效（`reference/v11/assets/sfx/`），音量照正片里同类音效：

| 动作 | 音 | 音量 | 时刻（相对结束语开头） |
|---|---|---|---|
| 起跳（jump_in） | whoosh | 0.3 | 0.24 |
| 落到画面前（jump_in） | thump | 0.44 | 0.78 |
| 竖大拇指（thumbs_up） | pop | 0.26 | 3.34 |
| 点订阅（subscribe） | click | 0.3 | 5.12 |
| 指评论（comment） | pop-hi | 0.26 | 9.72 |
| 挥手（wave_big） | whoosh | 0.22 | 11.19 |

接到一期时合并工具把这些时刻整体加上 `at`，并进本期 `route.json` 的 `sfx`（本期原有的音效不动）。正片最后那段的欢呼、拉远这两下属于本期路线，不在这里。

## 接到一期

用画布底座的合并工具（`channels/raychui/stage/`，说明见底座 README「片尾结束语」）：

```bash
cd channels/raychui/stage
npm run outro -- --data <本期数据目录> --outro ../episodes/01-page-three/outro/outro.json --at <秒> --out <新目录>
npm run render -- --data <新目录> --assets $RAYCHUI_MEDIA_ROOT --manifest ../episodes/01-page-three/outro/media.sha256 --out <成片.mp4>
```

- 本期路线先在 `at` 之前把镜头拉到整张画布的全景并停住（全景停一拍），小炸站定、面朝观众（不在走路）。`at` 是小炸起跳的时刻，不早于本期最后一个词说完。
- 工具追加一条从 `at + 1.3` 秒开始播的结束语录音，本期整轨的采样和时间一个不动；结束语的 3 条字幕接在本期最后一句之后；加上前景小炸；片长定为口播说完后 1.5 秒（`--tail` 可改，1–2 秒）。
- 前景小炸起跳那一刻在画布上的他的位置、按他的大小出现（画布上的他同时消失），边跳边变大，落在画面右侧（1920×1080 下脚底 (1390, 930)，精灵显示高 1010，人约 670 像素高），朝左做手势、手伸向画面中间，脸和手都在字幕胶带上方。换画面尺寸时按高度等比缩放。
- 素材根不是大文件库根时，用 `--audio-src` 给出录音在素材根下的路径。
