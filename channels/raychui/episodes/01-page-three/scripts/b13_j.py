"""J 章（P35–P37，496.6–550.9）：知道有人做到过，就敢去试。

P35：走到 J1，左边拍上黑板（Berkeley · 1939，示意），右边拍上空本子；举高教鞭，黑板标题写出 “Homework?”；笔在本子上抄两道题；
     交卷（呈上）；再举高教鞭，黑板标题换成 “Two unsolved statistics problems”；吃惊。
P36：走到 J2（黑板左边），拍上一英里卡（One mile / May 1954 / 46 days later，留 3 秒）；圈 46 days later；
     左上点出伦敦马拉松计时牌（Sawe 1:59:30），第二名那行（Kejelcha 1:59:41）在 finished second 亮起（留 5 秒）。
P37：想；举高教鞭圈第二行（a person who's already tried）；随后一路往左走到第三页正下方（K 章），途中拉远看见第三页。
"""

import b13_lib as L
from b13_c import sticky
from b13_d import label
from b13_e import up_card, pointer_up, ring
from b13_i import YL, seat
from b13_lib import L_, R_, W, MUTED, NAVY, r3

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


def deco(cx, st):
    """v2 页边小件：三段长走路经过的空纸上放和故事有关的小东西（一直在墙上，不算新内容；开头 0–72 秒看不到）。
    I→J 路上 Berkeley · 1939 小签（Dantzig 的统计课）；J1→J2 路上一段跑道线（一英里）；J→K 路上几颗连线的星（K 章业余天文）。"""
    cx.put(st, sticky("J-deco-berkeley", 16820, 2470, 230, headline="Berkeley · 1939", body="statistics class", paper="kraft", rot=-4))
    lanes = [L.stroke(f"M 0 {46 + 24 * k} C 200 {12 + 24 * k}, 440 {12 + 24 * k}, 640 {46 + 24 * k}", MUTED, 3) for k in range(4)]
    cx.put(st, L.path("J-deco-track", 14360, 2600, 640, 150, lanes, opacity=0.6))
    cx.put(st, label("J-deco-mile", "1 mile = 4 laps", 14560, 2560, 22, MUTED, None, -2))
    stars = [(0, 60), (90, 18), (170, 70), (260, 30), (330, 96)]
    pts = " L ".join(f"{x + 10} {y + 10}" for x, y in stars)
    sk = [L.stroke(f"M {pts}", MUTED, 2, opacity=0.7)] + [
        L.stroke(f"M {x + 10 - 7} {y + 10} L {x + 10 + 7} {y + 10} M {x + 10} {y + 10 - 7} L {x + 10} {y + 10 + 7}", NAVY, 3) for x, y in stars]
    cx.put(st, L.path("J-deco-stars", 11420, 2470, 360, 130, sk))


def build(cx, t_end=550.9):
    cam, st = cx.cam, "j"
    deco(cx, st)

    # ------------------------------------------------------------------ P35：Dantzig
    tj = 500.55
    cx.walk(J1, 494.1, tj, facing=L_)
    cam.via(498.3, (16900, 2520, 0.55))                                # 换章：右边还看得见 I 章末的卡，路上有 Berkeley · 1939 的页边小签
    t = cx.slap(tj + 0.05, L_)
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
    cx.walk(J1 + 60, t0 + 1.5, t0 + 1.9, facing=R_)                     # 往本子那边挪半步（拆开长站），交卷
    cx.act("present", R_, W.s("P35", "handed") - 0.3, W.e("P35", "solutions") + 0.1)
    cx.walk(J1, W.e("P35", "solutions") + 0.2, W.e("P35", "solutions") + 0.6, facing=L_)
    t0 = W.s("P35", "no", after=511) - 0.3
    pointer_up(cx, t0, L_, 1.0)
    hw["show"] = [{"from": hw["show"][0]["from"], "to": r3(t0 + 0.3)}]      # 擦掉 Homework?，再写新标题
    overlay(cx, st, "J-bb-unsolved", "bb-unsolved", bb, t0 + 0.3, 0.5)
    cx.act("surprise", L_, W.s("P35", "either") - 0.1, 513.7)

    # ------------------------------------------------------------------ P36：一英里、马拉松
    tj2 = 519.7                                       # v2：黑板新标题写出（512.9）后留到 515.0 再走，读满 2.5 秒
    cx.walk(J2, 515.0, tj2, facing=L_)
    t = cx.slap(tj2 + 0.05, L_)
    tr, trb = cx.slap_sheet(st, "J-track", "ghj", "track", t, L_, rot=-1, tapes=[L.tape("cream", 170, -10, 110, -3)])
    sp = L.asset("ghj", "track")["spots"][2]
    t0 = W.s("P36", "Forty-six") - 0.3
    cx.point(t0, t0 + 1.1, L_, "pointer")
    cx.put(st, ring("J-46-ring", (tr["x"] + sp["x"] + sp["w"] / 2, tr["y"] + sp["y"] + sp["h"] / 2), sp["w"] / 2 + 16, sp["h"] / 2 + 10, t0 + 0.3, 71))
    cx.walk(J2 - 60, t0 + 1.25, t0 + 1.65, facing=L_)                  # 在一英里卡和比分牌之间挪一步
    t0 = W.s("P36", "London") - 0.3
    pointer_up(cx, t0, L_, 1.1)
    # v2：比分牌往上提 45（v1 压住一英里卡上缘）
    mr, mrb = up_card(cx, st, "J-marathon", "ghj", "marathon", t0, L_, (J2, YL), right_of_tip=120, lift=95, rot=1)
    cx.walk(J2 - 130, 530.4, 530.8, facing=L_)
    t0 = W.s("P36", "finished") - 0.3
    pointer_up(cx, t0, L_, 1.0)
    overlay(cx, st, "J-marathon-row2", "marathon-row2", mr, t0 + 0.3, 0.5)

    # ------------------------------------------------------------------ P37：找一个已经试过的人
    cx.walk(J2 - 60, 536.6, 537.0, facing=R_)
    cx.act("think", L_, W.s("P37", "So") + 0.1, W.e("P37", "league") - 0.1)
    t0 = W.s("P37", "person") - 0.3
    pointer_up(cx, t0, L_, 1.2)
    r2 = L.asset("ghj", "marathon-row2")["spots"][0]
    cx.put(st, ring("J-row2-ring", (mr["x"] + r2["x"] + r2["w"] / 2, mr["y"] + r2["y"] + r2["h"] / 2), r2["w"] / 2 + 12, r2["h"] / 2 + 8, t0 + 0.3, 72))
    # “How far did they actually get? There's a good example in an unlikely place.”：一路往左走到 K 章（第三页正下方）
    cx.walk(K1, 543.55, 551.4, facing=L_)
    cam.via(547.5, (11700, 2320, 0.5))                                 # 换章拉远：看见上面第三页那一排

    # ------------------------------------------------------------------ 镜头
    # v2：镜头少动——黑板标题、一英里卡、比分牌各自落下后静住让人读
    fj1 = seat(L.frame_box((bbb[0] - 40, bbb[1] - 30, nbb[2] + 40, YL - 10), zig=(J1, YL), s_max=1.0))
    # 黑板标题在卡面最上沿：镜头只横移、略往上（v1 推近把标题顶出画面上沿）
    cam.beats(tj, 515.0, fj1, [(tj + 0.1, -70, -40, 0.0), (504.6, 50, -40, 0.0), (509.4, 10, -40, 0.0), (511.3, -60, -50, 0.0)], move=0.9)
    fj2 = seat(L.frame_box((mrb[0] - 40, mrb[1] - 30, J2 + 160, YL - 10), zig=(J2, YL), s_max=1.0))
    cam.beats(tj2, 543.55, fj2, [(tj2 + 0.1, -50, 20, 0.04), (523.9, -20, 30, 0.05), (527.2, 10, -50, 0.06),
                                 (533.0, -50, -40, 0.08), (537.2, -40, -20, 0.08), (541.9, -70, -40, 0.1)], move=0.9)
    return {"J2": J2}
