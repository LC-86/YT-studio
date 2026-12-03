# RayChui 频道母版：首页剪报（亮出 → 读满 5 秒 → 盖住 → 问三问）

一张印着网站首页的剪报贴在实验室手账上。先被牛皮纸盖着，小炸一把扯开，观众完整看 5 秒（恰好 300 帧），牛皮纸啪地盖回，再逐个问三个问题，纸上只写锚词（what? / who? / why?），整句问题只出现在字幕里。

画面规格沿用 v11 样片：1280×720、60 帧、奶油方格纸、Caveat 米白胶带字幕、小炸序列帧。屏显全英文。

## 复做（A）

```bash
cd channels/raychui/templates/homepage-recall
npm ci                                    # 或在临时目录装好依赖后把 node_modules 链接过来
export YT_STUDIO_ROOT=/path/to/YT-studio  # 本机主仓库，含 sources/ 和 samples/lab-notes-oneshot/
node scripts/prepare.mjs inputs/a.json    # 生成 public 目录，默认 /tmp/raychui-homepage-recall/public
npx remotion render src/index.ts HomepageRecall ../../../../samples/raychui/channel-proof/homepage-recall-A.mp4 \
  --props=inputs/a.json --public-dir=/tmp/raychui-homepage-recall/public
python3 -I scripts/verify_frames.py ../../../../samples/raychui/channel-proof/homepage-recall-A.mp4 inputs/a.json
```

预览：`npx remotion studio src/index.ts --props=inputs/a.json --public-dir=/tmp/raychui-homepage-recall/public`。

`verify_frames.py` 需要 ffmpeg 和 numpy；它从解码后的 MP4 逐帧统计剪报标题区的深蓝印刷字，只有标题恰好出现在“揭开帧 … 盖住帧前一帧”且共 300 帧时才输出 PASS。

## 素材从哪里来

模板本身不带媒体。`scripts/prepare.mjs` 按下面的规则把素材拷进 public 目录：

| 素材 | 解析方式 |
|---|---|
| 本期旁白 | `audio.source`，相对 `$YT_STUDIO_ROOT`（也接受绝对路径）。按 `sourceStart`–`sourceEnd` 截取，加 `gainDb` 增益和 30/80 ms 淡入淡出，存为 `audio.file` |
| 字体、方格纸、胶带、字幕胶带、黄便签、whoosh/thump 音效、小炸序列帧 | `$RAYCHUI_V11_PUBLIC`，默认 `$YT_STUDIO_ROOT/samples/lab-notes-oneshot/ray-remotion-oneshot/public` |
| 牛皮纸、剪报纸纹、撕边、秒表 | 代码生成（SVG 噪点与种子随机撕边），不需要文件 |

小炸只拷 `src/poses.json` 列出的帧段。输出的 public 目录和成片都不进 Git。

## 公开参数（`inputs/*.json`）

换文案只改 `page`，不碰代码。所有时间都是**本期旁白原轨上的秒数**，可直接抄时间表。

| 字段 | 作用 |
|---|---|
| `page.headline` | 标题，必填。自动在 22–56 px 间取最大能放下的字号，最多 4 行 |
| `page.subtitle` | 副标题，最多 3 行；`""` 隐藏 |
| `page.audience` | 受众行，如 “For small-business owners”，最多 2 行；`""` 隐藏 |
| `page.eyebrow` | 标题上方的小字；`""` 隐藏 |
| `page.brand` / `page.nav` | 品牌名、导航项；`""` / `[]` 时只画 logo 和灰条，不增加要读的字 |
| `page.cta` / `page.ctaNote` | 按钮文字和旁边的小字；`""` 隐藏 |
| `page.heroArt` | `"abstract"` 右侧淡色插画，`"none"` 去掉插画让文案用满整宽 |
| `page.label` | 剪报上方铅笔小字，A 写 “Hypothetical home page” |
| `setupNote` | 开场桌上的便签 `{kicker, text}`；`null` 不显示 |
| `audio` | `source`、`sourceStart`、`sourceEnd`、`gainDb`、`file` |
| `reveal.at` | 页面第一帧完整可读的原轨时间。必须正好落在整帧上 |
| `reveal.readFrames` | 可读帧数，频道锁定 300 |
| `questions` | 每问的锚词和该问在原轨上的起点，锚词在起点那一帧开始写 |
| `captions` | 整句字幕：显示区间 + 若干实测片段（`chunks`） |
| `durationSec` | 成片总长 |

文案放不下时渲染会直接报错，提示缩短哪一项或改 `heroArt: "none"`，不会溢出或被裁。另一个制作人做新版本时，复制 `a.json` 改 `id`、`page` 和 `audio.file` 即可；不传 `--props` 时才会用 A 作默认值，传了新文件就不会继承 A 的字段。

## 锁定规则（写在代码里，按锚点自动推算）

- `sourceStart` 要选成 `reveal.at - N/60`（N 为整数），否则校验报错并给出建议值。
- 揭开帧 = `(reveal.at - sourceStart) × 60`；盖住帧 = 揭开帧 + 300。首页印刷层只在 `[揭开帧, 盖住帧)` 内挂载，此外任何一帧都没有页面文字。
- 揭开前 12 帧：小炸抓住牛皮纸边，纸微微抬起（影子变大），页面仍全盖住。揭开帧时纸已经离开剪报，只在画面左缘留一帧拖影。
- 读页 300 帧内：剪报不被任何东西压住，小炸停在页外一帧不动，唯一会动的是右上角铅笔秒表（只走一圈，灰色斜线填充）和极慢的推镜。
- 盖住帧：牛皮纸已经整张压住，配 thump 和 3 px 镜头轻震；小炸做推按动作。
- 提问：字幕放整句，纸上只在每问起点写锚词和空线，不写答案、不重复问句。

## A 这一版

- 文案按《中英对照审稿》P23：标题 “Reconcile your accounts automatically every day”，受众 “For small-business owners”。不加品牌名、导航文字和副标题。按钮写中性的 “Get started”，不写 “Try it free”，避免暗示有免费试用。
- 原声取选定 Gary Chen 音色整轨 05:12.606–05:29.040（P22b “That gives you a specific thing to investigate.” 到第三问后的停顿），末尾留约 1 秒静帧，共 17.5 秒、1,050 帧。首页可读区间 05:18.356–05:23.339（第 345–644 帧），05:23.356（第 645 帧）已盖住。
- 字幕片段起止和三问起点取自第 06 步粗样已对过波形的句锚；片段内逐词变色按字母比例估算。
- 便签 “To investigate · Distraction?” 承接 P22 的 LIFT 分心项。

## 已知限制

- v11 小炸没有“抓取 / 写字”动作，扯纸和盖纸借用推按（push）姿势，写锚词时纸上直接出字。
- 没有配乐，只有原声加两处音效。
- 秒表、牛皮纸纤维和撕边是程序生成，和 v11 位图素材的质感接近，但不完全一样。
