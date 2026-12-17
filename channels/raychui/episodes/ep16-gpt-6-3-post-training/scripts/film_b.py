"""P10–P19：马自达车头与风洞 → 内部模型和 Astra 的成绩 → 剪报板 → 拔掉渲染器 → 订阅票。"""
from film_kit import *
from film_kit import _id
from film_a import ILL, house, lampdot, model_box, movie, dials
from machine_kit import scene3d

MAN = {c["clip_id"]: c for c in json.loads((bs.RUN / f"v3/{bs.SLUG}/clip_manifest.json").read_text())["clips"]}
QBOX = {}
CARW, CARH, NW = 1000, 340, 250        # 整车宽高；车头件宽


def top(x, u=1.0):
    """车顶轮廓：x 处车身上沿的 y（车头朝左，0 = 鼻尖）。"""
    pts = [(0, 205 - 22 * u), (40, 168 - 14 * u), (110, 140 - 6 * u), (250, 118), (360, 100), (470, 38), (560, 18), (690, 20), (800, 62), (910, 96), (985, 108), (1000, 150)]
    if x <= 0:
        return pts[0][1]
    for (a, p), (b, q) in zip(pts, pts[1:]):
        if a <= x <= b:
            k = (x - a) / (b - a)
            return p + (q - p) * k * k * (3 - 2 * k)
    return 150


def nose_svg(u, sw=7, fill="#d7402d", hatch=False, kx=1.0):
    n = [(x, top(x, u)) for x in range(4, NW + 1, 12)] + [(NW, top(NW, u))]
    p = "M" + " L".join(f"{x:.0f} {y:.1f}" for x, y in n) + f" L{NW} 262 L96 262 Q{30 - 12 * u:.0f} 262 {14 - 6 * u:.0f} {236 - 4 * u:.0f} Q{-4 + 2 * u:.0f} {214 - 8 * u:.0f} 4 {top(4, u):.0f}Z"
    lamp = f"<path d='M60 {top(60, u) + 26:.0f} Q104 {top(60, u) + 6:.0f} 150 {top(120, u) + 20:.0f} L140 {top(120, u) + 36:.0f} Q100 {top(60, u) + 34:.0f} 60 {top(60, u) + 26:.0f}Z' fill='#fff6d8' stroke='{WARM}' stroke-width='4'/>"
    grill = f"<path d='M22 {222 - 4 * u:.0f} L86 226 M26 {238 - 4 * u:.0f} L90 242' stroke='{WARM}' stroke-width='7' stroke-linecap='round'/>"
    ht = "".join(f"<path d='M{20 + i * 34} 262 L{70 + i * 34} 130' stroke='#2f9a55' stroke-width='9' opacity='.8'/>" for i in range(6)) if hatch else ""
    return f"<defs><clipPath id='np'><path d='{p}'/></clipPath></defs><path d='{p}' fill='{fill}' stroke='{WARM}' stroke-width='{sw}' stroke-linejoin='round'/><g clip-path='url(#np)'><path d='M0 262 L{NW} 262 L{NW} 236 L0 240Z' fill='rgba(0,0,0,.18)'/>{ht}</g>{lamp}{grill}"


def body_svg():
    n = [(x, top(x)) for x in range(NW, CARW + 1, 14)] + [(CARW, 150)]
    p = "M" + " L".join(f"{x:.0f} {y:.1f}" for x, y in n) + f" L996 236 Q990 262 960 262 L{NW} 262Z"
    win = "M392 104 L476 48 Q560 30 628 32 L628 104Z M646 33 Q716 34 782 72 L800 104 L646 104Z"
    wheel = lambda x: f"<circle cx='{x}' cy='262' r='62' fill='#2b2722' stroke='{WARM}' stroke-width='6'/><circle cx='{x}' cy='262' r='33' fill='#d9d2c4' stroke='{WARM}' stroke-width='5'/>" + "".join(f"<path d='M{x} 262 L{x + 30 * math.cos(a):.0f} {262 + 30 * math.sin(a):.0f}' stroke='{WARM}' stroke-width='5'/>" for a in [i * 1.2566 for i in range(5)])
    return (f"<path d='{p}' fill='#d7402d' stroke='{WARM}' stroke-width='7' stroke-linejoin='round'/><path d='{win}' fill='#cfe3ea' stroke='{WARM}' stroke-width='5'/>"
            f"<path d='M637 110 L634 250 M{NW} 190 L960 176' stroke='{WARM}' stroke-width='4' fill='none'/><path d='M700 150 h46' stroke='{WARM}' stroke-width='7' stroke-linecap='round'/><path d='M952 128 h40 v26 h-40z' fill='#ffd9cf' stroke='{WARM}' stroke-width='4'/>" + wheel(345) + wheel(830))


def stream(name, x0, x1, wid, h, dy, messy=0.0, lines=6, n=30, gap=26, u=1.0, wake=None):
    """贴着车身流过的空气：一截截手绘短线沿流线走；messy 让尾部打卷。"""
    import random
    r = random.Random(5)
    path = []
    for k in range(lines):
        pts = []
        for i in range(61):
            x = x0 + (x1 - x0) * i / 60
            b = top(x, u) if x < CARW else 150 + (x - CARW) * .1
            near = 1 if x > -40 else max(0, 1 - (-40 - x) / 160)
            y = (190 - k * gap * 1.05) * (1 - near) + (b - 16 - k * gap * (.8 + .12 * k / lines)) * near
            if wake is not None and x > wake:
                q = (x - wake) / (x1 - wake)
                y += messy * q * 46 * math.sin(q * 11 + k * 1.7) + messy * q * 60 * (k < 3) * math.sin(k + q * 5)
            pts.append((x - x0, y + dy))
        path.append(pts)
    fr = []
    for f in range(n):
        s = ""
        for k, pts in enumerate(path):
            ph = (f / n + k * .37) % 1
            for j in range(-1, 6):
                a, b = int((j + ph) * 12), int((j + ph) * 12) + 7
                seg = pts[max(0, a):max(0, min(60, b)) + 1]
                if len(seg) > 1:
                    s += f"<path d='M{' L'.join(f'{x:.1f} {y:.1f}' for x, y in seg)}' fill='none' stroke='{'#2f7fa8' if not (messy and seg[0][0] + x0 > (wake or 1e9)) else '#b6422d'}' stroke-width='{6.5 - k * .5:.1f}' stroke-linecap='round'/>"
        if messy:
            for c, (ex, ey, er) in enumerate(((.5, 70, 44), (.78, 150, 58), (.62, 215, 34))):
                cx = (wake - x0) + (x1 - wake) * ex
                a0 = f / n * 360 + c * 90
                sp = " L".join(f"{cx + er * (i / 26) * math.cos(math.radians(a0 + i * 24)):.1f} {ey + dy + er * (i / 26) * math.sin(math.radians(a0 + i * 24)):.1f}" for i in range(4, 27))
                s += f"<path d='M{sp}' fill='none' stroke='#b6422d' stroke-width='6' stroke-linecap='round'/>"
        fr.append(f"<svg width='{wid}' height='{h}' viewBox='0 0 {wid} {h}'>{s}</svg>")
    movie(name, wid, h, fr)


def assets():
    W_ = lib.add
    slip("sign_clues", "PUBLIC CLUES", 62, cls="marker", seed=41, tp="kraft")
    # ---- 马自达
    slip("mazda", "OpenAI × Mazda report", 48, seed=43, icon=True, tp="sage")
    blades = [f"<svg width='210' height='210' viewBox='0 0 210 210'><g transform='rotate({i * 7.5} 105 105)'>" + "".join(f"<path d='M105 105 Q{105 + 70 * math.cos(a - .5):.0f} {105 + 70 * math.sin(a - .5):.0f} {105 + 86 * math.cos(a):.0f} {105 + 86 * math.sin(a):.0f} Q{105 + 60 * math.cos(a + .45):.0f} {105 + 60 * math.sin(a + .45):.0f} 105 105Z' fill='#7fb0c4' stroke='{WARM}' stroke-width='5'/>" for a in [j * math.pi / 2 for j in range(4)]) + "</g></svg>" for i in range(12)]
    movie("fan", 250, 400, [f"<div class='a' style='left:20px;top:20px'>{b}</div>" for b in blades],
          pre=f"<div class='a' style='left:102px;top:210px;width:44px;height:160px;background:linear-gradient(90deg,#8a6238,#c9a06c);border:6px solid {WARM}'></div>" + board(44, 356, 160, 28, KRAFT, seed=44, edge=6) + f"<div class='a' style='left:12px;top:12px;width:226px;height:226px;border-radius:50%;background:#f3ead6;border:11px solid {WARM}'></div>",
          post=f"<div class='a' style='left:106px;top:106px;width:38px;height:38px;border-radius:50%;background:#d0512f;border:5px solid {WARM}'></div>")
    movie("nose", 290, 290, [f"<svg width='290' height='290' viewBox='-10 -10 290 290'>{nose_svg(-1.6 + 2.6 * i / 23)}</svg>" for i in range(24)])
    W_("nose_h", 290, 290, f"<svg width='290' height='290' viewBox='-10 -10 290 290'>{nose_svg(1, hatch=True)}</svg>")
    W_("carbody", 780, 336, f"<svg width='780' height='336' viewBox='{NW - 6} -10 780 336'>{body_svg()}</svg>")
    stream("air_nose", -130, 420, 550, 330, 40, u=.3)
    stream("air_car", -130, 1270, 1400, 380, 60, u=1.0)
    stream("air_wake", -130, 1360, 1490, 380, 60, messy=1.25, u=1.0, wake=1000)
    word("w_foam", "OpenFOAM", 50)
    slip("result", "result<br>→ next shape", 42, tone="#e4eef3", seed=47, tp=None)
    for i in range(10):
        W_(f"nz{i}", 116, 116, f"<svg width='116' height='116' viewBox='-14 70 290 220'>{nose_svg(-.8 + i * .28, sw=12, fill=('#d7402d', '#e0823a', '#5b8fa8', '#7aa36a', '#d9b24a')[i % 5])}</svg>")
    W_("clock", 190, 190, f"<div class='a' style='left:15px;top:15px;width:156px;height:156px;border-radius:50%;background:#fffdf6;border:9px solid {WARM};box-shadow:4px 7px 6px rgba(40,28,14,.3)'></div>" + T(15, 68, "24 h", 48, RED, wid=156, align="center"))
    W_("clock_hand", 14, 74, f"<svg width='14' height='74'><path d='M7 68 L7 6' stroke='{RED}' stroke-width='9' stroke-linecap='round'/></svg>")
    word("l_lpd", "LOCAL PRESSURE DEFICIT", 48, hl=True)
    scrib("l_prod", "production panel", 40)
    scrib("l_astra", "Astra's shape", 40)
    W_("hb_prod", 700, 60, f"<div class='a' style='left:4px;top:4px;width:688px;height:48px;border:5px solid {WARM};border-radius:7px;background:#c9bda6'></div>")
    W_("hb_new", 612, 60, f"<div class='a' style='left:4px;top:4px;width:600px;height:48px;border:5px solid {WARM};border-radius:7px;background:repeating-linear-gradient(110deg,#3f9e60 0 14px,#5fb77b 14px 28px)'></div>")
    word("n128", "−12.8%", 108, GREEN)
    slip("c128", "NOSE ONLY<br>local pressure<br>deficit −12.8%", 46, 450, cls="marker", color=GREEN, seed=49, tone="#eef7ea", tp="cream")
    slip("cdrag", "WHOLE CAR<br>total drag up", 52, cls="marker", color=RED, seed=50, tone="#fff0ea", tp="cream")
    word("w_whole", "not whole-car drag", 50, RED)
    scrib("w_wake", "messy wake", 46, RED)
    W_("uparrow", 120, 250, f"<svg width='120' height='250'><path d='M60 240 L60 40 M20 84 L60 22 L100 84' fill='none' stroke='{REDPEN}' stroke-width='22' stroke-linecap='round' stroke-linejoin='round'/></svg>")
    # ---- 成绩对照
    flow = "".join(f"<path d='M20 {60 + i * 26} Q110 {30 + i * 30} 240 {58 + i * 26}' fill='none' stroke='#2f7fa8' stroke-width='6' stroke-linecap='round'/>" for i in range(3)) + f"<path d='M70 128 Q130 70 210 128Z' fill='#d7402d' stroke='{WARM}' stroke-width='5'/>"
    beam = f"<path d='M24 60 Q130 66 240 122' fill='none' stroke='{WARM}' stroke-width='26'/><path d='M24 60 Q130 66 240 122' fill='none' stroke='#e0823a' stroke-width='15'/><path d='M18 20 V110' stroke='{WARM}' stroke-width='12'/><path d='M226 24 V84 M208 66 L226 90 L244 66' stroke='{REDPEN}' stroke-width='8' fill='none'/>"
    arm = f"<path d='M70 140 L70 92 L140 44 L206 84' fill='none' stroke='{WARM}' stroke-width='26' stroke-linejoin='round'/><path d='M70 140 L70 92 L140 44 L206 84' fill='none' stroke='#7fb0c4' stroke-width='14' stroke-linejoin='round'/><path d='M206 84 L230 74 M206 84 L222 106' stroke='{WARM}' stroke-width='9'/><circle cx='70' cy='92' r='10' fill='#fff' stroke='{WARM}' stroke-width='5'/><circle cx='140' cy='44' r='10' fill='#fff' stroke='{WARM}' stroke-width='5'/>"
    for i, (d, t) in enumerate(((flow, "fluid"), (beam, "structure"), (arm, "robotics"))):
        W_(f"sim{i}", 320, 270, paper(16, 14, 284, 238, f"<svg class='a' style='left:10px;top:14px' width='264' height='156' viewBox='0 0 264 156'>{d}</svg>" + T(0, 176, t, 44, WARM, "kalam", 284, "center"), 61 + i) + tape("cream", 110, 2, 96, -4 + i * 4))
    W_("tray", 470, 170, board(16, 60, 430, 84, KRAFT, seed=65, edge=10, inner=T(0, 14, "TRAINING TASKS", 44, wid=430, align="center")))
    model_box("internal", "INTERNAL MODEL", "OpenAI", seed=66, wid=400, h=270)
    slip("unseen", "unseen<br>task", 48, tone="#efe4f5", seed=67)
    word("l_int", "INTERNAL MODEL", 46)
    word("l_ast", "GPT-6.3 ASTRA", 46)
    W_("sb_int", 794, 80, f"<div class='a' style='left:4px;top:6px;width:780px;height:62px;border:6px solid {WARM};border-radius:8px;background:repeating-linear-gradient(110deg,#4f93b5 0 16px,#6eabc8 16px 32px)'></div>")
    W_("sb_ast", 390, 66, f"<div class='a' style='left:4px;top:6px;width:375px;height:46px;border:6px solid {WARM};border-radius:8px;background:repeating-linear-gradient(110deg,#b9ae98 0 16px,#cfc5b0 16px 32px)'></div>")
    W_("handle", 44, 110, f"<div class='a' style='left:8px;top:6px;width:26px;height:94px;border-radius:9px;background:linear-gradient(90deg,#d0512f,#8e2a17);border:5px solid {WARM}'></div>")
    for n, t, s in (("n26", "0.26", 80), ("n52", "0.52", 96), ("n2125", "0.21–0.25", 66)):
        word(n, t, s, "#2f5c78" if n != "n2125" else "#6b6052")
    scrib("l_axis", "average score, with more time to reason", 40)
    slip("howtr", "how Astra was trained?", 50, seed=69, icon=True)
    # ---- 剪报板
    slip("who", "CodingDINO", 66, 620, cls="marker", seed=71, tp="kraft", h=230)
    scrib("who2", "by Qize Yu + co-authors<br>independent, open source", 44)
    slip("noexp", "an Astra experiment", 48, seed=72)
    slip("norel", "an OpenAI release", 48, seed=73, icon=True, tp="sage")
    for i, t in enumerate(("SVG", "HTML", "Three.js", "Blender")):
        wood(f"fmt{i}", t, 190 if i < 2 else 230, 84, 46, seed=75 + i)
    for c in ("CL01", "CL02", "CL03", "CL04", "CL05"):
        QBOX[c] = lib.quote(c, MAN[c]["png_path"], MAN[c]["width"])
    house("mainex", 300, 270, 1, "main example", GREEN, 80)
    house("pr0", 270, 236, .12, "compare", RED, 81)
    movie("pr1", 294, 260, [paper(10, 10, 270, 236, f"<div class='a' style='left:12px;top:12px;width:246px;height:168px;border:4px solid {WARM};overflow:hidden'>{scene3d(238, 160, .5 + .5 * i / 23, scale=40, line=2)}</div>" + T(0, 190, "edit", 32, RED, "kalam", 270, "center"), 82) for i in range(24)])
    house("pr2", 270, 236, 1, "render again", GREEN, 83)
    house("pr3", 270, 236, 1, "single pass", WARM, 83)
    W_("scoretray", 660, 420, board(16, 14, 610, 366, KRAFT, seed=85, edge=10) + T(16, 18, "TRAINING SCORE", 46, wid=610, align="center"))
    wood("tok0", "VALID FINISH + RENDER?", 570, 76, 40, seed=86)
    wood("tok1", "MATCHES?", 290, 76, 46, seed=87)
    for n, t, c in (("g_yes", "yes", GREEN), ("g_no", "no", RED)):
        scrib(n, t, 44, c)
    house("unfin", 200, 180, .05, None, seed=88)
    slip("nofin", "no valid finish", 42, tone="#fff0ea", color=RED, seed=89, tp=None)
    word("zero", "0", 120, RED)
    slip("full", "counts", 46, tone="#eef7ea", color=GREEN, seed=90, tp=None)
    deep = "".join(f"<path d='M{60 + i * 46} 250 L{150 + i * 30} 60' stroke='#2f7fa8' stroke-width='5'/>" for i in range(6)) + "".join(f"<path d='M{60 + i * 22} {250 - i * 48} H{290 - i * 4}' stroke='#2f7fa8' stroke-width='5'/>" for i in range(4))
    W_("depth", 350, 290, f"<svg width='350' height='290'>{deep}</svg>")
    scrib("w_depth", "+ depth,<br>some scenes", 46, "#2f5c78")
    # ---- 拔掉渲染器
    word("h_multi", "CodingDINO", 60, hl=True)
    word("h_single", "CodingDINO-Single", 60, hl=True, hlc="#f4c9b8")
    W_("same_w", 1060, 90, "<div class='a' style='left:6px;top:12px;width:1040px;height:62px;background:repeating-linear-gradient(92deg,rgba(255,255,255,.12) 0 3px,transparent 3px 9px),linear-gradient(180deg,#f6dc86,#ebc65a);clip-path:polygon(0 8%,1% 30%,0 48%,1% 70%,0 96%,99% 100%,100% 78%,99% 55%,100% 33%,99% 0);filter:drop-shadow(3px 5px 4px rgba(0,0,0,.3))'></div>" + T(6, 14, "EXACT SAME WEIGHTS", 46, wid=1040, align="center"))
    W_("renderer", 270, 250, board(16, 60, 230, 160, ("#9aa7ad", "#6f7d84"), seed=91, edge=9) + T(16, 112, "RENDERER", 42, "#fff", wid=230, align="center"))
    W_("plug", 92, 60, f"<div class='a' style='left:30px;top:8px;width:50px;height:40px;border-radius:8px;background:#3a3530;border:5px solid {WARM}'></div><div class='a' style='left:4px;top:14px;width:30px;height:8px;background:#d9d2c4;border:3px solid {WARM}'></div><div class='a' style='left:4px;top:34px;width:30px;height:8px;background:#d9d2c4;border:3px solid {WARM}'></div>")
    W_("socket", 62, 96, board(8, 8, 44, 76, ("#fffdf6", "#e6dcc6"), seed=94, edge=0) + "".join(f"<div class='a' style='left:24px;top:{26 + i * 22}px;width:16px;height:9px;background:{WARM}'></div>" for i in range(2)))
    W_("codesheet", 170, 150, paper(10, 10, 146, 126, "".join(f"<div class='a' style='left:16px;top:{20 + i * 24}px;width:{(100, 74, 112, 60)[i]}px;height:10px;border-radius:5px;background:{('#4f93b5', '#3f9e60', '#c9772f', '#8d806c')[i]}'></div>" for i in range(4)), 93, line=True))
    W_("qb_full", 1010, 100, f"<div class='a' style='left:4px;top:4px;width:1000px;height:88px;border:5px solid {WARM};border-radius:7px;background:#cfc5b0'></div>" + T(26, 18, "multi-turn loop", 48, WARM, "kalam"))
    W_("qb_one", 864, 100, f"<div class='a' style='left:4px;top:4px;width:854px;height:88px;border:5px solid {WARM};border-radius:7px;background:repeating-linear-gradient(110deg,#e89a2c 0 14px,#f2b04d 14px 28px)'></div>" + T(26, 18, "single pass, no render", 48, WARM, "kalam"))
    word("n854", "85.4%", 104, RED)
    slip("src854", "authors' own report, average of 12 metrics:<br>share of multi-turn quality kept", 42, seed=95, tp="sage")
    scrib("l854", "quality = 100%", 48)
    # ---- 订阅
    W_("subbtn", 470, 150, "<div class='a' style='left:16px;top:14px;width:430px;height:112px;border-radius:24px;background:linear-gradient(180deg,#f0402c,#cf1f10);border:7px solid " + WARM + ";box-shadow:0 9px 0 #7d130a,5px 14px 10px rgba(40,28,14,.35)'></div>" + f"<div class='anton a' style='left:16px;width:430px;text-align:center;top:30px;font-size:62px;color:#fff;letter-spacing:.04em'>SUBSCRIBE</div>")
    W_("subbtn_dn", 470, 150, "<div class='a' style='left:16px;top:22px;width:430px;height:112px;border-radius:24px;background:linear-gradient(180deg,#8f8a83,#6f6a63);border:7px solid " + WARM + "'></div>" + f"<div class='anton a' style='left:16px;width:430px;text-align:center;top:38px;font-size:62px;color:#fff;letter-spacing:.04em'>SUBSCRIBED</div>")
    W_("week", 560, 120, paper(14, 12, 520, 92, "".join(T(14 + i * 71, 16, c, 46, wid=70, align="center") for i, c in enumerate("MTWTFSS")), 97))
    scrib("l_week", "one AI tool, every week", 46)
    import film_kit
    film_kit.ITEMS.update(mag=dict(src=A["magnifier"]["src"], hand="R", dx=-118, dy=-128, width=170, transformOrigin="70% 70%"))


def quote_ring(st, cid, x, y, t, sw=7):
    qx, qy, qw, qh = QBOX[cid]
    return st.box(x + qx - 16, y + qy - 8, x + qx + qw + 12, y + qy + qh + 4, t, sw=sw)


def play(z, S, keep):
    desk, light, train, car, score, clip = (S[k] for k in ("desk", "light", "train", "car", "score", "clip"))
    # ================= P10–P11 举着放大镜走到线索台
    z.hold.append(dict(item="mag", start=112.7, end=116.5))
    z.act(112.6, "present", "left")
    z.walk(113.3, 116.05, car, 350, "push", "right")
    cam(113.4, 116.2, car, 690, 1.42)
    ns = car.add(E(dict(type="frames", id=_id("nose"), src=A["nose"]["src"], fps=20, count=24, width=290, height=290, x=420, y=363, clock=dict(start=119.95, end=121.2)), None))
    sg = car.put("sign_clues", 640, 130, 114.6, "slide", .4, rot=-1.5)
    stop = car.pen([(1240, 110), (1250, 250), (1240, 420)], w("P10", "stop"), .25, REDPEN, 15)
    mz = car.put("mazda", 560, 140, 117.0, "slide", .4, rot=-1)
    away(116.6, sg, stop, dy=-420)
    z.act(119.9, "push", "right")
    fan = car.put("fan", 30, 312, 121.3, "left", .5, fps=30, clock=9999.0)
    ext_n = w("P11", "OpenFOAM")
    fan.gone(ext_n)
    z.walk(121.3, 121.7, car, 350, "point", "right")
    car.loop("fan", 30, 312, ext_n, 151.2, 30)
    car.put("fan", 30, 312, 151.2, "cut")
    an = car.loop("air_nose", 290, 333, ext_n + .15, 126.6, 30)
    of = car.put("w_foam", 780, 290, ext_n, "wipe", .4)
    rs = car.put("result", 690, 360, w("P11", "results"), "right", .5, rot=-3)
    z.act(w("P11", "guide") - .1, "push", "right")
    ns2 = car.add(E(dict(type="frames", id=_id("nose"), src=A["nose"]["src"], fps=30, count=24, width=290, height=290, x=420, y=363, clock=dict(start=w("P11", "guide") + .6, end=w("P11", "guide") + 1.45)), w("P11", "guide") + .6, "cut"))
    ns.gone(w("P11", "guide") + .6)
    mz.away(126.7, dy=-420)
    car.put("mazda", 20, -26, 127.3, "slide", .35, rot=-1, sc=.84)
    # ================= P12 局部 −12.8%，整车反而更差
    away(126.7, of, rs, dy=-420)
    z.walk(126.8, 127.6, car, 700, "present", "right")
    cam(126.9, 128.3, car, 830, 1.15)
    td = w("P12", "dozens")
    z.act(td - .1, "cheer", "right")
    mini = [car.put(f"nz{i}", 560 + i * 108, 150 + (14 if i % 2 else 0), td + i * .1, "pop", .28, rot=(-5, 4)[i % 2]) for i in range(10)]
    ck = car.put("clock", 1480, 250, w("P12", "24") - .5, "pop", .3)
    ch = car.put("clock_hand", 1480 + 86, 250 + 26, w("P12", "24") - .5, "cut", style=dict(transformOrigin="50% 92%"))
    ch.to(w("P12", "24") - .2, 1.6, rot=720)
    tw = w("P12", "shape")
    rg = car.ring(560 + 6 * 108 + 58, 212, 72, 66, tw, GREENPEN)
    for i, m in enumerate(mini):
        if i != 6:
            m.dim(tw + .2, .3)
    z.walk(131.6, 132.3, car, 1290, "point", "left")
    t8 = w("P12", "12.8%")
    lp = car.put("l_lpd", 700, 284, t8 - .9, "wipe", .5)
    b0 = car.put("hb_prod", 716, 392, t8 - .6, "wipe", .5)
    pl = car.put("l_prod", 740, 398, t8 - .3, "wipe", .3)
    b1 = car.put("hb_new", 716, 468, t8, "wipe", .5)
    pa = car.put("l_astra", 740, 474, t8 + .2, "wipe", .3)
    n8 = car.put("n128", 730, 526, t8 + .25, "stamp", .3)
    z.walk(135.4, 136.0, car, 1190, "point", "left")
    to = w("P12", "over")
    z.walk(138.4, 139.5, car, 345, "point", "left")
    nh = car.put("nose_h", 420, 363, to, "wipe", .6)
    z.act(141.2, "shrug", "right")
    ww = car.put("w_whole", 1090, 560, w("P12", "not"), "wipe", .5)
    sk = car.strike(1096, 640, 1560, 636, w("P12", "drag") , 10)
    # 整车从右边拉过来接上
    thi = w("P12", "higher-fidelity")
    away(thi - .75, *mini, rg, ck, ch, gap=.02, dy=-420)
    away(thi - .5, lp, b0, pl, b1, pa, n8, ww, sk, gap=.03, dy=-500)
    z.walk(thi - .8, thi - .1, car, 1560, "push", "left")
    bd = car.put("carbody", 664 + 560, 363, thi, "right", .5)
    g = z.glide(thi + .55, thi + 1.9, car, 1000, "left")
    bd.follow("x", [(a, 1224 + v) for a, v in g])
    c8 = car.put("c128", 340, 92, thi + 1.0, "slide", .4, rot=-1.5)
    z.walk(145.5, 146.0, car, 1120, "present", "right")
    cam(145.6, 147.2, car, 960, 1.1)
    tr = w("P12", "rose")
    ac = car.loop("air_car", 290, 303, w("P12", "STAR-CCM+") - .2, w("P12", "disrupted"), 30)
    aw = car.loop("air_wake", 290, 303, w("P12", "disrupted"), 151.2, 30)
    wk_end = car.put("air_wake", 290, 303, 151.2, "cut")
    cd = car.put("cdrag", 880, 110, w("P12", "total"), "slide", .4, rot=1.5)
    up = car.put("uparrow", 1470, 100, tr, "cut")
    up.d["translateY"] = K((tr, 170), (tr + .7, 0, "cubic"))
    z.walk(148.6, 149.2, car, 1300, "point", "right")
    wk = car.put("w_wake", 1460, 625, w("P12", "wake"), "wipe", .4)
    for e in (wk, wk_end):          # 隔壁站只会露出半截，先收掉
        e.to(151.9, .4, op=.004).to(662, .1, op=1)

    # ================= P13 模拟变成训练题，内部模型涨分
    z.walk(151.1, 152.7, score, 300, "present", "right")
    cam(151.2, 152.9, score, 660, 1.2)
    sims = [score.put(f"sim{i}", x, 262, w("P13", k), "slide", .4, rot=r) for i, (k, x, r) in enumerate((("fluid", 400, -2), ("structural", 720, 2), ("robotics", 1030, -1)))]
    tray = score.put("tray", 960, 520, 152.15, "cut")
    tt = w("P13", "training")
    z.act(tt - .75, "push", "right")
    g = z.glide(tt - .5, tt + .95, score, 910, "right")          # 手顶着第一张的左边，一路把三张推进训练盘
    for i, e in enumerate(sims):
        scoop(e, g, (400, 720, 1030)[i], 400, 26 * i)
        e.to(tt + .35, .6, y=312 + 4 * i, rot=(-3, 2, -1)[i])
    box = score.put("internal", 20, 40, w("P13", "internal"), "left", .5)
    dl = dials(score, 20, 40, 400, 270, t=w("P13", "internal"))
    for q in dl:
        q.d["translateX"] = K((w("P13", "internal"), -260), (w("P13", "internal") + .5, 0, "cubic"))
    for j, q in enumerate(dl):
        q.to(w("P13", "0.26") - .9, .8, rot=-20 + j * 14).to(w("P13", "0.52") - 1.2, 1.3, rot=40 + j * 10)
    z.walk(160.0, 160.5, score, 930, "point", "left")
    un = score.put("unseen", 250, 100, w("P13", "unseen") - .1, "down", .4, rot=-4, sc=.7)
    un.to(w("P13", "unseen") + 1.5, .4, op=0)
    score.tick(440, 60, w("P13", "simulation") + .1, 1.8)
    # 拉着横条往右走
    cam(163.2, 164.8, score, 846, 1.15)
    X0 = 600
    away(162.95, *sims, tray, gap=.04, dy=-420)
    la = score.put("l_axis", 600, 186, w("P13", "time"), "wipe", .7)
    li = score.put("l_int", 594, 300, w("P13", "0.26") - .7, "wipe", .5)
    t26, t52 = w("P13", "0.26"), w("P13", "0.52")
    z.walk(163.6, 164.3, score, 768, "push", "left")
    sb = score.put("sb_int", X0, 486, t26 - .9, "cut")
    hx = score.put("handle", X0 - 20, 472, t26 - .9, "cut")
    L26, L52, up_ = 390, 780, t26 + .72           # 柱长按分数折算：0.26 正好是 0.52 的一半，到 0.26 先停住
    g1 = z.glide(t26 - .85, t26 - .02, score, 768 + L26 - 52, "left")
    g2 = z.glide(up_, t52 + .12, score, 768 + L52 - 52, "left")
    end = [(a, 52 + v) for a, v in g1] + [(a, L26 + v) for a, v in g2]
    sb.d["wipe"] = K(*[(a, max(.01, (v + 4) / 794)) for a, v in end])
    hx.follow("x", [(a, X0 - 18 + v) for a, v in end])
    score.pen([(X0 + 4 + L26, 474), (X0 + 4 + L26, 566)], up_, .2, "#2f5c78", 6)        # 0.26 的位置留一道刻度
    n26 = score.put("n26", 1080, 282, t26, "stamp", .25)
    n26.dim(t52 - .1, .6)
    ar_ = score.arrow([(1290, 342), (1350, 338)], t52 - .3, .2, "#2f5c78", 9, 22)
    n52 = score.put("n52", 1360, 268, t52, "stamp", .25)
    z.walk(170.1, 170.6, score, 1200, "point", "left")
    ta = w("P13", "Astra")
    lb = score.put("l_ast", 594, 20, ta, "wipe", .4)
    sa = score.put("sb_ast", X0, 104, ta + .1, "cut")
    wb = [(ta + .1, .03), (ta + .7, .819, "cubic")] + [(ta + .7 + i * .35, (.972, .819)[i % 2], "cubic") for i in range(1, 8)]
    sa.d["wipe"] = K(*wb)
    nb = score.put("n2125", 1004, 92, w("P13", "0.21"), "stamp", .25)
    # ================= P14 涨的是内部模型，不是 Astra
    z.walk(174.2, 175.2, score, 515, "point", "right")
    rg1 = score.box(580, 288, 1606, 580, w("P14", "gain"), "#2f9a55", seed=61)
    rb = score.pen([(560, 258), (1000, 264), (1500, 258)], w("P14", "not"), .4, REDPEN, 14, seed=15)
    dim(177.2, .5, la)
    tray = score.put("tray", 20, 520, 177.3, "up", .4)          # 训练盘带着三张模拟题回到左边
    sims = [score.put(f"sim{i}", 70 + 26 * i, 330 + 4 * i, 177.45 + i * .12, "slide", .35, rot=(-3, 2, -1)[i], sc=.9) for i in range(3)]
    score.els.remove(tray), score.els.append(tray)
    z.walk(177.6, 178.4, score, 420, "push", "left")
    tw = w("P14", "workflows")
    score.ring(250, 600, 250, 66, tw, seed=8)
    z.walk(182.1, 182.4, score, 515, "present", "right")
    hw = score.put("howtr", 640, 158, w("P14", "not", 2) - .1, "slide", .35, rot=-1)
    la.gone(w("P14", "not", 2)), rb.gone(w("P14", "not", 2))
    score.strike(670, 250, 1330, 196, w("P14", "trained"), 14)
    z.act(w("P14", "trained") - .1, "point", "right")

    # ================= P15 回到例子：独立开源项目
    hush(185.5, [e for e in score.els if e.now["x"] > 540])          # 分数条先退淡，小炸再从这里走过去
    z.walk(185.8, 187.3, clip, 640, "point", "left")
    cam(185.9, 187.5, clip, 720, 1.2)
    tc = w("P15", "CodingDINO")
    mx = clip.put("mainex", 860, 340, 186.75, "cut", rot=2)
    mx.away(195.5, dx=700, dy=0)
    wh = clip.put("who", 40, 20, tc, "slide", .4, rot=-1)
    wh2 = clip.put("who2", 92, 146, w("P15", "independent"), "wipe", .8)
    z.walk(191.6, 192.4, clip, 720, "present", "right")
    nx = clip.put("noexp", 720, 20, w("P15", "not") , "slide", .35, rot=1)
    s1 = clip.strike(750, 100, 1230, 70, w("P15", "experiment"), 13)
    ny = clip.put("norel", 740, 190, w("P15", "OpenAI") - .1, "slide", .35, rot=-1)
    s2 = clip.strike(770, 270, 1260, 236, w("P15", "release"), 13)
    z.act(w("P15", "experiment") - .1, "point", "right")
    # ================= P16 四种格式，真剪报，三步演一遍
    away(195.9, nx, s1, ny, s2, gap=.05)
    away(201.9, wh, wh2, gap=.05)
    z.walk(195.7, 196.4, clip, 200, "point", "right")
    fx = 320
    fm = []
    for i, k in enumerate(("SVG", "HTML", "Three.js", "Blender")):
        tk = w("P16", k)
        e = clip.put(f"fmt{i}", fx, 470, tk, "pop", .3)
        fm.append(e)
        fm.append(clip.tick(fx + (190 if i < 2 else 230) - 30, 446, tk + .35, 1.1))
        fx += 236 if i < 2 else 276
    z.walk(199.4, 200.6, clip, 480, "present", "right")
    QX, QY = 250, -24
    q1 = clip.put("q_cl01", QX, QY, w("P16", "repository"), "down", .5, rot=-.5)
    away(203.5, *fm, gap=.03, dy=160)
    z.walk(203.6, 204.5, clip, 1260, "point", "left")
    cam(203.45, 204.8, clip, 840, 1.15)
    r1 = quote_ring(clip, "CL01", QX, QY, w("P16", "The", 2))
    p0_ = clip.put("pr0", 300, 400, w("P16", "compare"), "slide", .35, rot=-2)
    te = w("P16", "edit")
    p1_ = clip.add(E(dict(type="frames", id=_id("pr1"), src=A["pr1"]["src"], fps=30, count=24, width=294, height=260, x=620, y=400, clock=dict(start=te + .25, end=te + 1.1)), te, "slide", .35, rot=1))
    p2_ = clip.put("pr2", 930, 400, w("P16", "render"), "slide", .35, rot=-1)
    z.walk(w("P16", "edit") - .4, w("P16", "edit") + .1, clip, 1300, "push", "left")
    # ================= P17 分数怎么给
    away(209.0, q1, r1, p0_, p1_, p2_, gap=.04)
    z.walk(209.2, 210.0, clip, 1130, "point", "right")
    cam(209.1, 210.2, clip, 862, 1.12)
    tr_ = clip.put("scoretray", 1050, -10, w("P17", "score") - .2, "right", .5)
    q2 = clip.put("q_cl02", -20, -20, w("P17", "repository's"), "down", .5, rot=-.4)
    z.act(w("P17", "repository's") - .1, "point", "left")
    r2 = quote_ring(clip, "CL02", -20, -20, w("P17", "Trajectory"))
    z.walk(214.4, 214.8, clip, 1130, "present", "right")
    t0_ = clip.put("tok0", 1070, 64, w("P17", "execution"), "down", .4)
    tvz = w("P17", "visual")
    ay = clip.arrow([(1180, 158), (1184, 190), (1182, 226)], tvz - .35, .3, GREENPEN, 11, 24)          # 先过第一道，才轮到像不像
    ly = clip.put("g_yes", 1206, 164, tvz - .3, "wipe", .2)
    t1_ = clip.put("tok1", 1070, 222, tvz, "down", .4)
    ct = clip.put("full", 1400, 226, w("P17", "target"), "stamp", .25)
    tw_ = w("P17", "without")
    uf = clip.put("unfin", 1162, 446, tw_, "right", .5, rot=-3)
    nf = clip.put("nofin", 1280, 570, w("P17", "valid"), "slide", .3, rot=2)
    z.act(tw_, "push", "right")
    ct.away(tw_ + .1, dy=-300)
    tfn = w("P17", "finish")
    z.act(tfn - .34, "cheer", "right")          # 手把没完成的卷子抛上去，第一道就弹回来
    uf.to(tfn, .4, x=1250, y=120, rot=2, sc=.6).to(tfn + .5, .5, x=1200, y=392, rot=10, sc=.9)        
    dim(tfn + .45, .22, ay, ly, t1_, d=.3)
    an_ = clip.arrow([(1560, 158), (1564, 190), (1562, 226)], w("P17", "gets") - .1, .25, REDPEN, 11, 24)
    ln_ = clip.put("g_no", 1586, 164, w("P17", "gets") - .05, "wipe", .2)
    zr = clip.put("zero", 1512, 212, w("P17", "zero"), "stamp", .3, rot=-4)
    z.act(w("P17", "zero"), "oops", "right")
    tdp = w("P17", "depth") - 1.0
    away(tdp - .3, uf, nf, dy=-40, dx=700)
    dim(tdp - .3, 0, an_, ln_, zr, d=.2)
    dim(tdp - .2, 1, ay, ly, t1_, d=.3)
    dp = clip.put("pr2", 1220, 440, tdp, "slide", .35)
    dl_ = clip.put("depth", 1196, 420, tdp + .5, "wipe", .6, op=.85)
    wd = clip.put("w_depth", 1390, 232, tdp + .3, "wipe", .5)
    z.act(tdp, "point", "right")

    # ================= P18 同一套权重，拔掉渲染器
    ma, ad, b, bd_, mg, g2_, ls, lo, tp_, sc, rl, pt, ckm, h2 = keep["train"]
    for e in (g2_, ls, lo, tp_, sc, ckm, h2, *[q for q in train.els if q.t and abs(q.t - 68.3) < .01]):
        e.gone(160)
    for e in [ma, b, mg] + ad + bd_:
        e.to(200, .1, op=1)
    for q, p in zip(bd_, ad):          # 同一套权重：三只旋钮指向完全一样
        q.to(200, .1, rot=p.now["rotate"])
    rn = train.put("renderer", 1440, 120, 205, "cut")
    rl_ = train.put("led_green", 1530, 92, 205, "cut", src=dict(steps=[dict(t=0, v=A["led_green"]["src"]), dict(t=round(w("P18", "without") + .16, 3), v=A["led_off"]["src"])]))
    sk_ = train.put("socket", 1372, 478, 205, "cut")
    tp = w("P18", "without")
    PX, PY = 1406, 494                             # 插头插好时的位置；机身中心在手心里

    REST = [(1540, 250), (1546, 360), (1556, 450), (1536, 510), (PX + 78, PY + 30)]          # 插着时的线
    FALL = [(1540, 250), (1592, 400), (1622, 540), (1606, 640), (1546, 651)]                  # 掉到地上时的线

    def cord(a_, b_, v, u):
        """一根线：两头永远是渲染器和插头。v 是插头被拉开的距离，u 是掉落进度；a_ 到 b_ 之间只画这一根。"""
        pts = [(p[0] + v * min(1, i / 2) + (q[0] - p[0] - v * min(1, i / 2)) * u, p[1] + (q[1] - p[1]) * u) for i, (p, q) in enumerate(zip(REST, FALL))]
        c = train.pen(pts, a_ - .2, .01, "#3a3530", 11, seed=9, amp=.4, step=40)
        c.d["show"] = [{"from": round(a_, 4), **({"to": round(b_, 4)} if b_ else {})}]
        train.els.remove(c), train.els.insert(train.els.index(rn), c)
        return c

    z.walk(223.3, tp - .25, train, PX + 50 + 125, "push", "left")
    cam(223.4, 225.2, train, 860, 1.12)
    g = z.glide(tp, tp + .36, train, PX + 50 + 125 + 56, "left")
    plug = train.put("plug", PX, PY, 205, "cut")
    plug.follow("x", [(a_, PX + v_) for a_, v_ in g])
    t_drop, d_drop = tp + .62, .22
    plug.to(t_drop, d_drop, x=1470, y=622, rot=-16, ease="linear")
    fr = lambda t: (math.floor(t * 60) - .5) / 60          # 每一帧换一段，帧与帧之间不重叠
    marks = [fr(tp) + i / 60 for i in range(int((t_drop + d_drop - tp) * 60) + 3)]
    cord(205, marks[0], 0, 0)
    for m0, m1 in zip(marks, marks[1:] + [None]):
        t = m0 + .5 / 60
        v = next((va + (vb - va) * (t - ta) / (tb - ta) for (ta, va), (tb, vb) in zip(g, g[1:]) if ta <= t <= tb), 0 if t < g[0][0] else g[-1][1])
        cd_ = cord(m0, m1, v, min(1, max(0, (t - t_drop) / d_drop)))
    z.act(tp + .6, "surprise", "left")
    hm = train.put("h_multi", 130, -4, 205, "cut")
    hs = train.put("h_single", 830, -4, w("P18", "CodingDINO-Single"), "stamp", .3)
    ts = w("P18", "same")
    z.walk(ts - .9, ts - .2, train, 820, "cheer", "right")
    sm = train.put("same_w", 190, 92, ts, "wipe", .6)
    tp1 = w("P18", "writes")
    z.act(tp1 - .4, "push", "right")
    train.els.remove(b), train.els.remove(ma)
    cs = train.put("codesheet", 880, 436, tp1 - .35, "pop", .3)          # 手推着代码页，从箱子左边塞进去
    g = z.glide(tp1 + .2, tp1 + 1.05, train, 1015, "right")
    cs.follow("x", [(a_, 880 + v_) for a_, v_ in g]).gone(tp1 + 1.06)
    z.act(tp1 + 1.2, "present", "right")
    for i in range(3):
        e = train.put("codesheet", 600, 260, tp1 - .2 + i * .9, "cut", sc=.75)
        e.to(tp1 - .2 + i * .9, .45, x=560, y=440, arc=-60).to(tp1 + .26 + i * .9, .45, x=10, y=330, arc=0).to(tp1 + .72 + i * .9, .3, x=260, y=250).gone(tp1 + 1.1 + i * .9)
    train.els += [ma] + ad_fix(train, ad) + [b] + ad_fix(train, bd_)
    one = train.put("pr3", 1400, 380, w("P18", "single") + .5, "left", .6, rot=3)
    one.d["width"], one.d["height"] = 236, 209
    # 85.4%
    z.walk(233.9, 234.8, train, 1590, "point", "left")
    ta_ = w("P18", "authors")
    for e in [ma, b, mg, hm, hs, sm, one, sk_] + ad + bd_:          # 讲完的机器全收掉，只留条和出处
        e.to(ta_ - .45, .4, op=0, ease="linear")
    dim(ta_ - .45, .35, rn, rl_, cd_, plug)
    sr = train.put("src854", 130, 10, ta_, "slide", .35, rot=-.5)
    t12 = w("P18", "12")
    tks = [train.tick(196 + i * 84, 236, t12 + i * .09, .9) for i in range(12)]
    t85 = w("P18", "85.4%")
    away(t85 - .6, *tks, gap=.01, dy=-420)
    qf = train.put("qb_full", 150, 250, t85 - .45, "wipe", .35)
    q1b = train.put("qb_one", 150, 390, t85 - .1, "wipe", .8)
    q1b.d["wipe"] = K((t85 - .1, .02), (t85 + .8, 1, "cubic"))
    n85 = train.put("n854", 1040, 366, t85 + .5, "stamp", .3, rot=-3)
    z.act(t85 + .4, "cheer", "left")
    train.put("l854", 800, 262, w("P18", "quality"), "wipe", .5)
    z.act(w("P18", "suggests"), "present", "left")
    train.ring(1196, 446, 176, 72, w("P18", "experiment"), seed=9)
    train.arrow([(138, 300), (104, 310), (80, 336), (72, 368), (80, 402), (104, 428), (138, 440)], w("P18", "carry"), .5, GREENPEN, 11)
    trn = w("P18", "renderer")
    z.act(trn, "point", "right")
    rn.to(trn - .1, .15, op=1), rl_.to(trn, .2, sc=1.25, op=1).to(trn + .3, .2, sc=1.0)

    # ================= P19 灯箱吐出订阅票
    tab = keep["tab"]
    for e in keep["p8"]:
        e.gone(240)
    hush(246.2, [e for e in train.els if e.t is None or e.t > 204], .25)          # 85.4% 的条先退淡，小炸再走过去
    z.walk(246.5, 248.1, light, 800, "present", "left")
    cam(246.6, 248.4, light, 420, 1.2)
    tsu = w("P19", "subscribe")
    bt = light.put("subbtn", 130, 600, 247.9, "cut", src=dict(steps=[dict(t=0, v=A["subbtn"]["src"]), dict(t=round(tsu + .2, 3), v=A["subbtn_dn"]["src"])]))
    bt.to(247.9, .4, y=400)
    z.walk(tsu - .46, tsu - .18, light, 690, "slap", "left")
    bt.to(tsu + .12, .1, sc=.94).to(tsu + .24, .25, sc=1.03)
    z.act(tsu + .9, "point", "left")
    wk_ = light.put("week", 90, 150, w("P19", "AI") - .2, "down", .4, rot=-1)
    tl_ = light.tick(330, 156, w("P19", "week"), 1.3)
    lw = light.put("l_week", 130, 600, w("P19", "every"), "wipe", .4)
    for e in (bt, wk_, tl_, lw):
        e.gone(300)


def ad_fix(train, ds):
    """旋钮要压在箱子上面：跟着箱子一起换到更高一层。"""
    for d in ds:
        train.els.remove(d)
    return list(ds)
