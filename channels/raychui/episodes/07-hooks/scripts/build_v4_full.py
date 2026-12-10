"""第 7 期 v4 整片数据（不含片尾）：data-v4-pre/。制作卡 /Volumes/MySSD/80-Runtime/plans/YT-studio/2026-12-10-ep07-design/card-full.md §1。

    RAYCHUI_MEDIA_ROOT=… python3 -I scripts/build_v4_full.py

各章在 v4_o / v4_c1 / v4_c2 / v4_c3（样段 A）/ v4_c4 / v4_c5（样段 B）/ v4_c6 / v4_c7 / v4_c8 / v4_end；
样段两章原样并入，只由 C2、C4 给它们的上下文站加入场轨道（enter）。拼完检查镜头、路线、动作首尾相接、无缝无叠。
之后 `npm run outro` 接片尾输出 data-v4/。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import v4lib  # noqa: E402
from v4lib import EP, NARR, camera, canvas, sfx_list, words, write, zig  # noqa: E402
from v4_o import o  # noqa: E402
from v4_c1 import c1  # noqa: E402
from v4_c2 import c2  # noqa: E402
from v4_c3 import c3  # noqa: E402
from v4_c4 import c4  # noqa: E402
from v4_c5 import c5  # noqa: E402
from v4_c6 import c6  # noqa: E402
from v4_c7 import c7  # noqa: E402
from v4_c8 import c8  # noqa: E402
from v4_end import end  # noqa: E402

DUR = 642.85


def stitch(name, parts, tkey=0):
    out = []
    for p in parts:
        for k in p:
            if out and abs(k[tkey] - out[-1][tkey]) < 1e-6:
                if k[1:4] != out[-1][1:4]:
                    sys.exit(f"{name}：{k[tkey]} 秒处前后两段位置不同 {out[-1]} / {k}")
                continue
            if out and k[tkey] < out[-1][tkey]:
                sys.exit(f"{name}：时间倒序 {out[-1]} → {k}")
            out.append(k)
    return out


def main():
    v4lib.set_off(0)
    st_o, cam_o, path_o, act_o, sfx_o = o()
    st1, cam1, path1, act1, sfx1 = c1()
    st2, cam2, path2, act2, sfx2, enter_a = c2()
    st3, cam3, path3, act3, sfx3 = c3(enter_a)
    st4, cam4, path4, act4, sfx4, enter_b = c4()
    st5, cam5, path5, act5, sfx5 = c5(enter_b)
    st6, cam6, path6, act6, sfx6 = c6()
    st7, cam7, path7, act7, sfx7 = c7()
    st8, cam8, path8, act8, sfx8 = c8()
    ste, came, pathe, acte, sfxe, holds, items = end(st_o)

    cam = stitch("镜头", [cam_o, cam1, cam2, cam3, cam4, cam5, cam6, cam7, cam8, came])
    path = stitch("路线", [path_o, path1, path2, path3, path4, path5, path6, path7, path8, pathe])
    acts = [a for g in (act_o, act1, act2, act3, act4, act5, act6, act7, act8, acte) for a in g]
    for a, b in zip(acts, acts[1:]):
        if abs(a[1] - b[0]) > 1e-6:
            sys.exit(f"动作没有首尾相接：{a} → {b}")
    if acts[0][0] != 0 or abs(acts[-1][1] - DUR) > 1e-6:
        sys.exit(f"动作没有铺满 0–{DUR}：{acts[0]} … {acts[-1]}")
    sfx = sorted(sfx_o + sfx1 + sfx2 + sfx3 + sfx4 + sfx5 + sfx6 + sfx7 + sfx8 + sfxe, key=lambda s: s[1])
    z = zig(path, acts)
    z["holds"] = holds
    z["source"]["items"] = items
    route = {"version": 1, "duration": DUR, "frame": {"width": 1920, "height": 1080}, "camera": camera(cam), "zig": z,
             "audio": [{"src": NARR, "at": 0, "from": 0, "end": 640.78}], "sfx": sfx_list(sfx)}
    stations = st_o + st1 + st2 + st3 + st4 + st5 + st6 + st7 + st8 + ste
    write("data-v4-pre", canvas(stations), route, words(1, 218), out=EP / "data-v4-pre")
    print(f"站点 {len(stations)}、镜头关键帧 {len(cam)}、路线关键帧 {len(path)}、动作 {len(acts)}、音效 {len(sfx)}")


main()
