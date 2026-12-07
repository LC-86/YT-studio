# 源数据格式：时间跟着词走

画面时间不写死成秒，写成“跟哪个词”“跟哪件事”。锚点编译器（`npm run anchors`）按逐词时间表把它们换算成秒，产出底座渲染用的 `layout.json`、`route.json`。整轨重录后换一份逐词时间表重新编译，画面就跟着走。

本文以 `scripts/lib/anchors/` 的实现为准（源数据结构在 `source-schema.ts`，表达式在 `expr.ts`）。编译产物的格式见 [data-format.md](data-format.md)。例子取自第一期 `episodes/01-page-three/source/`。

## 文件

```
episodes/<期名>/
  source/layout.src.json   画布布局的源
  source/route.src.json    路线的源
  source/script.txt        配音稿副本，空行分段
  data/layout.json         编译产物
  data/route.json          编译产物
  data/words.json          逐词时间表，正本
```

- 有 `source/` 的期，`data/layout.json`、`data/route.json` 不手改：改源数据，重新编译。
- `data/words.json` **不是编译产物**。它是时间和字幕（显示文字、分行）的正本：时间来自对齐命令，文字和分行可以在审片工作台上改。编译器只读它，原样带过。
- `source/script.txt` 是段号的唯一来源：按空行分段，依次是 P01、P02…（满 100 后三位）。段号要和审稿里的短段号一致。每段按空白切词，不含字母数字的独立记号（如单独的 `—`）并进前一个词。
- 配音稿的词和 `words.json` 的词**按位置**一一配对，词数不等就编译失败；归一后文字不同只给警告。`words.json` 里超出配音稿的尾部词属于段 `OUTRO`（片尾结束语）。
- 源数据和编译产物同形状。多出来的写法只有三样：时间位置可以写字符串表达式；布局元素可以写 `at`；路线可以写 `events`、镜头段表和各项的 `id`。

## 时间表达式

```
表达式 := 基准 [("+" | "-") 秒数]
```

| 写法 | 意思 | 第一期的例子 |
|---|---|---|
| `段号:词` | 该段里这个词第 1 次出现的词头 | `"P06:pay-0.12"`：P06 的 pay 开口前 0.12 秒 |
| `段号:词#次数` | 第几次出现 | `"P01:why#2+0.58"` |
| `段号:词~` | 词尾（可和 `#次数` 连用，`~` 在后） | `"P42:over~+1.37"` |
| `段号:[序号]` | 该段第几个词，1 起；加 `~` 取词尾 | 第一期没有用到。写法如 `P06:[14]` |
| `段号:^` | 该段第一个词的词头 | 第一期没有用到。写法如 `P06:^` |
| `段号:$` | 该段最后一个词的词尾 | `"P42:$+3.07"` |
| `@事件名` | 那件事开始的时刻 | `"@H-flap-open+0.25"`（元素出现后）、`"@k002-1.6"`（走路到达点前） |
| `@事件名.end` | 那件事结束的时刻 | 第一期没有用到。写法如 `@c001.end+0.5` |
| `=秒数` | 绝对秒，不跟配音走 | `"=0"` |

- 偏移和相对量一律是**秒**，不随配音伸缩。动画时长、动作时长、走路时长因此保持不变。
- 词的比较：两边都转小写，`’` 换成 `'`，去掉 `a-z0-9'` 以外的字符。按**配音稿**的词找，不按字幕显示文字。归一后为空的词只能用 `[序号]`。不支持多词短语。
- 结束语的词写 `OUTRO:词`。
- 事件可以引用事件，编译器按依赖顺序求值；互相引用成环会报错并列出整条环。
- 事件名可以自带“-数字”结尾（元素 id 常见）：整串正好是一个事件名时按事件名算，否则末尾的 `±秒数` 是偏移。要写“事件 X 减 1 秒”而另有事件叫 `X-1` 时，写 `@X-1.0`。

### 哪些东西是事件

| 事件 | 名字 | 有 `.end` 吗 |
|---|---|---|
| 写了 `at` 的布局元素 | 元素的 `id`，时刻是 `at` | 没有 |
| `zig.actions[]` 写了 `id` 的项 | `id`（第一期 `a000`…） | 有：下一个动作的开始 |
| `zig.path[]` 写了 `id` 的项 | `id`（`k000`…） | 没有 |
| `zig.holds[]` 写了 `id` 的项 | `id`（`h000`…） | 有 |
| `sfx[]` 写了 `id` 的项 | `id`（`s000`…） | 没有 |
| 镜头段写了 `id` 的项 | `id`（`c000`…） | 有 |
| 路线顶层 `events` | 自己起 | 没有 |

事件名不能含空格，全片不能重名（重名时引用它会报“引用不明”）。`id` 只在源数据里起作用，动作、路径点、道具、音效、镜头段的 `id` 不进编译产物。

## layout.src.json

带时间的元素写一个 `at`，元素自己的时间字段写**相对 `at` 的秒数**。第一期的 `P06-receipt`（节选）：

```json
{"type": "part", "part": "patch", "id": "P06-receipt", "at": "P06:pay-0.12", "x": 5734, "y": 431,
 "opacity": {"keys": [{"t": 0, "v": 0}, {"t": 0.2, "v": 1}]},
 "translateY": {"keys": [{"t": 0, "v": -30}, {"t": 0.24, "v": 0, "ease": "cubic"}]},
 "show": [{"from": 0}]}
```

- **数字**看位置：在写了 `at` 的元素里是相对 `at` 的秒数；元素和它的祖先都没写 `at` 时是绝对秒。要在有 `at` 的元素里写绝对时间，用 `"=12.5"`。
- 子元素（`children`、部件的 `params.children` / `before` / `tapes`）不写 `at` 时沿用最近祖先的 `at`；自己什么时候出现要单独定的子元素写自己的 `at`。
- “片头就在”的东西起点写 `"=0"`。
- 撤下时刻跟别的事件走时直接写表达式：`"show": [{"from": 0, "to": "@H-flap-open"}]`。
- 能写时间的位置：`show[].from/to`；`x y opacity rotate scale translateX translateY wipe background src` 各轨道的 `keys[].t`、`over.start/end`、`spring.start`、`steps[].t`、`wave.from/to`、`wave.amp.keys[].t`；`paths[].draw/opacity` 里的同类字段；`clock.start/end`；部件的 `params.src` 轨道和 `params.clip.start/end`。`over` 下的 `keys[].t` 是进度、弹簧的 `from/to` 是值，不是时间。

## route.src.json

路线里的数字都是绝对秒，跟配音走的写成表达式。

| 字段 | 源里怎么写 | 第一期的例子 | 重配音时 |
|---|---|---|---|
| `events` | 具名事件，别处用 `@名字` 引用 | `{"outro": "P42:$+3.07"}` | 跟它的词走 |
| `duration` | 表达式 | `"@outro+13.635"` | 跟结束语走 |
| `zig.actions[]` | `id`、`action`、`facing`、`start`；**不写 `end`**（结束 = 下一个动作的开始），只有最后一个写 | `"start": "@P01-last-0.35"` | 触发动作跟它引出的元素；填充动作吸收空档 |
| `zig.path[]` | `t` 写表达式。走路：到达点跟词或事件，出发点写 `@到达点-时长` | `"P01:points-0.22"`、`"@k002-1.6"` | 走路时长和步速不变 |
| `zig.holds[]` | `start`、`end`、`until` 和 `rotate` 轨道的时间写表达式；`fade` 是时长 | `"end": "@a007-0.05"` | 跟拿起、放下的动作走 |
| `sfx[].at`、`audio[].at/end` | 表达式 | `"@P01-page3+0.02"` | 偏移不变 |
| `front`（结束语整块） | 所有时间写 `@outro+偏移` | `"@outro+1.1"` | 整块平移 |
| `camera` | `segments`（段表）或 `keys`（原格式），二选一 | 见下 | 只有段表会跟配音走 |

### 镜头段表

```json
"camera": {"segments": [
  {"id": "c000", "kind": "hold", "drift": [[0, 7190, 1550, 1.245, "linear"], [0.5, 7190.9, 1550, 1.245], [1, 7193.4, 1549.9, 1.245]]},
  {"id": "c001", "kind": "move", "start": "P01:you-0.1", "samples": [[0, 7193.4, 1549.9, 1.245], [0.1, 7197.4, 1549.8, 1.245]]}
]}
```

（`c001` 的采样这里只留头两项。）

- 段首尾相接，盖满 0 到 `duration`，第一段从 0 开始。同类段可以连续出现。
- **运动段 `move`**：`start` 是表达式；`samples` 每项 `[相对 start 的秒, x, y, scale, 可省的缓动]`，秒数从 0 开始严格递增。时长 = 最后一个采样的秒数，不随配音变；采样里放不了表达式。
- **停留段 `hold`**：不写 `start`（= 上一段结束），一直到下一个运动段开始；配音长短的变化全由它吸收。`drift` 每项 `[进度 0–1, x, y, scale, 可省的缓动]`，缓移随停留时长拉伸。
- 缓动是 `linear`（可省）或 `cubic`。

## 命令

都在 `channels/raychui/stage/` 下运行。先设三个变量（下面的例子都用它们，对第一期照抄可跑）：

```bash
export RAYCHUI_MEDIA_ROOT=/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media   # 本机取值
E=../episodes/01-page-three                       # 期目录
D=/Volumes/MySSD/80-Runtime/tmp/a6-check          # 临时输出目录
```

退出码：0 成功；1 有错误，不写产物（`align` 照样写报告）；2 输入有误。

| 命令 | 做什么 |
|---|---|
| `anchors check` | 编译 `source/`，和 `data/` 逐值比对，不写文件。数字差 ≤ 1e-6 算一致 |
| `anchors compile` | 编译到 `--out`；`--words` 换逐词时间表，`--report` 写 `compile-report.json`，`--audio-src` 改写旁白（`audio[0]`）在素材根下的路径 |
| `anchors align` | 配音稿 + 整轨转写 → `words.json`，附对齐质量报告。超过 3 行的句子分成行数相近的几块，尽量断在逗号等处（`scripts/lib/anchors/caption-blocks.ts`） |
| `anchors recaption` | 已有的 `words.json` 按同样的分块法重排：一句拆成几块或超过 3 行的才动，词和时间不变；`--max-chars` 改每行字数上限（默认 42） |
| `anchors stretch` | 造一份“某几段变长或变短”的假时间表，自测用；加 `--audio`、`--audio-out` 同时伸缩整轨 |
| `anchors lift` | 把现成的 `layout.json`、`route.json` 反推成源数据（迁移用） |

```bash
npm run anchors -- check --episode $E
npm run anchors -- compile --episode $E --out $D/data --report $D/compile-report
```

字幕排版检查 `npm run captions -- --data <数据目录>`：按 `Captions.tsx` 的排法逐块算胶带位置，报出超过 3 行、胶带出画面（比最大宽还宽，或倾斜后越过画面左右下边）、一句拆成几块时行数相差超过 1 的（例如 3 行 + 1 行）。行宽按 `src/caption-glyphs.json` 的 Caveat SemiBold 字宽估算；换字幕字体后用 `npm run caption-glyphs -- <字体.ttf>` 重新生成。快检对每一期的 `data/` 都跑。

两项自测。第一项把所有词后移 10 秒，没有绑到词上的时间会在这里露出来；第二项把一段拉长，看运动段时长是否不变、有没有撞车：

```bash
npm run anchors -- check --episode $E --shift 10
npm run anchors -- check --episode $E --stretch 1.1 --paras P06-P07
```

`lift` 只用于还没有源数据的期。它生成的是机器建议的锚点，**会盖掉 `--out` 里已有的源数据**，人工审过的锚点随之丢失，所以 `--out` 不要指向已经审过的 `source/`：

```bash
npm run anchors -- lift --data $E/data --script $E/source/script.txt --out $D/lifted --report $D/lift-report
```

## 编译报告

错误（退出码 1，不写产物）和警告打印在终端；`--report` 另写 `compile-report.json`（`ok`、`warnings`、`problems`、`规则11候选`）。词数不等时直接退出，不写这份报告。`--out` 里上一次的产物不会被清掉，看退出码再用。

| 错误 | 含义 | 怎么处理 |
|---|---|---|
| 正文词数和配音稿不等 | 录音和稿子对不上，报出第一处位置 | 改过稿子就更新 `source/script.txt`，再重新对齐 |
| 段里没有这个词 / 只出现几次 / 没有第几个词 | 引用的词被删了或挪了 | 改成引用新稿里的词 |
| 没有这个事件 / 引用不明 / 没有结束时刻 / 成环 | 事件引用写错 | 按提示里的字段位置改 |
| 看不懂的时间表达式、源数据结构不对 | 写法错 | 对照本文 |
| 动作开始、路径点时间撞上前一个；道具结束不晚于开始 | 话变短后两件事挤到一起 | 让短的填充动作改挂下一个动作，由前面的姿势吸收；或让两件事用同一个基准（见下） |
| 运动相撞 | 前一段镜头运动还没完，下一段就要开始 | 让两段归到同一基准（走路或前一段镜头），或合理挪后一段的 `start` |
| 编译产物不合法 | 过不了底座校验 | 按提示的字段位置改源数据 |

| 警告 | 含义 | 怎么处理 |
|---|---|---|
| 字幕显示文字与配音稿不同 | 字幕改过字，或对齐有误 | 确认是有意改的即可 |
| 走路步子跟不上 | 横向速度超出 60–420 画布像素/秒 | 改走路时长或距离 |
| 停留段太短（不到 0.2 秒） | 两段运动几乎相连 | 看预演；顿挫明显就归到同一基准 |
| 缓移会被判成镜头移动 | 停留段缩短后缓移变快，超过检查工具的静止阈值 | 看检查工具和预演的结论，需要时减小 `drift` 的幅度 |
| 空出几秒、前面没有停留段 | 段表没首尾相接 | 补一个停留段 |
| 规则 11 候选（只作提醒） | 镜头停着、没口播、小炸没做事，连续超过 1.5 秒 | 看预演，确属干等就补动作或收紧停顿 |

挑基准的两条办法（第一期演示章节审锚点时用的）：

- 一个很短的填充动作后面跟着另一个词上的动作：填充改挂下一个动作。
- 走路到达点和它要贴的那张卡各跟一个词：到达点改挂卡片事件。

编译通过不代表画面合格：硬规则照常用检查工具判，走路滑步照常看预演报告。

## 对齐

先用本机的 mlx-whisper 把整轨转写成逐词时间，输出 `{"words": [{"text", "start", "end"}]}`。模型 `mlx-community/whisper-large-v3-turbo` 只从本机缓存读，不联网：

```bash
TTS=/Volumes/MySSD/20-Content/youtube/RayChui/_shared/voice-tests/local-tts-20261103   # 装着 mlx-whisper 的环境，见 ../../outro/README.md「合成环境」
HF_HOME=/Volumes/MySSD/80-Runtime/hf-cache HF_HUB_OFFLINE=1 $TTS/.venv/bin/python -I -B scripts/anchors-transcribe.py \
  $RAYCHUI_MEDIA_ROOT/episodes/01-page-three/narration/full-final-paced.wav --out $D/transcript.json
```

再配到配音稿上：

```bash
npm run anchors -- align --script $E/source/script.txt --transcript $D/transcript.json --prev $E/data/words.json --anchors $E/source --out $D/aligned/words.json --report $D/align-report
```

- `--prev`：沿用旧时间表里词序没变的句子的分行和显示文字；变了的句子重新分行，列在报告的“重新分行的句子”里。首次对齐不写。审片工作台上改过的字如果和配音稿归一后不同（改了词本身，不只是标点或大小写），那一句不会被沿用：对照期目录 `edits.jsonl` 补回。
- `--anchors`：另列“落在插值词上的锚点”。这些词转写没配上，时间是按字符数插值的，要听着核对。
- 报告是 `align-report.md`（给人看）和 `align-report.json`。超过下面任一阈值时退出码 1，**不写 `words.json`**。逐项核对过报告、确认可用后，加 `--accept` 放行：

| 指标 | 超过即拦 |
|---|---|
| 全片漏词率 | 2% |
| 单段漏词率 | 10% |
| 全片替换率 | 5% |
| 多词率 | 2% |
| 最长连续插值 | 4 个词或 1.5 秒 |

- 对齐结果仍要抽查：开头、中段、结尾各十个词，和原声相差不超过 0.1 秒。第一期整轨实测词头偏差中位数 0.008 秒、95 分位 0.140 秒，偏差大的多是句首词（转写把词的区间拉进了句间空档）。
- 对齐只产生配音稿里的词，**不含片尾结束语的字幕**。见下一节。

## 重配音

整轨重录后，出数据按四步走：

1. **转写**新整轨（见「对齐」）。
2. **`anchors align`**：转写配到配音稿上，`--prev` 给本期 `data/words.json`。输出只有正文，**不含片尾结束语的字幕**。
3. **`anchors compile`**：用新时间表编译。结束语的表演、录音、音效在路线源里跟 `@outro` 走，编译后自动就位；产物缺结束语字幕时命令会提醒。
4. **`npm run outro`**（本期路线带结束语时）：接在编译产物后面、不写 `--at`，只把结束语字幕补进 `words.json`，时间取路线里结束语录音开始的时刻；路线和布局原样复制。字幕已经在时不重复接。`--out` 里已有产物时不覆盖，重跑前换目录或删掉旧的。

之后的校验、检查工具、预演、写回都用第 4 步的目录（路线不带结束语时用第 3 步的）。

做之前和做完要注意：

- 稿子改过就先更新 `source/script.txt`。整轨换了文件名时，改 `source/route.src.json` 的 `audio[0].src`。
- 看对齐质量报告；按「编译报告」处理错误和警告，改的是 `source/`，直到编译通过。
- 通过后才写回期目录的 `data/`。写之前确认主编没在审片工作台上改这一期，并读 `edits.jsonl`：主编改过的值不覆盖，确需改动要在返修回应里写明（见 `docs/agents/review-desk.md`）。

第一期只审定过 P06–P07、P17–P19、P27–P28 三段的锚点。拿实际转写对齐出的时间表编译全片，会报出其余段落的相撞。所以下面的例子不做真转写，改用 `stretch` 造的假时间表（P06–P07 拉长 10%），取其中的正文词当作新整轨的转写结果，照抄可跑通（变量见「命令」）：

```bash
rm -rf $D/redub
# 第 1 步的替身：造假的新配音时间，只留正文词作“转写结果”
npm run anchors -- stretch --words $E/data/words.json --script $E/source/script.txt --paras P06-P07 --factor 1.1 --out $D/redub/stretched.json
node -e 'const fs=require("fs");const [src,script,out]=process.argv.slice(1);const n=fs.readFileSync(script,"utf8").split(/\s+/).filter((t)=>/[\p{L}\p{N}]/u.test(t)).length;const words=JSON.parse(fs.readFileSync(src)).sentences.flatMap((s)=>s.lines.flat()).slice(0,n);fs.writeFileSync(out,JSON.stringify({words}))' $D/redub/stretched.json $E/source/script.txt $D/redub/transcript.json
# 第 2–4 步
npm run anchors -- align --script $E/source/script.txt --transcript $D/redub/transcript.json --prev $E/data/words.json --anchors $E/source --out $D/redub/words.json --report $D/redub/align-report
npm run anchors -- compile --episode $E --words $D/redub/words.json --out $D/redub/compiled --report $D/redub/compile-report
npm run outro -- --data $D/redub/compiled --outro ../outro/outro.json --out $D/redub/data
# 校验、检查工具、预演、看主编是否在改
npm run validate -- --data $D/redub/data --assets $RAYCHUI_MEDIA_ROOT
../checks/check rules --data $D/redub/data --report $D/redub/rules
npm run previz -- --data $D/redub/data --assets $RAYCHUI_MEDIA_ROOT --manifest $E/media.sha256 --out $D/redub/previz/previz.mp4
(cd ../../../tools/review-desk && npm run lease -- status --episode "$PWD/../../channels/raychui/episodes/01-page-three")   # 退出码 0 空闲，3 主编正在改
```

（`lease` 在审片工作台目录运行，新检出先在那里 `npm ci`。）
