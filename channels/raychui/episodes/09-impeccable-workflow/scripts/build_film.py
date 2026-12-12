"""第九期整片数据（设计诊所，39 段一镜到底）。写 data-pre/{layout,route,words}.json，再由 `npm run outro` 接结束语出 data/。
    python3 -I scripts/build_film.py
读：《英文配音稿.txt》《逐词时间表.json》。站点与配色见《视觉设计稿.md》，拍子见 storyboard/单元大纲.md。
时间全部跟词走（at(段, 词)）；镜头只随小炸走路（或 point/present 推近、wave 拉远）而动，缩放 ≤ 1.32（R13）。
开头 A（P01–P02）与 P13（B）沿用定调小样，按主编 12-12 意见改了三处：字幕标准写法、P13 镜头避开字幕、病历夹完整入画与 P2 虚线绕开小炸。"""
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EP = HERE.parent
sys.path.insert(0, str(EP.parents[1] / "parts"))
from paperkit.scene import arrow_d, ell, hand_d, tape, zig  # noqa: E402

A = "episodes/09-impeccable-workflow/assets/"
VOICE = "episodes/09-impeccable-workflow/narration/voice-master.wav"
CORAL, HL, INKC, S = "#D97757", "#FFD23F", "#26231F", 0.9  # S：病人页显示倍数（1000 宽画成 900）
PAGE = (2260, 930)  # 病人页左上（画布）；比定调小样下移 130，给专科走廊的字幕带让位
CHART = (1250, 380)
ZWS = "​"

# ---------- 词时间 ----------
paras = [p.split() for p in re.split(r"\n\s*\n", (EP / "英文配音稿.txt").read_text()) if p.strip()]
words = json.loads((EP / "逐词时间表.json").read_text())
flat = [w for s in words["sentences"] for l in s["lines"] for w in l]
assert len(flat) == sum(map(len, paras)), "逐词时间表和配音稿词数不符"
first = [sum(map(len, paras[:i])) for i in range(len(paras))]

# ---------- 收紧停顿：整轨里长于 0.6 秒的静音收到 0.6 秒（旁白分段取用，同第七期），逐词时间一起前移 ----------
KEEP = 0.3  # 静音两头各留 0.3 秒
_wav = Path(os.environ["RAYCHUI_MEDIA_ROOT"]) / "episodes/09-impeccable-workflow/narration/voice-master.wav"
_log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(_wav), "-af", "silencedetect=noise=-37dB:d=0.6", "-f", "null", "-"],
                      capture_output=True, text=True).stderr  # 成片母带比整轨低约 3 dB，−37 dB 对应成片的 −40 dBFS 检查线
_sil = list(zip(map(float, re.findall(r"silence_start: (\S+)", _log)), map(float, re.findall(r"silence_end: (\S+)", _log))))
CUTS = [(a + KEEP, b - KEEP) for a, b in _sil if a > 0.5 and b - a > 2 * KEEP + 0.05]


# 留白换场：①↔③ 竖着换场时病人页一定从字幕带底下扫过，把这三次走路放进句间留白（没字幕），留白补到 2.9 秒
_cut0 = lambda t: t - sum(min(b, max(t, a)) - a for a, b in CUTS)  # noqa: E731
_brk = [first[16] - 1, first[18] + paras[18].index("distill."), first[20] - 1,  # P16 末、P19「That's a job for distill.」、P20 末
        first[12] + paras[12].index("page."),  # P13「…for the Nightwatch page.」之后（走向 P1 广角）
        first[33] - 1, first[36] - 1, first[36] + paras[36].index("loop."), first[13] - 1]  # P33 末（走向⑥）、P37 拉全景前、「closes the loop.」后推回
_plen = {first[33] - 1: 3.6, first[36] - 1: 3.4, first[36] + paras[36].index("loop."): 3.4}  # 长距离走位多留点白
_q = lambda q: next((b for a, b in CUTS if a <= q <= b), q)  # noqa: E731  补白点落在被收掉的静音里时挪到它的尾端
INS = [(_q(flat[i]["end"] + 0.1), max(0.0, _plen.get(i, 2.7) - (_cut0(flat[i + 1]["start"]) - _cut0(flat[i]["end"])))) for i in _brk]


def shift(t, start=False):
    """原整轨时刻 → 收紧停顿、补留白后的时刻（start：落在补白点上的片段起点算补白之后）。"""
    return t - sum(min(b, max(t, a)) - a for a, b in CUTS) + sum(e for q, e in INS if q < t or (start and q == t))


for w in flat:
    w["start"], w["end"] = round(shift(w["start"]), 3), round(shift(w["end"]), 3)
for s_ in words["sentences"]:
    s_["start"], s_["end"] = round(shift(s_["start"]), 3), round(shift(s_["end"]), 3)
_wav_dur = float(re.search(r"Duration: (\d+):(\d+):([\d.]+)", _log).group(3)) + 60 * int(re.search(r"Duration: (\d+):(\d+)", _log).group(2))
_brks = sorted(CUTS + [(q, q) for q, _ in INS])
_edges = [0.0] + [c for ab in _brks for c in ab] + [_wav_dur]
AUDIO = [dict(src=None, at=round(shift(a, True), 3), **({"from": round(a, 3)} if a else {}), end=round(shift(b), 3))
         for a, b in zip(_edges[0::2], _edges[1::2]) if b > a + 0.001]
PAUSES = [flat[i]["end"] for i in _brk]  # 留白起点（flat 已是收紧后时刻）
norm = lambda w: w.strip(".,:;!?\"'“”").lower()  # noqa: E731


def at(p, word, occ=1, end=False):
    seq = [norm(x) for x in word.split()]
    idx = [i for i in range(len(paras[p - 1])) if [norm(x) for x in paras[p - 1][i:i + len(seq)]] == seq]
    w = flat[first[p - 1] + idx[occ - 1] + (len(seq) - 1 if end else 0)]
    return w["end"] if end else w["start"]


def p_start(p):
    return flat[first[p - 1]]["start"]


def p_end(p):
    return flat[first[p - 1] + len(paras[p - 1]) - 1]["end"]


def K(*kv, ease="cubic"):
    return {"keys": [dict(t=round(t, 3), v=v, **({"ease": ease} if i else {})) for i, (t, v) in enumerate(kv)]}


def spring(t, a=0.6, b=1):
    return {"spring": {"start": round(t, 3), "damping": 12, "stiffness": 220, "mass": 0.45}, "from": a, "to": b}


def pc(x, y):
    """病人页内像素 → 画布坐标。"""
    return PAGE[0] + S * x, PAGE[1] + S * y


SIZES = {}


def size(name):
    """素材显示比例（宽/高），读 PNG 头。"""
    if name not in SIZES:
        import struct
        from paperkit.media import root
        with open(root() / (A + name + ".png"), "rb") as f:
            f.read(16)
            w, h = struct.unpack(">II", f.read(8))
        SIZES[name] = (w, h)
    return SIZES[name]


def pic(id_, name, x, y, w, shade=True, **kw):
    """贴件 = 自带投影的 *-shadow.png（paperkit.shadow：四周各 24 显示像素）。"""
    if not shade:
        return dict(type="image", id=id_, src=A + name + ".png", x=x, y=y, width=w, **kw)
    k = w / (size(name)[0] / 2)
    return dict(type="image", id=id_, src=A + name + "-shadow.png", x=round(x - 24 * k, 2), y=round(y - 24 * k, 2),
                width=round(w + 48 * k, 2), **kw)


EVENTS = []  # (时刻, 是否配音效)


def enter(e, t, how="pop", snd=False, to=None, dur=0.5):
    """出场：pop 弹出、wipe 擦出、slide 落下、slidex 右侧滑入、grow 长大、fade 淡入。"""
    e["show"] = [dict({"from": round(t - 0.02, 3)}, **({"to": round(to, 3)} if to else {}))]
    if how == "pop":
        e.update(opacity=spring(t, 0, 1), scale=spring(t, 1.25, 1))
        e.setdefault("style", {"transformOrigin": "50% 50%"})
    elif how == "wipe":
        e["wipe"] = K((t, 0), (t + dur + 0.1, 1), ease="linear")
    elif how == "slide":
        e.update(translateY=K((t, -60), (t + 0.45, 0)), opacity=K((t, 0), (t + 0.25, 1)))
    elif how == "slidex":
        e.update(translateX=K((t, 140), (t + 0.5, 0)), opacity=K((t, 0), (t + 0.25, 1)))
    elif how == "grow":
        e["scale"] = K((t, 0.2), (t + 0.45, 1))
        e.setdefault("style", {"transformOrigin": "50% 50%"})
    elif how == "fade":
        e["opacity"] = K((t, 0), (t + 0.4, 1))
    EVENTS.append((t, snd))
    return e


def fade_out(e, to):
    """出场后在 to 前 0.35 秒淡出（大块元素一帧消失会被判成跳切）。"""
    t0 = e["show"][0]["from"] + 0.02
    e["opacity"] = K((t0, 0), (t0 + 0.25, 1), (to - 0.35, 1), (to, 0))
    e["show"][0]["to"] = round(to, 3)
    return e


def img(id_, name, x, y, w, t, how="pop", rot=None, snd=False, to=None, shade=True, **kw):
    e = pic(id_, name, x, y, w, shade, **kw)
    if rot is not None:
        e["rotate"] = rot
    return enter(e, t, how, snd, to)


def txt(id_, text, x, y, t, sz=34, color=CORAL, font="hand", how="wipe", rot=None, to=None):
    e = dict(type="text", id=id_, text=text, x=x, y=y, width=round(len(text) * sz * 0.56 + 12), height=round(sz * 1.35),
             font=dict(family=font, size=sz, color=color), style={"whiteSpace": "nowrap"})
    if rot is not None:
        e["rotate"] = rot
    return enter(e, t, how, to=to, dur=min(1.0, 0.04 * len(text) + 0.2))


def note(id_, x, y, t, w, how="pop", rot=-3, paper="yellow", to=None, snd=False, **params):
    return enter(dict(type="part", part="sticky-note", id=id_, x=x, y=y, rotate=rot, params=dict(paper=paper, width=w, **params)),
                 t, how, snd, to)


def path(id_, d, color=CORAL, sw=5, draw=None, op=1, **kw):
    pth = dict(d=d, stroke=color, strokeWidth=sw, linecap="round", linejoin="round", opacity=op)
    if draw:
        pth["draw"] = draw
    v = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", d)]  # 外框只包住这条线（字幕遮挡检查按外框算）
    x0, y0, x1, y1 = min(v[0::2]) - sw - 6, min(v[1::2]) - sw - 6, max(v[0::2]) + sw + 6, max(v[1::2]) + sw + 6
    return dict(type="path", id=id_, x=round(x0, 1), y=round(y0, 1), width=round(x1 - x0, 1), height=round(y1 - y0, 1),
                viewBox=f"{x0:.1f} {y0:.1f} {x1 - x0:.1f} {y1 - y0:.1f}", paths=[pth], **kw)


def mark(id_, d, t, sw=5, color=CORAL, dur=0.45, snd=False, to=None, **kw):
    """手绘批注：画出（draw）。"""
    e = path(id_, d, color, sw, K((t, 0), (t + dur, 1)), **kw)
    e["show"] = [dict({"from": round(t - 0.02, 3)}, **({"to": round(to, 3)} if to else {}))]
    EVENTS.append((t, snd))
    return e


def ring(id_, cx, cy, rx, ry, t, **kw):
    return mark(id_, ell(cx, cy, rx, ry, seed=len(id_)), t, **kw)


def under(id_, x0, x1, y, t, **kw):
    return mark(id_, hand_d([(x0, y), (x1, y + 3)], seed=len(id_)), t, **kw)


def tick(id_, x, y, t, s=1.0, **kw):
    return mark(id_, f"M{x} {y} L{x + 14 * s} {y + 16 * s} L{x + 40 * s} {y - 22 * s}", t, sw=7, **kw)


def cross(id_, x, y, w, h, t, **kw):
    return mark(id_, f"M{x} {y} L{x + w} {y + h} M{x + w} {y} L{x} {y + h}", t, sw=7, **kw)


def bang(id_, x, y, t, **kw):
    return mark(id_, f"M{x} {y} L{x + 2} {y + 34} M{x + 3} {y + 50} L{x + 3} {y + 53}", t, sw=8, **kw)


def qmark(id_, x, y, t, **kw):
    return mark(id_, f"M{x - 16} {y - 18} C {x - 16} {y - 46}, {x + 20} {y - 46}, {x + 20} {y - 20} C {x + 20} {y - 4}, {x} {y - 2}, {x} {y + 14} M{x} {y + 30} L{x + 1} {y + 33}", t, sw=6, **kw)


def dashed(p0, p1, p2, p3, on=16, off=11, n=400):
    """三次贝塞尔虚线（底座 path 没有 dasharray）：按弧长切成一段段 M…L…。"""
    pts = [tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3))
           for t in (i / n for i in range(n + 1))]
    out, acc = [], 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if acc % (on + off) < on:
            out.append(f"M{x0:.1f} {y0:.1f} L{x1:.1f} {y1:.1f}")
        acc += ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    return " ".join(out)


def station(id_, title, x0, y0, x1, y1, els):
    for e in els:  # 元素按画布坐标写，这里换成相对站点
        e["x"] = round(e["x"] - x0, 2)
        e["y"] = round(e["y"] - y0, 2)
    return dict(id=id_, title=title, region=dict(x=x0, y=y0, width=x1 - x0, height=y1 - y0), elements=els)


# ---------- 字幕展示词：TTS 防误读拼写映射回标准写法（音轨与逐词时间不变） ----------
MAP = [("p zero", "P0"), ("p one", "P1"), ("p two", "P2"), ("p three", "P3"), ("design dot m d", "DESIGN.md"), ("f a q", "FAQ")]
MAXC = 40


def wrap(toks, n_max=3):
    """按字数均衡分行；toks 里 (词, 强制在它前面换行)。"""
    segs, cur = [], []
    for w, brk in toks:
        if brk and cur:
            segs.append(cur)
            cur = []
        cur.append(w)
    segs.append(cur)
    lines = []
    for seg in segs:
        total = sum(len(w["text"].strip(ZWS)) + 1 for w in seg if w["text"] != ZWS)
        n = max(1, math.ceil(total / MAXC))
        lim = math.ceil(total / n) + 4
        line, ln = [], 0
        for w in seg:
            L = 0 if w["text"] == ZWS else len(w["text"]) + 1
            if line and L and ln + L > lim and len(lines) + 1 < n_max + 2:
                lines.append(line)
                line, ln = [], 0
            line.append(w)
            ln += L
        lines.append(line)
    return lines


def display_words():
    out = json.loads(json.dumps(words))
    for s in out["sentences"]:
        ws = [w for l in s["lines"] for w in l]
        hit = False
        for key, std in MAP:
            seq = key.split()
            i = 0
            while i <= len(ws) - len(seq):
                if [norm(w["text"]) for w in ws[i:i + len(seq)]] == seq and not ws[i].get("_m"):
                    tail = re.sub(r"^.*?([.,:;!?]*)$", r"\1", ws[i + len(seq) - 1]["text"])
                    merged = dict(text=std + tail, start=ws[i]["start"], end=ws[i + len(seq) - 1]["end"], _m=True)
                    fill = [dict(text=ZWS, start=ws[i]["start"], end=ws[i]["start"], _z=True) for _ in seq[1:]]
                    at_end = i + len(seq) == len(ws)
                    ws[i:i + len(seq)] = [merged] + [dict(z, start=merged["end"], end=merged["end"]) for z in fill] if at_end else fill + [merged]
                    hit = True
                    i += len(seq)
                else:
                    i += 1
        if not hit:
            continue
        # 占位的零宽词挪到行首或行尾，不在行中间留出双倍空隙
        best = None
        for mode in ("before", "after"):
            toks = []
            for j, w in enumerate(ws):
                brk = False
                if w.get("_z") and mode == "before" and j > 0 and not ws[j - 1].get("_z"):
                    brk = True
                toks.append((w, brk))
            if mode == "after":  # 零宽词搬到合并词后面
                toks2, k = [], 0
                while k < len(toks):
                    if toks[k][0].get("_z"):
                        run = []
                        while k < len(toks) and toks[k][0].get("_z"):
                            run.append(toks[k])
                            k += 1
                        if k >= len(toks) or not toks[k][0].get("_m"):
                            toks2.extend(run)
                            continue
                        m = toks[k]
                        toks2.append((dict(m[0]), m[1] or run[0][1]))
                        toks2.extend((dict(z[0], start=m[0]["end"], end=m[0]["end"]), False) for z in run)
                        if k + 1 < len(toks):
                            toks[k + 1] = (toks[k + 1][0], True)
                        k += 1
                    else:
                        toks2.append(toks[k])
                        k += 1
                toks = toks2
            lines = wrap(toks)
            score = len(lines) + 0.5 * any(sum(w["text"] != ZWS for w in l) == 1 for l in lines)
            if best is None or score <= best[0]:
                best = (score, lines)
        s["lines"] = [[{k: v for k, v in w.items() if not k.startswith("_")} for w in l] for l in best[1]]
    for s in out["sentences"]:
        for l in s["lines"]:
            for w in l:
                w.pop("_m", None)
                w.pop("_z", None)
    return out


def build():
    # ======== 关键时刻 ========
    t_off, t_clean, t_pop, t_worse = at(1, "off"), at(1, "cleaner"), at(1, "pop"), at(1, "worse")
    t_sweep = at(2, "process")
    t_signs = [at(2, "First"), at(2, "Second"), at(2, "Third")]
    b0, t_one, t_two, t_each = p_start(13), at(13, "one"), at(13, "two"), at(13, "Each")
    t_many = at(13, "many")
    t_end = p_end(39)

    ST = {k: [] for k in ("triage", "patient", "wing", "fitting", "bindery", "principles")}
    decor = []

    # ======== ① 病人页（A：P01–P02，同定调小样） ========
    t_works, t_broken, t_so, t_fixing, t_creep = at(1, "works"), at(1, "broken"), at(1, "So"), at(2, "Fixing"), at(2, "creep")
    t_find, t_lockw = at(2, "find"), at(2, "lock")
    t3 = at(3, "three")  # 「walk through all three」：三块牌缩到页顶，便签收起
    tilt = K((0, 0), (t_clean, 0), (t_clean + 0.5, 1.6), (t_pop + 0.5, 3.0), (t_worse + 0.3, 4.2), (t_sweep, 4.2), (t_sweep + 0.6, 0))
    notes, t_notes_off = [], t3 + 0.6
    for i, (tx, t, xy, rot) in enumerate((("make it cleaner", t_clean, (80, 90), -6), ("make it pop!", t_pop, (430, 230), 5),
                                           ("…and more?", t_worse, (700, 60), -3))):
        n = note(f"note-{i + 1}", xy[0], xy[1], t, 180, rot=rot, headline=tx, to=t_notes_off, snd=i == 0)
        n.update(z=5, translateX=K((t_sweep, 0), (t_sweep + 0.7, -250 - xy[0] + i * 14), (t_notes_off - 0.5, -250 - xy[0] + i * 14),
                                       (t_notes_off, -950 - xy[0])),  # 扫成一叠，每张留出标题；收起时往左滑走，不从字幕带底下过
                 translateY=K((t_sweep, 0), (t_sweep + 0.7, 345 - xy[1] + i * 64)))
        notes.append(n)
    local = lambda id_, d, t, dur=0.45, w=7: dict(mark(id_, d, t, w, dur=dur), z=4)  # noqa: E731  页内坐标
    q = lambda x, y: f"M{x - 16} {y - 18} C {x - 16} {y - 46}, {x + 20} {y - 46}, {x + 20} {y - 20} C {x + 20} {y - 4}, {x} {y - 2}, {x} {y + 14} M{x} {y + 30} L{x + 1} {y + 33}"  # noqa: E731
    chk = lambda x, y: f"M{x} {y} L{x + 14} {y + 16} L{x + 40} {y - 22}"  # noqa: E731
    fade = K((t_sweep, 1), (t_sweep + 0.4, 0))
    marks = [dict(local("ok-1", chk(232, 262), t_works), opacity=fade), dict(local("ok-2", chk(840, 330), t_broken), opacity=fade),
             *[dict(local(f"q{i}", q(x, y), t_off + 0.15 * i, 0.35, 6), opacity=K((t_clean - 0.3, 1), (t_clean, 0)))
               for i, (x, y) in enumerate(((420, 120), (600, 300), (860, 440)))]]
    # 疗后补丁（页内坐标 = 页像素 × 0.9）
    t_dist, t_type, t_fly = at(19, "strips"), at(20, "adjusts"), at(26, "only then")
    t_land = t_fly + 3.8
    patches = [enter(pic("patch-distill", "patch-distill", 36, 387, 846, False), t_dist, "wipe", True),
               enter(pic("patch-typeset", "patch-typeset", 36, 86.4, 612, False), t_type, "wipe", True),
               enter(pic("patch-live", "patch-live", 36, 382, 846, False), t_land, "wipe", dur=0.7)]
    page_grp = dict(type="group", id="patient-page", x=PAGE[0], y=PAGE[1], width=900, height=540, rotate=tilt,
                    style={"transformOrigin": "50% 60%"},
                    children=[pic("page-skel", "page-skel", 0, 0, 900),
                              pic("page-full", "page-full", 0, 0, 900, shade=False, wipe=K((0.3, 0), (1.2, 1), ease="linear")),
                              *marks, *patches, *notes])
    signs = []
    for i, (n, t) in enumerate(zip(("find", "fix", "lock"), t_signs)):
        y = 960 + 120 * i
        g = dict(type="group", id=f"sign-{n}", x=1955, y=y, width=300, height=96, rotate=[-2, 1.5, -1][i],
                 show=[{"from": round(t - 0.02, 3)}], style={"transformOrigin": "0% 0%"},
                 translateX=K((t3, 0), (t3 + 1.0, 1990 + 175 * i - 1955)), scale=K((t3, 1), (t3 + 1.0, 0.5)),
                 children=[pic(f"sign-{n}-img", "sign-" + n, 0, 0, 300), tape(-28, 18, 70, -40)])
        if n == "fix":
            g.update(wipe=K((t, 0), (t + 0.5, 1), ease="linear"), translateY=K((t3, 0), (t3 + 1.0, 45 - y)))
        else:
            g.update(translateY=K((t, -60), (t + 0.45, 0), (t3, 0), (t3 + 1.0, 45 - y)), opacity=K((t, 0), (t + 0.25, 1)))
        EVENTS.append((t, n == "find"))
        signs.append(g)
    unders = [dict(mark(f"under-{n}", f"M1985 {y + 130} L2150 {y + 133}", t, 5, dur=0.4), opacity=K((t3 - 0.1, 1), (t3 + 0.3, 0)))
              for n, y, t in (("find", 906, t_find), ("lock", 1146, t_lockw))]
    t_v2 = at(37, "written")
    ST["patient"] += [pic("page-kraft", "page-kraft", PAGE[0] - 22, PAGE[1] - 20, 930), page_grp,
                      dict(type="group", id="wristband", x=2830, y=1405, width=240, height=62, rotate=-4, z=6,
                           translateX=K((0.5, 160), (1.1, 0)), opacity=K((0.5, 0), (0.8, 1)),
                           children=[dict(pic("wristband-img", "wristband", 0, 0, 225), show=[{"from": 0, "to": round(t_v2, 3)}]),
                                     enter(pic("wristband-v2", "wristband-v2", 0, 0, 234), t_v2, "grow", True), tape(150, -14, 60, 24)]),
                      *signs, *unders]
    EVENTS.append((0.5, False))

    # ======== P03：病人上桌（①） ========
    P = ST["patient"]
    off3 = at(3, "closer,") - 0.1  # 推近病人页前收起左侧批注（推近后它们会被画框切掉）
    P += [note("impeccable", 1650, 920, at(3, "Impeccable,"), 300, paper="kraft", rot=-2, headline="Impeccable", body="front-end design skill", to=off3),
          txt("cc", "Claude Code", 1660, 1065, at(3, "Claude"), 32, INKC, to=off3),
          txt("cx", "· Codex", 1860, 1065, at(3, "Codex."), 32, INKC, to=off3),
          ring("nw-logo", *pc(105, 72), 82, 26, at(3, "Nightwatch"), to=off3),
          txt("notgen", "✓ not the generic AI look", 1650, 1115, at(3, "generic"), 28, how="slidex", to=off3),
          *[bang(f"prob-{i}", *pc(x, y), at(3, "problems.") + 0.25 * i, to=p_start(4) + 3.0) for i, (x, y) in enumerate(((262, 236), (760, 424), (470, 535)))]]
    P.append(ring("pricing-look", *pc(470, 470), 330, 44, at(3, "closer,"), snd=True, to=p_start(13)))

    # ======== ② 分诊台 U1（P04–P15） ========
    T = ST["triage"]
    t4, t6, t8 = p_start(4), p_start(6), p_start(8)
    T += [note("feels-off", 420, 540, at(4, "Feels"), 240, headline="“feels off”", to=t6),  # 往中间放，画面中间不留大空
          cross("feels-x", 435, 560, 200, 90, at(4, "fix."), to=t6),
          img("list-card", "list-card", 760, 560, 260, at(4, "list."), "slide", rot=2, to=t6, snd=True)]
    # P05 终端逐字打出
    tx0, ty0 = 180, 200
    T.append(img("term", "term-base", tx0, ty0, 600, at(5, "critique"), "wipe", snd=True))
    tok_x = [tx0 + 48, tx0 + 48 + 168, tx0 + 48 + 168 + 128]
    for n, x, t in (("skill", tok_x[0], at(5, "slash")), ("cmd", tok_x[1], at(5, "command name")), ("target", tok_x[2], at(5, "target."))):
        T.append(img("tok-" + n, "tok-" + n, x, ty0 + 66, size("tok-" + n)[0] / 2, t, "wipe", shade=False, z=2,
                     to=at(5, "file path") if n == "target" else None))
    for i, (lab, t) in enumerate((("skill", at(5, "slash")), ("command", at(5, "command name")), ("target", at(5, "target.")))):
        T.append(txt("lab-" + lab, lab, tok_x[i] + 6, ty0 + 300, t + 0.3, 26))
        T.append(under("ul-" + lab, tok_x[i], tok_x[i] + [150, 110, 110][i], ty0 + 104, t + 0.2, sw=4))
    T += [img("tok-path", "tok-path", tok_x[2], ty0 + 66, size("tok-path")[0] / 2, at(5, "file path"), "wipe", shade=False, z=2),
          note("plain", 810, 215, at(5, "plain words."), 250, rot=3, body="or just: “the pricing page”", to=at(6, "any page,")),
          img("out1", "tok-out1", tx0 + 46, ty0 + 150, size("tok-out1")[0] / 2, at(5, "Hit"), "wipe", shade=False, z=2, snd=True),
          img("out2", "tok-out2", tx0 + 46, ty0 + 180, size("tok-out2")[0] / 2, at(5, "enter.") + 0.4, "wipe", shade=False, z=2)]
    # P06
    T += [txt("final", "✓ ran once: the final review", 200, 545, at(6, "final"), 30, font="marker", to=t8),
          note("anypage", 820, 600, at(6, "any page,"), 230, paper="mint", rot=-4, headline="any page · any time", to=t8),
          mark("magnifier", ell(tok_x[2] + 150, ty0 + 84, 38, 38, a0=0, a1=360) + f" M{tok_x[2] + 178} {ty0 + 112} L{tok_x[2] + 215} {ty0 + 150}",
               at(6, "hunts"), sw=6, to=t8)]
    # P07–P08 两位审查员
    T += [img("badge-dir", "badge-director", 820, 215, 200, at(7, "two reviewers"), "pop", rot=-2, snd=True),
          img("badge-scan", "badge-scanner", 1040, 220, 200, at(7, "reviewers") + 0.5, "slidex", rot=2),
          under("job-1", 835, 1005, 392, at(7, "different job.")), under("job-2", 1055, 1225, 396, at(7, "different job.") + 0.3),
          ring("dir-ring", 920, 290, 120, 90, at(8, "design director.")),
          img("mini-br", "mini-browser", 830, 410, 200, at(8, "browser,"), "grow"),
          img("heur-src", "heur-src", 180, 530, 300, at(8, "Jakob"), "wipe", rot=-1, snd=True),
          txt("x3", "× 3", 510, 540, at(8, "Three"), 44, font="marker")]
    # P09 三条原则
    for i, (wd, x) in enumerate((("One:", 180), ("Two:", 470), ("Three:", 760))):
        T.append(img(f"heur-{i + 1}", f"heur-{i + 1}", x, 650, 270, at(9, wd), "slide" if i != 1 else "slidex", rot=[1.5, -2, 1][i], snd=i != 1))
    T += [qmark("wonder", 440, 640, at(9, "wondering?")), under("ul-remember", 500, 720, 770, at(9, "remember")),
          bang("stuck", 1035, 640, at(9, "stuck?"))]
    # P10 认知负荷：选项堆成小山，晃
    t10 = at(10, "many choices")
    for i in range(6):
        T.append(img(f"chip-{i}", f"chip-{i}", 1075 + (i % 2) * 18, 640 - i * 46, 130, t10 + 0.35 * i, "pop", rot=(-6, 5, -3, 7, -5, 4)[i],
                     snd=i == 0))
    T += [txt("stall", "…brain stalls", 1010, 775, at(10, "stalls?"), 26, font="marker", rot=-3)]
    # P11 规则扫描器（下移一格）
    cw = (180, 860)
    T += [img("code-win", "code-win", cw[0], cw[1], 480, at(11, "reads"), "wipe", snd=True),
          img("blacklist", "blacklist", 690, 850, 200, at(11, "blacklist"), "slide", rot=-1.5),
          txt("scanner-lab", "RULE SCANNER ↓", 200, 800, at(11, "rule scanner."), 30, font="marker"),
          dict(pic("scanbar", "beam", cw[0] + 8, cw[1] + 50, 464, False), show=[{"from": round(at(11, "line by"), 3), "to": round(at(11, "line by") + 3.2, 3)}],
               translateY=K((at(11, "line by"), 0), (at(11, "line by") + 3.0, 160), ease="linear"), opacity=0.8),
          cross("flag-1", cw[0] + 400, cw[1] + 110, 30, 30, at(11, "flags")), cross("flag-2", cw[0] + 400, cw[1] + 140, 30, 30, at(11, "flags") + 0.4),
          tick("habit-1", 860, 905, at(11, "habits"), 0.6), tick("habit-2", 860, 935, at(11, "corner"), 0.6),
          tick("rule-tick", 900, 1000, at(11, "breaks a rule."))]
    # P12 病历夹（同小样）
    rx = lambda i: CHART[1] + 120 + i * 120 + 56  # noqa: E731  处方签上沿（画布 y）
    t_chart = at(12, "one list")
    T += [enter(pic("chart-kraft", "chart-kraft", CHART[0] - 20, CHART[1] - 24, 510, rotate=1.5), t_chart, "fade"),
          dict(enter(pic("chart", "chart", CHART[0], CHART[1], 470), t_chart, "slide", True),
               scale=K((b0 + 0.1, 1), (b0 + 0.6, 1.04)), style={"transformOrigin": "40% 50%"}),
          dict(tape(CHART[0] + 380, CHART[1] - 10, 80, 30), show=[{"from": round(t_chart, 3)}]),
          ring("p0-ring", CHART[0] + 85, CHART[1] + 142, 62, 34, at(12, "P zero")),
          under("p0-why", CHART[0] + 145, CHART[0] + 400, CHART[1] + 156, at(12, "flow breaks,")),
          ring("p3-ring", CHART[0] + 85, CHART[1] + 502, 62, 34, at(12, "P three,")),
          *[under(f"cmd-{i}", CHART[0] + 150, CHART[0] + 390, rx(i) + 44, at(12, "names the command") + 0.2 * i, sw=4) for i in (0, 3)],
          txt("nextstep", "→ your next step", CHART[0] + 20, CHART[1] + 600, at(12, "next step"), 28)]
    # ---------- B：清单落到病人（P13） ----------
    cta = pc(150, 275)
    price = pc(427, 470)
    decor += [
        dict(enter(path("hl-p1", f"M1398 {rx(1) + 22} L1640 {rx(1) + 22}", HL, 30, op=0.5), t_one + 0.2, "wipe"), z=8),
        dict(mark("line-p1", dashed((1690, rx(1) + 20), (1860, 640), (2150, 900), (2262, cta[1])), t_one + 0.5, dur=0.8), z=8),
        dict(mark("ring-p1", ell(cta[0], cta[1] + 4, 122, 34, seed=3), t_one + 1.3, snd=True), z=8),
        dict(enter(path("hl-p2", f"M1398 {rx(2) + 22} L1640 {rx(2) + 22}", HL, 30, op=0.5), t_two + 0.2, "wipe"), z=8),
        dict(note("tag-6plans", 2640, 1235, t_many, 170, "slidex", rot=-4, paper="kraft", headline="6 plans?!", to=t_dist + 0.6), z=8),
        dict(note("note-next", 1540, 1030, t_each, 200, rot=5, headline="copy · paste · run", to=p_start(15)), z=8),
        dict(mark("line-p2", dashed((1690, rx(2) + 20), (1980, 800), (2200, 1250), (2262, price[1] - 12)), t_two + 0.5, dur=0.8, to=t_dist + 0.8), z=8),
        dict(mark("ring-p2", ell(price[0], price[1], 268, 40, seed=4), t_two + 1.3, to=t_dist + 0.8), z=8),
        dict(mark("under-rx", f"M1400 {rx(1) + 44} L1630 {rx(1) + 46} M1400 {rx(2) + 44} L1630 {rx(2) + 46}", t_each, 4, dur=0.6), z=8)]
    # P14 audit：工程报告夹
    T += [img("report", "report", 900, 820, 300, at(14, "audit."), "slide", rot=-1.5, snd=True),
          note("user-side", 1240, 948, at(14, "user's side:"), 180, rot=-5, paper="mint", headline="USER'S SIDE", to=p_start(15) + 2),
          note("eng-side", 905, 742, at(14, "engineer's side:"), 200, rot=3, paper="kraft", headline="ENGINEER'S SIDE", to=p_start(15) + 2),
          *[ring(f"aud-{i}", 1000, 912 + 40 * i, 110, 18, at(14, w), snd=i == 1) for i, w in enumerate(("phone?", "slowly?", "contrast"))],
          under("habits-again", 700, 880, 1028, at(14, "AI design habits.")),
          tick("a11y", 1150, 870, at(14, "accessibility"))]
    # P15 先 critique
    T += [img("num-1", "num-1", 1215, 352, 64, at(15, "start with critique."), "grow", snd=True),
          img("num-2", "num-2", 870, 800, 56, at(15, "start with critique.") + 0.5, "grow"),
          ring("first-ring", 1247, 384, 50, 46, at(15, "first few seconds")),
          txt("first", "first!", 1300, 330, at(15, "comes first."), 30, font="marker", rot=-6)]

    # ======== ③ 专科走廊 U2 前半（P17–P23） ========
    W = ST["wing"]
    t17 = p_start(17)
    W += [mark("rail", hand_d([(1960, 128), (3330, 132)], seed=5, amp=0.6), at(17, "Stage"), sw=14, color="#8A6A45"),
          note("fixall", 2640, 420, at(17, "fix all"), 280, rot=-4, headline="fix ALL of this", snd=True, to=at(19, "busy,")),
          cross("fixall-x", 2650, 430, 250, 150, at(17, "Don't."))]
    boards = ("distill", "typeset", "layout", "quieter", "bolder", "clarify", "harden")
    BXY = {n: (1990 + 330 * (i % 4), 150 + 130 * (i // 4)) for i, n in enumerate(boards)}
    tb = at(18, "right department,")
    for i, n in enumerate(boards):
        W.append(img("board-" + n, "board-" + n, *BXY[n], 300, tb + 0.4 * i, ("slide", "wipe", "slide", "grow")[i % 4], rot=(-1.5, 1, -1, 2)[i % 4],
                     snd=i == 0))
    W += [img("doctor", "doctor", 2000, 420, 300, at(18, "one doctor"), "pop", rot=-2),
          *[tick(f"doc-{k}", 2040 + 84 * i, 540, at(18, w), 0.7) for i, (k, w) in enumerate((("t", "teeth,"), ("e", "eyes,"), ("a", "arm")))],
          cross("doc-x", 2010, 430, 280, 180, at(18, "treats none")),
          txt("one2one", "1 problem → 1 specialist", 2990, 292, at(18, "splits"), 34, font="marker")]
    hl_board = lambda n, t: mark("hl-" + n, f"M{BXY[n][0] - 6} {BXY[n][1] - 6} L{BXY[n][0] + 306} {BXY[n][1] - 6} L{BXY[n][0] + 306} {BXY[n][1] + 102} L{BXY[n][0] - 6} {BXY[n][1] + 102} Z", t, sw=10, color=HL, op=0.8)  # noqa: E731
    W += [hl_board("distill", at(19, "distill."))]
    # P21 其余五科 + harden 边界卡
    for n in ("layout", "quieter", "bolder", "clarify", "harden"):
        x, y = BXY[n]
        W.append(under("ul-" + n, x + 70, x + 280, y + 112, at(21, n.capitalize())))
    W += [img(f"edge-{i + 1}", f"edge-{i + 1}", 2340, 420 + 72 * i, 330, at(21, w), ("slidex", "pop", "wipe")[i], rot=(-1, 1.5, -1)[i], snd=i == 0)
          for i, w in enumerate(("username", "no data", "connection"))]
    # P22 不用背：处方签复制、空打 /impeccable
    W += [img("rx-typeset", "rx-typeset", 2720, 420, 300, at(22, "slash impeccable typeset."), "wipe", rot=-2),
          dict(img("rx-copy", "rx-typeset", 2720, 420, 300, at(22, "copy"), "fade", rot=2), translateY=K((at(22, "copy"), 0), (at(22, "copy") + 0.6, 62))),
          img("rx-blank", "rx-blank", 2730, 565, 220, at(22, "by itself,"), "grow", snd=True),
          *[img(f"rx-s{i}", f"rx-s{i}", 2960, 420 + 70 * i, 200, at(22, "suggests") + 0.4 * i, "slidex", rot=(2, -1, 1.5)[i]) for i in range(3)],
          ]
    # P23 印章（③ 右半）
    W += [img("stamp", "stamp-tweak", 3460, 300, 620, at(23, "tweak,"), "grow", rot=-6, snd=True),
          *[txt(f"keep-{i}", s, 3540, 470 + 56 * i, at(23, w), 36, INKC) for i, (s, w) in
            enumerate((("✓ style kept", "style"), ("✓ structure kept", "structure."), ("✓ 0 other lines", "not a single line.")))],
          mark("lands", arrow_d(3950, 470, 4090, 550, head=22, bend=-30), at(23, "exactly"), sw=6),
          txt("nobreak", "no new breaks", 3900, 575, at(23, "doesn't break"), 30, font="marker")]

    # ======== ④ 选样台 live（P24–P26） ========
    F = ST["fitting"]
    t_pick = at(25, "pick")
    F += [img("mat", "mat", 3250, 1030, 1000, at(24, "the live command"), "wipe", snd=True),
          fade_out(note("noidea", 3300, 1050, at(24, "no idea"), 250, rot=-3, body="what does “right” look like?"), at(25, "several") + 0.3),
          img("proto-a", "proto-a", 3300, 1150, 300, at(25, "several"), "pop", rot=-1.5, snd=True),
          img("proto-b", "proto-b", 3620, 1150, 300, at(25, "design options,"), "slide", rot=1),
          img("proto-c", "proto-c", 3940, 1150, 300, at(25, "prototypes."), "wipe", rot=-1)]
    t_ck = at(25, "click between")
    F.append(dict(img("cursor", "cursor", 3560, 1300, 44, t_ck, "fade", shade=False, z=4),
                  translateX=K((t_ck + 0.3, 0), (t_ck + 0.8, 320), (t_ck + 1.3, 640), (t_pick + 0.3, 640), (t_pick + 1.0, -40))))
    F += [ring("pick-a", 3450, 1258, 175, 128, t_pick + 0.6),
          note("perfect", 3300, 1420, at(25, "perfect prompt."), 240, rot=3, snd=True, body="the perfect prompt?"),
          cross("perfect-x", 3310, 1430, 220, 90, at(25, "beats")),
          *[tick(f"react-{i}", 3560 + 320 * i, 1180, at(25, "react.") + 0.25 * i, 0.9) for i in range(3)],
          txt("faster", "faster »", 3650, 1560, at(25, "faster."), 40, font="marker"),
          under("u-card", 3310, 3590, 1385, at(26, "card per plan,"), snd=True), under("u-table", 3630, 3910, 1385, at(26, "comparison table,")),
          under("u-quiz", 3950, 4230, 1385, at(26, "short quiz."))]
    t_keep = at(26, "keep one,")
    for k, dx in (("b", 40), ("c", 120)):
        e = next(x for x in F if x["id"] == "proto-" + k)
        e.setdefault("opacity", K((t_keep, 1)))["keys"] += K((t_keep, 1), (t_keep + 0.5, 0.55))["keys"][1:]  # 接在出场动画后面，不覆盖出场
        drop = K((t_keep, 0), (t_keep + 0.5, 150))
        if "translateY" in e:
            e["translateY"]["keys"] += drop["keys"]
        else:
            e["translateY"] = drop
    decor.append(dict(img("fly-a", "proto-a", 3300, 1150, 300, t_fly, "fade", to=t_land + 0.4, z=9),
                      translateX=K((t_fly, 0), (t_land, 2296 - 3300 - 60)), translateY=K((t_fly, 0), (t_land, 1182 - 1150 - 60)),
                      scale=K((t_fly, 1), (t_land, 0.55)), style={"transformOrigin": "0% 0%"}))
    EVENTS.append((t_fly, True))

    # ======== ① 回访：distill / typeset / 修好了吗（P19–P20、P27） ========
    P += [txt("features-stay", "features stay ✓", 2290, 1474, at(19, "features."), 30),
          tick("pricing-ok", *pc(900, 452), at(19, "what matters")),
          ring("small-type", *pc(290, 226), 260, 22, at(20, "small")),
          mark("spacing", hand_d([pc(30, 110), pc(22, 110), pc(22, 240), pc(30, 240)], seed=7), at(20, "line spacing,"), sw=5),
          mark("rhythm", hand_d([pc(60 + 30 * i, 252 - 8 * (i % 2)) for i in range(15)], seed=8), at(20, "rhythm"), sw=4),
          fade_out(img("rx-typeset-p", "rx-typeset", 2300, 742, 260, at(20, "typeset."), "slide", rot=-3), PAUSES[2] + 0.4),  # 回专科走廊前收起，不压字幕
          tick("cta-ok", *pc(250, 262), at(21, "harden")),
          tick("live-ok", *pc(950, 470), t_land + 0.8),
          tick("fixed", *pc(930, 40), at(27, "fixed."), 1.4, snd=True),
          note("done", 1850, 950, at(27, "Done?"), 220, rot=-4, headline="Done?", to=p_start(28) + 3.5),
          txt("notquite", "not quite…", 1870, 1110, at(27, "Not quite."), 36, to=p_start(28) + 3.5),
          mark("ghost", dashed((1850, 1190), (1850, 1190), (2200, 1190), (2200, 1190)) + " " + dashed((2200, 1190), (2200, 1430), (2200, 1430), (2200, 1430)) + " "
               + dashed((2200, 1430), (1850, 1430), (1850, 1430), (1850, 1430)) + " " + dashed((1850, 1430), (1850, 1190), (1850, 1190), (1850, 1190)),
               at(27, "new page,"), sw=4, color=INKC, dur=0.8, to=p_start(28) + 3.5),
          txt("ghost-l", "next page", 1880, 1210, at(27, "new page,") + 0.4, 28, INKC, to=p_start(28) + 3.5),
          bang("ghost-bang", 2010, 1280, at(27, "exact problems"), to=p_start(28) + 3.5)]
    for e in decor:
        if e["id"] in ("ring-p1", "line-p1"):  # 治好就撤掉标记和连线
            e["show"][0]["to"] = round(at(21, "harden") + 0.3, 3)

    # ======== ⑤ 装订台 U3（P28–P33） ========
    B = ST["bindery"]
    bs = 500 / 540
    brow = lambda i: (1800 + 76 * bs, 1800 + (130 + 52 * i) * bs)  # noqa: E731  手册第 i 行（画布）
    B += [img("binder", "binder", 1800, 1800, 500, at(28, "design dot M D."), "slide", rot=-1, snd=True),
          *[under(f"bu-{i}", brow(r)[0], brow(r)[0] + 190, brow(r)[1] + 16, at(28, w)) for i, (r, w) in enumerate(((0, "which colors,"), (2, "which type sizes,")))],
          fade_out(under("bu-2", brow(5)[0], brow(5)[0] + 190, brow(5)[1] + 16, at(28, "button")), PAUSES[5] + 0.1),  # P37 全景时在字幕带底下，拉远前收起
          mark("reads-arrow", arrow_d(2310, 1950, 2440, 1880, head=20, bend=-20), at(28, "reads"), sw=5, to=p_start(29)),
          enter(path("newpage", hand_d([(2450, 1800), (2700, 1800), (2700, 1960), (2450, 1960), (2450, 1800)], seed=4), INKC, 4), at(28, "new page,"), "wipe", True,
                to=p_start(29)),
          tick("matches", 2540, 1880, at(28, "matches"), to=p_start(29)),
          txt("site18", "site now: 18px", 2400, 2000, at(29, "bigger now."), 34, to=at(29, "F A Q")),
          ring("b16", brow(4)[0] + 90, brow(4)[1], 120, 24, at(29, "old, small sizes.")),
          note("rules", 2390, 1840, at(28, "finishes"), 290, paper="mint", rot=3, headline="site built ✓",
               body="→ write the rules down", to=at(28, "reads")),
          img("faq", "faq", 2380, 1800, 540, at(29, "F A Q"), "slidex", rot=1, snd=True),
          ring("faq-tiny", 2650, 1960, 250, 70, at(29, "tiny text"), to=at(33, "follows")),
          bang("faq-bang", 2950, 1830, at(29, "shows up again,")),
          img("pill-doc", "pill-doc", 2390, 2190, 300, at(30, "Run document."), "wipe", snd=True),
          mark("strike16", f"M{brow(4)[0] + 90} {brow(4)[1]} L{brow(4)[0] + 160} {brow(4)[1] - 2}", at(30, "updates"), sw=5),
          txt("hand18", "18px", brow(4)[0] + 232, brow(4)[1] - 26, at(30, "match"), 38, font="marker", rot=-4)]
    # P31 扫描光带：从病人页扫到手册（镜头拉开到 1.0）
    t_sc = at(31, "scans")
    decor.append(dict(pic("beam-scan", "beam", 1820, 1760, 1120, False), z=7, opacity=0.85,
                      show=[{"from": round(t_sc, 3), "to": round(t_sc + 3.6, 3)}],
                      translateY=K((t_sc, 0), (t_sc + 3.4, 520), ease="linear")))
    EVENTS.append((t_sc, True))
    sw = (("#14213D", "colors,"), ("#F2A541", "colors,"), ("#F5F1E8", "colors,"))
    t32 = p_start(32)
    B += [*[mark(f"sw-{i}", ell(2420 + 56 * i, 2305, 20, 20, seed=i, a0=0, a1=360), at(31, w) + 0.2 * i, sw=16, color=c, to=t32) for i, (c, w) in enumerate(sw)],
          txt("sw-type", "18px", 2590, 2282, at(31, "type sizes,"), 36, INKC, font="marker", to=t32),
          txt("sw-btn", "[button]", 2700, 2282, at(31, "component styles"), 32, INKC, to=t32),
          txt("v2", "v2 · from what's built", 1850, 1745, at(31, "fresh set"), 30, font="marker", rot=-2),
          under("really", 2400, 2860, 2350, at(31, "actually there."), to=t32)]
    # P32 新人手册
    B += [img("book-2023", "book-2023", 2700, 2200, 240, at(32, "employee handbook."), "slide", rot=-3),
          fade_out(cross("book-x", 2710, 2210, 220, 130, at(32, "three years ago.")), PAUSES[5] + 0.1),
          img("book-today", "book-today", 2716, 2214, 240, at(32, "today,"), "wipe", rot=2, snd=True),
          txt("newhire", "new hire = your AI", 2390, 2290, at(32, "new hire,", 2), 32, INKC)]
    # P33 FAQ 重排
    B += [img("faq-fixed", "faq-fixed", 2380 + 36, 1800 + 99, 504, at(33, "follows"), "wipe", shade=False, z=3, snd=True),
          tick("faq-ok", 2860, 1880, at(33, "consistent"), 1.3)]

    # ======== ⑥ 原则卡 + 闭环（P34–P37） ========
    R = ST["principles"]
    card_y = lambda k: 1460 + (120 + 52 * k) * (700 / 720) - 40  # noqa: E731
    R += [img("pcard", "pcard", 180, 1460, 700, at(34, "most valuable"), "wipe", rot=-1, snd=True),
          fade_out(note("onecmd", 960, 1500, at(34, "single"), 190, rot=3, paper="mint", headline="not one command"), at(34, "evolving,") + 0.1),  # 原则卡写字前中间不空
          img("lighthouse", "lighthouse", 920, 1470, 200, at(34, "evolving,"), "slide", rot=2),
          *[img(f"ref-{i + 1}", f"ref-{i + 1}", 1150, 1460 + 175 * i, 150, at(35, "references") + 0.4 * i, ("pop", "slidex", "grow")[i], rot=(-4, 3, -2)[i], snd=i == 0)
            for i in range(3)],
          *[txt(f"pr-{i}", s, 290, card_y(i + 1), at(35, w), 32, INKC) for i, (s, w) in
            enumerate((("• look to the real world", "real world,"), ("• find the core experience", "core experience"), ("• set the principles", "design principles.")))],
          under("measure", 290, 700, card_y(4) + 34, at(35, "measure against."), snd=True),
          *[note(f"step-{i}", 180 + 175 * i, 1920, at(36, w), 160, rot=(-3, 2, -2, 3)[i], paper=("kraft", "mint", "yellow", "kraft")[i], headline=s, snd=i in (0, 2))
            for i, (s, w) in enumerate((("critique", "run critique,"), ("specialists", "specialist commands"), ("live", "the live command"), ("document", "document writes")))],
          ring("drift", 268, 1958, 100, 40, at(36, "drifted"))]
    tP = at(37, "Principles,")
    loop = (((560, 1430, 600, 1190), -70, "Principles", (620, 1250), tP + 0.4),
            ((1760, 300, 1960, 230), -50, "Critique", (1480, 130), at(37, "critique,")),
            ((3700, 820, 3900, 1020), -60, "Specialists", (3900, 840), at(37, "specialists,")),
            ((3700, 2080, 3050, 2330), -70, "Document", (3250, 1930), at(37, "document.")),
            ((870, 2270, 560, 2085), -60, "", (0, 0), at(37, "closes")))
    for i, (a, bend, lab, lxy, t) in enumerate(loop):
        decor.append(dict(mark(f"loop-{i}", arrow_d(*a, head=56, bend=bend), t, sw=14, dur=0.7, snd=i in (0, 4)), z=9))
        if lab:
            decor.append(dict(txt(f"loop-l{i}", lab, *lxy, t + 0.2, 88, font="marker"), z=9))
    P += [txt("recap-1", "1 · critique it", 1790, 920, at(38, "Critique it."), 36, font="marker"),
          txt("recap-2", "2 · right specialist", 1790, 980, at(38, "right specialist."), 36, font="marker"),
          txt("recap-3", "3 · write it down", 1790, 1040, at(38, "write the fix"), 36, font="marker"),
          note("comments", 1820, 1150, at(39, "comments."), 210, rot=-5, paper="mint", headline="comments ↓", snd=True)]
    # 订阅句（P16）：小炸按订阅，旁边一张小贴纸
    ST["triage"].append(note("sub", 1960, 790, at(16, "one click."), 170, rot=4, paper="mint", headline="subscribe", body="one click", to=p_end(16) + 3))

    # ======== 小炸站位、走路与镜头 ========
    Z1, Z1r, Z2a, Z2c, Z12, ZB, Z2d = (1800, 1660), (3250, 1660), (1480, 920), (1470, 1310), (1800, 1110), (2050, 1540), (1860, 1150)
    Z3a, Z3b, Z4, Z5, Z6 = (3330, 850), (4300, 860), (4450, 1870), (3020, 2590), (1480, 2260)
    F1, F1z, F1r, F1h = (2400, 1330, 1.2), (2480, 1310, 1.28), (2680, 1330, 1.2), (2700, 1290, 1.25)
    F2a, F2c, FB0, FB2, F2d = (900, 640, 1.2), (900, 960, 1.2), (1480, 823, 1.12), (2150, 1170, 0.95), (1250, 840, 1.08)
    F3a, F3b, F4, F5, F6, PAN = (2700, 450, 1.2), (3900, 450, 1.2), (4000, 1450, 1.2), (2550, 2200, 1.2), (950, 1880, 1.2), (2400, 1350, 0.4)
    PANL = (2400, 1530, 0.36)  # 闭环那几句：两行字幕胶带高到 878 px，全景再拉远、往下取景，装订台整体落到胶带上方
    t_so_end, t_fix_end = t_so + 0.9, t_fixing + 0.9
    # (走路起, 走路止, 小炸落点, 镜头落点, 镜头起, 镜头止)；镜头 None = 不动
    walks = [(t_so, t_so_end, (2000, 1660), (2470, 1310, 1.22), t_so - 0.1, t_so + 0.8),
             (t_fixing, t_fix_end, Z1, F1, t_fixing, t_fixing + 0.9),
             (t3 + 0.7, t3 + 1.6, (2000, 1630), F1, None, None),  # 便签收起后往右挪一步：P03 推近 F1z 时不碰左边
             (t4 - 1.0, t4 + 0.3, (1752, 1510), (1800, 1250, 1.25), None, None),  # ①→② 先横后竖：病人页从右边出画，不从字幕带底下扫过
             (t4 + 0.55, t4 + 2.4, Z2a, F2a, None, None),
             (p_end(10) + 0.1, p_start(11) + 0.9, Z2c, F2c, p_end(10) + 0.2, p_start(11) + 1.2),
             (p_end(11) + 0.1, p_start(12) + 0.7, Z12, FB0, p_end(11) + 0.2, p_start(12) + 1.1),
             (PAUSES[3] + 0.15, PAUSES[3] + 2.45, ZB, FB2, None, None),
             (PAUSES[7] + 0.15, PAUSES[7] + 2.45, Z2d, F2d, None, None),  # P13 末留白里走：1 秒内横扫 900 px 太急
             (PAUSES[0] + 0.15, PAUSES[0] + 2.45, Z3a, F3a, None, None),  # 留白里换场：没字幕
             (PAUSES[1] + 0.15, PAUSES[1] + 2.45, Z1r, F1r, None, None),
             (PAUSES[2] + 0.15, PAUSES[2] + 2.45, Z3a, F3a, None, None),
             (p_start(23) - 0.2, p_start(23) + 3.0, Z3b, F3b, p_start(23) - 0.1, p_start(23) + 3.3),
             (p_start(24) - 0.5, p_start(24) + 2.8, Z4, F4, p_start(24) - 0.4, p_start(24) + 3.1),
             (t_fly, t_fly + 3.6, Z1r, F1r, t_fly + 0.1, t_fly + 3.9),
             (p_start(28) - 0.2, p_start(28) + 2.6, Z5, F5, p_start(28) - 0.1, p_start(28) + 2.9),
             (PAUSES[4] + 0.15, PAUSES[4] + 3.35, Z6, F6, None, None),
             (PAUSES[5] + 0.15, PAUSES[5] + 3.15, Z1, PANL, None, None)]
    pushes = [(t_off - 0.75, t_off + 0.1, (2440, 1310, 1.22), "point"), (at(3, "closer,") - 0.3, at(3, "closer,") + 1.2, F1z, "point"),
              (at(20, "typeset.") - 0.3, at(20, "typeset.") + 1.3, F1h, "point"),
              (PAUSES[6] + 0.15, PAUSES[6] + 3.15, F1, "present")]
    # 接上 13.635 秒结束语后的总长取整帧再进到毫秒（底座按帧向下取整、检查按四舍五入，两边帧数要一致）
    t_pull = math.ceil((math.ceil((t_end + 0.4 + 3.0 + 13.635) * 60) / 60 - 13.635) * 1000) / 1000 - 3.0
    zpath = [(0, *Z1)]
    cam = [(0, *F1)]
    moves = sorted([(w[0], w[1], w[3]) for w in walks] + [(p[0], p[1], p[2]) for p in pushes] + [(t_pull, t_pull + 2.6, PAN)])
    for t0, t1, f in moves:
        cam.append((t0, *cam[-1][1:]))
        cam.append((t1, *f))
    dur = round(t_pull + 3.2, 3)
    for w in walks:
        zpath += [(w[0], *zpath[-1][1:3]), (w[1], *w[2], "cubic")]  # 和镜头同起止、同缓动：走路时小炸在画面里的位置不漂
    zpath.append((dur, *zpath[-1][1:3]))


    # 小炸动作：走路 > 推镜头的 point/present > 画面事件旁的手势；空隙说话
    fixed = [(w[0], w[1], "walk", "right" if w[2][0] >= zp[1] else "left")
             for w, zp in zip(walks, [next(z for z in reversed(zpath) if z[0] <= w[0]) for w in walks])]
    fixed += [(p[0], p[0] + 1.25, p[3], "right") for p in pushes]
    fixed += [(at(16, "Most"), p_end(16), "press_subscribe", "right"), (t_pull, t_pull + 2.6, "wave", "right")]
    fixed.sort()
    busy = lambda t, d: any(a[0] - 0.2 < t + d and t < a[1] + 0.1 for a in fixed)  # noqa: E731
    cyc = ["point", "nod", "present", "think", "slap", "point", "shrug", "present", "nod", "surprise", "think", "cheer"]
    beats, last, k = [], -9, 0
    for t, _ in sorted(EVENTS):
        t0 = t - 0.35
        if t0 - last >= 2.2 and t0 > 0.2 and not busy(t0, 1.25):
            beats.append((t0, t0 + 1.2, cyc[k % len(cyc)], "left" if k % 3 == 2 else "right"))
            last, k = t0, k + 1
    acts, cur, fk = [], 0.0, 0
    fill = ["nod", "think", "present", "shrug", "nod", "comment", "think", "point", "cheer", "slap"]
    for s, e, a, f in sorted(fixed + beats):
        s = max(s, cur)
        while s - cur > 2.4:  # 空档里说一会儿、比一个小手势，不让画面干等
            acts += [(cur, cur + 1.0, "talk", f), (cur + 1.0, cur + 2.2, fill[fk % len(fill)], "left" if fk % 4 == 3 else "right")]
            cur, fk = cur + 2.2, fk + 1
        if s > cur + 0.15:
            acts.append((cur, s, "talk", f))
        elif s > cur:
            s = cur
        if e > s + 0.15:
            acts.append((s, e, a, f))
            cur = e
    if dur > cur + 0.15:
        acts.append((cur, dur, "talk", "right"))
    acts = [a for a in acts if a[1] > a[0] + 0.1]
    camera = {"keys": []}
    for t, x, y, s_ in cam:
        if camera["keys"] and t <= camera["keys"][-1]["t"] + 0.001:
            camera["keys"][-1].update(x=x, y=y, scale=s_)
            continue
        camera["keys"].append(dict(t=round(t, 3), x=x, y=y, scale=s_, **({"ease": "cubic"} if camera["keys"] else {})))

    # 音效：配在标了 snd 的画面事件上，轮换、相隔 ≥ 1 秒、同文件 60 秒内 ≤ 2 次
    files = ["book-place-2", "card-shove-1", "book-flip-1", "card-place-2", "ui-click-3", "card-place-3", "book-place-1",
             "soft-thud-1", "card-place-4", "ui-click-4", "drop-3", "ui-click-2", "maximize-2", "ui-click-5"]
    sfx, used, fi = [], [], 0
    for t, snd in sorted(EVENTS):
        if not snd or (sfx and t - sfx[-1]["at"] < 3.0):
            continue
        for _ in range(len(files)):
            f = files[fi % len(files)]
            fi += 1
            if sum(1 for u, tt in used if u == f and t - tt < 60) < 2 and (not used or used[-1][0] != f):
                break
        used.append((f, t))
        sfx.append(dict(src=f"sfx/kenney/{f}.wav", at=round(max(0, t - 0.06), 3), volume=0.065))
    # 留白换场铺风声；片尾拉远铺声（同第七期 post_route）：口播结束到结束语之间不冷场
    sfx = [x for x in sfx if all(not (q - 1.0 < x["at"] < q + 3.6) for q in PAUSES)]
    sfx += [dict(src="sfx/made/zoom-air.wav", at=round(q + 0.1, 3), volume=0.12) for q in PAUSES]
    sfx += [dict(src="sfx/kenney/card-shove-1.wav", at=round(q + 1.6, 3), volume=0.09) for q in PAUSES]
    sfx += [dict(src="sfx/made/zoom-air.wav", at=round(q + _plen[i] - 1.3, 3), volume=0.08) for i, q in zip(_brk[4:7], PAUSES[4:7])]  # 3.4–3.6 秒长留白后半段再铺一声风，不冷场（−40 dBFS 下 ≤ 0.8 秒）
    sfx = sorted(sfx, key=lambda x: x["at"])
    sfx = [x for x in sfx if x["at"] < t_pull - 1.0] + [
        dict(src="sfx/made/zoom-air.wav", at=round(t_pull, 3), volume=0.06),
        dict(src="sfx/kenney/card-shove-1.wav", at=round(t_pull + 1.0, 3), volume=0.09),
        dict(src="sfx/kenney/soft-thud-1.wav", at=round(t_pull + 2.3, 3), volume=0.09)]

    region = dict(triage=(140, 120, 1900, 1360, "② 分诊台：critique"), patient=(1600, 860, 3300, 1760, "① 病人：Nightwatch"),
                  wing=(1900, 40, 4760, 920, "③ 专科走廊"), fitting=(3350, 950, 4760, 2050, "④ 选样台：live"),
                  bindery=(1650, 1720, 3600, 2680, "⑤ 装订台：document"), principles=(120, 1320, 1640, 2660, "⑥ 原则卡"))
    stations = [station(k, region[k][4], *region[k][:4], ST[k]) for k in ("triage", "patient", "wing", "fitting", "bindery", "principles")]
    layout = dict(version=1, canvas=dict(width=4800, height=2700, color="paper",
                                         paper=dict(src="reference/v11/assets/paper/lab-notes-canvas.png", tile=dict(width=3192, height=1800))),
                  decor=[dict(id="marks", z=8, elements=decor)], stations=stations)
    route = dict(version=1, duration=dur, frame=dict(width=1920, height=1080), camera=camera,
                 zig=zig(zpath, [(round(s, 3), round(e, 3), a, f) for s, e, a, f in acts]), audio=[dict(a, src=VOICE) for a in AUDIO], sfx=sfx)
    out = EP / "data-pre"
    out.mkdir(parents=True, exist_ok=True)
    (out / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1))
    (out / "route.json").write_text(json.dumps(route, ensure_ascii=False, indent=1))
    (out / "words.json").write_text(json.dumps(display_words(), ensure_ascii=False))
    keys = {"01-frame0": 0.0, "02-p02-signs": t_signs[2] + 1.4, "03-p05-terminal": at(5, "enter.") + 1.0, "04-p13-chart": b0 + 1.0,
            "05-p13-rings": t_two + 2.2, "06-p18-wing": at(18, "splits") + 1.5, "07-p26-fitting": t_keep + 1.0,
            "08-p30-bindery": at(30, "match") + 1.2, "09-p37-loop": at(37, "document.") + 1.0, "10-panorama": t_pull + 2.9}
    (EP / "storyboard/keyframes.json").write_text(json.dumps({k: round(v, 3) for k, v in keys.items()}, indent=1))
    print(json.dumps(dict(duration=dur, outroAt=round(t_pull + 3.0, 3), events=len(EVENTS), sfx=len(sfx), actions=len(acts))))


if __name__ == "__main__":
    build()
