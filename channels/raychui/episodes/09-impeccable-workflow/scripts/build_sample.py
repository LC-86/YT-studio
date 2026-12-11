"""第九期定调小样数据：整片时间轴上的 A（P01–P02）+ B（P13）。写 sample/data/{layout,route,words}.json。
    python3 -I scripts/build_sample.py
读：《英文配音稿.txt》《逐词时间表.json》。坐标见《视觉设计稿.md》第 3 节和 storyboard/单元大纲.md 第 2 节。
时间全部跟词走（at(段, 词)）；镜头缩放 ≤ 1.32（R13）。复用 paperkit.scene 的 hand_d / arrow_d / ell / tape / zig。"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EP = HERE.parent
sys.path.insert(0, str(EP.parents[1] / "parts"))
from paperkit.scene import arrow_d, ell, tape, zig  # noqa: E402

A = "episodes/09-impeccable-workflow/sample/assets/"
VOICE = "episodes/09-impeccable-workflow/narration/voice-master.wav"
CORAL, HL, S = "#D97757", "#FFD23F", 0.9  # S：病人页显示倍数（1000 宽画成 900）
PAGE = (2260, 800)  # 病人页左上（画布）
CHART = (1250, 380)

# ---------- 词时间 ----------
paras = [p.split() for p in re.split(r"\n\s*\n", (EP / "英文配音稿.txt").read_text()) if p.strip()]
words = json.loads((EP / "逐词时间表.json").read_text())
flat = [w for s in words["sentences"] for l in s["lines"] for w in l]
assert len(flat) == sum(map(len, paras)), "逐词时间表和配音稿词数不符"
first = [sum(map(len, paras[:i])) for i in range(len(paras))]


def at(p, word, occ=1, end=False):
    idx = [i for i, w in enumerate(paras[p - 1]) if w.strip(".,:;!?\"'").lower() == word.lower()]
    w = flat[first[p - 1] + idx[occ - 1]]
    return w["end"] if end else w["start"]


def p_start(p):
    return flat[first[p - 1]]["start"]


def p_end(p):
    return flat[first[p - 1] + len(paras[p - 1]) - 1]["end"]


def K(*kv, ease="cubic"):
    return {"keys": [dict(t=round(t, 3), v=v, **({"ease": ease} if i else {})) for i, (t, v) in enumerate(kv)]}


def spring(t, a=0.6, b=1):
    return {"spring": {"start": round(t, 3), "damping": 12, "stiffness": 220, "mass": 0.45}, "from": a, "to": b}


def pic(id_, name, x, y, w, shade=True, **kw):
    """贴件 = 自带投影的 *-shadow.png（paperkit.shadow：四周各 24 显示像素）。"""
    if not shade:
        return dict(type="image", id=id_, src=A + name + ".png", x=x, y=y, width=w, **kw)
    k = w / {"page-kraft": 1050, "chart-kraft": 510}.get(name, w)
    return dict(type="image", id=id_, src=A + name + "-shadow.png", x=round(x - 24 * k, 2), y=round(y - 24 * k, 2),
                width=round(w + 48 * k, 2), **kw)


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


def path(id_, d, color=CORAL, sw=5, draw=None, op=1, **kw):
    pth = dict(d=d, stroke=color, strokeWidth=sw, linecap="round", linejoin="round", opacity=op)
    if draw:
        pth["draw"] = draw
    v = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", d)]  # 外框只包住这条线（字幕遮挡检查按外框算）
    x0, y0, x1, y1 = min(v[0::2]) - sw - 6, min(v[1::2]) - sw - 6, max(v[0::2]) + sw + 6, max(v[1::2]) + sw + 6
    return dict(type="path", id=id_, x=round(x0, 1), y=round(y0, 1), width=round(x1 - x0, 1), height=round(y1 - y0, 1),
                viewBox=f"{x0:.1f} {y0:.1f} {x1 - x0:.1f} {y1 - y0:.1f}", paths=[pth], **kw)


def station(id_, title, x0, y0, x1, y1, els):
    for e in els:  # 元素按画布坐标写，这里换成相对站点
        e["x"] = round(e["x"] - x0, 2)
        e["y"] = round(e["y"] - y0, 2)
    return dict(id=id_, title=title, region=dict(x=x0, y=y0, width=x1 - x0, height=y1 - y0), elements=els)


def build():
    # 关键时刻
    t_off, t_clean, t_pop, t_worse = at(1, "off"), at(1, "cleaner"), at(1, "pop"), at(1, "worse")
    t_sweep = at(2, "process")
    t_signs = [at(2, "First"), at(2, "Second"), at(2, "Third")]
    a_end = round(p_end(2) + 0.45, 3)
    b0, t_one, t_two, t_each = p_start(13), at(13, "one"), at(13, "two"), at(13, "Each")
    t_many = at(13, "many")
    b_end = round(p_end(13) + 0.5, 3)
    dur = round(flat[-1]["end"] + 3.0, 3)  # 末 3 秒：全景示意（小炸引出后拉）

    # ---------- ① 病人页 ----------
    t_works, t_broken, t_so, t_fixing, t_creep = at(1, "works"), at(1, "broken"), at(1, "So"), at(2, "Fixing"), at(2, "creep")
    t_find, t_lockw = at(2, "find"), at(2, "lock")
    tilt = K((0, 0), (t_clean, 0), (t_clean + 0.5, 1.6), (t_pop + 0.5, 3.0), (t_worse + 0.3, 4.2), (t_sweep, 4.2), (t_sweep + 0.6, 0))
    notes, t_notes_off = [], p_start(4) + 0.6  # 「Stage one」时便签收进页底退场
    for i, (txt, t, xy, rot) in enumerate((("make it cleaner", t_clean, (80, 90), -6), ("make it pop!", t_pop, (430, 230), 5),
                                            ("…and more?", t_worse, (700, 60), -3))):
        notes.append(dict(type="part", part="sticky-note", id=f"note-{i + 1}", x=xy[0], y=xy[1], z=5,
                          show=[{"from": round(t - 0.02, 3), "to": round(t_notes_off, 3)}], rotate=rot,
                          opacity=spring(t, 0, 1), scale=spring(t, 1.25, 1),
                          translateX=K((t_sweep, 0), (t_sweep + 0.7, -250 - xy[0] + i * 30)),
                          translateY=K((t_sweep, 0), (t_sweep + 0.7, 420 - xy[1] + i * 10), (t_notes_off - 0.5, 420 - xy[1] + i * 10), (t_notes_off, 900 - xy[1])),
                          style={"transformOrigin": "50% 50%"},
                          params=dict(paper="yellow", width=210, headline=txt)))
    local = lambda id_, d, t, dur=0.45, w=7: dict(path(id_, d, CORAL, w, K((t, 0), (t + dur, 1))), z=4)  # noqa: E731  页内坐标
    qmark = lambda x, y: f"M{x - 16} {y - 18} C {x - 16} {y - 46}, {x + 20} {y - 46}, {x + 20} {y - 20} C {x + 20} {y - 4}, {x} {y - 2}, {x} {y + 14} M{x} {y + 30} L{x + 1} {y + 33}"  # noqa: E731
    check = lambda x, y: f"M{x} {y} L{x + 14} {y + 16} L{x + 40} {y - 22}"  # noqa: E731
    fade = K((t_sweep, 1), (t_sweep + 0.4, 0))
    marks = [dict(local("ok-1", check(232, 262), t_works), opacity=fade), dict(local("ok-2", check(840, 330), t_broken), opacity=fade),
             *[dict(local(f"q{i}", qmark(x, y), t_off + 0.15 * i, 0.35, 6), opacity=K((t_clean - 0.3, 1), (t_clean, 0)))
               for i, (x, y) in enumerate(((420, 120), (600, 300), (860, 440)))]]
    page_grp = dict(type="group", id="patient-page", x=PAGE[0], y=PAGE[1], width=900, height=540, rotate=tilt,
                    style={"transformOrigin": "50% 60%"},
                    children=[pic("page-skel", "page-skel", 0, 0, 900),
                              pic("page-full", "page-full", 0, 0, 900, shade=False, wipe=K((0.3, 0), (1.2, 1), ease="linear")),
                              *marks, *notes])
    t4 = p_start(4)  # 「Stage one」：三块牌缩成页顶的小标签，给 U1 的连线让路（小炸 point 触发）
    signs = []
    for i, (n, t) in enumerate(zip(("find", "fix", "lock"), t_signs)):
        y = 830 + 120 * i
        g = dict(type="group", id=f"sign-{n}", x=1955, y=y, width=300, height=96, rotate=[-2, 1.5, -1][i],
                 show=[{"from": round(t - 0.02, 3)}], style={"transformOrigin": "0% 0%"},
                 translateX=K((t4, 0), (t4 + 0.7, 2300 + 175 * i - 1955)), scale=K((t4, 1), (t4 + 0.7, 0.5)),
                 children=[pic(f"sign-{n}-img", f"sign-{n}", 0, 0, 300), tape(-28, 18, 70, -40)])
        if n == "fix":
            g.update(wipe=K((t, 0), (t + 0.5, 1), ease="linear"), translateY=K((t4, 0), (t4 + 0.7, 700 - y)))
        else:
            g.update(translateY=K((t, -60), (t + 0.45, 0), (t4, 0), (t4 + 0.7, 700 - y)), opacity=K((t, 0), (t + 0.25, 1)))
        signs.append(g)
    unders = [dict(path(f"under-{n}", f"M{1985} {y} L{2150} {y + 3}", CORAL, 5, K((t, 0), (t + 0.4, 1))), opacity=K((t4 - 0.1, 1), (t4 + 0.3, 0)))
              for n, y, t in (("find", 906, t_find), ("lock", 1146, t_lockw))]
    patient = station("patient", "① 病人：Nightwatch 初版", 1600, 700, 3300, 1700, [
        pic("page-kraft", "page-kraft", PAGE[0] - 22, PAGE[1] - 20, 930),
        page_grp,
        dict(type="group", id="wristband", x=2830, y=1275, width=225, height=58, rotate=-4, z=6,
             translateX=K((0.5, 160), (1.1, 0)), opacity=K((0.5, 0), (0.8, 1)),
             children=[pic("wristband-img", "wristband", 0, 0, 225), tape(150, -14, 60, 24)]),
        *signs, *unders])

    # ---------- ② 分诊台（P05–P12 已显现；小样只用到 B 段） ----------
    shown = lambda p: [{"from": round(p_start(p), 3)}]  # noqa: E731
    rx = lambda i: CHART[1] + 120 + i * 120 + 56  # noqa: E731  处方签上沿（画布 y）
    triage = station("triage", "② 分诊台：critique", 160, 140, 1740, 1140, [
        dict(pic("terminal", "terminal", 240, 250, 600), show=shown(5)),
        dict(pic("badge-director", "badge-director", 880, 240, 230), rotate=-2, show=shown(7)),
        dict(pic("badge-scanner", "badge-scanner", 900, 440, 230), rotate=2, show=shown(11)),
        dict(pic("heur-src", "heur-src", 240, 590, 300), rotate=-1, show=shown(8)),
        dict(pic("heur-1", "heur-1", 250, 700, 250), rotate=1.5, show=shown(9)),
        dict(pic("heur-2", "heur-2", 560, 690, 250), rotate=-2, show=shown(9)),
        dict(pic("heur-3", "heur-3", 420, 810, 250), rotate=1, show=shown(9)),
        dict(pic("blacklist", "blacklist", 890, 650, 220), rotate=-1.5, show=shown(11)),
        dict(pic("chart-kraft", "chart-kraft", CHART[0] - 20, CHART[1] - 24, 510), rotate=1.5, show=shown(12)),
        dict(pic("chart", "chart", CHART[0], CHART[1], 470), show=shown(12), scale=K((b0 + 0.1, 1), (b0 + 0.6, 1.05)),
             style={"transformOrigin": "40% 50%"}),
        dict(tape(CHART[0] + 380, CHART[1] - 10, 80, 30), show=shown(12))])

    # ---------- B：清单落到病人（P13） ----------
    cta = (PAGE[0] + S * 150, PAGE[1] + S * 275)
    price = (PAGE[0] + S * 427, PAGE[1] + S * 470)
    decor = [
        dict(path("hl-p1", f"M1398 {rx(1) + 22} L1640 {rx(1) + 22}", HL, 30, op=0.5), wipe=K((t_one + 0.2, 0), (t_one + 0.6, 1), ease="linear")),
        path("line-p1", dashed((1690, rx(1) + 20), (1850, 640), (2150, 980), (cta[0] - 95, cta[1])), CORAL, 5,
             K((t_one + 0.5, 0), (t_one + 1.3, 1))),
        path("ring-p1", ell(cta[0], cta[1] + 4, 122, 34, seed=3), CORAL, 5, K((t_one + 1.3, 0), (t_one + 1.8, 1))),
        dict(path("hl-p2", f"M1398 {rx(2) + 22} L1640 {rx(2) + 22}", HL, 30, op=0.5), wipe=K((t_two + 0.2, 0), (t_two + 0.6, 1), ease="linear")),
        dict(type="part", part="sticky-note", id="tag-6plans", x=2075, y=1160, rotate=-4, show=[{"from": round(t_many, 3)}],
             translateX=K((t_many, 160), (t_many + 0.5, 0)), opacity=K((t_many, 0), (t_many + 0.2, 1)),
             params=dict(paper="kraft", width=170, headline="6 plans?!")),
        dict(type="part", part="sticky-note", id="note-next", x=1540, y=1030, rotate=5, z=3, show=[{"from": round(t_each, 3)}],
             opacity=spring(t_each, 0, 1), scale=spring(t_each, 1.3, 1), style={"transformOrigin": "50% 50%"},
             params=dict(paper="yellow", width=200, headline="copy · paste · run")),
        path("line-p2", dashed((1690, rx(2) + 20), (1720, 1300), (2100, 1300), (price[0] - 255, price[1] + 4)), CORAL, 5,
             K((t_two + 0.5, 0), (t_two + 1.3, 1))),
        path("ring-p2", ell(price[0], price[1], 268, 40, seed=4), CORAL, 5, K((t_two + 1.3, 0), (t_two + 1.9, 1))),
        path("under-rx", f"M1400 {rx(1) + 44} L1630 {rx(1) + 46} M1400 {rx(2) + 44} L1630 {rx(2) + 46}", CORAL, 4,
             K((t_each, 0), (t_each + 0.6, 1))),
    ]
    # ③–⑥ 定调前只有占位（单元级大纲），片尾全景示意帧用；U4 的珊瑚闭环箭头是内容（R7：制作路线不进画面）
    later = [station(f"s{k}", name, x0, y0, x1, y1, [dict(type="placeholder", id=f"ph-{k}", x=x0 + 30, y=y0 + 30, width=x1 - x0 - 60,
                                                          height=y1 - y0 - 60, label=name, note=note, color=col, show=shown(p))])
             for k, name, (x0, y0, x1, y1), note, col, p in (
                 (3, "③ SPECIALIST WING", (1900, 140, 4640, 860), "distill · typeset · layout · quieter · bolder · clarify · harden", "#2F6B4F", 17),
                 (4, "④ FITTING TABLE · live", (3300, 1000, 4640, 2000), "three pricing prototypes, pick one", "#3E7D5A", 24),
                 (5, "⑤ BINDERY · document", (1700, 1920, 4200, 2560), "DESIGN.md handbook · FAQ page relapse → fixed", "#3B5BA5", 27),
                 (6, "⑥ PRINCIPLES", (160, 1100, 1560, 2560), "principles card · loop starts here", "#D97757", 34))]
    t_loop = p_start(37)
    loop = [path(f"loop-{i}", arrow_d(*a, head=40, bend=b), CORAL, 9, K((t_loop + 1.2 * i, 0), (t_loop + 1.2 * i + 1, 1)))
            for i, (a, b) in enumerate((((700, 1120, 900, 980), -60), ((1720, 500, 1890, 500), -40), ((4000, 880, 4000, 990), -40),
                                        ((3400, 2010, 3200, 2110), -60), ((1680, 2300, 1580, 2300), -40)))]
    decor.extend(loop)
    layout = dict(version=1, canvas=dict(width=4800, height=2700, color="paper",
                                         paper=dict(src="reference/v11/assets/paper/lab-notes-canvas.png", tile=dict(width=3192, height=1800))),
                  decor=[dict(id="b-marks", z=8, elements=decor)], stations=[triage, patient, *later])

    # ---------- 镜头（每次移动由小炸的动作引出）与小炸 ----------
    cam = [(0, 2400, 1200, 1.2), (t_off - 0.75, 2400, 1200, 1.2), (t_off + 0.1, 2440, 1180, 1.22),  # 指 → 推近
           (t_so - 0.1, 2440, 1180, 1.22), (t_so + 0.8, 2470, 1180, 1.22),  # 走 → 跟
           (t_fixing, 2470, 1180, 1.22), (t_fixing + 0.9, 2400, 1200, 1.2),  # 退开 → 拉远
           (t_signs[0] - 0.1, 2400, 1200, 1.2), (t_signs[0] + 0.7, 2400, 1165, 1.2),  # 指 FIND
           (t_signs[2] - 0.1, 2400, 1165, 1.2), (t_signs[2] + 0.7, 2400, 1200, 1.2),  # 指 LOCK
           (a_end + 2, 2400, 1200, 1.2),
           (b0 - 6, 2400, 1200, 1.2), (b0 - 0.6, 1480, 780, 1.2), (b0 - 0.2, 1480, 780, 1.2), (b0 + 1.4, 1480, 780, 1.32),
           (t_one - 0.1, 1480, 780, 1.32), (t_one + 1.6, 1950, 920, 1.2), (t_two - 0.1, 1950, 920, 1.2),
           (t_two + 1.5, 2150, 1010, 1.2), (dur - 3, 2150, 1010, 1.2), (dur - 1, 2400, 1350, 0.4), (dur, 2400, 1350, 0.4)]
    camera = {"keys": [dict(t=round(t, 3), x=x, y=y, scale=s, **({"ease": "cubic"} if i else {})) for i, (t, x, y, s) in enumerate(cam)]}
    zpath = [(0, 1800, 1530), (t_so, 1800, 1530), (t_so + 0.9, 1900, 1530, "linear"), (t_fixing, 1900, 1530),
             (t_fixing + 0.9, 1800, 1530, "linear"), (b0 - 6.4, 1800, 1530), (b0 - 0.8, 1840, 1120, "linear"), (dur, 1840, 1120)]
    acts, cur = [], 0.0

    def act(end, name, facing="right"):
        nonlocal cur
        if end <= cur + 0.15:  # 两个词挨得太近：上一个动作直接接下一个
            return
        acts.append((round(cur, 3), round(end, 3), name, facing))
        cur = round(end, 3)

    beats = [(0, "think"), (t_works - 0.25, "nod"), (t_broken - 0.2, "present"), (t_off - 0.8, "point"), (at(1, "can't") - 0.2, "shrug"),
             (t_so, "walk"), (t_clean - 0.3, "slap"), (t_pop - 0.3, "slap"), (t_worse - 0.4, "oops"), (at(2, "not") - 0.2, "point"),
             (t_sweep - 0.3, "slap"), (t_fixing, "walk"), (at(2, "three") - 0.3, "present"), (t_signs[0] - 0.1, "point"),
             (t_signs[1] - 0.1, "present"), (t_signs[2] - 0.1, "point"), (t_creep - 0.4, "nod")]
    for (t, name), nxt in zip(beats, [b[0] for b in beats[1:]] + [a_end]):
        if t > cur + 0.15:
            act(t, "talk")
        act(min(nxt, t + (0.9 if name == "walk" else 1.25)), name, "left" if (name == "walk" and t == t_fixing) else "right")
    act(b0 - 6.4, "talk"); act(b0 - 0.8, "walk", "right"); act(b0 + 1.2, "present", "left"); act(t_one - 0.1, "talk", "left")
    act(t_two - 0.1, "point", "right"); act(t_many - 0.2, "point", "right"); act(t_each - 0.3, "surprise", "right")
    act(t_each + 0.9, "slap", "left"); act(dur - 3, "talk", "left"); act(dur, "present", "right")
    route = dict(version=1, duration=dur, frame=dict(width=1920, height=1080), camera=camera,
                 zig=zig(zpath, acts), audio=[dict(src=VOICE)],
                 sfx=[dict(src="sfx/kenney/book-place-2.wav", at=round(0.3 - 0.082, 3), volume=0.075),
                      dict(src="sfx/kenney/card-shove-1.wav", at=round(t_sweep - 0.12, 3), volume=0.06),
                      dict(src="sfx/kenney/book-flip-1.wav", at=round(t_signs[0] - 0.518, 3), volume=0.06),
                      dict(src="sfx/kenney/book-place-1.wav", at=round(t_one + 1.3 - 0.067, 3), volume=0.075)])
    out = EP / "sample/data"
    out.mkdir(parents=True, exist_ok=True)
    (out / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1))
    (out / "route.json").write_text(json.dumps(route, ensure_ascii=False, indent=1))
    (out / "words.json").write_text(json.dumps(words, ensure_ascii=False))
    cuts = dict(a=[0, a_end], b=[round(b0 - 0.35, 3), b_end])
    keys = {"00-frame0": 0.0, "01-p01-notes-tilted": t_worse + 0.9, "02-p02-sweep": t_sweep + 0.6, "03-p02-signs": t_signs[2] + 1.4,
            "04-p13-chart": b0 + 1.6, "05-p13-p1-ring": t_one + 2.1, "06-p13-p2-ring": t_two + 2.2, "07-panorama-loop": dur - 0.1}
    cuts["keyframes"] = {k: round(v, 3) for k, v in keys.items()}
    (EP / "sample/cuts.json").write_text(json.dumps(cuts, indent=1))
    print(json.dumps(dict(duration=dur, **cuts)))


if __name__ == "__main__":
    build()
