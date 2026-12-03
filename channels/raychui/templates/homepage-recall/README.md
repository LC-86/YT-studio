# RayChui 频道母版：首页剪报（亮出 → 读满 5 秒 → 盖住 → 问三问）

一张印着网站首页的剪报贴在实验室手账上，上面盖着一张顶边贴胶带的牛皮纸翻页。小炸指一下、摊手，翻页掀起翻到剪报上方的桌面；观众完整看 5 秒（恰好 300 帧）；翻页翻回来啪地盖住，再逐个问三个问题，纸上只写锚词（what? / who? / why?），整句问题只出现在字幕里。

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

`verify_frames.py` 需要 ffmpeg，以及能 `import numpy` 的 python3（系统默认的 python3 可能没有 numpy，请换成装了 numpy 的解释器）；加 `--png` 导出边界帧时还需要 Pillow。它从解码后的 MP4 逐帧统计剪报标题区的深蓝印刷字和页面上的牛皮纸色像素：只有标题恰好出现在“揭开帧 … 盖住帧前一帧”共 300 帧、且这 300 帧里页面上没有牛皮纸时，才输出 PASS。

## 素材从哪里来

模板本身不带媒体。`scripts/prepare.mjs` 按下面的规则把素材拷进 public 目录：

| 素材 | 解析方式 |
|---|---|
| 本期旁白 | `audio.source`，相对 `$YT_STUDIO_ROOT`（也接受绝对路径）。按 `sourceStart`–`sourceEnd` 截取，加 `gainDb` 增益和 30/80 ms 淡入淡出，存为 `audio.file` |
| 字体、方格纸、胶带（含翻页的长条合页胶带）、字幕胶带、黄便签、whoosh/thump 音效、小炸序列帧 | `$RAYCHUI_V11_PUBLIC`，默认 `$YT_STUDIO_ROOT/samples/lab-notes-oneshot/ray-remotion-oneshot/public` |
| 牛皮纸翻页、剪报纸纹、撕边、灰色占位页、秒表 | 代码生成（SVG 噪点、CSS 3D 翻转与种子随机撕边），不需要文件 |

小炸只拷 `src/poses.json` 列出的帧。输出的 public 目录和成片都不进 Git。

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
- 揭开帧 = `(reveal.at - sourceStart) × 60`；盖住帧 = 揭开帧 + 300。首页文字只在 `[揭开帧, 盖住帧)` 内挂载；此外的每一帧，页面都换成与文案无关的灰色占位条，不透露字数和措辞。
- 牛皮纸是顶边用胶带合页的翻页，绕合页做 3D 翻转，每一帧都连续，不整张瞬移：
  - 揭开帧前 40–20 帧：下沿轻轻翘起；前 20–3 帧：加速立起；前 3 帧到后 1 帧：翻过合页，摊在剪报上方桌面，到揭开帧前 3 帧已越过竖直（≥ 90°），不再压到页面。翻页移动时，露出的只是灰色占位页。
  - 读页 300 帧：翻页静静摊在剪报上方页外，剪报上无任何遮挡；小炸定格在页外；唯一会动的是右上角铅笔秒表（灰色斜线填充，只走一圈）和极慢的推镜。最后 16 帧翻页在剪报顶边外慢慢立起（预备动作只在边缘，不压页面）。
  - 盖住帧：页面已换成占位条（全部不可读），翻页随后 4 帧落下盖满，第 4 帧配 thump。
- 小炸始终站在页外原位，只有两段动作，都用 v11 序列帧里连续的帧：翻页掀起时“指 → 摊手”，翻页盖回后“摊手 → 思考”。其余时间定格，不播待机眨眼。
- 提问：字幕放整句，纸上只在每问起点写锚词和空线，不写答案、不重复问句。

## A 这一版

- 文案按《中英对照审稿》P23：标题 “Reconcile your accounts automatically every day”，受众 “For small-business owners”。不加品牌名、导航文字和副标题。按钮写中性的 “Get started”，不写 “Try it free”，避免暗示有免费试用。
- 原声取选定 Gary Chen 音色整轨 05:12.606–05:29.040（P22b “That gives you a specific thing to investigate.” 到第三问后的停顿），末尾留约 1 秒静帧，共 17.5 秒、1,050 帧。首页可读区间 05:18.356–05:23.339（第 345–644 帧），05:23.356（第 645 帧）起已不可读，翻页在第 649 帧盖满。
- 字幕片段起止和三问起点取自第 06 步粗样已对过波形的句锚；片段内逐词变色按字母比例估算。
- 便签 “To investigate · Distraction?” 承接 P22 的 LIFT 分心项。
- 修订记录：首版 `62c1223` 里盖纸是一帧内整张跳开、跳回，小炸在两个边界帧换姿势、换表情。本版改为合页翻页的连续动作，小炸只做两段连续动作，读页阶段静止；时长、文案和锁帧不变。首版成片另存为 `samples/raychui/channel-proof/homepage-recall-A-v1-62c1223.mp4` 供对照。

## 已知限制

- v11 小炸没有“抓取 / 翻纸 / 写字”动作，所以他不碰翻页，只用手势提示；翻页靠合页自己翻转。锚词是直接在纸上出字。
- 锁帧要求第 344→345 帧、第 644→645 帧之间页面从“不可读”直接变“完整可读”（反之亦然），所以这两处是占位条与真实文字的硬切；翻页的动作放在硬切前后的几帧里完成。
- 没有配乐，只有原声加两处音效（翻页 whoosh、落下 thump）。
- 秒表、牛皮纸纤维和撕边是程序生成，和 v11 位图素材的质感接近，但不完全一样。
