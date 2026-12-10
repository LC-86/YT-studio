"""第 7 期 v4 两段样段的数据：sample-v4/a（第 3 章 + 片中订阅句）、sample-v4/b（第 5 章）。

    RAYCHUI_MEDIA_ROOT=… python3 -I scripts/build_v4_samples.py

站点、镜头、路线、动作、音效在 v4_c3.py（样段 A）、v4_c5.py（样段 B），公共函数在 v4lib.py；
样段数据的时间减去样段偏移（A 147.80、B 280.30）。整片见 build_v4_full.py。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import v4lib  # noqa: E402
from v4lib import NARR, camera, canvas, sfx_list, words, write, zig  # noqa: E402
from v4_c3 import c3  # noqa: E402
from v4_c5 import c5  # noqa: E402


def sample(name, fn, off, dur, s0, s1):
    v4lib.set_off(off)
    st, cam, path, acts, sfx = fn()
    route = {"version": 1, "duration": dur, "frame": {"width": 1920, "height": 1080}, "camera": camera(cam), "zig": zig(path, acts),
             "audio": [{"src": NARR, "at": 0, "from": off, "end": dur}], "sfx": sfx_list(sfx)}
    write(name, canvas(st), route, words(s0, s1))


sample("a", c3, 147.80, 62.0, 49, 73)
sample("b", c5, 280.30, 101.6, 98, 130)
