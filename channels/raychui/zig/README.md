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
- 只有 `walk` 能给 `distance`（画布像素，沿朝向）和 `dy`（画布像素，向下为正）。给了 `distance` 时，走到落点的时刻由步子决定，下一个动作不能再写 `at`；落点时刻在输出的 `actions[].end` 里。只给时间不给距离时，走多远由步子决定，在输出的 `actions[].moved` 里。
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
