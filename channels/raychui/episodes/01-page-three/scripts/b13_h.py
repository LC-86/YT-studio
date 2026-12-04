"""H 章（P27–P30，370.75–436.4）：借别的行业的办法——名词换成动词，再看谁也在做这件事。

P27：回到 HS_L，掀开 P24 盖下的牛皮纸（flip），首页重新露出；举高教鞭翻计时牌 Did they understand? → Would they stop?。
     走到首页左边的 HH（新区 h），举高教鞭点出行业索引盒（usual page layouts）、右上点出书（The Art of Innovation），
     左下拍上名词/动词卡，教鞭划掉 home page。
P28：笔在 VERB 两行写 get a stranger to stop / and get curious；左上点出预告片、右上点出短视频、右下拍上橱窗——三个场景并排在首页旁。
P29：举高教鞭圈预告片第一帧；平举教鞭把橱窗里抢眼的摆设敲下去（leave out）；走回 HS_L（带回首页）。
P30：在首页左下旧卡堆上拍季报卡（NOUN Quarterly report），翻面拿掉名词，背面写三行。I 章从 HS_L 出发走回 G2。
"""

import b13_g
import b13_lib as L
from b13_e import YH, HS_L, HP_K, F_HSL, pointer_up, ring, frames
from b13_d import label
from b13_lib import L_, R_, W, CORAL, RED, r3

HH = 19900                 # 首页左边新区 h 的停留点
A = "ghj"


def _sp(name, i):
    return L.asset(A, name)["spots"][i]


def _el(cx, sid, id_):
    return [e for e in cx.st[sid].elements if e.get("id") == id_][0]


def build(cx, t_end=436.4):
    cam = cx.cam
    st = "h"

    # ------------------------------------------------------------------ P27：掀开牛皮纸，翻计时牌
    tf = 371.62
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
    t0 = 372.65                                       # 教鞭尖 372.95 点到计时牌（comprehension），attention 时翻面
    pointer_up(cx, t0, L_, 2.8)
    t_sw = W.s("P27", "attention.")
    b13_g.TIMER["el"]["clock"] = {"start": r3(t_sw - 7 / 30), "end": r3(t_sw - 7 / 30 + 14 / 30)}
    cam.beats(371.6, 375.5, F_HSL, [(371.9, 60, 10, 0.02), (373.0, -60, -30, 0.03), (374.3, -110, -50, 0.05)], move=0.9)

    # ------------------------------------------------------------------ 走到 HH：行业索引盒、书、名词/动词卡
    cx.walk(HH, 375.5, 378.4, facing=L_)
    t0 = W.s("P27", "usual") - 0.5
    pointer_up(cx, t0, L_, 1.3)
    e, wix = up_card(cx, st, "H-web-index", "web-index", t0, L_, right_of_tip=120, rot=-1.5)
    t0 = W.s("P27", "Tom") - 0.3
    pointer_up(cx, t0, R_, 1.3)
    e, book = up_card(cx, st, "H-book", "book", t0, R_, right_of_tip=120, rot=1.5)
    t = cx.slap(W.s("P27", "Turn") - 0.3, L_, d=0.55)
    nv, nvb = cx.slap_sheet(st, "H-noun-verb", A, "noun-verb", t, L_, rot=-1, gap=40, tapes=[L.tape("cream", 220, -10, 110, -3)])
    px0, py0 = nv["x"], nv["y"]
    nb = _sp("noun-verb", 0)
    t0 = 388.02                                       # 教鞭尖 388.32 落在 noun 上
    cx.point(t0, t0 + 1.1, L_, "pointer")
    sy = py0 + nb["y"] + nb["h"] * 0.52
    cx.put(st, L.path("H-strike", px0 + nb["x"] - 6, sy - 14, nb["w"] + 12, 28,
                      [L.stroke(f"M 2 16 L {nb['w'] + 10:.0f} 11", RED, 6, t=t0 + 0.3, dur=0.25)], show=L.show(t0 + 0.3)))
    cx.act("think", L_, W.s("P27", "What", after=389) - 0.1, W.e("P27", "do?") + 0.1)

    # ------------------------------------------------------------------ P28：写动词；三个场景并排
    tp = W.s("P28", "Try") - 0.05
    cx.point(tp, tp + 2.9, L_, "pen")
    for i, (s, word, d) in enumerate([("get a stranger to stop", "get", 0.9), ("and get curious", "and", 0.8)]):
        ln = _sp("noun-verb", 1 + i)
        tw = W.s("P28", word) + 0.02
        w_ = label(f"H-verb-{i + 1}", s, px0 + ln["x"] + 6, py0 + ln["y_baseline"] - 30, 26, CORAL, tw)
        w_["wipe"] = L.wipe(tw, d)
        cx.put(st, w_, (px0 + ln["x"] + 6, py0 + ln["y_baseline"] - 32, px0 + ln["x"] + ln["w"], py0 + ln["y_baseline"] + 2), tw)
    t0 = W.s("P28", "trailer") - 0.42
    pointer_up(cx, t0, L_, 1.2)
    k_tr = L.sheet_box(A, "trailer")[6]
    e, tr = up_card(cx, st, "H-trailer", "trailer", t0, L_, right_of_tip=338, rot=-1)
    t0 = W.s("P28", "video") - 0.3
    pointer_up(cx, t0, R_, 1.1)
    e, ph = up_card(cx, st, "H-phone", "phone-video", t0, R_, right_of_tip=120, lift=100, rot=3)
    t = cx.slap(W.s("P28", "window") - 0.3, R_)
    pw = L.asset(A, "window-flashy")["place_on_window"]
    flashy = L.image("H-flashy", L.FULL + "ghj/window-flashy.png", pw["x"], pw["y"], 246)
    t_ko = W.s("P29", "leave")                        # 教鞭敲到摆设
    flashy.update({
        # 教鞭从左边敲：往右上弹起，再朝右下飞出画面（不从字幕带里穿过去）
        "translateX": {"keys": [{"t": r3(t_ko), "v": 0}, {"t": r3(t_ko + 0.3), "v": 140}, {"t": r3(t_ko + 0.8), "v": 620}]},
        "translateY": {"keys": [{"t": r3(t_ko), "v": 0}, {"t": r3(t_ko + 0.3), "v": -50, "ease": "cubic"}, {"t": r3(t_ko + 0.8), "v": 520}]},
        "rotate": {"keys": [{"t": r3(t_ko), "v": 0}, {"t": r3(t_ko + 0.3), "v": -10}, {"t": r3(t_ko + 0.8), "v": 60}]},
        "show": [{"from": 0, "to": r3(t_ko + 0.8)}],
    })
    win, wb = cx.slap_sheet(st, "H-window", A, "window", t, R_, rot=1, children=[flashy], tapes=[L.tape("cream", 200, -10, 110, 2)])
    cx.act("present", R_, W.s("P28", "catch") - 0.2, W.e("P28", "somewhere") + 0.1)

    # ------------------------------------------------------------------ P29：预告片第一帧；橱窗拿掉一件
    t0 = W.s("P29", "show") - 0.3
    pointer_up(cx, t0, L_, 1.2)
    c = _sp("trailer", 0)["circle"]
    trx, try_ = tr[0] - 36 * k_tr, tr[1] - 36 * k_tr       # 成图左上角
    cx.put(st, ring("H-tr-ring", (trx + c["cx"], try_ + c["cy"]), c["r"], c["r"] * 0.86, t0 + 0.3, 51), None)
    cx.point(t_ko - 0.3, t_ko + 0.75, R_, "pointer")
    cx.sound(t_ko + 0.05, "thump", 0.3)
    # “take those questions back to the home page”：走回 HS_L
    cx.walk(HS_L, 410.55, 413.4, facing=R_)
    cx.act("nod", R_, W.s("P29", "range.") - 0.3, W.s("P29", "range.") + 0.9)

    # 镜头：HH 两段（P27 的三张卡；P28–P29 的三个场景）
    fh = L.frame_box((wix[0] - 40, wix[1] - 30, book[2] + 40, YH - 10), zig=(HH, YH), s_max=0.95)
    cam.beats(378.4, 394.6, fh, [(378.9, -110, -50, 0.0), (381.0, -20, -10, -0.017), (382.9, 120, -40, -0.034), (385.1, 40, 0, -0.05),
                                 (386.9, -80, 50, -0.066), (389.3, -30, 30, -0.082), (391.6, -110, 60, -0.097), (393.4, -50, 50, -0.112)], move=0.9)
    fh2 = L.frame_box((nvb[0] - 40, ph[1] - 30, wb[2] + 40, YH - 10), zig=(HH, YH), s_max=0.95)
    cam.beats(395.3, 410.5, fh2, [(395.5, -90, -40, 0.02), (397.0, -20, -20, 0.02), (398.0, 110, -60, 0.03), (399.6, 40, -10, 0.03),
                                  (401.3, 130, 40, 0.04), (402.8, 30, 10, 0.05), (405.0, -40, 0, 0.05), (406.6, -150, -50, 0.07),
                                  (408.4, -40, -10, 0.07), (409.5, 60, 20, 0.07)], move=0.9)

    # ------------------------------------------------------------------ P30：季报卡，翻面，写三行
    t = cx.slap(W.s("P30", "quarterly") - 0.3, L_)
    qf, qb = cx.slap_sheet("home", "H-qr-front", A, "qr-front", t, L_, rot=-1, children=[_qr_shadow("H-qr-front")])
    t_fl = W.s("P30", "report", nth=2) - 0.4
    cx.act("flip", L_, t_fl, t_fl + 1.2)
    t_q = r3(t_fl + 0.4 - 7 / 30)
    qf["show"] = [{"from": qf["show"][0]["from"], "to": t_q}]
    fl = frames("H-qr-flip", L.FULL + "ghj/qr-flip/f-%03d.png", qf["x"], qf["y"], qf["params"]["width"], t_q, count=14, rot=-1)
    fl["show"] = [{"from": t_q, "to": r3(t_q + 14 / 30)}]
    cx.put("home", fl)
    back, _ = L.sheet("H-qr-back", A, "qr-back", qf["x"], qf["y"], None, children=[_qr_shadow("H-qr-back")])
    back.update({"rotate": -1, "show": L.show(t_q + 14 / 30)})
    cx.put("home", back, qb, t_q + 14 / 30)
    cx.act("think", L_, W.s("P30", "What") + 0.1, W.e("P30", "do?") - 0.05)
    lines = [("half an hour", "half", 0.6), ("understand the cause", "understand", 0.8), ("decide under uncertainty", "make", 0.9)]
    cx.point(W.s("P30", "half") - 0.3, W.s("P30", "understand") + 1.2, L_, "pen")
    cx.point(W.s("P30", "make") - 0.3, W.s("P30", "make") + 1.4, L_, "pen")
    for i, (s, word, d) in enumerate(lines):
        ln = _sp("qr-back", i)
        tw = W.s("P30", word) + 0.05
        w_ = label(f"H-qr-{i + 1}", s, qf["x"] + ln["x"] + 4, qf["y"] + ln["y_baseline"] - 29, 24, CORAL, tw)
        w_["wipe"] = L.wipe(tw, d)
        cx.put("home", w_, (qf["x"] + ln["x"], qf["y"] + ln["y_baseline"] - 31, qf["x"] + ln["x"] + ln["w"], qf["y"] + ln["y_baseline"] + 2), tw)
    cx.act("present", L_, W.s("P30", "That") + 0.05, W.e("P30", "borrow.") - 0.3)
    cam.beats(413.4, 435.45, F_HSL, [(414.0, -40, 0, 0.02), (415.9, -150, 20, 0.04), (417.4, -90, 10, 0.05), (418.9, -160, 30, 0.06), (420.5, -80, 10, 0.06),
                                     (422.2, -140, 30, 0.07), (424.25, -200, 60, 0.2), (425.5, -150, 50, 0.21), (426.8, -210, 65, 0.22),
                                     (428.1, -160, 50, 0.23), (429.7, -200, 60, 0.23), (431.6, -250, 20, 0.22), (433.4, -190, 30, 0.21)], move=0.9)
    return {"HH": HH}


def _qr_shadow(id_):
    """季报卡（正反面同一撕口）的深投影：ghj/qr-shadow.png，相对成图左上角 (-18, -14)，宽 486，垫在卡下。"""
    pl = L.asset(A, "qr-shadow")["place"]
    return L.image(f"{id_}-shadow", L.FULL + "ghj/qr-shadow.png", pl["x"], pl["y"], 486, z=-1)


def up_card(cx, sid, id_, name, t0, facing, right_of_tip=120, lift=14, rot=-1.5):
    """同 b13_e.up_card，素材区固定 ghj，脚下取 HH。"""
    from b13_e import up_card as _up
    return _up(cx, sid, id_, A, name, t0, facing, (HH, YH), right_of_tip=right_of_tip, lift=lift, rot=rot)
