# 声音工具

从仓库根进入 `channels/raychui`，使用检查工具锁定的 Python 与 NumPy。需要本机有 `ffmpeg`、`ffprobe`。`$RUN` 是本期专用的工作盘运行目录，输入与输出不要重名。

```sh
cd channels/raychui
uv run --project checks --locked python -B -m voice.kit.pacing \
  --script "$RUN/voiceover.txt" --takes "$RUN/takes" --out "$RUN/narration"
uv run --project checks --locked python -B -m voice.kit.master \
  --body "$RUN/body-mix.wav" --outro "$RUN/outro.wav" \
  --video "$RUN/picture.mp4" --out "$RUN/final.mp4"
checks/check sound --narration "$RUN/narration" --script "$RUN/voiceover.txt" \
  --words "$RUN/words.json" --route "$RUN/route.json" --film "$RUN/final.mp4" \
  --scripts "$RUN/录音" --ref-film "$REFERENCE" --report "$RUN/qc" --page "$RUN/qc/compare.html"
```

- 英文稿按空行分段，另支持每行 `P01<Tab>英文稿`。`--mapping` 指向 `口播拼写映射表.md`（口播拼写 | 标准显示词），默认找稿件同目录。合成稿和检查都按展开后的实读词计数。
- `pacing` 默认读取 `P01-*.wav` 等候选。也可带 `--worker <期目录/录音/tts_worker.py> --python <本机 TTS Python> --model <本地模型目录> --ref-audio <参考音频> --ref-text <参考文本> --count 3`，沿用本机合成协议，不下载模型。只选实测速率合规的条；保留天然段间静谷，不补句内静音。输出 `full.wav`、`picks.json`、`synth-copy.txt`。原条保留供复验；历史相对路径可用检查器的 `--takes` 指定目录。
- `master` 输入是按画面时间线准备的两段混音（正文含转场留白，片尾从发声起点算）；未做声音处理的纯旁白可加 `--voice-chain`。不带 `--video` 输出 WAV。带视频时只取画面流并复制，AAC 封装后重测，不达标不交付。工具不替代逐词对齐与画面渲染。
- `check sound` 用 `words.json` 正文首末词差、各段首末词差重算，不用自报 WPM。支持底座 `sentences[].lines[][]`，片尾取 `route.audio` 的 `outro` 音轨 `at` 或显式 `outro_start`（秒）。`picks.json` 按 `P01` 等键存储，`start/end`、`breaths[].cut_sec` 为整轨秒，`take_dur` 为未裁切原条秒，`tempo` 为单倍率或倍率数组。复验优先 `voice-master.wav`，其次 `master.wav`、`full.wav`、`voiceover.wav`；若没有 WAV 只检交付音轨。默认扫描录音产物目录的变速脚本，额外脚本目录用 `--scripts`，倍率无法静态核实也会拦截。`--ref-film` 与 `--page` 可省略。
- 返回 `0` 全过、`1` 有违规、`2` 输入有误。检查结果写标准输出；`--report` 另存 `sound.json`。红灯也会生成试听页。审片台登记命令加 `--audio-compare "$RUN/qc/compare.html"`；只开放工作盘 `80-Runtime/studio-b/runs/`、`80-Runtime/review-desk/audio-compare/` 或 `RAYCHUI_TMP`（默认 `80-Runtime/tmp/`）内的页面及同目录 `clips/` 下的 WAV、MP3。各版独立目录，登记后别覆盖或搬走。
