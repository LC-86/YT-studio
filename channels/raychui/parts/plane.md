# 纸飞机道具

画布上隔着几行、走不过去时，小炸坐纸飞机过去。第一期（01-page-three）K 章讲完后从最下一行飞回最上一行的第三页，全片一次；出现在主编验收通过的第一期成片 v8 里，第 10 步收库入库（#14）。道具图由本库的 `parts make plane` 做，动作在小炸动作库，路线写法见下。

![纸飞机](previews/plane.png)

## 组成

| 东西 | 在哪 | 说明 |
|---|---|---|
| 道具图（前后两层） | 每期自己出图：`parts make plane --out <本期素材根下的目录>`，写进本期清单 | 方格纸折的纸飞机，默认 1400×542（1080 高画面里最大显示约 700 的两倍）。`front` 是机身侧板和近侧机翼，画在小炸身前；`back` 是远侧机翼，画在他身后。他站在飞机里，腿被机身挡住，手扶两翼与机身的折痕。同时出 `preview.png`（两层叠起来看），只供查看，不进本期素材 |
| 生成脚本 | `paperkit/plane.py`（`parts make plane`） | 同样的参数重跑，结果逐字节相同。可调 `--width`（出图宽）、`--zig-height`（小炸显示高，决定输出的挂法）、`--seed`（笔触抖动） |
| 演示路线 | `scripts/plane_demo_route.py` | 生成一份 14 秒的演示数据，写路线时照着改 |
| 动作 | 动作库 `zigkit/plane_poses.py`：`plane_takeoff`、`plane_fly`、`plane_land`，目录见 [../zig/CATALOG.md](../zig/CATALOG.md)「纸飞机的动作」 | 取用时当场补画，`engine/` 没改。这三个动作的帧不画脚下的地面阴影；动作切换的混合帧只要画的是纸飞机动作也不画 |
| 底座能力 | `route.json` 的 `zig.source.items[].anchor: "feet"`、`behind`，`zig.holds[].rotate`、`onPage`、`until`、`fade` | 都是可省的字段，不写时渲染不变。见底座 `docs/data-format.md`「route.json」 |

第一期的写法（出图目录 `episodes/01-page-three/assets/plane/`、起落时刻、航线）在第一期的本期数据里，可以对照看。

## 动作

三个都是侧身动作，朝飞行方向（`facing` 写 `right` 或 `left`，飞机跟着翻面）。都没有走路步态：动作库不移动他（位移恒为 0），位置完全按 `zig.path` 插值。

| 动作 | 时长 | 时刻（相对动作开始） |
|---|---|---|
| `plane_takeoff` 起飞 | 约 1.2 秒 | 他站在铺在纸上的飞机里。0–0.3 秒蹲下、手扶折痕；0.3–0.55 秒原地起跳（0.42 秒最高）；0.75 秒落回蹲稳；0.9 秒起头后出现速度线。**路线从约 0.9 秒起让他离地** |
| `plane_fly` 飞 | 约 5.5 秒 | 蹲着扶住折痕、身体前倾、眯眼张嘴笑，头后有速度线；慢慢摇摆起伏（约 2.9 秒一个来回）。时长随意 |
| `plane_land` 落地 | 约 1.2 秒 | 0–0.2 秒随飞机触地一沉；0.2–0.6 秒松手站起、两臂张开；0.6–1.0 秒晃两下站稳。**路线在动作开始时落地停住** |

首尾相接写在 `zig.actions` 里，前面接走到飞机那里的 `walk`，后面接 `idle` 或走出飞机的 `walk`。

## 道具怎么挂

纸飞机是**挂在脚下的持物**（`zig.source.items` 加 `zig.holds`），不是图层：它随小炸移动、按朝向翻面，可以整体俯仰，起降时间和动作一起写在路线里。

`zig.source.items`（小炸显示高 `zig.height` = 500 时；其他高度用 `parts make plane --zig-height <高>` 重出，看输出 JSON 的 `items`，或把下面的 `dx dy width` 按比例换算）：

```json
"plane-back":  {"src": "episodes/01-page-three/assets/plane/back.png",  "anchor": "feet", "behind": true,
                "dx": -285.13, "dy": -173.0, "width": 538.22, "transformOrigin": "52.976% 83.026%"},
"plane-front": {"src": "episodes/01-page-three/assets/plane/front.png", "anchor": "feet",
                "dx": -285.13, "dy": -173.0, "width": 538.22, "transformOrigin": "52.976% 83.026%"}
```

- `src` 相对本期素材根，写本期出图的位置（上面是第一期的）。渲染时用 `--manifest` 核对本期清单。
- `anchor: "feet"` 挂在他画出来的脚下那一点；`transformOrigin` 就是这一点，飞机绕他的脚俯仰。两层的 `dx dy width transformOrigin` 必须相同。
- 宽约 538 画布像素，约为他身高的 1.6 倍。1080 高画面里镜头 `scale` 约 1.3 时飞机显示宽约 700 画面像素，出图按这个尺寸的两倍，再近会糊。

`zig.holds`（两层各一项，时间相同）：

```json
{"item": "plane-back",  "start": <起飞开始>, "end": <落地结束>, "onPage": true, "rotate": {"keys": [...]}},
{"item": "plane-front", "start": <起飞开始>, "end": <落地结束>, "onPage": true, "rotate": {"keys": [...]}}
```

- `start` = `plane_takeoff` 的开始，`end` = `plane_land` 的结束。
- `onPage: true`：起飞之前飞机已经铺在纸上，位置就是起飞那一刻他的脚下；落地以后留在落地处，他走开时从飞机里迈出去。这样起落都有交代，不会凭空出现或消失。起飞前飞机从片头起就在那里：要它在起飞那一章已经在页面上，这一行镜头扫过那里时就能看到。
- `from`、`fadeIn`（可省）：一期飞好几程、不想让每架飞机从片头起就躺在起飞处时，写 `from`（起飞前什么时候铺到纸上）和 `fadeIn`（淡入秒数），飞机只在起飞前一小会儿淡入到他脚下；落地一头照样用 `until`、`fade` 淡出。第二期（02-impeccable）八程都这样写，在原地起落，不另走进走出。
- `rotate`（可省）：俯仰角，度，顺时针为正，按朝右写（朝左自动镜像）。爬升时机头朝上写负数。建议不超过 ±14°：他本人不随飞机转，转多了脚会从机身下面露出来。起飞前、落地后回到 0。

## 路线

- **起飞**：`plane_takeoff` 那 1.2 秒里，前约 0.9 秒 `path` 停在原地（他站在飞机里蹲下、起跳），之后开始离地。
- **飞行**：`plane_fly` 期间 `path` 沿弧线走完约 6,600 画布像素。写法：每 0.25 秒左右一个关键帧，段内写 `linear`；起落两端放慢，例如按 smoothstep 取时间。速度不受步态限制。
- **落地**：`plane_land` 开始的时刻 `path` 到达落点并停住。
- **镜头**：跟着飞机走。中途可以拉远，看清他跨过几行；到落点前推回来。
- 演示数据的生成脚本是 `scripts/plane_demo_route.py`（用法写在文件开头），照着它写即可：贝塞尔弧线、smoothstep 取时间、按航线切线乘 0.35 取俯仰角、镜头跟随。

## 不会当成滑步（已核对）

- **预演分析**（`stage/scripts/lib/previz-report.ts`）：滑步表和走路表只来自动作库取用结果的 `walks`。`zig-take.ts` 的 `toPlan` 只给 `action === "walk"` 的动作建 `walks`，其余动作的位置按 `path` 插值（`zigAt`），所以飞行既不算走路，也不算滑步。`test/plane.test.ts` 有一项核对：路线里放一段飞行，`walks` 只含 `walk`，滑步表不含飞行段。演示片的预演报告是“滑步 0 段”。
- **检查工具**（`checks/`）：没有滑步这一条。`criteria.py` 里 `WALK_ACTIONS = {"walk"}` 只用于第 2 条判断“小炸有没有走动”，判据是 `zig_path_length ≥ 20` 或者在做 `walk`。飞行时脚底移动远超 20 画布像素，算走动，镜头跟着平移、拉远都成立。飞行段不需要放宽任何口径。
- 可能要留意的是第 1 条（相邻帧画面重合不少于 3/4）：飞得快、镜头跟得也快时，两帧之间的平移要小于画面宽的 1/4（60 fps 下 1920 宽约每秒 28,800 画面像素），一般远远到不了。
