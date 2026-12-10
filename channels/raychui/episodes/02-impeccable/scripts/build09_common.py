"""卡 09（全片制作 v5）的公共部分：路径、逐词时间表、时间表达式、制作卡里的表。

时间一律写成跟词走的表达式（源数据格式 stage/docs/source-format.md）：`段号:词±秒` 或 `@事件±秒`。
这里另存一份算好的秒数，只用来排序、查撞车和写制作记录，不写进源数据。
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EP = HERE.parent
CH = EP.parent.parent  # channels/raychui
REPO = CH.parent.parent
STAGE = CH / "stage"
SAMPLE = EP / "sample-p18-p22"
BOARD = EP / "storyboard" / "storyboard.json"
CARD = EP / "storyboard" / "全片制作卡.md"
sys.path.insert(0, str(REPO / "tools" / "storyboard"))
from model import WordTable  # noqa: E402

MEDIA = Path(os.environ.get("RAYCHUI_MEDIA_ROOT", "/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media"))
REL = "episodes/02-impeccable/assets-v5"
ASSETS = MEDIA / REL
SAMPLE_SHIFT = (3000, 2300)  # 样片 v9 坐标放进全片画布（制作卡 1.5 节）

CORAL = "#D97757"
INK = "#26231F"
HL = "#FFD23F"
EPS_OP = 0.001  # 「在纸上但看不见」：序列帧、贴片在登场前的透明度（检查工具按 >0 算在场，成片里 8 位量化后是 0）


def r3(v):
    return round(float(v) + 0.0, 3)


_W = None


def words():
    global _W
    if _W is None:
        _W = WordTable((EP / "source" / "script.txt").read_text(), json.loads((EP / "data" / "words.json").read_text()))
    return _W


EXPR = re.compile(r"^(?P<base>.*?)(?P<off>[+-]\d+(?:\.\d+)?)?$")


def split(expr: str):
    """表达式拆成（基准, 偏移秒）。基准是词引用或事件引用。"""
    if expr.startswith("@"):
        m = re.match(r"^(@[A-Za-z0-9_]+?)([+-]\d+(?:\.\d+)?)?$", expr)
        if m:
            return m[1], float(m[2] or 0)
    m = EXPR.match(expr)
    return m["base"], float(m["off"] or 0)


def ex(expr: str, add: float = 0.0) -> str:
    """在表达式上再加 add 秒，合成一个偏移（表达式只能带一个偏移）。"""
    base, off = split(expr)
    v = round(off + add, 3)
    if abs(v) < 5e-4:
        return base
    return f"{base}{v:+g}"


def tsec(expr: str, events: dict | None = None) -> float:
    """算出表达式的秒数。事件引用从 events 里取（事件名 → 秒）。"""
    base, off = split(expr)
    if base.startswith("@"):
        return round(events[base[1:]] + off, 6)
    if base.startswith("="):
        return round(float(base[1:]) + off, 6)
    return round(words().resolve(base, base) + off, 6)


def load_board():
    return json.loads(BOARD.read_text())


def card_text():
    return CARD.read_text()


def card_section(title_start: str, title_end: str) -> str:
    t = card_text()
    return t[t.index(title_start):t.index(title_end)]


def smooth(p: float) -> float:
    return p * p * (3 - 2 * p)
