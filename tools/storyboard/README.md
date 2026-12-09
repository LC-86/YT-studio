# 分镜工具

从仓库根目录运行。需要 Python 3.10 或更新版本。样例全在本目录，三条命令都只读已有输入。

```bash
S=tools/storyboard/samples
T=tools/storyboard/storyboard

"$T" lint "$S/storyboard.json" --words "$S/matched/words.json" --script "$S/script.txt"
"$T" page "$S/storyboard.json" --words "$S/matched/words.json" --script "$S/script.txt" --out 分镜页.html
"$T" verify "$S/storyboard.json" --data "$S/matched" --script "$S/script.txt"
"$T" verify "$S/storyboard.json" --data "$S/mismatched" --script "$S/script.txt"
```

- `lint` 输出每项标准的分镜数值、阈值和通过情况。失败项列出该单元涉及的节拍编号。最后一行是「未覆盖的段落」：`window.paras` 里没有任何节拍落在上面的段号，全覆盖时写「无」；有遗漏时退出码为 1。分镜页的对照标准表下面也显示这一行。字段或时间有误时，按提示里的节拍和字段检查。
- `page` 生成中文 HTML。打开文件就能看节拍流程、三行节奏时间带、每拍的口播和草图、以及标准表。点击时间带上的标签可跳到节拍。草图要用可独立显示的 SVG 或 PNG，会一起写进 HTML。即使标准表里有不通过项，也会生成页面。
- `verify` 读取数据目录的 `words.json`、`layout.json` 和 `route.json`。画面事件按元素编号和出场、变化、退场分类独立配对，小炸动作按动作名配对，两者相差最多 0.3 秒。音效按开始时间配对，相差最多 0.15 秒。每条实际事件只用一次，额外画面事件只在标注时段内报告。元素显现参考时间窗、透明度、擦出、缩放和描线。变化比较换图时间或动画开始时间，连续运动视为一次。数据里的元素 id 是分镜 id，或以「分镜 id-」开头（分镜对象的部件，如 `stopwatch-hand`、`A-card1-ring`），都算这个分镜对象，取最长的匹配。同一分镜对象同类的几个事件落在分镜写的 `dur` 内（几层一起缩小、指针一秒跳一格），只算一次。「变化」的方式是圈出或划掉时，数据里是新画的一条线，它画出的「出场」也算这次变化。父元素与内部构件一起出现时，分镜写了构件的出场就单独核对；没写不算多出。

退出码 `0` 表示通过或页面已写出，`1` 表示有标准不通过或与成品不一致，`2` 表示输入有误或无法写出页面。

锚点沿用 [源数据格式](../../channels/raychui/stage/docs/source-format.md)。配音稿按空行分段，段号从 `P01` 起，词按位置和逐词时间表配对。可以用 `P01:word#2~+0.1`、`P01:[3]`、`P01:^`、`P01:$`。草图路径相对于分镜文件。小炸动作名来自[动作库](../../channels/raychui/zig/CATALOG.md)，`trigger` 和 `movedBy` 引用同一节拍里的动作编号。一段镜头跨拍延续时，后面那拍的 `movedBy` 写「节拍.动作」（如 `B16.z1`）：被引用的节拍要在本拍之前、它的镜头就由这个动作引出，从那一拍到本拍之间镜头不能停住，否则报输入有误。移动镜头留空引出动作会在第 10 项报不通过。

## 交付物和文件格式

一份分镜交三样，都放在期目录的 `storyboard/` 下：

1. `storyboard.json`：可执行的制作参数，唯一正本。
2. `sketches/`：关键构图草图，每个节拍至少一张（SVG 或 PNG，16:9，画出取景框、小炸位置和大小、主要元素的位置、字幕带）。
3. `分镜页.html`：给主编和后续各步看的页面，由 `page` 从前两样生成，不手写。

`storyboard.json` 的骨架（完整的例子是 `channels/raychui/episodes/02-impeccable/storyboard/storyboard.json`）：

```json
{
  "version": 1,
  "episode": "02-impeccable",
  "window": {"from": 231.0, "to": 294.8, "paras": ["P18", "P19"]},
  "canvas": {"note": "这一段用到的站点怎么摆、将来怎么放进整张画布"},
  "units": [{
    "id": "U-check2",
    "title": "第二条检查：主次分明",
    "paras": ["P18", "P19"],
    "takeaway": "观众看完能用自己的话说出的一句话",
    "logic": "这一单元怎么推进，一两句话",
    "beats": [{
      "id": "B03",
      "para": "P20",
      "at": "P20:newspaper-0.2",
      "role": "举例",
      "says": "这一拍口播在说什么（中文一句）",
      "viewer": "观众此刻该看懂什么",
      "sketch": "sketches/B03.svg",
      "frame": {"station": "E", "camera": "停住", "zigHeightPx": 610, "movedBy": null},
      "zig": [{"id": "z1", "action": "slap", "facing": "right", "at": "P20:newspaper-0.35"}],
      "visuals": [{
        "id": "E-news", "what": "报纸头版", "change": "出场", "how": "擦出",
        "at": "P20:newspaper-0.1", "dur": 0.7, "trigger": "z1",
        "asset": "新做：报纸拆成报头、头条、三条小新闻四层", "note": "头条先出，小新闻后出"
      }],
      "sfx": [{"at": "P20:newspaper", "tier": "重音", "kind": "纸张拍落", "src": "sfx/kenney/card-place-4.wav", "relDb": -16}],
      "leaves": "这一拍结束后画面上留下什么，旧重点怎么退"
    }]
  }]
}
```

字段约定：

- **时间**一律用底座源数据的表达式（`段号:词`、`#次数`、`~`、`±秒`，见 [源数据格式](../../channels/raychui/stage/docs/source-format.md)），不写绝对秒；`window` 的两个秒数只作标注。
- **`role`**：提问、铺垫、拆开、举例、对比、结论、回扣、过渡，八选一。
- **`frame.camera`**：停住、跟走、推近、拉远；不是「停住」时 `movedBy` 必须写引出它的小炸动作 id。
- **`visuals[].change`**：出场、变化、退场。`how`：出场用画出、擦出、弹出、淡入、滑入、序列帧；变化用长大、缩小、移位、划掉、圈出、换图、序列帧；退场用淡出、滑出、盖住。`trigger` 写引出它的小炸动作 id（章程硬规则 3）。
- **`visuals[].asset`**：`现有：<文件或部件>`、`新做：<说明，含分层和要动的层>`。示意画面照旧标 Illustration。
- **`sfx[].tier`**：重音、轻声。`src` 写音效库里的文件，或 `新做：<听起来像什么>`。没有音效的节拍写空数组。
- **`zig[].action`** 从[动作库目录](../../channels/raychui/zig/CATALOG.md)里选。
- **底座能力的边界**：出场和变化只用底座已有的写法：`draw`、`wipe`、`opacity`、`scale`、`rotate`、`translateX/Y`、`x/y` 轨道、换图（`src` 的 `steps`）和序列帧贴纸（`frames`）。翻转、形变这类底座没有的效果用序列帧或换图做。

## 九项标准

从每个讲述单元首拍算到下一单元首拍，首尾使用分镜标注范围。节拍结束于下一拍开头，最后一拍结束于范围终点。每分钟密度按单元实际时长折算。

| 计划序号 | 标准与算法 |
|---|---|
| 1 | 推进逻辑。提问或铺垫、拆开或举例或对比、结论或回扣，三组各至少一拍。每拍填观众应看懂的内容，以及怎样收尾和交接重点。 |
| 2 | 画面事件密度。出场与变化每分钟 20–36 个，退场单独列在分镜页和成品对照里。 |
| 4 | 出场方式。按出场与变化的方式计数，任意完整 60 秒至少 4 种，短单元整段至少 4 种。单元内最常见的一种占比不超过 50%。 |
| 5 | 过程型占比。画出、擦出、滑入、移位、长大、序列帧持续至少 0.4 秒，合计占第 2 项事件至少 50%。 |
| 6 | 已有画面变化。每单元至少 3 个标为「变化」的事件。 |
| 7 | 小炸触发动作。动作至少 4 种，指和展示合计不超过 65%。讲话、待机、走路、纸飞机动作不计入。 |
| 8 | 音效。重音和轻声都要有，总密度 3–5 个/分钟，重音最多 2.5 个/分钟。相邻间隔至少 1 秒，首尾一起算最长空档，最多 25 秒。同文件不连用，任意 60 秒内最多 2 次。起点前后 0.3 秒内有声的画面事件不超过 35%。重音比人声低 15–16 分贝，轻声低 20–24 分贝。 |
| 9 | 停住时小炸高度。每处停住的取景填 570–660 像素。 |
| 10 | 镜头由小炸引出。每次跟走、推近或拉远都要引用引出的动作。 |

这里的 [criteria.py](criteria.py) 与成品实测的 `channels/raychui/checks/checkkit/criteria.py` 共用的数值阈值要一起改。

`python3 -B -m unittest discover -s tools/storyboard` 可单独跑命令行样例。快检和全量都包含这组。
