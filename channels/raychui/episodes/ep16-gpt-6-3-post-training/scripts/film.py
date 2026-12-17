"""第 16 期全片：小样（build_scene.py）之后接 P05–P50、全景和固定片尾，写出 data/layout.json、route.json、words.json。

桌面 4 列 3 行，机器在正中：
  judge | car    | score | clip
  support+feed | desk（机器、摊开的考卷）| light（灯箱）| train
  logs  | trays  | hack  | api
用法：python film.py
"""
from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys

import build_scene as bs
import html_kit as hk
import film_kit as fk
from build_scene import A, CH, EP, K, MEDIA, OUT, PRE, SLUG

OX, OY, CW, CHH = 3780, 2820, 10300, 5794          # 世界原点；与小样错开整块纸纹，画面不变
END = fk.SP["P50"][-1]["end"]
PANO0, PANO1, OUTRO = round(END - .25, 3), round(END + 1.65, 3), round(END + 3.2, 3)
PANO = (1450, 425, 1920 / 8560)
BODY = round(OUTRO + .2, 3)

S = {i: fk.Station(i, x, y, w) for i, x, y, w in (
    ("desk", 0, 0, 2640), ("light", 2640, 0, 900), ("train", 3940, 0, 1700), ("car", 0, -1200, 1700), ("score", 1750, -1200, 1650), ("clip", 3450, -1200, 1790),
    ("feed", -750, 0, 750), ("trays", -700, 1200, 1700), ("logs", -2500, 1200, 1750), ("support", -2500, 0, 1750), ("judge", -1750, -1200, 1700),
    ("hack", 1100, 1200, 1700), ("api", 2900, 1200, 1800))}
bs.ELS[:] = [e for e in bs.ELS]
z = fk.Zig(bs.zpath[:-1], bs.acts)
bs.cam[:] = [k for k in bs.cam if k[0] <= 40.5]

import film_a  # noqa: E402
film_a.assets()
keep = film_a.play(z, S["desk"], S["light"], S["train"])
for name in ("film_b", "film_c", "film_d"):
    if (EP / "scripts" / f"{name}.py").exists():
        m = __import__(name)
        m.assets()
        m.play(z, S, keep)

# ================================================================ 全景
bs.move(max(PANO0, bs.cam[-1][0] + .01), PANO1, PANO[0], PANO[2], PANO[1])
for i in range(1, 17):          # 到位后不停死，继续很慢地往后退，一直接到片尾
    u = i / 16
    bs.cam.append((PANO1 + (BODY - PANO1) * u, PANO[0], PANO[1], PANO[2] * (1 - .05 * u * (1.6 * u + .4) / 2)))
z.acts.append((PANO0, "cheer", "left"))
path, acts = z.build(BODY)

fresh = hk.flush()
Z = bs.zig(path, acts)
Z["path"] = [dict(k, x=round(k["x"] + OX, 2), y=round(k["y"] + OY, 2)) for k in Z["path"]]
Z["source"]["items"] = dict(bs.ITEMS, **getattr(fk, "ITEMS", {}))
Z["holds"] = sorted(bs.HOLDS + z.hold, key=lambda h: h["start"])
camera = [dict(t=round(t, 4), x=round(x + OX, 2), y=round(y + OY, 2), scale=round(s, 5), ease="linear") for t, x, y, s in bs.cam]
camera = [k for i, k in enumerate(camera) if i == 0 or k["t"] > camera[i - 1]["t"]]


def shift(e):
    """小样里直接写在画布坐标上的整机和飞行木条，挪到新的世界原点。"""
    for f, d in (("x", OX - bs.OX), ("y", OY - bs.OY)):
        v = e[f]
        e[f] = dict(keys=[dict(k, v=k["v"] + d) for k in v["keys"]]) if isinstance(v, dict) else v + d
    return e


decor = [dict(d, elements=[shift(e) for e in d["elements"]]) for d in bs.decor]
decor += [dict(id=f"front-{i}", z=40, elements=[dict(e.done()) for e in es]) for i, es in getattr(fk, "FRONT", {}).items()]
def passing(i, st, t0, t1, es):
    """小炸从后面走过：把挡在他前面的东西原样复制一层，只在这一小段里盖在他上面。"""
    def re_id(g):
        g["id"] = f"{g['id']}-o{i}"
        for c in g.get("children", []):
            re_id(c)
        return g
    win = [{"from": round(t0, 3), "to": round(t1, 3)}]
    if st is None:
        src = next(d for d in decor if d["id"] == "machine_back")["elements"][0]
        return dict(id=f"pass-{i}", z=40, elements=[dict(re_id(copy.deepcopy(src)), show=win)])
    kids = [re_id(copy.deepcopy(e.done())) for e in es]
    return dict(id=f"pass-{i}", z=40, elements=[dict(type="group", id=f"pass-g{i}", x=OX + st.x, y=OY + st.y, width=st.w, height=st.h, position="absolute", children=kids, show=win)])


decor += [passing(i, *o) for i, o in enumerate(fk.OVER)]
stations = []
for id_, s in S.items():
    els = [e.done() for e in s.els]
    stations.append(dict(id=id_, region=dict(x=OX + s.x, y=OY + s.y, width=s.w, height=s.h), elements=(bs.ELS + els) if id_ == "desk" else els))
layout = dict(version=1, canvas=dict(width=CW, height=CHH, color="paper", paper=dict(src=PRE + "graphPaper.png", tile=dict(width=1440, height=960))), decor=decor, stations=stations)

# 小样之后的音效：只落在真碰到、真盖上、真亮灯的时刻，用小样同一组声音
W = fk.w
fk.SFX += [(t, n, v, 5) for t, n, v in (
    (W("P06", "works"), "bell", .4), (W("P07", "won't"), "card_place", 1), (W("P08", "initial"), "card_slide", 1), (W("P09", "hasn't"), "stamp_hit", .8),
    (W("P12", "over"), "page_turn", 1), (W("P12", "rose"), "card_slide", 1), (W("P18", "without"), "card_place", 1), (W("P19", "subscribe") + .12, "card_place", 1),
    (W("P21", "flywheel"), "card_place", 1), (W("P24", "Scripted"), "card_slide", 1), (W("P26", "logs"), "card_slide", 1), (W("P28", "35%"), "stamp_hit", .7),
    (W("P30", "truth"), "stamp_hit", .8), (W("P31", "blank") + .3, "stamp_hit", .8), (W("P33", "pass") + .02, "stamp_hit", .9), (W("P33", "pass") + 3.02, "stamp_hit", .6),
    (W("P35", "mislead"), "page_turn", 1), (W("P35", "never"), "stamp_hit", .8), (W("P37", "same") - .05, "card_place", 1), (W("P38", "broke"), "stamp_hit", .8),
    (W("P39", "same") + .1, "card_place", 1), (W("P40", "reality"), "stamp_hit", .9), (W("P41", "reward"), "card_place", 1), (W("P42", "wrote") - .6, "page_turn", 1),
    (W("P43", "pass") + .05, "stamp_hit", .9), (W("P43", "green") + .12, "page_turn", 1), (W("P45", "controlled"), "card_slide", .8), (W("P46", "behind") + .2, "card_place", 1),
    (W("P47", "safeguard") - .1, "stamp_hit", .7), (W("P50", "theory"), "page_turn", .8), (W("P50", "cheat") + .15, "bell", .5))]
SFX = [(s["at"], s["src"].rsplit("/", 1)[1][:-4], s["volume"], 9) for s in bs.sfx_out] + getattr(fk, "SFX", [])
sfx = []
for t, n, v, pr in sorted(SFX, key=lambda q: (-q[3], q[0])):
    if sum(1 for q in sfx if int(q["at"] // 60) == int(t // 60)) < 5 and all(abs(q["at"] - t) >= 2.5 for q in sfx):
        sfx.append(dict(src=f"{PRE}{n}.wav", at=round(t, 3), volume=v))
sfx.append(dict(src="sfx/made/zoom-air.wav", at=round(PANO1 - .37, 3), volume=.13))         # 拉远到位：很轻的镜头风声，自己渐弱到约 680.3 秒，接住片尾前的空档
sfx.append(dict(src=f"{PRE}page_turn.wav", at=round(PANO1 - .3, 3), volume=.9))          # 叠一声轻翻纸
sfx.sort(key=lambda q: q["at"])
route = dict(version=1, duration=BODY, frame=dict(width=1920, height=1080), camera=dict(keys=camera), zig=Z,
             audio=[dict(src=f"episodes/{SLUG}/narration/voice-master.wav", at=0.0, end=BODY, **{"from": 0.0})], sfx=sfx)
words = json.loads((EP / "data/captions.json").read_text())
words["sentences"] = bs.split_captions(words["sentences"])

TMP = hk.WORK / "film"
shutil.rmtree(TMP, ignore_errors=True)
(TMP / "body").mkdir(parents=True)
for n, o in (("layout", layout), ("route", route), ("words", words)):
    (TMP / "body" / f"{n}.json").write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
r = subprocess.run(["npm", "run", "--silent", "outro", "--", "--data", str(TMP / "body"), "--outro", str(CH / "outro/outro.json"), "--at", f"{OUTRO:.3f}", "--out", str(TMP / "out"),
                    "--audio-src", "outro/outro-matched.wav"], cwd=CH / "stage", capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stdout[-3000:] + r.stderr[-5000:])
for n in ("layout", "route", "words"):
    shutil.copyfile(TMP / "out" / f"{n}.json", EP / "data" / f"{n}.json")
root = EP / "data/assets/outro"
for p in (MEDIA / "outro").iterdir():       # 按钮等片尾件用公共的；录音用本期匹配到 -14 LUFS 的那份
    q = root / p.name
    if p.name != "outro.wav" and not q.exists():
        q.symlink_to(p)
for n in ("sfx", "reference"):
    q = EP / "data/assets" / n
    if not q.is_symlink():
        q.symlink_to(MEDIA.resolve() / n)
dur = json.loads((EP / "data/route.json").read_text())["duration"]
print(json.dumps(dict(body=BODY, duration=dur, pano=[PANO0, PANO1, OUTRO], html=len(hk.JOBS), fresh=fresh, elements=sum(len(s["elements"]) for s in stations), acts=len(acts), sfx=len(sfx), dash=json.dumps(layout).count('"dash"'))))
