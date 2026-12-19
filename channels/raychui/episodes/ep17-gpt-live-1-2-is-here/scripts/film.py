"""第 17 期全片：一张「装书架的工作台」手帐页，一镜到底。写出 data/layout.json、route.json、words.json（带固定片尾）。

桌面两行，小炸走路，远距离坐纸飞机：
  第一行（y=0）：bench 装书架角（含 EARNS IT 板）| lanes 三条轨 | check 两问清单
  第二行（y=1250）：evidence 证据墙 | cold 冷水角（DON'T COUNT ON IT）
  lanes → 飞回 bench → 飞下第二行 evidence → 走到 cold → 飞上 check → 飞回 bench 把书架装完，镜头拉远看全页。
用法：python film.py      （先跑 make_assets.py 出素材）
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys

import fk
from fk import CH, EP, OX, OY, PRE, SLUG, STAGE, TMP, Station, Zig

ROW2 = 1250
S = {i: Station(i, x, y, w) for i, x, y, w in (
    ("bench", 0, 0, 3000), ("lanes", 3000, 0, 2200), ("check", 5200, 0, 1800),
    ("evidence", 0, ROW2, 4300), ("cold", 4300, ROW2, 2000))}
CW, CHH = 7000 + 2 * OX, ROW2 + 900 + 2 * OY

# 第二行与清单站也铺一层纸箱板地面（先放，压在最底下）
# 第一行 bench 右段与 lanes 也补齐（双审：全景里第一行木条断开）；bench 640 那块由 u1 放
for sid, xs in (("bench", (-480, 1760)), ("lanes", (-120, 1000)),
                ("evidence", range(-80, 4300, 1120)), ("cold", range(0, 2000, 1120)), ("check", range(-60, 1800, 1120))):
    for x in xs:
        S[sid].put("floor", x, 640)
z = Zig(S["bench"], 1440, "present", "right")
UNITS = ["u1", "u2", "u3", "u4", "u5", "u6"]
for name in UNITS:
    if (EP / "scripts" / f"{name}.py").exists():
        __import__(name).play(z, S)

END = fk.WORDS_END
OUTRO = round(END + 1.6, 3)
BODY = round(OUTRO + .2, 3)
if fk.CAM[-1][0] < BODY:
    fk.CAM.append((BODY, *fk.CAM[-1][1:]))
path, acts = z.build(BODY)

Z = fk.zig_json(path, acts)
Z["path"] = [dict(k, x=round(k["x"] + OX, 2), y=round(k["y"] + OY, 2)) for k in Z["path"]]
Z["source"]["items"] = getattr(fk, "ITEMS", {})
Z["holds"] = sorted(z.hold, key=lambda h: h["start"])
camera = [dict(t=round(t, 4), x=round(x + OX, 2), y=round(y + OY, 2), scale=round(s, 5), ease="linear") for t, x, y, s in fk.CAM]
camera = [k for i, k in enumerate(camera) if i == 0 or k["t"] > camera[i - 1]["t"]]

stations = []
for id_, s in S.items():
    els = [e.done() for e in s.els]
    stations.append(dict(id=id_, region=dict(x=OX + s.x, y=OY + s.y, width=s.w, height=s.h), elements=els))
decor = [dict(id=d["id"], z=d["z"], elements=[e.done() for e in d["els"]]) for d in getattr(fk, "DECOR", [])]
layout = dict(version=1, canvas=dict(width=CW, height=CHH, color="paper", paper=dict(src=PRE + "graphPaper.png", tile=dict(width=1440, height=960))),
              decor=decor, stations=stations)

# 音效：只落在真碰到、真盖上、真弹出的时刻；每分钟至多 5 声、相隔至少 2.5 秒，重要的先占位
sfx = []
for t, n, v, pr in sorted(fk.SFX, key=lambda q: (-q[3], q[0])):
    if sum(1 for q in sfx if int(q["at"] // 60) == int(t // 60)) < 5 and all(abs(q["at"] - t) >= 2.5 for q in sfx):
        sfx.append(dict(src=f"{PRE}{n}.wav", at=round(t, 3), volume=v))
sfx.sort(key=lambda q: q["at"])
route = dict(version=1, duration=BODY, frame=dict(width=1920, height=1080), camera=dict(keys=camera), zig=Z,
             audio=[dict(src=f"episodes/{SLUG}/narration/voice-master.wav", at=0.0, end=BODY, **{"from": 0.0})], sfx=sfx)


def split_captions(sents):
    """两行一屏切开；词和时间原样。"""
    return [dict(start=l[0][0]["start"], end=l[-1][-1]["end"], lines=l) for s in sents for l in [s["lines"][j:j + 2] for j in range(0, len(s["lines"]), 2)]]


words = json.loads((EP / "data/captions.json").read_text())
words["sentences"] = split_captions(words["sentences"])

shutil.rmtree(TMP / "body", ignore_errors=True)
shutil.rmtree(TMP / "out", ignore_errors=True)
(TMP / "body").mkdir(parents=True)
for n, o in (("layout", layout), ("route", route), ("words", words)):
    (TMP / "body" / f"{n}.json").write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
r = subprocess.run(["npm", "run", "--silent", "outro", "--", "--data", str(TMP / "body"), "--outro", str(CH / "outro/outro.json"), "--at", f"{OUTRO:.3f}", "--out", str(TMP / "out"),
                    "--audio-src", "outro/outro-matched.wav"], cwd=STAGE, capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stdout[-3000:] + r.stderr[-5000:])
for n in ("layout", "route", "words"):
    shutil.copyfile(TMP / "out" / f"{n}.json", EP / "data" / f"{n}.json")
dur = json.loads((EP / "data/route.json").read_text())["duration"]
print(json.dumps(dict(body=BODY, duration=dur, outro=OUTRO, elements=sum(len(s["elements"]) for s in stations), acts=len(acts), sfx=len(sfx),
                      dash=json.dumps(layout).count('"dash"'))))
