# 小炸动作库

按动作名取用小炸，指定朝向和行走距离，得到一串透明 PNG 帧和每帧的位移。选哪个动作看[动作目录](CATALOG.md)；引擎来源、固定版本和与 v11 的核对见 [ENGINE.md](ENGINE.md)。

所有命令都通过本目录的 `zig` 运行（它用 `uv` 按 `uv.lock` 装好 Python 3.13 和锁定的 Pillow / numpy）。先设好频道大文件库：

```bash
export RAYCHUI_MEDIA_ROOT=/Volumes/MySSD/10-Projects/apps/YT-studio/samples/raychui/channel-media   # 本机取值
```

## 取用

单个动作：

```bash
channels/raychui/zig/zig take --action walk --facing left --distance 600 --out <本期目录>/zig
channels/raychui/zig/zig take --action point --duration 2.5 --out <本期目录>/zig
```

一条路线上的整串动作，写成轨道文件：

```bash
channels/raychui/zig/zig take --track <本期目录>/zig-track.json --out <本期目录>/zig
```

`--out` 放在本期层（例如 `$RAYCHUI_MEDIA_ROOT/episodes/<期名>/zig`）。取用结果是中间件，随时可以用同一轨道重新取用。库里已有的帧直接链接过来；库里没有的当场补画：动作之间 0.22 秒的过渡、眨眼、讲话嘴型等随全片时间变化的帧，以及一个动作超过库存 4 秒的部分。补画每帧约 0.1 秒 CPU，并行进行，38 秒的轨道几秒完成。结果与 v11 一次渲完整段的画法逐像素相同。

### 轨道文件

```json
{
  "fps": 30,
  "spriteScale": 0.5721,
  "end": 38.0,
  "actions": [
    {"at": 0.0, "action": "point", "facing": "right"},
    {"at": 6.2, "action": "walk", "facing": "right", "distance": 960, "dy": 0},
    {"action": "present"},
    {"at": 13.5, "action": "idle"}
  ]
}
```

- 时间是全片时间（秒），对准逐词时间表。动作从 `at` 开始，持续到下一个动作开始。
- 省略 `at` 的动作紧接上一个动作结束时开始；这时上一个动作要用 `duration`（秒）或行走的 `distance` 自己定长度。最后一个动作也一样：用 `duration` / `distance`，或给轨道 `end`。
- `facing`：`right`（默认）或 `left`。
- 只有 `walk` 能给 `distance`（画布像素，沿朝向）和 `dy`（画布像素，向下为正）。走路有三种定法：
  - **只给距离**（下一个动作不写 `at`）：按库里的步子走，走到落点的时刻由步子决定，在输出的 `actions[].end` 里。
  - **只给时间**：按库里的步子走，走多远由步子决定，在输出的 `actions[].moved` 里。
  - **距离和时间都给**（`distance` 加上 `duration`、下一个动作的 `at` 或轨道 `end`）：路线定速度。动作库随速度调步频和步幅，让这段时间里的步子正好走完这段距离、脚踩实，到达时刻就是结束时刻。速度超出可调范围时按最接近的步态走，差额滑过去（同 v11），输出里标 `slide`。见下「路线定速的行走」。
- `spriteScale`：画布上 1 个精灵像素合几个画布像素，默认 v11 的 500/874（小炸显示高 500）。`distance`、`dy` 和输出的位移都按它换算。
- `fps` 只能是 30。v11 的完整例子：[tests/v11/track.json](tests/v11/track.json)。

### 输出 `zig.json`

```json
{
  "fps": 30, "firstFrame": 0, "spriteScale": 0.5721,
  "sprite": {"width": 644, "height": 874, "anchor": [322, 849]},
  "actions": [{"action": "walk", "facing": "right", "start": 6.2, "end": 8.1, "firstFrame": 186, "lastFrame": 243, "moved": [324.976, 0.0]}],
  "frames": [{"frame": 200, "file": "frames/0588f12cb696c3238c718c68.png", "source": "library",
              "action": "walk", "facing": "right", "x": 71.262, "y": 0.0,
              "hands": {"L": [269.1, 676.6], "R": [359.6, 661.6]}}]
}
```

- `frames` 每个全片帧（30 fps）一项，`file` 相对 `--out`。`source` 是 `library`（取自动作库）或 `drawn`（本次补画）。
- 放到画布上：设小炸在轨道第一帧时脚下的画布点为 `(X0, Y0)`，第 n 帧精灵左上角在 `(X0 + x − 322·s, Y0 + y − 849·s)`，显示尺寸 `644·s × 874·s`，`s = spriteScale`。`anchor` 沿用 v11 `ZigActor` 的脚点约定。
- `x`、`y` 是累计位移（画布像素）。行走时 `x` 按支撑脚的实际后蹬量逐帧前进，脚不打滑，所以速度随步子起伏；画布底座直接用它，不要自己插值。
- `hands` 是双手的精灵像素坐标，用来挂笔、卡片等道具。正面动作里做动作的手：朝右是 `R`，朝左是 `L`。
- 走路后面接别的动作时，`actions[]` 里这段走路多一项 `settleLast`：收脚的最后一帧（含）。`moved` 算到这一帧；`lastFrame` 仍是停步那一帧。
- 路线定速的走路在 `actions[]` 里多一项 `gait`：`cadence`（每秒几步）、`stride`（每步多少画布像素）、`swing`（大腿摆幅，弧度）、`speed`（步子走出的速度）、`needed`（路线要的速度，画布像素/秒）、`slide`（步子跟不上或收不住，要滑步）。

### 路线定速的行走

库里的走路每秒 3 步、每步约 63 画布像素（v11 显示尺寸，约 188 像素/秒）。给定距离和时间时，速度是库里的 s 倍，步频和步幅各约放大 √s 倍：步频在库里的 0.6–1.6 倍之间（每秒 1.8–4.8 步），大腿摆幅在 0.22–0.62 弧度之间（库里 0.42），手臂摆动和身体起伏随摆幅变化；一项到头时另一项补足。合起来能踩实的速度约为库里的 0.32–2.28 倍，即 v11 显示尺寸下约 60–420 画布像素/秒（起步那 0.2 秒还在转身，实际略低）。

- 步态按段求解：先按速度估一个 s，再用引擎实际的支撑脚位移修正，误差小于 0.3%；余下的误差按比例摊进每一步，使到达时刻和落点都准确。摊进去的超过 2% 才算滑步（`slide`）。
- 下一个动作的第一帧画的仍是走路的最后一个姿势（过渡从它开始），这一步算在走路里，所以小炸在结束时刻停步。
- **停步收脚**：走路之后接别的动作时，过渡的约 0.22 秒（7 帧）里小炸收脚站定：还侧着身时支撑脚不动，转成正面那一帧两只脚按左右对应、平均不动，身体跟着脚调整位置。走路本身少走这一点，收完脚正好站在落点。以前这段时间身体不动、脚在原地重新摆位，转正面那一帧两脚整体挪 15–20 画布像素，看起来像小跳一步。只给距离的走路同样收脚。对齐的是画出来的鞋（侧身时鞋在脚点前方 7 个引擎单位，正面时向外 3.5 个），不是腿的端点。路线定速时步态求解把收脚算在内；收脚要补多远随停步时的步相略有跳动，求不准的几个像素在收脚那几帧补上（至多 30 精灵像素，每帧约 2.4 画布像素以内），不算滑步。
- 库里的步子（s = 1）直接用库帧；其他速度的步子当场补画（每帧约 0.1 秒 CPU，并行）。引擎文件没有改：变速的步态在 `zigkit/draw.py` 里用引擎同一个走路循环换参数生成，库帧和 v11 逐像素重组不受影响。
- v11 的 `ZigActor` 在 60 fps 成片里用 `Math.round(t * 30)` 取帧。

## 入库与校验

```bash
channels/raychui/zig/zig build    # 把 11 个动作 × 两个朝向画进 $RAYCHUI_MEDIA_ROOT/zig/frames，重写 media.sha256、library/、previews/
channels/raychui/zig/zig verify   # 逐个核对大文件库里的帧与 media.sha256
channels/raychui/zig/zig test     # 全部检查，约 30 秒
```

- 库帧按指纹（引擎画出的全部笔画的哈希）命名，相同画面只存一份。`media.sha256` 是清单（章程格式，也可用 `shasum -a 256 -c` 核对），`library/clips.json` 记引擎指纹和每个动作每帧用哪张，`previews/` 是动作目录里的预览图；三者都进 Git，由 `build` 生成，重跑结果逐字节不变。
- 清单与文件不符（缺失或内容不同）时，`take` 和 `verify` 报错退出；重跑 `build` 即可恢复。
- 引擎或其依赖一改，指纹全部变化，旧库作废：`take` 会要求先 `build`。
- `zig test` 里的 v11 对照读取 v11 原序列帧，默认在本机 v11 工程里，位置变了用 `ZIG_V11_FRAMES` 指定。

## 环境

- Python 环境由 `uv` 按 `pyproject.toml` / `uv.lock` 准备，版本锁死，因为库帧要逐像素比对。
- 思考动作的问号用 Pillow 的 raqm 排版（与 v11 一致），需要 libfribidi。macOS 上 `zig` 自动把 Homebrew 的 `/opt/homebrew/lib` 加进动态库查找路径；找不到时命令会报错说明。
