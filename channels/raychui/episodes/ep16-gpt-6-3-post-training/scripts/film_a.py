"""P05–P10：摊开的考卷 → 比对灯箱 → 训练与重跑两只模型箱 → 回到灯箱 → THEORY 牌。"""
from film_kit import *
from machine_kit import scene3d

hk_flip = "const F=document.querySelectorAll('.f');window.setU=u=>{const k=Math.round(u*(F.length-1));F.forEach((e,i)=>e.style.display=i===k?'block':'none')}"


ILL = f"<div class='ui' style='font-size:22px;line-height:30px;font-weight:700;letter-spacing:.06em;color:#6b6052'>ILLUSTRATION</div>"          # 编出来的示意数字都带这行小字


def movie(name, wid, h, frames, pre="", post=""):
    """逐帧画好的小动画（每帧一段 SVG/HTML）。"""
    frames = [s.replace("id='sk'", f"id='sk{i}'").replace("url(#sk)", f"url(#sk{i})").replace("id='np'", f"id='np{i}'").replace("url(#np)", f"url(#np{i})") for i, s in enumerate(frames)]
    lib.add(name, wid, h, pre + "".join(f"<div class='f' style='display:none'>{s}</div>" for s in frames) + post, frames=len(frames), script=hk_flip)


def house(name, wid, h, u, label=None, col=GREEN, seed=171, tone="#fffdf6", scale=None, fs=32):
    """一张小屋渲染图的拍立得。"""
    lab = T(0, h - fs * 1.45, label, fs, col, "kalam", wid, "center") if label else ""
    ih = h - 24 - (fs * 1.35 if label else 0)
    lib.add(name, wid + 24, h + 24, paper(10, 10, wid, h, f"<div class='a' style='left:12px;top:12px;width:{wid - 24}px;height:{ih}px;border:4px solid {WARM};overflow:hidden'>{scene3d(int(wid - 32), int(ih - 8), u, scale=scale or (wid - 32) / 6, line=2)}</div>" + lab, seed, tone))


def lampdot(name, c, size=44):
    m = f"radial-gradient(circle at 50% 50%,#000 {size / 2 + 8:.0f}px,transparent {size / 2 + 39:.0f}px)"          # 光晕在画框里圆圆地淡完，不被切成方块
    lib.add(name, size + 80, size + 80, f"<div class='a' style='inset:0;-webkit-mask-image:{m};mask-image:{m}'><div class='a' style='left:40px;top:40px;{bulb(size, c, c != 'off')}'></div></div>")


def model_box(name, title, sub="", tone=KRAFT, seed=201, wid=330, h=340, icon=False):
    """模型箱：厚纸板盒子，上面有名字，下面三只旋钮座。"""
    dials = "".join(f"<div class='a' style='left:{wid / 2 - 138 + i * 96}px;top:{h - 130}px;width:84px;height:84px;border-radius:50%;background:#fffdf6;border:6px solid {WARM};box-shadow:3px 5px 4px rgba(40,28,14,.3)'></div>" for i in range(3))
    lib.add(name, wid + 50, h + 50, board(20, 16, wid, h, tone, seed=seed, edge=10)
            + f"<div class='a' style='left:38px;top:34px;width:{wid - 36}px;height:{130 if sub else 116}px;background:linear-gradient(180deg,#fbf4e4,#ece0c8);border:4px solid {WARM};border-radius:6px'></div>"
            + (lib.icon_html(62, 52, 52) if icon else "") + T(20 + (64 if icon else 0), 44 if sub else 56, title, 50 if len(title) < 8 else 34, WARM, wid=wid - (64 if icon else 0), align="center")
            + (T(20, 108, sub, 36, "#3c352c", "kalam", wid, "center") if sub else "") + f"<div class='a' style='left:20px;top:16px;width:0;height:0'>{dials}</div>")


def dials(st, x, y, wid=330, h=340, t=None):
    """三根旋钮指针，坐标跟着模型箱走。"""
    return [st.put("dial_hand", x + 20 + wid / 2 - 138 + i * 96 + 37, y + 16 + h - 130 + 12, t, "cut", rot=-50 + i * 14, style=dict(transformOrigin="50% 78%")) for i in range(3)]


def ext(pid, field, pts, n=None):
    """给小样里已有的元素接上后面的关键帧。"""
    hit = [e for e in bs.ELS if e["id"].rsplit("-", 1)[0] == pid]
    assert hit, pid
    for e in hit if n is None else [hit[n]]:
        old = e.get(field, dict(opacity=1.0, scale=1.0).get(field, 0.0))
        ks = old["keys"] if isinstance(old, dict) else [dict(t=0.0, v=old, ease="linear")]
        v0 = ks[-1]["v"]
        for t, v in pts:
            ks.append(dict(t=round(t, 3), v=v0 if v is None else v, ease="linear"))
            v0 = ks[-1]["v"]
        e[field] = dict(keys=ks)


def assets():
    W_ = lib.add
    word("cdino", "CodingDINO", 84, hl=True)
    scrib("cdino_s", "open-source running example", 46)
    for i, t in enumerate(("box(<b>2</b>, <b>1.1</b>)", "roof(<u>'none'</u>)", "render()", "roof(<u>'red'</u>)", "roof(<i>null</i>)")):
        W_(f"kode{i}", 320, 64, f"<div class='mono c a' style='left:4px;top:4px;font-size:41px;font-weight:500;color:#e6eaf7'>{t}</div>", css=lib.CODE_CSS)
    # 灯箱：空的发光台面
    W_("table", 660, 520, board(36, 40, 576, 424, KRAFT, seed=141, edge=10)
       + f"<div class='a' style='left:70px;top:66px;width:508px;height:358px;border:5px solid {WARM};background:radial-gradient(circle at 50% 45%,#fffef4,#f3ecd2 70%,#e6dab6)'></div>"
       + T(84, 400, "ILLUSTRATION", 11, "#6b6252", "ui", extra="font-weight:700;letter-spacing:.14em") + tape("sage", 14, 24, 120, -32) + tape("cream", 522, 420, 110, -28))
    W_("table_dark", 510, 360, "<div class='a' style='left:0;top:0;width:500px;height:350px;background:linear-gradient(160deg,#3c3a42,#26242b)'></div>")
    for n, i0, i1 in (("rend1", 0, 20), ("rend2", 19, 40)):        # 第一段屋顶歪着落下来，第二段才对齐
        movie(n, 500, 350, [scene3d(500, 350, .42 + .58 * i / 39, scale=82, line=3, tree_dx=.62 * (1 - i / 39)) for i in range(i0, i1)], pre="<div class='a' style='left:0;top:0;width:500px;height:350px'>", post="</div>")
    W_("ghost", 500, 350, scene3d(500, 350, 1.0, scale=82, line=5, ghost="#1f8a4c"))
    wood("tab_runs", "RUNS?", 250, 74, 46, seed=211)
    wood("tab_match", "MATCHES?", 330, 74, 46, seed=212)
    for c in ("off", "amber", "green", "red"):
        lampdot(f"led_{c}", c)
    slip("err_run", "ERROR REPORT<br>line 2: roof is null", 37, 372, "#fff0ea", "#a3301c", seed=161, tp="sage")
    W_("bar_frame", 560, 74, f"<div class='a' style='left:6px;top:8px;width:540px;height:50px;border-radius:9px;border:6px solid {WARM};background:#efe6d2'></div>")
    W_("bar_fill", 540, 50, "<div class='a' style='left:0;top:0;width:528px;height:38px;background:repeating-linear-gradient(110deg,#3f9e60 0 14px,#5fb77b 14px 28px)'></div>")
    word("score_t", "visual score", 44)
    W_("knob", 60, 92, f"<div class='a' style='left:14px;top:4px;width:26px;height:78px;border-radius:9px;background:linear-gradient(90deg,#d0512f,#8e2a17);border:5px solid {WARM}'></div>")
    # 训练站
    model_box("model_a", "MODEL", "first draft skills")
    model_box("model_b", "MODEL", "same box", seed=205)
    W_("dial_hand", 10, 50, f"<svg width='10' height='50'><path d='M5 44 L5 5' stroke='{RED}' stroke-width='9' stroke-linecap='round'/></svg>")
    word("h_train", "TRAINING", 60, hl=True)
    word("h_rerun", "RERUN CHECKS", 60, hl=True, hlc="#cfe0ea")
    W_("mini_grader", 200, 260, board(16, 46, 160, 190, KRAFT, seed=221, edge=7) + f"<div class='a' style='left:40px;top:88px;width:112px;height:118px;background:#6d4c29;box-shadow:inset 0 8px 10px rgba(20,10,0,.5)'></div>"
       + "".join(f"<div class='a' style='left:28px;top:{100 + i * 50}px;width:136px;height:32px;background:#fbf4e4;border:4px solid {WARM}'></div><div class='a' style='left:134px;top:{105 + i * 50}px;width:20px;height:20px;border-radius:50%;background:#3fbf6a;border:3px solid {WARM}'></div>" for i in range(2))
       + f"<div class='a' style='left:72px;top:6px;{bulb(44, 'green', False)}'></div>")
    for i, u in enumerate((.1, .45, .8, 1.0)):
        house(f"tiny{i}", 104, 92, u, seed=230 + i)
    scrib("l_rl", "agentic reinforcement learning", 44)
    scrib("l_pt", "= a kind of post-training", 44, RED)
    slip("l_self", "changes the model", 46, tone="#dff0df", color=GREEN, seed=8, tp=None)
    slip("l_only", "only a score", 46, tone="#e4eef3", color="#2f5c78", seed=9, tp=None)
    slip("scorecard", "SCORE<br>7 / 10" + ILL, 52, 220, cls="marker", seed=12, tp="sage", h=196)
    W_("bigtape", 380, 90, "<div class='a' style='left:8px;top:14px;width:360px;height:58px;background:repeating-linear-gradient(92deg,rgba(255,255,255,.12) 0 3px,transparent 3px 9px),linear-gradient(180deg,#e9d9ae,#d8c188);clip-path:polygon(0 8%,2% 30%,0 48%,2% 70%,0 96%,98% 100%,100% 78%,98% 55%,100% 33%,98% 0);filter:drop-shadow(3px 5px 4px rgba(0,0,0,.3))'></div>" + T(40, 20, "no change inside", 38, WARM, "kalam"))
    # P08
    slip("by_auth", "reported by CodingDINO's authors", 42, seed=15, tp="sage")
    house("d_before", 236, 246, .12, "before", RED, 241)
    house("d_after", 236, 246, .86, "after training", GREEN, 242)
    for i in range(7):
        house(f"chip{i}", 82, 72, .15 + .13 * i, seed=250 + i)
    W_("w_renders", 190, 96, T(6, 4, "renders", 44, "#3c352c", "kalam") + f"<div class='a' style='left:8px;top:60px'>{ILL}</div>")
    word("w_core", "GRADE IT  →  PRACTICE IT", 60, hl=True)
    # P09–P10
    for i, t in enumerate(("different<br>training data", "more time<br>to think")):
        slip(f"q{i}", t, 52, 350, ("#fff6cf", "#e4eef3")[i], seed=31 + i, tp=("cream", "sage")[i], h=190)
    word("qm", "?", 130, RED)
    slip("norecipe", "these results<br>can't tell us", 50, tone="#fff0ea", color=RED, seed=35)
    W_("magnifier", 190, 190, f"<div class='a' style='left:108px;top:104px;width:28px;height:90px;border-radius:9px;background:linear-gradient(90deg,#a5652f,#6f3f18);border:5px solid {WARM};transform:rotate(-45deg);transform-origin:50% 0'></div>"
       f"<div class='a' style='left:8px;top:8px;width:118px;height:118px;border-radius:50%;border:11px solid {WARM};background:radial-gradient(circle at 35% 30%,rgba(255,255,255,.85),rgba(190,225,235,.35))'></div>")


def play(z, desk, light, train):
    L = 2640            # light 站的原点
    # ================= P05 沿着例子走一圈
    t = p0("P05")
    z.walk(40.62, 42.1, desk, 2376, "slap", "right")
    z.walk(42.75, 43.9, light, 20, "point", "left")
    cam(40.9, 43.9, desk, 2540, 1.14)
    for n, dt in (("recipe", 0), ("nosay", .06)):      # 经过时顺手揭走
        ext(n, "translateY" if n == "nosay" else "y", [(42.32 + dt, 0 if n == "nosay" else None), (42.85 + dt, -640)])
    for e in bs.ELS:
        n = e["id"].rsplit("-", 1)[0]
        if n in ("nosay", "recipe"):
            e["show"] = [dict(e["show"][0], to=42.93)]
    for i in range(3):
        ext(f"code{i}", "opacity", [(42.0, None), (42.4, 0), (657.15, 0), (657.5, 1), (672.3, 1), (672.7, 0), (676.97, 0), (677.3, 1)])
    for n in ("t3d_q", "tcode_q"):
        ext(n, "opacity", [(42.0, None), (42.5, 0)])
    ext("opensheet", "opacity", [(42.2, None), (42.8, 1), (100.6, 1), (101.4, .4), (113.3, .4), (113.6, 0), (657.15, 0), (657.6, 1), (672.3, 1), (672.7, 0), (676.97, 0), (677.3, 1)])
    for n in ("t3d", "tcode"):
        ext(n, "opacity", [(42.2, None), (42.8, 1), (54.0, 1), (54.5, 0), (100.6, 0), (101.4, .4), (113.3, .4), (113.6, 0), (657.15, 0), (657.6, 1), (672.3, 1), (672.7, 0), (676.97, 0), (677.3, 1)])
    for e in bs.ELS:        # 两页指回机器的地面长线在字幕带上沿，小样讲完就淡掉
        if e["type"] == "path" and 1300 < e["x"] < 1900 and e["y"] > 560:
            e["opacity"] = dict(keys=[dict(t=0.0, v=1, ease="linear"), dict(t=40.85, v=1, ease="linear"), dict(t=41.2, v=0, ease="linear")])
            e["show"] = [dict(e["show"][0], to=41.22)]
    for e in bs.ELS:        # 否认条下的红线、两只小勾、作废划线，跟着纸一起拿走
        if e["type"] == "path" and (e["y"] < 240 and e["x"] > 2000 or 2100 < e["x"] < 2200 and 350 < e["y"] < 480):
            up, t_ = (8, 42.38) if e["y"] < 150 else (0, 42.32)          # 红线跟着纸一起走，不提前消失
            e["translateY"] = K((t_, 0), (t_ + .53, -640 - (up or 300)))
            e["show"] = [dict(e["show"][0], to=42.93)]
    z.act(44.3, "present", "left")
    hd = desk.put("cdino", 1790, 8, w("P05", "CodingDINO"), "stamp", .3)
    hs = desk.put("cdino_s", 1800, 124, w("P05", "CodingDINO") + .55, "wipe", .6)
    tg = desk.put("lab_target", 1774, 520, w("P05", "image"), "stamp", .25, rot=2)
    z.walk(47.45, 47.9, desk, 2612, "point", "left")
    ty = w("P05", "writes")
    ks = [desk.put(f"kode{i}", 2196, 323 + i * 70, ty + .1 + i * .42, "wipe", .36) for i in range(3)]
    tab = light.put("table", 67, 122)
    # 渲染：把打印出来的图从代码页右边展开，再推上灯箱
    tr = w("P05", "renders")
    z.walk(tr - .55, tr - .1, desk, 2440, "push", "right")
    rd = light.add(E(dict(type="frames", id=_id("rend1"), src=A["rend1"]["src"], fps=30, count=20, width=500, height=350, x=-121, y=193, clock=dict(start=59.0, end=59.68)), tr, "wipe", .34))
    g = z.glide(tr + .4, tr + 1.15, desk, 2698, "right")
    rd.follow("x", [(a, -121 + v) for a, v in g])
    # 比对：目标图的绿轮廓揭下来，盖到渲染图上
    tc = w("P05", "compares")
    gh = light.put("ghost", 137, 193, tc, "left", .6)
    z.act(tc, "point", "right")
    te = w("P05", "edits")
    mis = light.ring(290, 250, 130, 60, te - .35)
    ar = light.arrow([(50, 110), (0, 78), (-60, 92), (-100, 150), (-112, 260), (-120, 372), (-150, 414)], te - .1, .4, REDPEN)
    dim(te, .3, ks[0], ks[2])
    st1 = desk.strike(2198, 425, 2430, 414, te + .5, 9)
    z.walk(te + .05, te + .5, desk, 2540, "point", "left")
    ks[1].to(te + .95, .2, op=0)
    dim(te + .95, 0, st1, d=.2)
    fx = desk.put("kode3", 2196, 393, te + 1.1, "wipe", .4)

    # ================= P06 两问：跑没跑、像不像
    cam(53.95, 55.2, light, 330, 1.2)
    for e in (hd, hs):          # 镜头移走后标题只剩半截，先收掉，回到这页再露面
        e.to(54.0, .5, op=.004)
        e.to(101.0, .4, op=1)
    r1 = light.put("tab_runs", 98, 22, w("P06", "run"), "pop", .3)
    L1 = light.put("led_off", 98 + 190, 4, w("P06", "run"), "cut", src=dict(steps=[dict(t=0, v=A["led_off"]["src"]), dict(t=w("P06", "runs"), v=A["led_amber"]["src"]), dict(t=w("P06", "works"), v=A["led_green"]["src"]), dict(t=w("P06", "not"), v=A["led_red"]["src"]), dict(t=63.72, v=A["led_green"]["src"])]))
    r2 = light.put("tab_match", 388, 22, w("P06", "picture"), "pop", .3)
    L2 = light.put("led_off", 388 + 262, 4, w("P06", "picture"), "cut", src=dict(steps=[dict(t=0, v=A["led_off"]["src"]), dict(t=w("P06", "visual"), v=A["led_amber"]["src"]), dict(t=67.2, v=A["led_green"]["src"])]))
    z.walk(54.2, 54.7, light, 14, "point", "right")
    dim(55, .5, mis, ar)
    dim(w("P06", "runs") - .2, 0, mis, ar)          # 改过的代码要重跑，旧的红圈收掉
    ks[2].dim(w("P06", "runs"), 1, .2)
    z.act(57.6, "point", "right")
    tw = w("P06", "works")
    z.act(tw, "present", "right")
    # 另一种情况：第 2 行写坏了，跑不起来。没有图，只有错误单
    tn, tfx = w("P06", "not"), 63.6
    z.walk(tn - .75, tn + .1, light, 775, "surprise", "right")
    fx.gone(tn - .2)
    light.put("kode4", 2196 - L, 393, tn - .2, "wipe", .25).gone(tfx)          # 这几笔在代码页上，小炸人在灯箱右边
    light.pen([(2202 - L, 449), (2320 - L, 453), (2440 - L, 447)], tn + .05, .25, REDPEN, 8).gone(tfx)
    fx = light.put("kode3", 2196 - L, 393, tfx, "wipe", .3)
    rd.to(tn, .25, sc=.9, op=0).gone(tn + .3)
    gh.to(tn, .25, sc=.9, op=0)
    er = light.put("err_run", 716, 120, tn + .3, "up", .3, rot=1.5)
    z.act(tn + .9, "present", "right")
    # 改回来：又能跑，图重新印出来
    er.away(tfx - .1, dx=300, dy=-260)
    rd2 = light.add(E(dict(type="frames", id=_id("rend2"), src=A["rend2"]["src"], fps=20, count=21, width=500, height=350, x=137, y=193, clock=dict(start=66.05, end=67.12)), tfx + .12, "wipe", .4))
    light.els.remove(rd2), light.els.insert(light.els.index(gh), rd2)          # 绿轮廓压在图上面
    gh.to(tfx + .3, .25, op=1, sc=1.0)
    # 视觉分往上涨
    tv = w("P06", "training")
    z.walk(tv, tv + .75, light, -20, "present", "right")
    bf = light.put("bar_frame", 100, 590, tv + .2, "up", .4)
    fl = light.put("bar_fill", 112, 604, tv + .6, "cut")
    fl.d["wipe"] = K((tv + .6, .02), (w("P06", "visual"), .04), (w("P06", "visual") + .8, .42, "cubic"), (66.1, .42), (67.15, .95, "cubic"))
    sc_t = light.put("score_t", 690, 590, w("P06", "visual"), "wipe", .35)
    z.act(w("P06", "grades"), "point", "right")
    z.walk(65.9, 66.15, light, 14, "present", "right")
    tk0 = light.tick(730, 290, 67.2, 1.6)
    away(67.72, sc_t, tk0, gap=.04, dy=-420)

    # ================= P07 训练：转的是模型自己的旋钮
    z.walk(67.75, 69.6, train, 790, "point", "left")
    cam(67.8, 69.9, train, 560, 1.2)
    train.put("h_train", 160, -24, 68.3, "wipe", .5)
    b = train.put("model_b", 244, 150, 79.0, "cut")
    bd = dials(train, 244, 150, t=79.0)
    sh = []
    ma = train.put("model_a", 244, 150)
    ad = dials(train, 244, 150)
    mg = train.put("mini_grader", -10, 190, 67.95, "pop", .3)
    cx, cy_, rx, ry = 400, 325, 330, 205
    T0, P = 68.6, 3.2
    for i in range(4):          # 考卷绕着模型箱转：出箱 → 过机器 → 回箱
        e = train.put("tiny0", 0, 0, T0 + i * .8, "cut")
        steps_, pts = [(T0 + i * .8, "tiny0")], []
        a = 0.0
        while T0 + i * .8 + a < 80.2:
            tt = T0 + i * .8 + a
            u = a / P
            an = -math.pi / 2 - 2 * math.pi * u
            pts.append((tt, cx - 64 + rx * math.cos(an), cy_ - 58 + ry * math.sin(an)))
            k = int(u + .72)
            nm = f"tiny{min(3, k)}"
            if steps_[-1][1] != nm:
                steps_.append((tt, nm))
            a += .1
        e.follow("x", [(q, x) for q, x, _ in pts]).follow("y", [(q, y) for q, _, y in pts])
        e.d["src"] = dict(steps=[dict(t=round(q, 3), v=A[n]["src"]) for q, n in steps_])
        e.gone(80.2)
        sh.append(e)
    for k in range(5):          # 每过一张，旋钮转一格
        for j, h in enumerate(ad):
            h.to(70.6 + k * 1.9 + j * .12, .4, rot=-50 + j * 14 + (k + 1) * (22 - j * 3))
    z.walk(71.1, 71.5, train, 740, "present", "left")
    rl = train.put("l_rl", 60, 572, w("P07", "agentic"), "wipe", .8)
    pt = train.put("l_pt", 100, 618, w("P07", "post-training"), "wipe", .6)
    ckm = train.ring(400, 376, 168, 62, w("P07", "updates"))
    z.act(w("P07", "updates"), "point", "left")
    # 拉出第二只箱子
    td = w("P07", "difference")
    z.walk(td, td + .4, train, 653, "push", "left")
    cam(td + .5, td + 2.3, train, 1055, 1.05)
    g = z.glide(td + .55, td + 2.1, train, 1449, "left")
    for e, x0 in [(b, 244)] + [(q, q.now["x"]) for q in bd]:
        e.follow("x", [(a, x0 + v) for a, v in g])
    for e in (rl, pt):
        e.to(td - .1, .3, op=0, ease="linear").gone(td + .25)
    h2 = train.put("h_rerun", 940, -24, td + 2.2, "wipe", .4)
    ls = train.put("l_self", 200, 520, w("P07", "itself"), "stamp", .3, rot=-2)
    z.act(w("P07", "rerunning") - .1, "point", "left")
    g2 = train.put("mini_grader", 800, 200, w("P07", "rerunning"), "pop", .3)
    q = train.put("tiny3", 850, 290, w("P07", "checks"), "down", .45)
    q.to(w("P07", "checks") + .75, .5, y=420, op=0)
    sc = train.put("scorecard", 790, 448, w("P07", "scores"), "down", .35)
    z.walk(82.2, 82.5, train, 1450, "point", "left")
    z.act(w("P07", "won't") - .3, "slap", "left")
    tp_ = train.put("bigtape", 1020, 446, w("P07", "won't"), "stamp", .25, rot=-3)
    lo = train.put("l_only", 1000, 536, w("P07", "won't") + .45, "wipe", .5)

    q.gone(84)
    dim(86.3, .3, *[e for e in train.els if e not in sh and e is not q], d=.8)

    # ================= P08 回到灯箱：第一稿更准、重画更少
    z.walk(86.2, 87.9, light, 815, "present", "left")
    cam(86.3, 88.1, light, 360, 1.2)
    for e in (rd2, gh, bf, fl, r1, r2, L1, L2):
        e.gone(86.75 if e in (bf, fl) else 88.45)
    ba = light.put("by_auth", 60, 10, 88.45, "slide", .4)
    z.act(88.4, "point", "left")
    z.walk(89.0, 89.5, light, 690, "point", "left")
    db = light.put("d_before", 130, 200, w("P08", "improves"), "right", .5, rot=-2)
    da = light.put("d_after", 380, 200, w("P08", "initial"), "right", .6, rot=1.5)
    z.act(91.4, "present", "left")
    wr = light.put("w_renders", 64, 606, w("P08", "cuts") - .5, "wipe", .3)
    z.walk(91.3, 91.8, light, 880, "point", "left")
    ch = [light.put(f"chip{i}", 262 + i * 80, 606, w("P08", "cuts") - .35 + i * .07, "pop", .25) for i in range(7)]
    tk = w("P08", "cuts") + .3
    xs = []
    for j, i in enumerate((6, 5, 4, 3, 2)):
        xs.append(light.cross(278 + i * 80, 630, tk + .1 + j * .22, 58))
        ch[i].to(tk + .75 + j * .22, .45, dy=90, rot=14, op=0)
        xs[-1].to(tk + .75 + j * .22, .45, dy=90, op=0)
    z.walk(94.2, 95.2, light, 20, "point", "right")
    dim(94.6, .3, wr, ch[0], ch[1], ba)
    tl = w("P08", "grade")
    k1 = light.put("tab_runs", 98, 22, 95.6, "pop", .3)
    k2 = light.put("tab_match", 388, 22, 95.75, "pop", .3)
    ba.gone(95.6)
    for x, tt in ((98 + 190, tl), (388 + 262, tl + .5)):
        light.put("led_off", x, 4, 95.75, "cut", src=dict(steps=[dict(t=0, v=A["led_off"]["src"]), dict(t=tl - .4, v=A["led_amber"]["src"]), dict(t=round(tt, 3), v=A["led_green"]["src"])])).gone(240)
    db.to(tl + .6, .4, op=.35)
    away(97.8, wr, ch[0], ch[1], dy=120)
    wc = light.put("w_core", 72, 606, w("P08", "practice"), "wipe", .7)
    wc.to(w("P08", "practice") + .01, .01, sc=.72)
    wc.d["style"] = dict(transformOrigin="0% 50%")

    # ================= P09 OpenAI 没说过：线在 THEORY 牌前停住
    z.walk(100.9, 102.5, desk, 1870, "point", "left")
    cam(101.0, 102.7, desk, 1740, 1.2)
    ext("tag", "opacity", [(101.0, None), (101.5, 1), (112.6, 1), (113.2, .45), (113.3, .45), (113.6, 0), (657.15, 0), (657.6, 1)])
    ext("tag_astra", "opacity", [(101.0, None), (101.5, 1), (112.6, 1), (113.2, .45), (113.3, .45), (113.6, 0), (657.15, 0), (657.6, 1)])
    ext("theory", "opacity", [(101.0, None), (101.5, 1), (113.3, 1), (113.6, 0), (657.15, 0), (657.6, 1)])
    for e in (hd, hs):
        e.now["opacity"] = 1
        e.to(101.5, .2, op=.35)
    for e in bs.ELS:        # 小样里圈 THEORY 的红圈，跟着牌子一起收、一起露面
        if e["id"] == "pen-028":
            e["opacity"]["keys"] += K((113.3, .45), (113.6, 0), (657.15, 0), (657.6, 1))["keys"]
    dim(100.8, .35, tg, *[k for k in ks if k is not ks[1]], fx)
    tsay = w("P09", "hasn't")
    ln = desk.arrow([(2280, 214), (2120, 200), (1960, 208), (1850, 206)], w("P09", "Still"), .7, WARM, 9)
    bar_ = desk.pen([(1826, 128), (1834, 200), (1826, 282)], tsay, .22, REDPEN, 15)
    rg = desk.ring(1560, 310, 186, 60, w("P09", "said"), seed=15)
    z.act(tsay, "shrug", "left")
    z.act(tsay + 1.1, "point", "left")
    z.walk(106.9, 107.4, desk, 1960, "present", "right")
    q0 = desk.put("q0", 1985, 60, w("P09", "different"), "slide", .4, rot=-2)
    q1 = desk.put("q1", 2110, 264, w("P09", "time"), "slide", .4, rot=2)
    m0 = desk.put("qm", 2330, 50, w("P09", "data") + .1, "stamp", .25, rot=8)
    m1 = desk.put("qm", 2400, 264, w("P09", "think") + .1, "stamp", .25, rot=-6)
    z.act(w("P09", "These") - .1, "shrug", "right")
    nr = desk.put("norecipe", 2072, 498, w("P09", "can't"), "slide", .35, rot=-1)
    for e in (q0, q1, m0, m1, nr, ln, ln.mate, bar_, hd, hs, tg, fx, ks[0], ks[2], st1):
        e.gone(130)
    for e in (hd, hs, tg, fx, ks[0], ks[2]):          # 考卷收掉时，上面的字一起收
        e.to(113.3, .3, op=0)
    return dict(tab=tab, p8=(db, da, k1, k2, wc), train=(ma, ad, b, bd, mg, g2, ls, lo, tp_, sc, rl, pt, ckm, h2), rg=rg)


def _id(n):
    import film_kit
    return film_kit._id(n)
