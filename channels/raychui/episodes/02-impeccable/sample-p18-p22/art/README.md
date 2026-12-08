# 第二期样片 P18–P22 · 美术升级两个方向（静帧）

任务说明：`/Volumes/MySSD/80-Runtime/plans/YT-studio/20261208-ep02-storyboard/spec-07-art-upgrade.md`。

在手帐版（`../journal/`）基础上出两个美术方向，每个方向 5 张 1920×1080 静帧。5 张是上一版同样的 4 个画面，加 1 张「开头 3 秒」。全部用画布底座渲单帧，不渲视频。等主编选定方向后，才按这个方向重渲样片。

对照页：大文件库 `episodes/02-impeccable/sample-p18-p22/art/对照页.html`，单个文件，图片已内嵌。页面里按顺序是：参考研究、方向 A 五张、方向 B 五张、上一版，最后是缺的能力、和分镜的出入、自检和跑过的检查。

## 两个方向

| | A「编辑台」 | B「复印拼贴」 |
|---|---|---|
| 感觉 | 克制、精致，像编辑在校样上批注 | 热闹、浓烈，像把复印件剪下来贴进手帐 |
| 网页和纸 | 单色墨印（暖黑到纸白） | 复印机黑白，下面垫黑卡纸 |
| 强调色 | 只有朱红 `#E03A2F` | 只有荧光黄 `#FFD23F` |
| 大字 | Kalam 手写，分两级（黑色大字和灰色小注） | Permanent Marker 全大写，写在撕边纸条上 |
| 前景物件 | 每张一件（秒表、铅笔、直尺），都是虚化的 | 每张两三件，另有贴纸和胶带 |

两个方向共用这些：
- 每张只有一个主角，主角放大，其余退后。
- 屏幕上的英文都取自稿件。
- 小炸和字幕不动。

## 重建

```
cd channels/raychui/episodes/02-impeccable/sample-p18-p22/art
export RAYCHUI_MEDIA_ROOT=…/channel-media
uv run --quiet --with pillow --with numpy python -I scripts/make_art.py      # 素材 → 大文件库 art/assets/
uv run --quiet --with pillow --with numpy python -I scripts/build.py a b     # 数据 → a/ b/ a-open/ b-open/，静帧 → art/stills/{a,b}/
uv run --quiet python -I scripts/compare_page.py                             # 对照页 → art/对照页.html
```

- 用 `build.py a --no-render` 只编译数据，不渲图。
- 用 `build.py a --peek 257,266.5` 把指定秒数的画面渲到临时目录，用来查相邻镜头有没有露边。
- 临时文件放在 `RAYCHUI_TMP` 下，用完删掉。

## 文件

- `scripts/make_art.py`：生成两个方向的素材，包括网页印样、报纸、便签和纸条、黑卡纸、前景物件。物件的虚化、复印质感都预先做进图片。
- `scripts/build.py`：在手帐版各站元素上改纸面，写出 `{a,b}/source` 和 `{a,b}-open/source`，编译出 `data`，再渲静帧。
  - 路线、镜头、小炸、节拍、动画时间都照抄样片 v3。
  - 开头 3 秒是单独一套数据：一个站点，镜头停住，小炸原地「思考」。
- `scripts/compare_page.py`：生成对照页，参考帧取自大文件库 `art/ref/`。
- `media.sha256`：登记大文件库里的素材、静帧、参考帧和对照页。
- 其余都在大文件库，不进仓库。

## 和分镜的出入（都没改时间）

- ① 的大字改用这一刻的口播「fails the first check」。
- ② 主角便签放大到 2.3 倍（A）和 2.5 倍（B），改成以右缘为轴，分镜原来是 1.3 倍、以左缘为轴。
- ② 其余三条改成整列一起缩小变淡。缩小和变淡的值、时间照分镜，所以位置会往上收一些。
- ② 的取帧改在 235.4 秒。
- ③ 报纸改成竖版小报，整体上移 8 像素。
- 新加的元素：大字、箭头、强调笔画、前景物件。B 还有黑卡纸、贴纸和胶带。
- 前景物件不单独出场。它们放在只有那一镜看得到的位置，常驻，或在镜头外收起。

检查结果：
- `check look --pacing` 和 `check rules` 都通过。
- `storyboard verify` 报 3 条「多出」：一条是 ② 的强调下划线，两条是 ① 的铅笔在镜头外收起（铅笔本体和投影各算一条）。没有缺失。

## 缺的能力（正式重渲前要定）

- 底座没有前景景深层。前景物件只能和纸一起平移，没有视差。
- 元素不能实时模糊，也不能加质感，只能预先做进图片。
- 擦出只能从左往右。
- 还没开始画的线，圆头笔帽会露一个点。这次在美术层绕开了，底座没改。
