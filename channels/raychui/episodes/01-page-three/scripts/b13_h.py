"""H 章（P27–P30，370.75–436.4）：借别的行业的办法——名词换成动词，再看谁也在做这件事。

v2 重排（v1 小炸在 HH 原地站 32 秒、回首页又站 22 秒，七张卡叠成一堆）：h 区往左放宽到 17500，小炸沿墙往左走、每处只停几秒，
每张卡各占一块地方，互不压：
P27：回到 HS_L，掀开 P24 盖下的牛皮纸（flip），首页重新露出；举高教鞭翻计时牌 Did they understand? → Would they stop?。
     一路往左走到 H1，举高教鞭点出行业索引盒（usual page layouts）；再走到 H2，右上点出书（The Art of Innovation）；
     挪半步，右下拍上名词/动词卡，教鞭划掉 home page。
P28：笔在 VERB 两行写 get a stranger to stop / and get curious；左上点出预告片；走到 H3，右下拍上短视频手机；
     退半步，左下拍上橱窗——三个场景并排在一处，名词/动词卡一直在画内。
P29：回半步，举高教鞭圈预告片第一帧；平举教鞭把橱窗里抢眼的摆设敲出去（leave out）；一路走回首页旁（HQ，还在 h 区，首页左边）。
P30：揭掉首页左边的秒表和计时牌，在那里拍上季报卡——正面是开头第三页的缩印（PAGE 3 页签、柱形），NOUN 色带写 Quarterly report；
     翻到空白面，问完留 4 秒，再写三行。中间挪一步再收回。I 章从 HQ 出发走回 G2。
"""

import b13_g
import b13_lib as L
from b13_e import YH, HS_L, HP_K, F_HSL, pointer_up, ring, frames, peel
from b13_d import label
from b13_lib import L_, R_, W, CORAL, RED, r3

H1, H2, H2B, H3, H3B, HQ, HQB = 19400, 18700, 18640, 18400, 18300, 20100, 20040   # HQ 离首页区左界 150：镜头不算停进首页区（规则 4）
HH = H2                    # 旧名（别的章引用）
A = "ghj"


def _sp(name, i):
    return L.asset(A, name)["spots"][i]


def _el(cx, sid, id_):
    return [e for e in cx.st[sid].elements if e.get("id") == id_][0]


def up_at(cx, sid, id_, name, t0, facing, feet_x, x0, bottom, rot=-1.5, width=None):
    """举高教鞭点出纸卡，卡面左沿放在 x0、下沿在 bottom（按教鞭尖反算 right_of_tip 和 lift）。"""
    from b13_e import up_card as _up
    w, h, dx, dy, cw, ch, k = L.sheet_box(A, name, width)
    tx, ty = L.tip((feet_x, YH), facing, L.UP_TIP)
    rt = cw - (tx - x0) if facing == R_ else x0 - tx + cw
    return _up(cx, sid, id_, A, name, t0, facing, (feet_x, YH), right_of_tip=rt, lift=ty - bottom, rot=rot, width=width)


def build(cx, t_end=436.4):
    cam = cx.cam
    st = "h"

    # ------------------------------------------------------------------ P27：掀开牛皮纸，翻计时牌
    tf = b13_g.G_END + 0.02                           # v2：G 章末多在任务卡上留了 1 秒，小炸 372.6 才回到 HS_L
    cx.act("flip", R_, tf, tf + 1.0)
    topen = tf + 0.2                                  # 双手抓到下沿，盖板开始掀起
    flap = _el(cx, "home", "G-flap")
    flap["show"] = [{"from": flap["show"][0]["from"], "to": r3(topen)}]
    fo = frames("H-flap-open", L.FULL + "homepage/flap-open/f-%03d.png", flap["x"], flap["y"], flap["width"], topen, count=15)
    fo["show"] = L.show(topen)
    cx.put("home", fo)
    for i in range(3):                                # 写在盖板上的三问随盖板掀走
        q = _el(cx, "home", f"G-q{i + 1}")
        q["opacity"] = L.hide(topen + 0.05, 0.15)
        q["translateY"] = {"keys": [{"t": r3(topen), "v": 0}, {"t": r3(topen + 0.2), "v": -60}]}
        q["show"] = [{"from": q["show"][0]["from"], "to": r3(topen + 0.25)}]
    t0 = tf + 1.05                                    # 掀完盖纸举高教鞭点到计时牌（Now it's about earning attention），attention 时翻面
    pointer_up(cx, t0, L_, 375.45 - t0)
    t_sw = W.s("P27", "attention.")
    b13_g.TIMER["el"]["clock"] = {"start": r3(t_sw - 7 / 30), "end": r3(t_sw - 7 / 30 + 14 / 30)}
    cam.beats(b13_g.G_END, 375.5, F_HSL, [(tf + 0.2, 60, 10, 0.018), (373.8, -40, -20, 0.03), (374.75, -90, -40, 0.05)], move=0.7)

    # ------------------------------------------------------------------ H1：行业索引盒
    t1 = 379.43
    cx.walk(H1, 375.5, t1, facing=L_)
    t0 = t1 + 0.02
    pointer_up(cx, t0, L_, 1.3)
    e, wix = up_at(cx, st, "H-web-index", "web-index", t0, L_, H1, 19050, 1660, rot=-1.5)
    f1 = L.frame_box((wix[0] - 30, wix[1] - 30, wix[2] + 30, YH - 5), zig=(H1, YH), s_max=0.95)
    cam.beats(t1, 381.0, f1, [(t0 + 0.2, -20, -10, 0.0)], move=0.9)

    # ------------------------------------------------------------------ H2：书；挪半步拍名词/动词卡
    t2 = 382.85
    cx.walk(H2, 381.0, t2, facing=L_)
    t0 = W.s("P27", "Tom") - 0.3
    pointer_up(cx, t0, R_, 1.3)
    e, book = up_at(cx, st, "H-book", "book", t0, R_, H2, 18600, 1575, rot=1.5)
    cx.walk(H2B, 386.7, 387.1, facing=L_)
    t = cx.slap(W.s("P27", "Turn") - 0.3, R_, d=0.55)
    nv, nvb = cx.slap_sheet(st, "H-noun-verb", A, "noun-verb", t, R_, rot=-1, gap=20, tapes=[L.tape("cream", 220, -10, 110, -3)])
    px0, py0 = nv["x"], nv["y"]
    nb = _sp("noun-verb", 0)
    t0 = 388.02                                       # 教鞭尖 388.32 落在 noun 上
    cx.point(t0, t0 + 1.1, R_, "pointer")
    sy = py0 + nb["y"] + nb["h"] * 0.52
    cx.put(st, L.path("H-strike", px0 + nb["x"] - 6, sy - 14, nb["w"] + 12, 28,
                      [L.stroke(f"M 2 16 L {nb['w'] + 10:.0f} 11", RED, 6, t=t0 + 0.3, dur=0.25)], show=L.show(t0 + 0.3)))
    cx.act("think", R_, W.s("P27", "What", after=389) - 0.1, W.e("P27", "do?") + 0.1)

    # P28：写动词
    tp = W.s("P28", "Try") - 0.05
    cx.point(tp, 394.4, R_, "pen")
    for i, (s, word, d) in enumerate([("get a stranger to stop", "get", 0.9), ("and get curious", "and", 0.8)]):
        ln = _sp("noun-verb", 1 + i)
        tw = W.s("P28", word) + 0.02
        w_ = label(f"H-verb-{i + 1}", s, px0 + ln["x"] + 6, py0 + ln["y_baseline"] - 30, 26, CORAL, tw)
        w_["wipe"] = L.wipe(tw, d)
        cx.put(st, w_, (px0 + ln["x"] + 6, py0 + ln["y_baseline"] - 32, px0 + ln["x"] + ln["w"], py0 + ln["y_baseline"] + 2), tw)
    # 取景同时装下索引盒、书、名词/动词卡和左边预告片的位置（三处之间不用大摇镜头）
    f2 = L.frame_box((18080, wix[1] - 20, wix[2] + 20, YH - 5), zig=(H2, YH), s_max=0.95)
    cam.beats(t2, 396.9, f2, [(383.4, 20, -10, 0.0), (385.0, -10, -10, 0.0), (387.6, 20, 10, 0.0), (389.4, 40, 20, 0.0), (392.0, 30, 10, 0.0),
                              (394.95, -40, 0, 0.0)], move=1.0)

    # ------------------------------------------------------------------ 预告片（从 H2B 点出）；走到 H3：手机、橱窗
    t0 = 394.9
    pointer_up(cx, t0, L_, 1.2)
    k_tr = L.sheet_box(A, "trailer")[6]
    e, tr = up_at(cx, st, "H-trailer", "trailer", t0, L_, H2B, 18110, 1590, rot=-1)
    t3 = 397.55
    cx.walk(H3, 396.9, t3, facing=L_)
    t = cx.slap(W.s("P28", "video") - 0.3, R_)
    e, ph = cx.slap_sheet(st, "H-phone", A, "phone-video", t, R_, rot=3, gap=10)
    cx.walk(H3B, 398.85, 399.35, facing=L_)
    t = cx.slap(W.s("P28", "window") - 0.3, L_)
    pw = L.asset(A, "window-flashy")["place_on_window"]
    flashy = L.image("H-flashy", L.FULL + "ghj/window-flashy.png", pw["x"], pw["y"], 246)
    t_ko = W.s("P29", "leave")                        # 教鞭敲到摆设
    flashy.update({
        # v2：小炸在橱窗右边，从右边敲：往左上弹起，再朝左下飞出画面
        "translateX": {"keys": [{"t": r3(t_ko), "v": 0}, {"t": r3(t_ko + 0.3), "v": -140}, {"t": r3(t_ko + 0.8), "v": -620}]},
        "translateY": {"keys": [{"t": r3(t_ko), "v": 0}, {"t": r3(t_ko + 0.3), "v": -50, "ease": "cubic"}, {"t": r3(t_ko + 0.8), "v": 520}]},
        "rotate": {"keys": [{"t": r3(t_ko), "v": 0}, {"t": r3(t_ko + 0.3), "v": 10}, {"t": r3(t_ko + 0.8), "v": -60}]},
        "show": [{"from": 0, "to": r3(t_ko + 0.8)}],
    })
    win, wb = cx.slap_sheet(st, "H-window", A, "window", t, L_, rot=1, gap=30, children=[flashy], tapes=[L.tape("cream", 200, -10, 110, 2)])
    cx.act("present", L_, W.s("P28", "catch") - 0.2, W.e("P28", "somewhere") + 0.05)
    cx.walk(H3, W.e("P28", "somewhere") + 0.15, W.e("P28", "somewhere") + 0.65, facing=R_)

    # P29：预告片第一帧；橱窗拿掉一件
    t0 = W.s("P29", "show") - 0.3
    pointer_up(cx, t0, L_, 1.2)
    c = _sp("trailer", 0)["circle"]
    trx, try_ = tr[0] - 36 * k_tr, tr[1] - 36 * k_tr       # 成图左上角
    cx.put(st, ring("H-tr-ring", (trx + c["cx"], try_ + c["cy"]), c["r"], c["r"] * 0.86, t0 + 0.3, 51), None)
    cx.point(t_ko - 0.3, t_ko + 0.75, L_, "pointer")
    cx.sound(t_ko + 0.05, "thump", 0.3)
    f3 = L.frame_box((wb[0] - 30, tr[1] - 30, nvb[2] + 30, YH - 5), zig=(H3, YH), s_max=0.95)
    cam.beats(t3, 410.5, f3, [(398.3, 20, 10, 0.0), (401.9, -30, 10, 0.0), (404.4, 0, -10, 0.0),
                              (407.1, -40, -20, 0.018), (409.5, -60, 10, 0.018)], move=1.0)

    # ------------------------------------------------------------------ 走回首页旁（HQ）
    tq = 415.45
    cx.walk(HQ, 410.5, tq, facing=R_)

    # ------------------------------------------------------------------ P30：季报卡（开头第三页的缩印），翻面，写三行
    for id_ in ("G-stopwatch", "G-timer"):            # 揭掉秒表和计时牌，季报卡贴在它们的位置
        peel(_el(cx, "home", id_), tq - 0.25)
    t = cx.slap(tq + 0.1, R_)
    qf, qb = cx.slap_sheet("home", "H-qr-front", A, "qr-front", t, R_, rot=-1, gap=30, children=[_qr_shadow("H-qr-front")])
    t_fl = W.s("P30", "report", nth=2) - 0.4
    cx.act("flip", R_, t_fl, t_fl + 1.2)
    t_q = r3(t_fl + 0.4 - 7 / 30)
    qf["show"] = [{"from": qf["show"][0]["from"], "to": t_q}]
    # v2：翻面序列帧 28 张、60 fps（v1 14 张、30 fps；正面换成深色缩印后每一步变化太大，检查工具判成画面突变），时长不变
    fl = frames("H-qr-flip", L.FULL + "ghj/qr-flip/f-%03d.png", qf["x"], qf["y"], qf["params"]["width"], t_q, count=28, fps=60, rot=-1)
    fl["show"] = [{"from": t_q, "to": r3(t_q + 28 / 60)}]
    cx.put("home", fl)
    back, _ = L.sheet("H-qr-back", A, "qr-back", qf["x"], qf["y"], None, children=[_qr_shadow("H-qr-back")])
    back.update({"rotate": -1, "show": L.show(t_q + 28 / 60)})
    cx.put("home", back, qb, t_q + 28 / 60)
    cx.act("think", R_, W.s("P30", "What") + 0.1, W.e("P30", "do?") - 0.05)
    cx.walk(HQB, 423.0, 423.4, facing=L_)
    lines = [("half an hour", "half", 0.6), ("understand the cause", "understand", 0.8), ("decide under uncertainty", "make", 0.9)]
    cx.point(W.s("P30", "half") - 0.3, W.s("P30", "understand") + 1.2, R_, "pen")
    cx.point(W.s("P30", "make") - 0.3, W.s("P30", "make") + 1.4, R_, "pen")
    for i, (s, word, d) in enumerate(lines):
        ln = _sp("qr-back", i)
        tw = W.s("P30", word) + 0.05
        w_ = label(f"H-qr-{i + 1}", s, qf["x"] + ln["x"] + 4, qf["y"] + ln["y_baseline"] - 29, 26, CORAL, tw)
        w_["wipe"] = L.wipe(tw, d)
        cx.put("home", w_, (qf["x"] + ln["x"], qf["y"] + ln["y_baseline"] - 31, qf["x"] + ln["x"] + ln["w"], qf["y"] + ln["y_baseline"] + 2), tw)
    cx.walk(HQ, 429.8, 430.2, facing=R_)
    cx.act("nod", R_, W.s("P30", "That") + 0.05, 433.0)          # v2：点头不伸手（伸手会挡三行）；433.2 起走回 G2（3320 像素，限速内要 8.5 秒）
    # 取景右边只带一点首页：画面一半以上落在首页区就算镜头先进了首页区（小炸还在 h 区），规则 4 不过
    fq = L.frame_box((HQ - 70, qb[1] - 40, qb[2] + 120, YH - 5), zig=(HQ, YH), s_max=0.95)
    # 季报卡正面、空白面要静读（3 秒、4 秒），写三行时推近一点；433.2 小炸起步往右走，镜头先留到 434.4（他在画内走）
    cam.beats(tq, 434.4, fq, [(418.6, 20, 0, 0.0), (424.2, -30, 0, 0.03), (426.6, -40, -10, 0.04)], move=1.0)
    return {"HH": HH, "HQ": HQ}


def _qr_shadow(id_):
    """季报卡（正反面同一撕口）的深投影：ghj/qr-shadow.png，相对成图左上角 (-18, -14)，宽 486，垫在卡下。"""
    pl = L.asset(A, "qr-shadow")["place"]
    return L.image(f"{id_}-shadow", L.FULL + "ghj/qr-shadow.png", pl["x"], pl["y"], 486, z=-1)
