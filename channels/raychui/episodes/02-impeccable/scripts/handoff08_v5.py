"""卡 08：从 assets-v5/info.json 和 assets-v5/sfx/sfx.json 生成《素材交接.md》的「v5」一节（两个标记之间整段替换，其余不动）。

    RAYCHUI_MEDIA_ROOT=… python3 scripts/handoff08_v5.py

make08_v5.py 整套重出时会自动调用本脚本。
"""

import json
import os
from pathlib import Path

EP = Path(__file__).resolve().parent.parent
DOC = EP / "素材交接.md"
MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
OUT = MEDIA / "episodes/02-impeccable/assets-v5"
START, END = "<!-- v5:start（scripts/handoff08_v5.py 生成，勿手改） -->", "<!-- v5:end -->"

FALLBACKS = [
    "A-cost：制作卡写长条 420 高，素材框只有 417 高还要放标签，长条画成 330 高（短条 60）。",
    "C-pair：制作卡写各 170×330，素材框只有 286 高，按 170×280 出（宽不变）。",
    "G-3q：制作卡写各 720×200，素材框只有 540×555，按各 540×175 出（三张竖排，间距 15）。",
    "N-trio：制作卡写各 230×220，素材框只有 179 高，按各 230×170 出。",
    "B1-2022 / B1-2025 / B1-2026：v4 原图是横版，竖版框里放不下，按同一示例标题重画成竖版淡复印件（字和元素照 v4）。",
    "v4 沿用图（§2.2 的 B1-cyan、D-rule1–3、D-pill、D-dot、D-card 等）：按原比例放进显示框居中，不拉伸；框比原图宽的地方留纸色。",
    "U-E 和开头拼贴（O-*）：制作卡同时写了「新做」和「现有：样片 v9 的 …」，按「现有」引用样片定稿（ref.json 记源数据、files/ 拷图），不重画；"
    "引用元素的显示尺寸按样片布局量出，量不出的（文字）用制作卡给的位置外框。",
    "新音效只放本期 assets-v5/sfx/，没有登记进频道库 channels/raychui/sfx/CATALOG.md：制作卡写了要登记，但卡 08 不许往频道库放东西，按卡 08 办。",
    "两个新音效都按 make_sfx.py 的写法自己合成，没有用到制作卡给的替代做法（Kenney 截取、ui-click 两下）。",
]


def esc(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def main():
    info = json.loads((OUT / "info.json").read_text())
    sfx = json.loads((OUT / "sfx" / "sfx.json").read_text())
    A = info["assets"]
    n_layers = sum(len(v["layers"]) for v in A.values())
    n_ref = sum(1 for v in A.values() if v.get("refs"))
    L = [START, "", "## v5 素材（卡 08，全片分镜）", "",
         f"第 08 步卡 08（2026-12-09）：全片制作卡第 2 节 230 项（§2.1 新做或改做 196 项、§2.2 沿用 34 项）、第 3 节 62 个音效。"
         f"成图放大文件库 `episodes/02-impeccable/assets-v5/<编号>/`，共 {n_layers} 层；{n_ref} 项引用样片定稿（`ref.json` + `files/`）。"
         "尺寸、层、屏显英文、性质都在 `assets-v5/info.json`；音效对照在 `assets-v5/sfx/sfx.json`。全部登记进期目录 `media.sha256`。", "",
         "- 重出：`RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I scripts/make08_v5.py`（素材、音效、总览、本节、哈希一次出齐，重跑哈希不变）。",
         "- 核对：`python3 scripts/check08_v5.py` 打印「缺：无」。自检总览：大文件库 `episodes/02-impeccable/assets-check/08-v5-总览.html`（每层单看 + 合成）。",
         "- 层：同一素材各层同大、左上角对齐（带 at 的层除外）；成图像素 ÷ 2 = 显示像素。组：base 底；layer 叠层；frame:<组> 序列帧；state 换图态。",
         "- 美术：B2 剪报拼贴，中黑 #26231F、新闻纸 + 牛皮纸、荧光黄只划关键词、珊瑚批注、色块小炸橘 #D97757；示意画面带 Illustration；不用原片截图，不出现原片创作者的名字。",
         "- 深色印样：A-generic 各态 53.0–53.5%（上限 54%）、F-lumina 58.0%（62%）、G-medai 56.4%（62%）、J-night 91.3%（100%）、I-page 20.2%（49%）。",
         "", "### 替代和偏差", ""]
    L += [f"- {x}" for x in FALLBACKS]
    L += ["", "### 素材表", "", "| 编号 | 显示尺寸 | 文件（层名 · 组） | 屏显英文 | 性质 / 来源 |", "|---|---|---|---|---|"]
    for aid, v in A.items():
        files = [f"`{ly['file']}`（{ly['name']} · {ly['group']}）" for ly in v["layers"]]
        for r in v.get("refs", []):
            files.append(f"`{r['file']}`（引用 {'、'.join(r['ids'])}）" + (f"，图 {len(r['files'])} 张" if r["files"] else ""))
        disp = "×".join(str(round(x)) for x in v["display"])
        L.append(f"| {aid} | {disp} | {'<br>'.join(files)} | {esc('「' + '」「'.join(v['screen']) + '」' if v['screen'] else '无字')} | {esc(v['nature'])}"
                 + (f"<br>{esc(v['note'])}" if v.get("note") else "") + " |")
    L += ["", "### 音效", "", "新做 2 个（`assets-v5/sfx/made/`，48 kHz 双声道 16 bit，峰值 −1 dBFS）：", "",
          "| 文件 | 节拍 | 时长 | 主击 | 听起来 | 来源 | 许可 |", "|---|---|---|---|---|---|---|"]
    for name, d in sfx["new"].items():
        L.append(f"| `{name}` | {d['beat']} | {d['duration']} 秒 | {d['hit']} 秒 | {d['sound']} | {d['source']} | {d['license']} |")
    L += ["", f"全片 {len(sfx['cues'])} 条的时间、层、文件、时长、主击时刻见 `sfx.json`（文件是大文件库相对路径；新做的指向 `episodes/02-impeccable/assets-v5/sfx/made/`）。",
          "", END]
    block = "\n".join(L)
    txt = DOC.read_text()
    if START in txt:
        txt = txt[:txt.index(START)] + block + txt[txt.index(END) + len(END):]
    else:
        txt = txt.rstrip("\n") + "\n\n" + block + "\n"
    DOC.write_text(txt)
    print(f"素材交接.md v5 一节：{len(A)} 项、{len(sfx['new'])} 个新音效")


if __name__ == "__main__":
    main()
