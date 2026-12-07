# 片尾结束语

频道固定资产（频道章程硬规则第 10 条，[频道档案](../频道档案.md)「结束语」）。每期讲完后镜头拉到整张画布的全景，小炸跳到镜头前说结束语，点赞、分享、收藏、订阅四个按钮随口播逐个被点，最后挥手。录音、逐词时间、表演、按钮、音效录一次、做一次，以后每期复用，换一期只换身后的全景。

第一期（01-page-three）做出，出现在主编验收通过的第一期成片 v8 里（认可样例第 2 号，10:23.3 起），第 10 步收库时从期目录搬到这里（#14）。

![结束语：按钮全部点下、订阅变红，身后是虚化的全景](preview.jpg)

（第一期成片 v8 的 10:28.9。身后是第一期的全景，每期换成本期的。）

数据里没有任何本期内容，时间都相对结束语开头：第 0 秒小炸起跳，`voice.at`（1.3 秒）开始说话，口播说完后再留 1.5 秒，共 13.635 秒。

## 文件

| 文件 | 内容 |
|---|---|
| `outro.txt` | 结束语的英文，一行。改措辞只改这里 |
| `performance.json` | 小炸怎么演：nod → present → point_buttons → press_subscribe → cheer → think → comment → wave_big，每个手势按词对准、一直做到下一个（`minGap` 允许两个手势最近相隔几秒）；身后全景虚化（`backdrop`，1080p 半径 7）；四个按钮（`buttons`：图、位置、对准的词）；起跳和落地的时刻、落在画面哪里多大、朝向；音效（`sfx`，见下）。手写，改表演改这里 |
| `make` | 一条命令重做：合成录音 → 选条 → 调速、去首尾静音、对齐整轨响度 → 逐词时间 → 字幕句 → `outro.json`（程序在 `make_outro.py`，合成和转写由 `tts_helper.py` 在本机 TTS 环境里执行） |
| `outro.json` | **生成**。结束语这一组数据：文字、录音（位置、开始时刻、长度、校验值）、逐词时间文件名、总长、口播说完的时刻、前景小炸（画面尺寸、重画倍数、表演、关键帧、虚化、按钮）、音效（`sfx`，时间相对结束语开头） |
| `words.json` | **生成**。逐词时间，画布底座 `words.json` 格式，时间相对录音开头；分成 3 条字幕胶带 |
| `media.sha256` | 结束语用到的大文件清单（章程格式）：录音、9 张按钮图、8 个音效。`make` 重录时只换录音那一行 |
| `录音记录.md` | **生成**。合成的种子和温度、几条的比较和选条、调速、响度、逐词时间的抽查结果、字幕胶带和表演时刻 |
| `make_buttons.py` | 按钮图的生成脚本：用画小炸的同一套笔触画（主编选定 V1 有描边版，2026-12-05），输出 `v1-*` 和 `burst`。主编否掉的候选 `v1n`、`v2`、`v3` 成片没用到，#14 收库时撤掉 |
| `render_preview.py` | 结束语单独预览（不接正片）：给表演、全景图和录音，出一段预览片，调表演、按钮时用 |
| `preview.jpg` | 预览图 |

大文件库 `$RAYCHUI_MEDIA_ROOT/outro/`：

- `outro.wav`：结束语录音，24 kHz、24 位、单声道 PCM，同频道整轨；响度对齐第一期整轨末尾 4 句，-20.4 LUFS。
- `buttons/`：按钮图 `v1-{like,share,save,sub}-{0,1}.png`（0 未点、1 点下）和点击星 `burst.png`。

音效文件在大文件库 `sfx/`（Kenney CC0 和自制，来历见第一期期目录《来源素材.md》），v11 的 `pop`、`pop-hi` 在 `reference/v11/assets/sfx/`（底座清单）。核对：

```bash
cd "$RAYCHUI_MEDIA_ROOT" && shasum -a 256 -c /绝对路径/channels/raychui/outro/media.sha256
```

## 接到一期

用画布底座的合并工具（`channels/raychui/stage/`，说明见底座 README「片尾结束语」）：

```bash
cd channels/raychui/stage
npm run outro -- --data <本期数据目录> --outro ../outro/outro.json --at <秒> --out <新目录>
npm run render -- --data <新目录> --assets $RAYCHUI_MEDIA_ROOT --manifest ../outro/media.sha256 --out <成片.mp4>
```

- 本期路线先在 `at` 之前把镜头拉到整张画布的全景并停住，小炸站定、面朝观众（不在走路）。`at` 是小炸起跳的时刻，不早于本期最后一个词说完。主编不要片尾空等（第一期 v5、v7 的意见）：最后一句说完即接拉远，全景一成形就起跳。
- 工具追加一条从 `at + 1.3` 秒开始播的结束语录音，本期整轨的采样和时间一个不动；结束语的 3 条字幕接在本期最后一句之后；加上前景小炸、身后虚化和按钮层（按钮在前景小炸之下，手指盖住按钮）；结束语的 11 条音效整体加上 `at` 并进本期 `sfx`；片长定为口播说完后 1.5 秒（`--tail` 可改，1–2 秒）。
- 前景小炸起跳那一刻在画布上的他的位置、按他的大小出现（画布上的他同时消失），边跳边变大，落在画面右侧（1920×1080 下脚底 (1409, 806)，精灵显示高 898），朝左做手势、手伸向按钮。换画面尺寸时按高度等比缩放。
- 素材根不是大文件库根时，用 `--audio-src` 给出录音在素材根下的路径。

第一期的验证（#14）：从 v8 渲染数据里拆掉结束语（前景、结束语录音、3 条字幕、11 条音效），用这里的 `outro.json` 以 `--at 623.3` 接回去，得到的 `route.json`、`words.json`、`layout.json` 与 v8 渲染所用的数据逐项相同（只差文件路径从期目录改到了这里）。

## 音效

结束语自带 11 条音效（`performance.json` 的 `sfx`，每条 `{"src", "volume", "action", "offset"}`，时刻 = 这个动作第一次开始 + `offset`）。取自第一期 v8 的音效方案（主编确认的新方案），时刻和音量与 v8 相同：

| 时刻（相对结束语开头） | 跟着什么 | 音效 | 音量 |
|---|---|---|---|
| 0.03 | 起跳蓄力（主击落在离开纸面那一刻） | `sfx/kenney/maximize-2.wav` | 0.0223 |
| 0.78 | 落到镜头前 | `sfx/kenney/soft-thud-1.wav` | 0.0589 |
| 3.34、3.38 | Like 被点、变 Liked | `ui-click-3`，接 v11 `pop` | 0.2769、0.1098 |
| 3.92、3.96 | Share 被点、变 Shared | `ui-click-5`，接 `drop-3` | 0.1182、0.071 |
| 4.48、4.52 | Save 被点、变 Saved | `ui-click-4`，接 v11 `pop-hi` | 0.1289、0.1065 |
| 5.12、5.16、5.22 | Subscribe 被点、变红、铃铛 | `ui-click-2`，接 v11 `pop-hi`，再接 `bell-ding` | 0.1322、0.1195、0.0501 |

音量是第一期按“比处理后的人声低 13–16 dB”算出的线性倍数（人声处理链见第一期期目录 `sound/mix.py`）。第一期成片的音轨由 `sound/mix.py` 按整期的音效方案统一合成，结束语这 11 条也在方案里；以后各期若也用整期方案合成，接结束语后不要再把这 11 条重复加一遍。

`sfx/` 下的文件属于频道音效库，说明和目录见 [../sfx/](../sfx/README.md)。v11 的 `pop`、`pop-hi` 在大文件库 `reference/v11/assets/sfx/`。本目录 `media.sha256` 里的 8 行音效校验值和音效库清单相同，接结束语时用 `--manifest` 一并核对。

## 改文字、重录、重渲

1. 改 `outro.txt`（仍是一行）。请主编确认新措辞（频道档案「结束语」）。
2. 重做录音和数据：

   ```bash
   export RAYCHUI_MEDIA_ROOT=/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media
   channels/raychui/outro/make --reference-track <对齐响度的整轨.wav> --reference-words <它只含正文的逐词时间表>
   ```

   第一期用的是 `$RAYCHUI_MEDIA_ROOT/episodes/01-page-three/narration/full-final-paced.wav` 和期目录的 `words.json`。约 1 分钟。需要 `uv`、`ffmpeg`，以及本机 Qwen3-TTS 运行环境和模型（`make_outro.py` 里的 `TTS_DIR`，只读调用，见下面「合成环境」）。默认合成 4 条，选转写与定稿逐词一致、语速最接近每分钟 178 词的那条；想换一条用 `--take <k>`，多合成几条用 `--takes <n>`。几条合成和转写缓存在本机工作目录的 `raychui-outro/<指纹>`（默认 `/Volumes/MySSD/80-Runtime/tmp/raychui-outro/<指纹>`；按文字和设置的指纹；`RAYCHUI_TMP` 改整个工作目录，`RAYCHUI_OUTRO_WORK` 只改这份缓存；所在的盘没挂载就报错），同样的输入重跑不重新合成。
3. 看 `录音记录.md`：选了哪条、语速、响度、抽查偏差，以及每个手势落在哪一刻。手势或按钮要对准的词改没了（例如不再说 comments），`make` 会报出来，照着改 `performance.json`。请主编试听新录音。
4. 重新接到本期、重渲（见上）。

只改表演（手势提前量、落点、朝向、按钮、音效）时改完 `performance.json` 跑 `make --perform-only`：沿用 `outro.json` 里的录音和 `words.json`，只重算表演和音效，重写 `outro.json` 和 `录音记录.md` 的“小炸的表演”一节，不调 TTS，几秒钟。

重出按钮图（同样的参数逐字节相同）：

```bash
cd channels/raychui/zig && DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib uv run --project . --locked python -B ../outro/make_buttons.py engine <输出目录> $RAYCHUI_MEDIA_ROOT/stage/fonts
```

## 合成环境

重录用的 Qwen3-TTS 环境在 `TTS_DIR`（`/Volumes/MySSD/20-Content/youtube/RayChui/_shared/voice-tests/local-tts-20261103`）：

- `.venv/` 是 `uv venv` 建的 Python 3.12 虚拟环境，装着 mlx-audio 0.6.1、mlx-whisper 0.4.3 和依赖（含 torch，约 1.2 GiB）。
- `models/Qwen3-TTS-12Hz-1.7B-Base-bf16/` 是合成模型。

**2026-12-06 修过一次（#14）**：`.venv/bin/python` 原来链到旧用户目录 `/Users/cuilei/.local/share/uv/python/cpython-3.12-macos-aarch64-none/bin/python3.12`，那个目录已不在，环境跑不起来。现在改链到 MySSD 上 uv 管的同一款 Python：`/Volumes/MySSD/80-Runtime/dev-cache/uv-python/cpython-3.12-macos-aarch64-none/bin/python3.12`（3.12.16），`pyvenv.cfg` 的 `home` 同步改了。修完实测：

- 导入 mlx-audio、mlx-whisper、numpy 正常；
- 用 `tts_helper.py synth` 合成 “See you next time.” 一条，约 30 秒，出 24 kHz 录音。

以后同样的情况（链接指向的 Python 不在了）照此修：

```bash
D=/Volumes/MySSD/20-Content/youtube/RayChui/_shared/voice-tests/local-tts-20261103
PY=$(uv python find 3.12)          # 本机 uv 的 Python 都在 /Volumes/MySSD/80-Runtime/dev-cache/uv-python
ln -sfn "$PY" "$D/.venv/bin/python"
sed -i '' "s|^home = .*|home = $(dirname "$PY")|" "$D/.venv/pyvenv.cfg"
"$D/.venv/bin/python" -I -c "import mlx_audio, mlx_whisper, numpy"
```

整个环境丢了时重建：

```bash
uv venv --python 3.12 "$D/.venv"
uv pip install --python "$D/.venv/bin/python" "mlx-audio==0.6.1" "mlx-whisper==0.4.3"
```

模型目录要另外下载。转写模型 `mlx-community/whisper-large-v3-turbo` 也一样：

- 本机现在没有它的缓存；
- `make` 转写时按离线模式找缓存（`HF_HUB_OFFLINE=1`），找不到就报错；
- 第一次重录前，要从 Hugging Face 下载一次（公开模型，不用登录），放进 `$HF_HOME`。
- `make_outro.py` 没设 `HF_HOME` 时，用 `$XDG_CACHE_HOME/huggingface`，本机即 `/Volumes/MySSD/80-Runtime/dev-cache/xdg/huggingface`，不放内置盘。

表演用到的动作在小炸动作库，目录见 [../zig/CATALOG.md](../zig/CATALOG.md)「片尾结束语的动作」。
