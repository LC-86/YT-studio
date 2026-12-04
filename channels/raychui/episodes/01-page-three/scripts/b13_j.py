"""J 章（P35–P37，496.6–550.9）：知道有人做到过，就敢去试。

P35：走到 J1，左边拍上黑板（Berkeley · 1939，示意），右边拍上空本子；举高教鞭，黑板标题写出 “Homework?”；笔在本子上抄两道题；
     交卷（呈上）；再举高教鞭，黑板标题换成 “Two unsolved statistics problems”；吃惊。
P36：走到 J2（黑板左边），拍上一英里卡（One mile / May 1954 / 46 days later，留 3 秒）；圈 46 days later；
     左上点出伦敦马拉松计时牌（Sawe 1:59:30），第二名那行（Kejelcha 1:59:41）在 finished second 亮起（留 5 秒）。
P37：想；举高教鞭圈第二行（a person who's already tried）；随后一路往左走到第三页正下方（K 章），途中拉远看见第三页。
"""

import b13_lib as L
from b13_e import up_card, pointer_up, ring
from b13_i import YL, seat
from b13_lib import L_, R_, W, r3

K1 = 10370                 # K 章第一站（第三页正下方的下排）

J1, J2 = 15550, 13620


def overlay(cx, st, id_, name, base, t, d=0.6, area="ghj"):
    """与底图同尺寸、对齐的换图（黑板换标题、本子写字、计时牌亮第二行）：从左往右擦出。"""
    e, box = L.sheet(id_, area, name, base["x"], base["y"], None, tapes=base["params"].get("tapes", ()))   # 胶带照抄，盖上去看不出
    e.update({"wipe": L.wipe(t, d), "show": L.show(t)})
    if base.get("rotate") is not None:
        e["rotate"] = base["rotate"]["keys"][-1]["v"] if isinstance(base["rotate"], dict) else base["rotate"]
    cx.put(st, e, box, t)
    return e, box


def build(cx, t_end=550.9):
    cam, st = cx.cam, "j"

    # ------------------------------------------------------------------ P35：Dantzig
    cx.walk(J1, 494.05, 500.45, facing=L_)
    cam.via(497.25, (17350, 2500, 0.45))                               # 换章拉远：右半边留着 I 章刚讲完的材料，小炸从那里往左走；脚在屏幕 y≈540
    t = cx.slap(W.s("P35", "statistics") - 0.3, L_)
    bb, bbb = cx.slap_sheet(st, "J-blackboard", "ghj", "blackboard", t, L_, rot=-0.6,
                            tapes=[L.tape("cream", 60, -8, 110, -5), L.tape("cream", 560, -8, 110, 4)])
    t = cx.slap(W.s("P35", "problems") - 0.2, R_, d=0.55)
    nb, nbb = cx.slap_sheet(st, "J-notebook", "ghj", "notebook", t, R_, rot=2, tapes=[L.tape("kraft", 150, -10, 90, -4)])
    t0 = W.s("P35", "took") - 0.05
    pointer_up(cx, t0, L_, 1.0)
    hw, _ = overlay(cx, st, "J-bb-homework", "bb-homework", bb, t0 + 0.3, 0.45)
    t0 = W.s("P35", "and", after=507) - 0.1
    cx.point(t0, t0 + 1.4, R_, "pen")
    overlay(cx, st, "J-notebook-written", "notebook-written", nb, t0 + 0.1, 1.2)
    cx.act("present", R_, W.s("P35", "handed") - 0.3, W.e("P35", "solutions") + 0.1)
    t0 = W.s("P35", "no", after=511) - 0.3
    pointer_up(cx, t0, L_, 1.0)
    hw["show"] = [{"from": hw["show"][0]["from"], "to": r3(t0 + 0.3)}]      # 擦掉 Homework?，再写新标题
    overlay(cx, st, "J-bb-unsolved", "bb-unsolved", bb, t0 + 0.3, 0.5)
    cx.act("surprise", L_, W.s("P35", "either") - 0.1, 513.7)

    # ------------------------------------------------------------------ P36：一英里、马拉松
    cx.walk(J2, 513.75, 518.45, facing=L_)
    t = cx.slap(W.s("P36", "Roger") - 0.2, L_)
    tr, trb = cx.slap_sheet(st, "J-track", "ghj", "track", t, L_, rot=-1, tapes=[L.tape("cream", 170, -10, 110, -3)])
    sp = L.asset("ghj", "track")["spots"][2]
    t0 = W.s("P36", "Forty-six") - 0.3
    cx.point(t0, t0 + 1.1, L_, "pointer")
    cx.put(st, ring("J-46-ring", (tr["x"] + sp["x"] + sp["w"] / 2, tr["y"] + sp["y"] + sp["h"] / 2), sp["w"] / 2 + 16, sp["h"] / 2 + 10, t0 + 0.3, 71))
    t0 = W.s("P36", "London") - 0.3
    pointer_up(cx, t0, L_, 1.1)
    mr, mrb = up_card(cx, st, "J-marathon", "ghj", "marathon", t0, L_, (J2, YL), right_of_tip=120, lift=50, rot=1)
    t0 = W.s("P36", "finished") - 0.3
    pointer_up(cx, t0, L_, 1.0)
    overlay(cx, st, "J-marathon-row2", "marathon-row2", mr, t0 + 0.3, 0.5)

    # ------------------------------------------------------------------ P37：找一个已经试过的人
    cx.act("think", L_, W.s("P37", "So") + 0.1, W.e("P37", "league") - 0.1)
    t0 = W.s("P37", "person") - 0.3
    pointer_up(cx, t0, L_, 1.2)
    r2 = L.asset("ghj", "marathon-row2")["spots"][0]
    cx.put(st, ring("J-row2-ring", (mr["x"] + r2["x"] + r2["w"] / 2, mr["y"] + r2["y"] + r2["h"] / 2), r2["w"] / 2 + 12, r2["h"] / 2 + 8, t0 + 0.3, 72))
    # “How far did they actually get? There's a good example in an unlikely place.”：一路往左走到 K 章（第三页正下方）
    cx.walk(K1, 543.55, 551.4, facing=L_)
    cam.via(547.5, (11700, 2320, 0.5))                                 # 换章拉远：看见上面第三页那一排

    # ------------------------------------------------------------------ 镜头
    fj1 = seat(L.frame_box((bbb[0] - 40, bbb[1] - 30, nbb[2] + 40, YL - 10), zig=(J1, YL), s_max=1.0))
    cam.beats(500.45, 513.7, fj1, [(500.6, -80, -10, 0.04), (502.0, -40, 0, 0.05), (504.3, 90, 10, 0.05),
                                   (505.9, -40, -30, 0.06), (507.0, 70, 10, 0.08), (509.3, 30, 0, 0.08), (511.4, -80, -20, 0.09),
                                   (512.6, -40, 0, 0.09)], move=0.8)
    fj2 = seat(L.frame_box((mrb[0] - 40, mrb[1] - 30, J2 + 160, YL - 10), zig=(J2, YL), s_max=1.0))
    cam.beats(518.45, 543.55, fj2, [(518.5, -60, 20, 0.04), (520.5, 40, 10, 0.04), (522.4, -60, 30, 0.05),
                                  (524.0, 30, 50, 0.07), (525.8, -60, 20, 0.07), (527.4, 20, -60, 0.07), (529.4, -80, -40, 0.08),
                                  (531.3, 20, -60, 0.09), (533.2, -80, -30, 0.1), (535.0, 10, -40, 0.1), (537.4, -70, 0, 0.1),
                                  (539.4, 30, -20, 0.11), (541.9, -80, -40, 0.12)], move=0.8)
    return {"J2": J2}
