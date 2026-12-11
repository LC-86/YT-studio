# 纸面部件库

贴片、胶带、印章、便签、撕边与投影、会动的贴纸，首批全部出自 v11。新一期按[部件目录](CATALOG.md)的预览选用，在画布布局里写部件名和可替换项（文字、数据、图片），不改部件代码。

部件分两半：

- **部件**（`src/`）：画布布局里的一种元素，校验时由画布底座展开成图片、文字、组合等基本元素再渲染。字和排版实时生成，换文字只改数据。
- **贴图工序**（`paperkit/`，命令 `parts make`）：v11 用 Python 烤出来的纸面效果（撕边与投影、印章、便签纸、胶带、会动贴纸的画面帧），原样移植。字烤在图里的（印章）、要加纸边的（本期截图、照片）先用工序做一张图，放进本期素材根，再在部件里引用。

## 在布局数据里引用部件

```json
{"type": "part", "part": "sticky-note", "id": "scrap-0", "x": 90, "y": 70, "rotate": -11,
 "params": {"paper": "yellow", "width": 210, "title": "old chat #14", "body": "can you rebuild\nthe tracker…"}}
```

- `part` 是部件名，`params` 是可替换项，各部件有哪些见[部件目录](CATALOG.md)。
- 其余字段是底座元素的共用字段（位置、角度、不透明度、动画、`z`、`show`），作用于整件部件，写法见画布底座的[数据格式说明](../stage/docs/data-format.md)「元素」「动画轨道」。显现时机、翻找的抖动、贴上去的弹簧都写在这里，和部件无关。
- 部件可以放在站点和 `decor` 里，也可以放进别的部件的 `children`（例：印章压在便签上）。
- 写错时校验报出位置，例如 `layout.json › stations[2].elements[7].params.width：…`、未知部件名报在 `….part`。部件内部（展开后）的时间、颜色问题按展开后的位置报（`….children[0]…`）。
- 素材路径以 `@paper/` 开头时指部件库自己的贴图（频道大文件库 `paper/` 下），部件会自动用到；其余路径相对本期素材根。

v11 全片的写法见 `../stage/fixtures/v11/layout.json`：十三条胶带、七枚印章、七张便签、四张贴片、两张会动贴纸都从这里引用。

## 新一期的用法

1. 按[部件目录](CATALOG.md)的预览挑部件。
2. 字要烤进图的、要加纸边的，先跑贴图工序，输出写进本期素材根（`$RAYCHUI_MEDIA_ROOT/episodes/<期名>/…`，登记进期目录的 `media.sha256`）。
3. 在 `layout.json` 里写部件，用底座校验：`npm run validate -- --data <数据目录> --assets <本期素材根>`。

本期新做的贴图和部件留在本期层，收库时按章程的三条入库标准判断。

## 命令

都通过本目录的 `parts` 运行（Python 部分用 `uv` 按 `uv.lock` 装好 Python 3.13 和锁定的 Pillow / numpy，与小炸动作库相同）。需要环境变量 `RAYCHUI_MEDIA_ROOT`；`preview` 和 `test` 还要 `channels/raychui/stage` 下 `npm ci` 过，以及系统 ffmpeg。

```bash
channels/raychui/parts/parts make edge|stamp|sticky|tape|clip … --out <文件或目录>   # 贴图工序，参数见 parts make <工序> --help 和部件目录
channels/raychui/parts/parts make plane --out <目录> [--width 1400] [--zig-height 500]   # 纸飞机道具，前后两层，见 plane.md
channels/raychui/parts/parts media verify      # 核对部件库贴图与清单 media.sha256
channels/raychui/parts/parts media sync        # 缺了就从 v11 素材（reference/v11/assets）重新复制，再核对
channels/raychui/parts/parts preview           # 用底座渲出部件目录的预览图 previews/*.jpg（约 1 分钟）
channels/raychui/parts/parts test              # 全部检查
```

`make` 每次输出一行 JSON（成图大小；撕边与投影另给原图内容在成图里的位置 `window`；画面帧给 `count`），可直接抄进部件的可替换项。

`preview` 先跑 `samples/` 里每组数据的贴图工序，再把十二组拼成一期交给底座渲染（每组一帧），A、B 两组渲出来一样时报错。加 `--keep` 保留 `.work/preview/`（预览用的本期数据、素材和帧）。

`test` 包括：贴图工序按 v11 参数重做与 v11 贴图逐像素相同；各工序换文字、颜色、图片能出图；v11 用部件库表达后展开结果与抽取前完全相同；每件部件两组预览数据合法且不同；部件写错时报出位置。底座用部件库重渲 v11 的画面对比是底座的 `npm run check:v11`，结果见 [v11-parity.md](../stage/docs/v11-parity.md)。

`make plane`（`paperkit/plane.py`）：方格纸折的纸飞机道具，第一期（01-page-three #13）做、第 10 步收库入库（#14）。手绘笔触照小炸引擎（同一墨色、一实一虚两笔、7 单位一段的抖动），纸面是奶油色方格纸。出 `front.png`（机身侧板和近侧机翼，画在小炸身前）、`back.png`（远侧机翼，画在身后）、`preview.png`（两层叠起来看）。几何按小炸引擎的单位画，和动作库的 `plane_takeoff` / `plane_fly` / `plane_land` 对齐（他站在里面、手扶折痕）；输出 JSON 的 `items` 是按 `--zig-height` 算好的画布底座道具写法。同样的参数重跑逐字节相同。用法、挂法和路线写法见 [plane.md](plane.md)，部件目录里有它的预览。

## 部件库的贴图

清单 `media.sha256`（章程格式，路径相对 `RAYCHUI_MEDIA_ROOT`），列表在 `library.json`：

| 库内路径 | 内容 |
|---|---|
| `paper/tape/*.png` | v11 的七条胶带 |
| `paper/sticky/*.png` | v11 的五种便签纸 |

都与 v11 原图逐字节相同，`parts media sync` 从频道大文件库的 v11 素材复制（v11 素材本身由底座的 `npm run media -- sync` 从 v11 工程只读复制）。能否从头重做：五种便签纸和 `sage-steep` `kraft-steep` `cream-long` 三条胶带用 `parts make` 按 v11 参数重做与原图逐像素相同（`test` 里核对）；`sage` `sage-flat` `kraft` `cream` 四条胶带在 v11 工程里没有留下生成脚本，只能复制，用 `parts make tape` 做的同色胶带是同一做法、形状不同。

## 目录

| 位置 | 内容 |
|---|---|
| `CATALOG.md`、`previews/` | 部件目录和预览图 |
| `src/` | 部件定义（`index.ts` 登记全部部件）；`preview.ts` 拼预览用的一期 |
| `paperkit/` | 贴图工序：`recipes.py`（v11 的做法）、`clip.py`（画面帧）、`media.py`（库贴图）、`plane.py`（纸飞机道具） |
| `samples/` | 每件部件两组预览数据 |
| `scripts/preview.ts` | `parts preview` |
| `plane.md`、`scripts/plane_demo_route.py` | 纸飞机道具的用法和演示路线 |
| `tests/` | 贴图工序的检查（部件与底座的检查在 `../stage/test/parts.test.ts`） |
| `library.json`、`media.sha256` | 库贴图列表和清单 |

加一件部件：在 `src/` 写定义（格式零件由底座注入，见 `../stage/src/contract/schema.ts` 的 `PartKit`，部件文件只 `import type`），登记进 `src/index.ts` 和 `src/preview.ts` 的 `CATALOG`，在 `samples/` 写两组数据，跑 `parts preview` 和 `parts test`，补部件目录。

## 单期 Python 绘图与镜头脚本

从仓库根目录用 `PYTHONPATH=channels/raychui/parts uv run --project channels/raychui/parts python 本期脚本.py`。下面的窗口可直接写成底座图片素材。文字使用频道大文件库里的字体。

```python
from paperkit.drawing import term_screen, shadow
from paperkit.scene import zig, view, overflow

card = term_screen(480, 260, "Terminal", seed=7)
shadow(card).save("terminal.png")  # 四边各增加 24 个显示像素
actor = zig([(0, 900, 690)], [(0, 2, "point", "right")])
margin = -overflow((800, 390, 1000, 700), view((960, 540, 1)))
```

- `drawing` 取自第七期 make_v4_assets。Pic 用显示坐标画图，out 输出 2 倍 PNG 图像。paper_card、cut_edge、shadow 画米白纸面、撕边、投影。term_screen、traffic、illus 画窗口、红黄绿三点、Illustration 角标。Pic.ink、Pic.shape、bez、arc、rrect_pts 画开放笔触、填色图形、曲线、弧与圆角框。
- `scene` 取自第七期 v4lib、check_zig_inframe 和第二期 camera08。hand_d、ell、arrow_d 返回底座 SVG 路径字符串，tape 返回胶带元素。zig 用本段秒数、脚底路径和动作返回底座的小炸配置，造型和姿势由[既有动作库](../zig/CATALOG.md)提供。view 把镜头中心和缩放换算成世界坐标取景框，overflow 用同坐标系检查道具或动作外框是否越界。
- 字幕框随行数、字宽和路线配置变化。在 checks 环境调用 `checkkit.caption_geometry.tape_bounds(ep, cue, glyphs)` 得到旋转胶带的屏幕像素包围框。glyphs 读自 stage/src/caption-glyphs.json。世界坐标应先按镜头缩放投影再比较。
