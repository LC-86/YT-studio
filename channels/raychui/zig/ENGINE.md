# 小炸引擎：来源、版本与 v11 核对

`engine/` 是画小炸的引擎。它决定小炸的形象（涂鸦头发、大圆眼镜、龅牙、大耳朵、无鼻子、珊瑚色衬衫）和每个动作的姿势，形象由主编锁定。

## 来源

- v11 的 `scripts/render_zig.py` 引用 `/workspace/tmp-xiaozha-character/engine`，那是 v11 原制作环境（Linux）里的路径，本机没有。
- 入库的是本机试验区 `/Volumes/MySSD/30-Lab/anim-eval-cicd/P0-canvas/engine` 里小炸用到的 7 个文件，2026-12-03 复制。那个试验区目录现在已不在本机（2026-12-06 收库时核对），入库的 `engine/` 就是正本，来源以下表的校验值为准。原文件的 sha256：

  | 文件 | sha256 |
  |---|---|
  | `doodle/__init__.py`、`canvas/__init__.py` | `e3b0c442…b855`（空文件） |
  | `doodle/engine.py` | `19f81caa8e2d3d1f7b84f1258ccf6275670cad2047ea7dc748618c48887b6d18` |
  | `doodle/kit.py` | `e617089dce698840a264945cb81ad97ec2e77e805056ef9a0dcda185fa8890ef` |
  | `doodle/shapes.py` | `91e3b4e17e42cc3a4889995c591cdf0b7ae27cc5350ee6552eb77860a2cbc564` |
  | `canvas/hero.py` | `cebabc2dc31c7fdd971a1d334e94b5d37bd77c7bcfd76ee34b5c9ea6e5dec5ca` |
  | `canvas/kids.py` | `55ac772287bdb939e7f8b0fc583892cf5185ba2bc2fe8d5df839985860705dc4` |

- 试验区里与小炸无关的文件（`doodle/board.py`、`canvas/d3.py`、`kit3d.py`、`render.py`、`sfx.py`、`validate.py`、`sfx/`）没有入库。
- `engine/fonts/PermanentMarker-Regular.ttf` 取自 v11 工程 `public/fonts/`（Font Diner，Apache License 2.0，许可全文在同目录）。

## 为重现 v11 所做的四处改动

试验区引擎原样运行时，身体、姿势和衣服与 v11 相同，下面四处不同。每处改动在代码里以 `RayChui v11 parity` 注释标出，形象和动作本身没有改。

1. **头发形状**（`canvas/kids.py`）：原写法用 `hash('Z') & 0xffff` 作随机种子，而 Python 每个进程的字符串哈希都不同，所以每次运行头发都不一样。v11 那次运行的值是 22772：枚举全部 65536 个值，把头发笔画与 v11 帧对位打分，22772 得 0.72，其余最高 0.53；用它重渲后与 v11 逐像素一致。现在固定为 `HAIR_SEED = {'Z': 22772}`。
2. **线条不抖动**（`canvas/kids.py`）：原写法让线条每秒变形 6 次，而 v11 的帧在同一姿势下逐像素不变。改为 `bseed = seed`。
3. **问号字体**（`doodle/engine.py`）：原写法用 macOS 的 Marker Felt；v11 在 Linux 上画，问号是 Permanent Marker。试遍 v11 工程自带的 21 种字体，只有它逐像素一致。
4. **问号排版**：v11 的 Pillow 用 raqm 排版文字。不用 raqm 时问号在 2 帧（字号 192、310）差约 1 像素。这是运行环境要求，不改代码：`zig` 在 macOS 上借用 Homebrew 已装的 libfribidi 启用 raqm，没有 raqm 时报错。

## 固定版本

- 依赖锁在 `pyproject.toml` / `uv.lock`：Python 3.13、Pillow 13.0.0、numpy 2.5.5。全部 1140 帧只在这组版本上核对过，换版本须重跑 `zig test`。
- 引擎文件和渲染参数合成引擎指纹，写进清单。引擎一改，旧库自动作废，须重跑 `zig build` 和 `zig test`。

## 核对结果

- 用入库引擎按 v11 的 `KEYS` 从动作库取用，1140 帧与 v11 的 `public/zig/frames/` 逐像素一致：`zig test tests.test_v11_parity`。
- 对照用的 v11 帧整组 sha256 记在该检查里，v11 帧被改动时检查会失败。

## 修改引擎

改动小炸的形象或已有动作，须经主编认可。新增动作照 `canvas/kids.py` 里已有动作的写法加函数并注册到 `ACTS`，再加进 `zigkit/actions.py` 和 [CATALOG.md](CATALOG.md)，重跑 `zig build` 和 `zig test`。
