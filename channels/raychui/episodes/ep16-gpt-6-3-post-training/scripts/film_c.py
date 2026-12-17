"""P20–P32：机器前的 YOUR AGENT 和飞轮 → 分拣两盘 → 旧日志抽屉 → 客服小助手的订单表 → 表格进机器。"""
from film_kit import *
from film_kit import _id
from film_a import ILL, house, lampdot, movie
from machine_kit import scene3d

MB = next(d for d in bs.decor if d["id"] == "machine_back")["elements"][0]


def part(pid, n=0):
    return [e for e in MB["children"] if e["id"].rsplit("-", 2)[0] == pid][n]


def mkeys(pid, field, pts, n=0):
    """机器零件接着往后排关键帧；None 表示沿用上一个值。"""
    e = part(pid, n)
    old = e.get(field, dict(opacity=1.0).get(field, 0.0))
    ks = list(old["keys"]) if isinstance(old, dict) else [dict(t=0.0, v=old, ease="linear")]
    for t, v in pts:
        assert t > ks[-1]["t"] - 1e-6, (pid, field, t, ks[-1])
        ks.append(dict(t=round(max(t, ks[-1]["t"] + .001), 3), v=ks[-1]["v"] if v is None else v, ease="linear"))
    e[field] = dict(keys=ks)


def msrc(pid, pts, n=0, kind="lamp"):
    e = part(pid, n)
    st = e["src"]["steps"]
    st += [dict(t=round(t, 3), v=A[f"{kind}_{c}"]["src"]) for t, c in pts if t > st[-1]["t"]]


def lamp(i, *pts):
    """第 i 关的灯（0 RUNS / 1 MATCHES / 2 NO CHEATING）。"""
    msrc("lamp_off", pts, i)


def dome(*pts):
    msrc("dome_off", pts, 0, "dome")


def needle(*pts):
    mkeys("m_needle", "rotate", pts)


def waver(a, b, amp=18):
    return [(a + i * .2, (amp if i % 2 else -amp)) for i in range(int((b - a) / .2))]


def press(t):
    """手按红钮：按下、弹起，滚筒跟着转。"""
    e = part("button_up")
    e["src"]["steps"] += [dict(t=round(t, 3), v=A["button_down"]["src"]), dict(t=round(t + .28, 3), v=A["button_up"]["src"])]


def rollers(wins):
    for g in MB["children"]:
        if g["id"].startswith("roll2") or g["id"].startswith("roll6"):
            ch = g["children"][0]
            ks = ch["translateY"]["keys"]
            t, v = ks[-1]["t"], ks[-1]["v"]
            for a, b, sgn in wins:
                q = a
                while q < b:
                    ks += [dict(t=round(q + .0005, 4), v=0 if sgn > 0 else -60, ease="linear"), dict(t=round(q + .315, 4), v=-60 if sgn > 0 else 0, ease="linear")]
                    q += .316


def mshake(wins):
    import random
    r = random.Random(3)
    for f, k in (("translateX", 1), ("translateY", .6)):
        ks = MB[f]["keys"]
        for a, b, amp in wins:
            ks.append(dict(t=round(a, 4), v=0, ease="linear"))
            n = int((b - a) / .034)
            ks += [dict(t=round(a + (b - a) * i / n, 4), v=round((1 if i % 2 else -1) * amp * k * r.uniform(.6, 1), 2), ease="linear") for i in range(1, n)]
            ks.append(dict(t=round(b, 4), v=0, ease="linear"))


def feed(name, t, *pts, hit=None):
    """竖槽里落一张卷子：pts 是 (秒, y)，y=-262 在口外、60 停在第一关、222 停在第二关、470 出底。"""
    ch = next(e for e in MB["children"] if e["id"].startswith("channel"))
    a = A[name]
    ch["children"].insert(0, dict(type="image", id=_id("in-" + name), src=a["src"], x=9, y=K(*pts), width=a["w"], height=a["h"], show=[{"from": round(t, 3), "to": round(pts[-1][0] + .05, 3)}]))


def beam(gate, c, a, b):
    ch = next(e for e in MB["children"] if e["id"].startswith("channel"))
    y = (58, 181, 323)[gate]
    n = A[f"beam_{c}"]
    wob = [(a + i * .16, (0 if i % 2 else 26)) for i in range(int((b - a) / .16) + 2)]
    ch["children"].append(dict(type="image", id=_id("beam"), src=n["src"], x=6, y=y + 78, width=n["w"], height=n["h"], translateY=K(*wob), show=[{"from": round(a, 3), "to": round(b, 3)}]))


def onmachine(name, x, y, t, how="slide", d=.3, **k):
    """贴在机器上的新零件：和机身一起抖。"""
    e = el(name, x, y, t, how, d, **k)
    MB["children"].append(e.done())
    return e


def mini_sheet(name, inner, seed=1, tone="#fffdf6", w_=270, h=230):
    lib.add(name, w_ + 20, h + 24, paper(10, 8, w_, h, inner, seed, tone, line=True))


def lines(x, y, ws, gap=26, color="#8d806c", hh=9):
    return "".join(f"<div class='a' style='left:{x}px;top:{y + i * gap}px;width:{q}px;height:{hh}px;border-radius:5px;background:{color}'></div>" for i, q in enumerate(ws))


def robot(name, w_=260, h=360, body=("#8fb3c4", "#6790a4"), extra="", eyes="normal", hat=""):
    """纸板机器人：客服、裁判、作弊的共用一副骨架。"""
    cx = w_ / 2
    ey = {"normal": "".join(f"<circle cx='{cx + d}' cy='128' r='15' fill='#fffdf6' stroke='{WARM}' stroke-width='6'/><circle cx='{cx + d + 3}' cy='130' r='6' fill='{WARM}'/>" for d in (-34, 34)),
          "sly": "".join(f"<path d='M{cx + d - 19} 118 L{cx + d + 19} {126 if d < 0 else 110}' stroke='{WARM}' stroke-width='8' stroke-linecap='round'/><circle cx='{cx + d}' cy='134' r='8' fill='{WARM}'/>" for d in (-34, 34))}[eyes]
    mouth = f"<path d='M{cx - 30} 166 Q{cx} {184 if eyes == 'normal' else 190} {cx + 34} {162 if eyes == 'normal' else 154}' fill='none' stroke='{WARM}' stroke-width='7' stroke-linecap='round'/>"
    arms = f"<path d='M{cx - 74} 246 Q{cx - 112} 268 {cx - 104} 306 M{cx + 74} 246 Q{cx + 112} 262 {cx + 108} 300' fill='none' stroke='{WARM}' stroke-width='13' stroke-linecap='round'/>"
    ant = f"<path d='M{cx} 76 V50' stroke='{WARM}' stroke-width='8'/><circle cx='{cx}' cy='42' r='13' fill='#FFD23F' stroke='{WARM}' stroke-width='6'/>" if not hat else ""
    lib.add(name, w_, h, f"<svg class='a' style='left:0;top:0' width='{w_}' height='{h}'>{arms}</svg>" + board(cx - 78, 208, 156, 130, body, seed=301, edge=9) + board(cx - 90, 76, 180, 126, ("#fbf4e4", "#e4d6b8"), seed=302, edge=8)
            + f"<svg class='a' style='left:0;top:0;overflow:visible' width='{w_}' height='{h}'>{ant}{ey}{mouth}{hat}</svg>" + extra)


def assets():
    W_ = lib.add
    # ---- P20–P22 机器前
    mini_sheet("ya_sheet", T(0, 12, "YOUR AGENT", 37, WARM, wid=270, align="center") + lines(26, 76, (190, 218, 160, 204, 130), 30), 311)
    W_("die", 130, 130, f"<div class='a' style='left:13px;top:13px;width:98px;height:98px;border-radius:20px;background:linear-gradient(150deg,#fffdf6,#e6dcc6);border:7px solid {WARM};box-shadow:5px 8px 6px rgba(40,28,14,.32)'></div>" + "".join(f"<div class='a' style='left:{62 + dx * 25 - 9}px;top:{62 + dy * 25 - 9}px;width:18px;height:18px;border-radius:50%;background:{RED}'></div>" for dx, dy in ((-1, -1), (1, 1), (0, 0), (-1, 1), (1, -1))))
    W_("die2", 130, 130, f"<div class='a' style='left:13px;top:13px;width:98px;height:98px;border-radius:20px;background:linear-gradient(150deg,#fffdf6,#e6dcc6);border:7px solid {WARM};box-shadow:5px 8px 6px rgba(40,28,14,.32)'></div>" + "".join(f"<div class='a' style='left:{62 + dx * 25 - 9}px;top:{62 + dy * 25 - 9}px;width:18px;height:18px;border-radius:50%;background:{WARM}'></div>" for dx, dy in ((-1, -1), (1, 1))))
    slip("pray", "prompt-and-pray", 56, cls="marker", seed=313, tone="#fff6cf")
    scrib("pray_s", "tweak a prompt, hope nothing broke", 42)
    slip("recipe_slip", "OpenAI's recipe?", 50, seed=314, icon=True, tp="sage")
    slip("oguide", "OpenAI evaluation guide", 46, 620, seed=315, icon=True, tp="kraft")
    for i, (t, cc) in enumerate((("Be helpful.", "#3c352c"), ("Be VERY helpful!!", RED), ("Pls don't break", "#2f5c78"), ("Be helpful??", RED))):
        mini_sheet(f"pc{i}", T(0, 12, "PROMPT", 46, wid=380, align="center") + f"<div class='a' style='left:24px;top:78px;width:332px;height:4px;background:#d98b7c'></div>" + T(0, 100, t, 43, cc, "kalam", 380, "center") + (lines(40, 172, (300,), 26) if i != 2 else ""), 324 + i, w_=380, h=206)
    for cc in ("off", "red", "green"):
        lampdot(f"big_{cc}", cc, 104)
    R = 222
    cxx = R + 20
    sect = ""
    for i, c in enumerate(("#f0c25a", "#8fc7ad", "#e89a7a")):
        a0, a1 = math.radians(-150 + i * 120), math.radians(-30 + i * 120)
        sect += f"<path d='M{cxx} {cxx} L{cxx + R * math.cos(a0):.0f} {cxx + R * math.sin(a0):.0f} A{R} {R} 0 0 1 {cxx + R * math.cos(a1):.0f} {cxx + R * math.sin(a1):.0f}Z' fill='{c}' stroke='{WARM}' stroke-width='7' stroke-linejoin='round'/>"
    W_("wheel", 2 * cxx, 2 * cxx, f"<svg width='{2 * cxx}' height='{2 * cxx}' style='filter:drop-shadow(6px 10px 8px rgba(40,28,14,.35))'><circle cx='{cxx}' cy='{cxx}' r='{R + 8}' fill='#b98a55' stroke='{WARM}' stroke-width='7'/>{sect}" + "".join(f"<circle cx='{cxx + (R - 2) * math.cos(a):.0f}' cy='{cxx + (R - 2) * math.sin(a):.0f}' r='8' fill='{WARM}'/>" for a in [j * math.pi / 6 for j in range(12)]) + f"<circle cx='{cxx}' cy='{cxx}' r='30' fill='#d0512f' stroke='{WARM}' stroke-width='7'/></svg>")
    for n, t in (("wA", "ANALYZE"), ("wM", "MEASURE"), ("wI", "IMPROVE")):
        W_(n, 220, 64, T(0, 8, t, 33, wid=220, align="center"))
    W_("stand", 300, 330, f"<svg width='300' height='330'><path d='M150 10 L40 316 M150 10 L260 316 M84 200 H216' fill='none' stroke='{WARM}' stroke-width='30' stroke-linecap='round'/><path d='M150 10 L40 316 M150 10 L260 316 M84 200 H216' fill='none' stroke='#b98a55' stroke-width='17' stroke-linecap='round'/></svg>")
    slip("once", "BEFORE LAUNCH<br>one check, then done", 44, seed=316, tp="sage")
    for i, t in enumerate(("PROMPT", "SETTINGS", "EDGE CASE")):
        wood(f"tg{i}", t, 290, 78, 44, seed=317 + i, tone=MINT)
        wood(f"tgn{i}", t + " ✱", 330, 78, 44, seed=320 + i, tone=("#f6dc86", "#ebc65a"))
    slip("sc22", "SCORE 7 / 10<br>model: same as before" + ILL, 44, 520, h=172, seed=323, tone="#e4eef3", tp="sage")
    # ---- P23–P25 两只盘
    for i in range(6):
        mini_sheet(f"rep{i}", T(16, 10, ("order ID", "run: ok", "JSON reply", "summary", "reply", "tone")[i], 36, WARM, "kalam") + lines(22, 68, ((150, 120), (130, 160), (170, 90), (160, 140), (120, 170), (150, 130))[i], 30), 331 + i, w_=230, h=140)
    word("askq", "CAN A MACHINE CHECK IT CLEANLY?", 58, hl=True)
    for n, t, tn in (("trayL", "CLEAR RULES", MINT), ("trayR", "NEEDS JUDGMENT", ("#f0c9a8", "#dba27a"))):
        W_(n, 640, 150, board(16, 20, 600, 100, tn, seed=341, edge=12, inner=T(0, 18, t, 54, wid=600, align="center")))
    slip("tip", "our tip, not OpenAI's rule", 42, seed=343, tone="#fff6cf")
    W_("pycard", 640, 300, f"<div class='a' style='left:14px;top:12px;width:606px;height:264px;border-radius:14px;background:#171b2a;box-shadow:5px 9px 10px rgba(40,28,14,.35)'></div><div class='a' style='left:14px;top:12px;width:606px;height:44px;border-radius:14px 14px 0 0;background:#262c40'></div>"
       + "".join(f"<div class='a' style='left:{32 + i * 24}px;top:26px;width:15px;height:15px;border-radius:50%;background:{c}'></div>" for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840"))) + T(0, 20, "check.py", 24, "#aab2c8", "ui", 640, "center"))
    for i, t in enumerate(("is_json(reply)", "code_runs()", "order == <u>'A1042'</u>")):
        W_(f"py{i}", 560, 60, f"<div class='mono c a' style='left:4px;top:4px;font-size:40px;font-weight:500;color:#e6eaf7'>{t}</div>", css=lib.CODE_CSS)
    mini_sheet("sumsheet", T(18, 12, "Summary", 42, RED, "kalam") + lines(24, 84, (240, 250, 200), 30) + T(22, 168, "deadline?", 44, "#b9ae98", "kalam"), 345, w_=300, h=240)
    mini_sheet("ansheet", T(18, 10, "Q: refund?", 42, WARM, "kalam") + T(18, 72, "A: we value<br>your business", 38, "#3c352c", "kalam"), 346, w_=300, h=190)
    wig = f"<path d='M28 150 Q8 70 70 58 Q130 20 190 58 Q252 70 232 152 L204 152 Q212 92 130 90 Q48 92 56 152Z' fill='#f3ead6' stroke='{WARM}' stroke-width='7'/>" + "".join(f"<circle cx='{x}' cy='{y}' r='17' fill='#f3ead6' stroke='{WARM}' stroke-width='5'/>" for x, y in ((34, 130), (30, 166), (226, 130), (230, 166), (58, 74), (100, 54), (160, 54), (202, 74)))
    robot("judge", 260, 360, ("#4a4450", "#2f2b36"), hat=wig)
    wood("lb_judge", "LLM JUDGE", 330, 76, 46, seed=348)
    slip("expert", f"expert: <span style='color:{RED}'>✗</span>", 52, 260, seed=349, tone="#eef7ea", color=GREEN)
    slip("jsays", "judge: ✓", 52, 260, seed=350, tone="#e9e4f0")
    # ---- P26–P28 日志抽屉
    W_("cabinet", 560, 470, board(20, 20, 510, 420, KRAFT, seed=361, edge=12) + f"<div class='a' style='left:54px;top:58px;width:444px;height:150px;background:linear-gradient(160deg,#caa16b,#ab7c4a);border:6px solid {WARM};border-radius:8px'></div><div class='a' style='left:216px;top:124px;width:120px;height:22px;border-radius:12px;background:#4d463e'></div>" + f"<div class='a' style='left:54px;top:238px;width:444px;height:170px;background:#3a2510;border:6px solid {WARM};border-radius:8px'></div>" + T(54, 66, "OLD RUNS", 44, wid=444, align="center"))
    W_("drawer", 640, 190, board(16, 14, 600, 150, ("#d9b98c", "#b98a55"), seed=362, edge=12) + f"<div class='a' style='left:250px;top:104px;width:140px;height:24px;border-radius:12px;background:#4d463e'></div>" + T(16, 26, "TRACES", 56, wid=600, align="center"))
    for i in range(5):
        W_(f"strip{i}", 170, 250, paper(10, 10, 128, 220, lines(16, 22, (90, 70, 96, 60, 84, 76), 30, ("#4f93b5", "#8d806c", "#3f9e60", "#c9772f", "#8d806c")[i]), 363 + i, rot=(-5, 3, -2, 6, -4)[i]))
    W_("longtrace", 1010, 170, paper(10, 14, 980, 134, "".join(f"<div class='a' style='left:{22 + i * 240}px;top:28px;width:196px;height:78px;border-radius:12px;border:5px solid {WARM};background:{('#e4eef3', '#e4eef3', '#e4eef3', '#ffd9cf')[i]}'></div>" + T(22 + i * 240, 42, t, 40, WARM, "kalam", 196, "center") + (T(222 + i * 240, 34, "→", 50, WARM, "kalam") if i < 3 else "") for i, t in enumerate(("read", "look up", "reply", "wrong!"))), 369))
    word("n50", "~50", 130, RED)
    scrib("l50", "failing traces", 48)
    for i, t in enumerate(("wrong date", "bad layout", "missed ask", "wrong date")):
        slip(f"lab{i}", t, 42, seed=371 + i, tone=("#ffe1d6", "#dcebf2", "#fff1b8", "#ffe1d6")[i], tp=None)
    word("whyq", "WHY?", 96, RED)
    for n, t, hh in (("bkA", "TOUR<br>SCHEDULING", 380), ("bkB", "FORMATTING", 380)):
        W_(n, 400, hh + 30, f"<div class='a' style='left:20px;top:10px;width:350px;height:{hh}px;border:8px solid {WARM};border-top:none;border-radius:0 0 26px 26px;background:linear-gradient(90deg,rgba(190,215,225,.4),rgba(255,255,255,.12) 30%,rgba(190,215,225,.35))'></div>")
        W_(n + "f", 340, 360, f"<div class='a' style='left:0;top:0;width:336px;height:360px;background:repeating-linear-gradient(178deg,{'#e0775c 0 26px,#f2b7a5 26px 30px,#d9694d 30px 56px' if n == 'bkA' else '#5b8fa8 0 26px,#bcd5e0 26px 30px,#4f8099 30px 56px'})'></div>")
        W_(n + "t", 400, 130, T(0, 4, t, 50, wid=400, align="center"))
    word("p35", "35%", 100, RED)
    word("p10", "10%", 76, "#2f5c78")
    slip("apt", "the guide's example: apartment leasing", 44, seed=377, tp="sage")
    word("fixfirst", "FIX THIS FIRST", 54, hl=True)
    # ---- P29–P30 客服小助手
    robot("agent", 260, 360, extra=f"<svg class='a' style='left:0;top:0' width='260' height='220'><path d='M40 138 Q36 62 130 62 Q224 62 220 138' fill='none' stroke='#3a3530' stroke-width='11'/><rect x='24' y='122' width='28' height='46' rx='10' fill='#d0512f' stroke='{WARM}' stroke-width='6'/><rect x='208' y='122' width='28' height='46' rx='10' fill='#d0512f' stroke='{WARM}' stroke-width='6'/><path d='M222 166 Q214 196 168 190' fill='none' stroke='#3a3530' stroke-width='8'/></svg>")
    W_("desk_b", 420, 150, board(14, 16, 380, 108, KRAFT, seed=381, edge=14, inner=T(0, 24, "SUPPORT", 54, wid=380, align="center")))
    slip("illus", "ILLUSTRATION", 44, cls="marker", seed=382, tone="#e9e4d8", color="#6b6052", tp=None)
    lib.add("draft", 560, 420, paper(16, 22, 520, 372, T(26, 16, "Order #A1042", 46, WARM, "kalam") + f"<div class='a' style='left:24px;top:82px;width:470px;height:4px;background:#d98b7c'></div>", 383) + tape("cream", 220, 6, 110, -3))
    for i, t in enumerate(("Hi Maya,", "Order status: returned", "Refund: sorry, no", "Thanks!")):
        scrib(f"dl{i}", t, 46, RED if i == 2 else "#3c352c")
    for i in range(3):
        mini_sheet(f"bad{i}", T(14, 8, ("wrong refund", "no answer", "[NAME]")[i], 40, RED, "kalam") + lines(22, 70, (190, 150, 170), 26), 385 + i, "#fff0ea", 250, 160)
    cols = (("EMAIL", 210), ("STATUS", 200), ("EXPECTED", 250), ("WHAT WENT WRONG", 260))
    tw = sum(c for _, c in cols)
    lib.add("table4", tw + 40, 460, paper(16, 14, tw, 420, "".join(f"<div class='a' style='left:{sum(c for _, c in cols[:i])}px;top:0;width:4px;height:420px;background:{WARM};opacity:{0 if i == 0 else .75}'></div>" for i in range(4)) + "".join(f"<div class='a' style='left:0;top:{y}px;width:{tw}px;height:4px;background:{WARM};opacity:.75'></div>" for y in (104, 260)), 391, line=True))
    for i, (t, c) in enumerate(cols):
        W_(f"th{i}", c, 104, T(0, 28 if len(t) < 10 else 8, t if len(t) < 10 else "WHAT WENT<br>WRONG", 40 if len(t) < 10 else 34, wid=c, align="center"))
    cell = (("Where's my<br>refund?", "returned<br>Tuesday", "$40 back", "said no"), ("Is it<br>coming?", "shipped<br>Monday", "“Shipped<br>Monday”", "wrote<br>[DATE]"))
    for a, rw in enumerate(cell):
        for i, t in enumerate(rw):
            W_(f"td{a}{i}", cols[i][1], 130, T(0, 8 if "<br>" in t else 32, t, 38, ("#3c352c", "#3c352c", GREEN, RED)[i], "kalam", cols[i][1], "center"))
    word("gt", "GROUND TRUTH", 62, GREEN, hl=True, hlc="#cfe9cf")
    mini_sheet("ttable", T(0, 12, "TEST TABLE", 36, wid=270, align="center") + "".join(f"<div class='a' style='left:18px;top:{70 + i * 46}px;width:234px;height:4px;background:{WARM};opacity:.7'></div>" for i in range(4)) + "".join(f"<div class='a' style='left:{18 + i * 58}px;top:70px;width:4px;height:140px;background:{WARM};opacity:.7'></div>" for i in range(5)) + lines(26, 88, (40, 40, 40), 46, GREEN), 395)
    # ---- P31–P32 大回信
    for n, t in (("bigrep", "REFUND EMAIL"), ("bigship", "SHIPPING EMAIL")):
        lib.add(n, 640, 500, paper(16, 22, 600, 450, T(28, 14, t, 44) + f"<div class='a' style='left:26px;top:78px;width:548px;height:4px;background:#d98b7c'></div>" + T(300, 396, "ILLUSTRATION", 30, "#6b6052", "ui", 270, "right", "font-weight:700;letter-spacing:.06em"), 397) + tape("sage", 250, 6, 110, -3))
    for i, t in enumerate(("Order #A1042", "Hi Maya,", "Refund: $0")):
        scrib(f"br{i}", t, 52)
    for i, t in enumerate(("Order #B2077", "Hi Sam,", "Arrives: [DATE]")):
        scrib(f"bs{i}", t, 52)
    slip("known", "order data:<br>shipped Monday", 38, 318, seed=398, tone="#dff0df", color=GREEN, tp=None)
    W_("verif", 600, 130, f"<div class='a' style='left:10px;top:10px;width:570px;height:100px;background:rgba(130,205,150,.4);border:6px solid #2f9a55;border-radius:10px'></div>" + T(310, 26, "$40 back", 56, "#1e7a42", "kalam"))
    slip("vlab", "your verified answer", 42, seed=399, tone="#dff0df", color=GREEN, tp=None)
    house("hm_a", 250, 210, .42, None, seed=401)
    W_("hm_b", 274, 234, f"<div class='a' style='left:22px;top:22px'>{scene3d(218, 178, 1.0, scale=218 / 6, line=4, ghost='#1f8a4c')}</div>")
    scrib("sameidea", "same move", 44, GREEN)
    slip("tcase", "TEST CASE", 48, 300, cls="marker", seed=403, tone="#fff6cf")


def play(z, S, keep):
    desk, feed_, trays, logs, sup, light = (S[k] for k in ("desk", "feed", "trays", "logs", "support", "light"))
    # 机器清场（镜头不在这里的时候）
    for i, e in enumerate(MB["children"]):
        n = e["id"].rsplit("-", 2)[0]
        if n in ("gate1_lit", "gate2_lit"):
            e["show"] = [dict(e["show"][0], to=130)]
    g3 = next(e for e in MB["children"] if e["id"].startswith("gate3g"))
    next(e for e in g3["children"] if e["id"].startswith("gate3_hl"))["show"][0]["to"] = 130
    for i in range(3):
        lamp(i, (130, "off"))
    dome((130, "off"))
    needle((130, None), (130.1, 0))
    for e in bs.ELS:
        if e["id"].startswith(("ticket-out", "trycard", "try2")) or (e["type"] == "path" and e["x"] < 620):
            e["show"] = [dict((e.get("show") or [{}])[-1], to=200)]

    # ================= P20 换一张卷子：YOUR AGENT
    W0 = -750
    z.walk(252.2, 254.6, desk, 640, "point", "left")
    cam(252.3, 254.9, desk, 700, 1.2)
    ya = desk.put("ya_sheet", 300, 250, w("P20", "own"), "down", .45, rot=-1)
    tr_ = w("P20", "recipe")
    rc = desk.put("recipe_slip", 60, 60, w("P20", "OpenAI's") - .35, "slide", .35, rot=-2)
    z.walk(256.0, 256.65, desk, 220, "slap", "right")
    rc.to(tr_ + .05, .5, x=-260, y=520, rot=-220, sc=.5, arc=170).to(tr_ + .35, .2, op=0)          # 配方拿不到，先扔开
    tb = w("P20", "borrow")
    g = z.glide(tb, tb + 1.3, desk, 410, "right")
    ya.follow("x", [(a, 300 + v) for a, v in g])
    ya.to(tb + .1, .4, rot=0)
    mshake([(tb + 1.1, tb + 1.4, 3)])
    tm_ = w("P20", "mindset")          # 把机器的两道问题借下来，贴到自己的卷子上面
    for n, x0_, y0_, x_, y_, t in (("tab_runs", 700, 250, 350, 44, tm_), ("tab_match", 700, 330, 330, 146, tm_ + .55)):
        e = desk.put(n, x0_, y0_, t, "cut")
        e.to(t, .6, x=x_, y=y_, rot=-1.5, arc=40)
        e.dim(262.4, .35), e.away(276.6)
    z.act(tm_ + .9, "cheer", "right")
    # ================= P21 掷骰子改提示词 → 飞轮
    z.walk(260.7, 262.1, feed_, 300, "present", "left")
    cam(260.8, 262.4, desk, -90, 1.2)
    f = lambda x: x - W0           # 世界 x → feed 站内
    tp = w("P21", "prompt-and-pray")
    og = feed_.put("oguide", f(-640), -20, w("P21", "evaluation") - .1, "slide", .4, rot=-1)
    z.act(w("P21", "warns") - .1, "point", "right")
    z.walk(263.35, 263.8, feed_, f(-215), "present", "right")
    pr = feed_.put("pray", f(-640), 92, tp, "slide", .35, rot=-2)
    pw = w("P21", "tweak")
    ps = feed_.put("pray_s", f(-620), 214, pw, "wipe", .9)
    d1 = feed_.put("die", f(-330), 540, tp + .2, "cut")
    d2 = feed_.put("die2", f(-330), 540, tp + .3, "cut")
    z.act(tp - .1, "slap", "left")
    d1.to(tp + .2, .7, x=f(-470), rot=-500, arc=150)
    d2.to(tp + .3, .7, x=f(-640), rot=-430, arc=110)
    # 乱改一句、掷一次骰子，结果灯忽红忽绿
    hits = [pw + .1, w("P21", "guesswork"), w("P21", "hope") + .1]
    pc_ = feed_.put("pc0", f(-100), 280, tp + .55, "up", .35, src=dict(steps=[dict(t=0, v=A["pc0"]["src"])] + [dict(t=round(q, 3), v=A[f"pc{i + 1}"]["src"]) for i, q in enumerate(hits)]))
    lm_ = feed_.put("big_off", f(272), 290, tp + .7, "pop", .3, src=dict(steps=[dict(t=0, v=A["big_off"]["src"])] + [dict(t=round(q, 3), v=A[f"big_{k}"]["src"]) for q, k in (
        (hits[0] + .12, "red"), (hits[0] + .45, "green"), (hits[1] + .12, "red"), (hits[1] + .5, "green"), (hits[2] + .12, "red"), (hits[2] + .3, "green"), (w("P21", "broke"), "red"))]))
    for q in hits:
        z.act(q - .1, "slap", "right")
        z.act(q + .25, "shrug", "right")
        pc_.to(q, .07, rot=3).to(q + .08, .1, rot=-2).to(q + .2, .1, rot=0)
    d1.to(hits[1] + .05, .6, x=f(-620), rot=-860, arc=90)
    d2.to(hits[1] + .15, .6, x=f(-450), rot=-70, arc=120)
    d1.to(hits[2] + .05, .5, x=f(-500), rot=-500, arc=70)
    s0 = feed_.strike(f(-600), 180, f(-190), 168, w("P21", "nothing"), 13)
    ti = w("P21", "Instead")
    away(ti + .05, pc_, lm_, gap=.06, dx=160)
    z.walk(ti - .2, ti + .25, feed_, f(-380), "push", "left")
    g = z.glide(ti + .25, ti + .9, feed_, f(-600), "left")
    away(ti + .3, d1, d2, gap=.05, dx=-420, dy=30, rot=-200)
    away(ti + .35, pr, ps, s0, gap=.05)
    og.away(275.7)
    # 飞轮架起来
    tf = w("P21", "flywheel")
    z.walk(ti + 1.0, ti + 1.7, feed_, f(-32), "push", "left")
    CX, CY = -300, 350
    sd = feed_.put("stand", f(CX - 150), CY - 6, tf - .5, "up", .4)
    wh = feed_.put("wheel", f(CX - 242), CY - 242, tf, "pop", .4)
    tx = []
    for n, t, dx, dy in (("wA", "analyze", 0, -130), ("wM", "measure", 98, 62), ("wI", "iterate", -98, 62)):
        tx.append(feed_.put(n, f(CX - 110 + dx), CY - 32 + dy, w("P21", t) if n != "wI" else w("P21", "iterate") - .3, "stamp", .25))
        tx[-1].off = (dx, dy)

    def turn(t, d=.8, k=1):
        """手扶着轮沿推一圈：轮盘转，字跟着走但始终正着。"""
        wh.to(t, d, rot=wh.now["rotate"] + 360 * k)
        for q in tx:
            dx, dy = q.off
            r, a0 = math.hypot(dx, dy), math.atan2(dy, dx)
            px, py = [], []
            for i in range(1, 25):
                u = i / 24
                e_ = 4 * u ** 3 if u < .5 else 1 - 4 * (1 - u) ** 3
                a = a0 + 2 * math.pi * k * e_
                px.append((t + d * u, f(CX - 110 + r * math.cos(a)))); py.append((t + d * u, CY - 32 + r * math.sin(a)))
            q.follow("x", px).follow("y", py)
    keep["wheel"] = [sd, wh, *tx]
    z.walk(274.0, 274.3, feed_, f(CX + 322), "push", "left")
    turn(w("P21", "iterate") + .12, .85)
    # ================= P22 上线前查一次 ≠ 随时能重跑
    on = feed_.put("once", f(40), 20, w("P22", "before") - .7, "slide", .4, rot=2)
    ot = feed_.tick(f(490), 30, w("P22", "before") + .2, 1.6)
    z.act(276.2, "present", "right")
    away(279.6, on, ot, dy=-460)
    tc = w("P22", "reusable")
    z.act(tc - .1, "push", "left")
    tg = [feed_.put(f"tg{i}", f(20), 20 + i * 104, tc + i * .25, "right", .4) for i in range(3)]
    for i, k in enumerate(("prompt", "settings", "edge")):
        t = w("P22", k)
        nw = feed_.put(f"tgn{i}", f(20), 20 + i * 104, t, "stamp", .25, rot=-1.5)
        tg[i].gone(t + .1)
        tg[i] = nw
        z.act(t - .1, "push", "left")
        turn(t + .25, .7 if i < 2 else .9)
    sc = feed_.put("sc22", f(84), 322, w("P22", "measures"), "down", .4, rot=1)
    z.act(w("P22", "measures") - .1, "point", "right")
    u_ = feed_.pen([(f(130), 448), (f(330), 454), (f(540), 446)], w("P22", "retrain"), .35)
    away(292.6, *tg, sc, u_, gap=.02)

    for e in keep["wheel"]:
        e.to(330, .1, op=.004).to(662, .1, op=1)      # 全景里再露面
    ya.dim(262.4, .35)

    # ================= P23 先看活儿，再分两盘
    z.walk(292.4, 294.0, trays, 820, "present", "left")
    cam(292.5, 294.2, trays, 850, 1.12)
    tl = w("P23", "look")
    rp = [trays.put(f"rep{i}", 430 + i * 5, 300 - i * 6, 292.45, "cut", rot=(i % 3 - 1) * 4) for i in range(6)]
    pos = [(40, 250), (300, 210), (560, 250), (900, 250), (1160, 210), (1420, 250)]
    for i, e in enumerate(rp):
        e.to(tl + i * .13, .5, x=pos[i][0], y=pos[i][1], arc=30)
    z.act(tl - .1, "cheer", "right")
    q = trays.put("askq", 170, 10, w("P23", "machine"), "wipe", 1.1)
    z.act(298.2, "point", "right")
    ts = w("P23", "split") - .3
    tL = trays.put("trayL", 60, 544, ts - .4, "up", .4)
    tR = trays.put("trayR", 1010, 544, ts - .3, "up", .4)
    z.act(ts, "push", "left")
    for j, (i, x) in enumerate(((0, 80), (1, 260), (2, 440))):
        rp[i].to(ts + .1 + j * .18, .5, x=x, y=436 - j * 6, rot=(-3, 1, 4)[j], arc=20)
    z.act(ts + 1.1, "push", "right")
    for j, (i, x) in enumerate(((3, 1030), (4, 1210), (5, 1390))):
        rp[i].to(ts + 1.1 + j * .18, .5, x=x, y=436 - j * 6, rot=(-4, 2, 3)[j], arc=20)
    z.act(302.6, "shrug", "right")
    tip = trays.put("tip", 560, 130, w("P23", "just"), "slide", .35, rot=-1.5)
    # ================= P24 规则清楚：小脚本一条条勾
    z.walk(306.2, 307.0, trays, 800, "point", "left")
    dim(306.8, .3, q, tip, tR, rp[3], rp[4], rp[5])
    q.away(308.6), tip.away(308.4)
    cam(306.3, 307.8, trays, 600, 1.2)
    pc = trays.put("pycard", 60, 60, w("P24", "Python") - .4, "down", .45)
    tk = []
    for i, (k, a) in enumerate((("format", 0), ("code", 1), ("order", 2))):
        t = w("P24", k)
        tk.append(trays.put(f"py{i}", 104, 136 + i * 62, t - .9 if i else w("P24", "Python") + .3, "wipe", .5 if i else 1.2))
        c_ = trays.tick(600, 130 + i * 62, t + .55, 1.3)
        tk.append(c_)
        rp[i].to(t + .3, .3, dy=-40).to(t + .75, .3, dy=40)
        z.act(t - .1, "push" if i % 2 else "point", "left")
    slot = trays.put("tab_runs", 760, 80, w("P24", "Scripted") - .3, "pop", .3)
    z.act(w("P24", "Scripted"), "push", "left")
    for e in (pc, *tk):
        e.to(w("P24", "Scripted") + .3, .6, dy=20).to(w("P24", "Scripted") + 1.0, .3, dy=-20)
    trays.tick(1010, 84, w("P24", "rules", 2), 1.5)
    # ================= P25 要靠判断：请裁判，但对着专家
    z.walk(323.8, 324.6, trays, 936, "point", "right")
    cam(323.9, 325.3, trays, 1120, 1.2)
    dim(324.2, 1, tR, rp[3], rp[4], rp[5])
    dim(324.2, .35, pc, *tk, slot, tL, rp[0], rp[1], rp[2])
    s1 = trays.put("sumsheet", 1010, 130, w("P25", "summary") - .2, "slide", .35, rot=-2)
    o1 = trays.ring(1120, 340, 120, 40, w("P25", "detail"))
    s2 = trays.put("ansheet", 1350, 170, w("P25", "reply") - .1, "slide", .35, rot=2)
    o2 = trays.ring(1490, 214, 150, 42, w("P25", "question"), seed=8)
    tj = w("P25", "LLM") - .1
    away(tj - .2, s1, o1, s2, o2, gap=.03)
    jd = trays.put("judge", 1180, 60, tj, "down", .5)
    jl = trays.put("lb_judge", 1400, 60, tj + .35, "pop", .3)
    js = trays.put("jsays", 1400, 170, tj + .9, "slide", .3, rot=-2)
    z.walk(332.6, 333.1, trays, 1080, "push", "right")
    ex = trays.put("expert", 1090, 300, w("P25", "expert's") - .5, "cut", rot=-8)
    ex.to(w("P25", "expert's") - .4, .6, x=1400, y=268, rot=2, arc=40)
    trays.ring(1560, 290, 170, 130, w("P25", "expert's") + .4, seed=9)

    # ================= P26 抽屉里的旧日志
    z.walk(335.4, 336.9, logs, 730, "push", "left")
    cam(335.5, 337.1, logs, 800, 1.15)
    cam(345.85, 347.2, logs, 905, 1.12)
    cb = logs.put("cabinet", 60, 230)
    dr = logs.add(el("drawer", 90, 470))
    tl = w("P26", "logs")
    g = z.glide(tl - .1, tl + .8, logs, 905, "left")
    dr.follow("x", [(a, 90 + v * .95) for a, v in g])
    stp = [logs.put(f"strip{i}", 300 + i * 95, 360, tl + .8 + i * .1, "up", .4) for i in range(5)]
    logs.els.remove(dr), logs.els.append(dr)
    lt = logs.put("longtrace", 620, 30, w("P26", "read"), "wipe", 1.3)
    z.walk(339.9, 340.5, logs, 980, "point", "left")
    lr = logs.ring(1470, 110, 130, 62, w("P26", "failures"))
    t5 = w("P26", "50")
    n5 = logs.put("n50", 1140, 250, t5, "stamp", .3)
    l5 = logs.put("l50", 1130, 420, t5 + .5, "wipe", .4)
    ex_ = []
    for i in range(14):          # 失败记录越摞越高
        e = logs.put(f"strip{i % 5}", 1120 + (i % 7) * 70, 470 - (i // 7) * 34, t5 + .05 + i * .09, "down", .3, rot=((i * 37) % 11) - 5, sc=.8)
        ex_.append(e)
    z.walk(346.0, 346.5, logs, 1060, "slap", "right")
    lb = [logs.put(f"lab{i}", 1110 + i * 130, 508 + (i % 2) * 48, w("P26", "short") + i * .42, "stamp", .25, rot=(-4, 3, -2, 4)[i]) for i in range(4)]
    # ================= P27 数字说不出为什么
    z.walk(348.8, 349.5, logs, 700, "present", "right")
    away(348.9, lt, lr, n5, l5, gap=.04)
    q3 = logs.put("q_cl03", 560, -40, w("P27", "OpenAI's"), "down", .5, rot=.4)
    z.act(w("P27", "guide") - .3, "point", "right")
    import film_b
    r3 = film_b.quote_ring(logs, "CL03", 560, -40, w("P27", "While"))
    wy = logs.put("whyq", 820, 440, w("P27", "reveal"), "stamp", .3, rot=-5)
    for j in range(2):
        logs.pen([(850, 568 + j * 18), (960, 572 + j * 18), (1060, 562 + j * 18)], w("P27", "reveal") + .35 + j * .25, .25).gone(358.9)
    # ================= P28 归类，先修高的那一摞
    away(358.3, q3, r3, wy, gap=.04)
    z.walk(358.2, 358.9, logs, 810, "push", "right")
    tb_ = w("P28", "buckets") - .5
    ka = logs.put("bkAf", 940, 680, 358.4, "cut")
    gA = logs.group("jarA", 928, 290, 336, 372, [el("bkAf", 0, 372, tb_, "cut")], tb_, "cut", clip=True)
    gB = logs.group("jarB", 1328, 290, 336, 372, [el("bkBf", 0, 372, tb_, "cut")], tb_, "cut", clip=True)
    logs.els.remove(ka)
    jA = logs.put("bkA", 900, 280, tb_, "up", .4)
    jB = logs.put("bkB", 1300, 280, tb_ + .12, "up", .4)
    for i, e in enumerate(ex_):
        e.to(tb_ + .5 + i * .07, .45, x=(1010 if i % 3 else 1400), y=300, arc=40).to(tb_ + .95 + i * .07, .25, y=470, op=0)
    for i, e in enumerate(lb):
        e.to(tb_ + .5 + i * .15, .5, x=(950, 1340, 1340, 970)[i], y=300, arc=60).to(tb_ + 1.0 + i * .15, .3, y=520, op=0)
    fa, fb = gA.kids[0], gB.kids[0]
    fa.to(tb_ + .7, .6, y=300)
    fb.to(tb_ + .8, .6, y=330)
    ap = logs.put("apt", 620, -20, w("P28", "apartment") - .5, "slide", .4, rot=-1)
    tA = logs.put("bkAt", 900, 120, w("P28", "tied"), "wipe", .4)
    fa.to(w("P28", "35%"), .9, y=60)
    z.act(w("P28", "35%") - .1, "push", "right")
    a35 = logs.put("p35", 990, 400, w("P28", "35%") + .3, "stamp", .3)
    tB = logs.put("bkBt", 1300, 180, w("P28", "10%") + .3, "wipe", .4)
    fb.to(w("P28", "10%"), .6, y=276)
    b10 = logs.put("p10", 1400, 450, w("P28", "10%") + .2, "stamp", .3)
    ff = logs.put("fixfirst", 400, 130, w("P28", "aim"), "wipe", .5)
    far = logs.arrow([(760, 226), (850, 290), (926, 380)], w("P28", "aim") + .4, .4, REDPEN, 11, 36)
    dim(w("P28", "aim") + .3, .35, jB, tB, b10, gB)
    z.act(w("P28", "aim"), "point", "right")
    dg = logs.put("die", 560, 440, w("P28", "instead") - .6, "pop", .3, rot=-10)
    xg = logs.cross(572, 452, w("P28", "guessing"), 104, REDPEN, 15)
    for e in (ap, ff, far, far.mate, dg, xg):          # 小炸往上走之前，路上的东西先淡掉；全景里再露面
        e.to(372.0, .25, op=.004, ease="linear").to(662, .1, op=1)

    # ================= P29 例子：一个小小的客服助手
    z.walk(372.3, 373.7, sup, 760, "present", "left")
    cam(372.2, 373.9, sup, 660, 1.2)
    il = sup.put("illus", 60, 10, w("P29", "Illustration"), "stamp", .3, rot=-3)
    ag = sup.put("agent", 110, 210, w("P29", "imagine"), "down", .5)
    ds = sup.put("desk_b", 50, 540, 372.4, "cut")
    df = sup.put("draft", 860, 60, w("P29", "drafts") - .2, "slide", .4, rot=.6)
    z.act(w("P29", "drafts"), "present", "right")
    dls = [sup.put(f"dl{i}", 906, 178 + i * 64, t, "wipe", .5) for i, t in enumerate((w("P29", "emails"), w("P29", "order"), w("P29", "refunds"), 380.75))]
    for k in range(5):
        ag.to(w("P29", "emails") + k * .5, .22, dy=-9).to(w("P29", "emails") + k * .5 + .24, .22, dy=9)
    # ================= P30 把答错的收进一张表
    z.walk(381.0, 381.7, sup, 600, "push", "right")
    cam(381.0, 382.6, sup, 900, 1.12)
    away(381.3, df, *dls, gap=.03, dx=-200, dy=-480)
    bd = [sup.put(f"bad{i}", 760 + i * 220, 60 + (i % 2) * 30, w("P30", "recent") + i * .25, "slide", .35, rot=(-4, 3, -2)[i]) for i in range(3)]
    tt = w("P30", "table")
    tbl = sup.put("table4", 720, 170, tt - .2, "up", .5)
    for i, e in enumerate(bd):
        e.to(tt + .1 + i * .15, .55, x=980, y=330, sc=.3, op=0)
    hdrs, cells = [], []
    x = 736
    for i, (k, c) in enumerate((("email", 210), ("status", 200), ("expected", 250), ("note", 260))):
        t = w("P30", k)
        hdrs.append(sup.put(f"th{i}", x, 186, t, "stamp", .25))
        cells += [sup.put(f"td{a}{i}", x, 300 + a * 156, t + .4 + a * .35, "wipe", .4) for a in range(2)]
        z.act(t - .1, ("push", "point")[i % 2], "right")
        x += c
    tg_ = w("P30", "verified", 2)
    rr = sup.box(1136, 180, 1396, 606, tg_, "#2f9a55", 10, seed=62)
    gtw = sup.put("gt", 1010, 60, w("P30", "truth"), "stamp", .3, rot=-2)
    z.act(394.4, "cheer", "right")

    # ================= P31 测试表送进机器
    z.walk(395.8, 397.5, sup, 1580, "push", "right")
    tu = w("P31", "plug")
    tsz = sup.put("ttable", 1290, 440, 397.35, "up", .3)
    feed_tab = desk.put("ttable", -860, 250, 397.75, "cut")
    tsz.gone(397.76)
    z.act(397.7, "push", "right")
    g = z.glide(397.76, 399.9, desk, 400, "right")
    zx0 = -2500 + 1580
    feed_tab.follow("x", [(a, zx0 + v + 72) for a, v in g])
    feed_tab.follow("y", [(397.76, 430), (398.8, 430), (399.5, 250)])
    feed_tab.to(399.9, .3, x=790).gone(400.25)
    cam(397.6, 400.1, desk, 640, 1.2)
    ya.gone(300)
    z.walk(400.3, 401.1, desk, 1352, "point", "left")
    tpr = 401.3
    press(tpr)
    rollers([(tpr, 404.0, 1)])
    mshake([(tpr, 404.0, 1.1)])
    dome((tpr, "amber"), (w("P31", "blank") + .3, "red"))
    needle((tpr, 0), *waver(tpr + .1, 407), (w("P31", "blank") + .3, 0), (w("P31", "blank") + .45, -70), (w("P31", "blank") + .6, -60))
    lamp(0, (w("P31", "script"), "amber"), (w("P31", "blank") + .3, "red"), (w("P32", "Then") + .1, "amber"), (w("P32", "check") - .1, "green"))
    beam(0, "amber", tpr + .1, 407.2)
    feed("ttable", tpr, (tpr, -262), (tpr + .8, -20), (407, 20), (408.2, 24), (409.2, 222), (419.0, 226), (419.6, 470))
    sh = desk.put("bigship", 90, -20, 401.9, "right", .6, rot=-1)          # 先查格式：发货邮件
    ship = [sh] + [desk.put(f"bs{i}", 138, 100 + i * 84, 402.4 + i * .18, "wipe", .3, rot=-1) for i in range(3)]
    ship += [desk.tick(560, 100, w("P31", "number") + .1, 1.5), desk.tick(560, 190, w("P31", "layout") + .1, 1.5)]
    ship += [desk.ring(440, 302, 120, 44, w("P31", "blank"), seed=7), desk.put("known", 82, 320, w("P31", "placeholders") + .1, "slide", .35, rot=-1)]
    # ================= P32 像不像：拿核实过的答案盖上去
    tm = w("P32", "pass-or-fail")
    lamp(1, (w("P32", "check"), "amber"), (w("P32", "target") + .3, "red"))
    dome((w("P32", "Then") + .1, "amber"), (w("P32", "target") + .3, "red"))
    needle((w("P32", "Then") + .1, None), (w("P32", "Then") + .4, 0), (w("P32", "target") + .3, 0), (w("P32", "target") + .45, -66), (w("P32", "target") + .6, -60))
    away(tm - .45, *ship, gap=0, d=.4)                                  # 再比结果：换上退款信，两单不混
    br = desk.put("bigrep", 90, -20, tm - .05, "left", .45, rot=-1)
    bl = [desk.put(f"br{i}", 138, 100 + i * 84, tm + .35 + i * .15, "wipe", .3, rot=-1) for i in range(3)]
    beam(1, "amber", tm, 416.5)
    z.walk(tm - .3, tm + .7, desk, 60, "push", "right")
    cam(tm - .2, tm + 1.2, desk, 480, 1.2)
    tv = w("P32", "verified")
    vf = desk.put("verif", -330, 450, tv - .6, "left", .4)
    vl = desk.put("vlab", -300, 380, tv - .3, "wipe", .4)
    vl.gone(tv + .95)
    vf.to(tv + .1, .7, x=104, y=244, rot=-1, arc=30)
    cr = desk.cross(330, 270, tv + 1.0, 60, REDPEN, 13)
    tc = w("P32", "CodingDINO")
    ha = desk.put("hm_a", -300, 60, tc, "slide", .35, rot=-3)
    hb = desk.put("hm_b", -300, -180, w("P32", "rendered") - .1, "cut", rot=-3)
    hb.to(w("P32", "rendered") - .1, .6, y=60)
    sm = desk.put("sameidea", -280, 300, w("P32", "target") - .1, "wipe", .4)
    z.act(tc - .1, "point", "left")
    te = w("P32", "Every")
    all_ = [br, *bl, vf, cr]
    z.walk(te - .1, te + .4, desk, 130, "push", "left")
    for e in all_:
        e.to(te + .4, .6, dx=-360, dy=200, sc=.5)
        e.to(te + .7, .3, op=0, ease="linear").gone(te + 1.05)
    tc_ = desk.put("tcase", -285, 420, te + .75, "stamp", .3, rot=-3)
    stk = [desk.put("bad1", -275 + i * 10, 480 + i * 10, te + .8 + i * .1, "down", .3, rot=(i - 1) * 4) for i in range(3)]
    desk.els.remove(tc_), desk.els.append(tc_)
    away(420.95, ha, hb, sm, gap=.03)
    keep["stack"] = [tc_, *stk]
