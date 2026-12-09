"""卡 08 验收：全片制作卡 §2.1（新做或改做）、§2.2（沿用）、§3（音效）里的每一项，在大文件库 assets-v5/ 里都有。

    RAYCHUI_MEDIA_ROOT=… python3 scripts/check08_v5.py

素材：assets-v5/<编号>/ 目录里至少一张 png（或引用样片定稿的 ref.json），且 info.json 里有这一项、带显示尺寸和层（或引用）。
音效：§3 的 62 条，sfx.json 里条数对得上，每条指向的文件都在大文件库里；新做的 2 个在 assets-v5/sfx/made/。
全有就打印「缺：无」，退出码 0；缺了逐项列出，退出码 1。
"""

import json
import os
import re
import sys
from pathlib import Path

EP = Path(__file__).resolve().parent.parent
CARD = (EP / "storyboard" / "全片制作卡.md").read_text()
MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
OUT = MEDIA / "episodes/02-impeccable/assets-v5"


def section(start, end):
    return CARD[CARD.index(start):CARD.index(end)]


def ids_in(text):
    out = []
    for line in text.splitlines():
        m = re.match(r"\|\s*([A-Za-z][A-Za-z0-9-]*)\s*\|", line)
        if m and m.group(1) != "编号" and m.group(1) not in out:
            out.append(m.group(1))
    return out


new_ids = ids_in(section("### 2.1 新做或改做", "### 2.3"))
reuse_ids = ids_in(section("### 2.2 沿用的素材", "## 3. 音效清单"))
info = json.loads((OUT / "info.json").read_text())["assets"]

missing = []
for aid in new_ids + reuse_ids:
    d = OUT / aid
    rec = info.get(aid)
    has_png = d.is_dir() and any(d.rglob("*.png"))
    has_ref = d.is_dir() and any(d.glob("ref*.json"))
    if not (has_png or has_ref):
        missing.append(f"{aid}：assets-v5/{aid}/ 没有图也没有引用")
    elif not rec or not all(rec.get("display") or [0]) or not (rec.get("layers") or rec.get("refs")):
        missing.append(f"{aid}：info.json 里没有尺寸或层")

sfx_rows = [ln for ln in section("## 3. 音效清单", "**新做的音效").splitlines() if re.match(r"\|\s*[\d.]+（", ln)]
sj = json.loads((OUT / "sfx" / "sfx.json").read_text())
if len(sj["cues"]) != len(sfx_rows):
    missing.append(f"sfx.json 有 {len(sj['cues'])} 条，制作卡 §3 有 {len(sfx_rows)} 条")
for c in sj["cues"]:
    if not (MEDIA / c["file"]).is_file():
        missing.append(f"音效 {c['beat']}：{c['file']} 不在大文件库")
for name in ("made/eraser-swipe.wav", "made/phone-ring2.wav"):
    if not (OUT / "sfx" / name).is_file():
        missing.append(f"新音效 {name} 没有")

print(f"§2.1 新做或改做 {len(new_ids)} 项、§2.2 沿用 {len(reuse_ids)} 项、§3 音效 {len(sfx_rows)} 条（新做 2 个）")
if missing:
    print("缺：")
    for m in missing:
        print("  " + m)
    sys.exit(1)
print("缺：无")
