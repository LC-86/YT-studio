"""第二期样片 P18–P22 手帐质感静帧（Y4a）：在样片 v3 的源数据上只换素材质感，编译成 journal/data，用画布底座渲 4 张关键静帧。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22/journal
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with numpy python -I scripts/build.py [--no-render]

- 站点、时间、动画、小炸路线、镜头、音效、字幕全部沿用样片 v3（直接载入 ../scripts/build.py 的 LAYOUT，路线照抄 ../source/route.src.json）。
- 只换四处素材（规范条目见 channels/raychui/guide/手帐材质规范.md）：
  A 开场页 → 浏览器框撕边印纸，整组歪 −1.2°，两条胶带，右上角手写标签，左下咖啡渍；
  C 检查清单 → 软木板 + 带卷角投影的黄便签，每张一枚图钉、各自歪斜，1 号便签旁打勾，板角星星贴纸和 4 CHECKS 标签；
  E 报纸 → 新闻纸撕边 + 折痕，后面压第二叠报纸，回形针夹住，两条胶带，咖啡渍，头条加 TOP STORY 栏标；
  E′ AI 功能区 → 浏览器框撕边印纸（页面里的卡用网页投影），整组歪 −0.8°，两条胶带，TYPICAL AI PAGE 标签。
  每张大纸都带一张独立投影图（规范 S2）。原来画在画布坐标上的珊瑚色记号跟着纸一起转同样的角度，仍然压在原处。
- 渲染：frame = 秒 × 60；静帧写到大文件库 journal/stills/，登记进 journal/media.sha256。
"""

from __future__ import annotations

import copy
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOURNAL = HERE.parent
SAMPLE = JOURNAL.parent
EPISODE = SAMPLE.parent
STAGE = EPISODE.parent.parent / "stage"
MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
REL = "episodes/02-impeccable/sample-p18-p22/journal"
NEW = f"{REL}/assets"
INFO = json.loads((MEDIA / NEW / "info.json").read_text())["files"]
V11 = "reference/v11/assets"

spec = importlib.util.spec_from_file_location("sample_build", SAMPLE / "scripts" / "build.py")
sb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sb)  # 只执行模块顶层（算出 LAYOUT 等），不跑它的 main()

# 4 张关键静帧：样片内秒数 → 全片秒数（样片从 231.0 秒起）
STILLS = [("01-open", 0.0), ("02-checklist", 3.65), ("03-newspaper", 29.0), ("04-ai-cards", 40.0)]
FROM = 231.0


def by_id(elements, eid):
    return next(e for e in elements if e.get("id") == eid)


def tape(color, x, y, width, rotate, **extra):
    return {"type": "part", "part": "tape", "x": x, "y": y, "width": width, "rotate": rotate, "params": {"color": color}, **extra}


def img(eid, src, x, y, width, **extra):
    return {"type": "image", "id": eid, "src": src, "x": round(x, 2), "y": round(y, 2), "width": round(width, 2), **extra}


def shadow(eid, name, shown_w, x=0.0, y=0.0):
    """规范 S2：投影图按物件的实际显示宽度等比缩放，向右下偏 (6, 10)"""
    obj = INFO[name]
    sh = INFO[f"{name}-shadow"]
    natural = (obj.get("display") or [obj["size"][0] / 2])[0]
    f = shown_w / natural
    return img(eid, f"{NEW}/{sh['file']}", x - 30 * f + 6, y - 30 * f + 10, sh["display"][0] * f)


def hand(eid, text, x, y, size=30, color="coral", width=None, family="hand", **extra):
    """手写批注（规范 D7）：字只取稿件里的词"""
    el = {"type": "text", "id": eid, "text": text, "x": x, "y": y,
          "font": {"family": family, "size": size, "color": color, "lineHeight": 1.1}, **extra}
    if width:
        el["width"] = width
    return el


def mark(eid, d, x, y, w, h, stroke=3.5, **extra):
    """手绘记号（规范 D1）：珊瑚色笔画，d 用本元素内的坐标"""
    return {"type": "path", "id": eid, "x": x, "y": y, "width": w, "height": h, "viewBox": f"0 0 {w} {h}",
            "paths": [{"d": d, "stroke": "coral", "strokeWidth": stroke, "linecap": "round", "linejoin": "round"}], **extra}


STAR = "M17 2 L21 13 L32 13 L23 20 L27 31 L17 24 L7 31 L11 20 L2 13 L13 13 Z"


def rotated(el, deg, pivot_region):
    """画布坐标上的记号（铺满站点区域的 path）绕纸的中心转同样的角度，仍压在纸上原处"""
    el["rotate"] = deg
    el.setdefault("style", {})["transformOrigin"] = f"{pivot_region[0]:.1f}px {pivot_region[1]:.1f}px"
    return el


# ================================================================ A 开场页（规范 M1、P1、F1、S2、R1、D2、D4）
# 返修 1（协调者）：首帧内容挤在上半屏。开场页整页下移 70（上沿 470、下沿约 1259，首帧里在屏幕 80～869，字幕胶带上沿 875 之上），
# 首帧取景、小炸都不动；P22 推近（FAP）里三张卡、角标仍在字幕上方
A_X, A_Y, A_W = 500, 470, 750      # 右缘仍在 1250；加了浏览器标题栏，宽从 780 收到 750
A_ROT = -1.2
KA = A_W / INFO["A-browser"]["size"][0]           # 显示像素 / 成图像素
A_H = INFO["A-browser"]["size"][1] * KA
AWX, AWY = INFO["A-browser"]["window"]["x"], INFO["A-browser"]["window"]["y"]


def a_local(cx, cy):
    """开场页内容坐标（显示像素，浏览器窗口左上为 0）→ 组内坐标"""
    return (AWX + 2 * cx) * KA, (AWY + 2 * cy) * KA


def a_canvas(cx, cy):
    x, y = a_local(cx, cy)
    return A_X + x, A_Y + y


PIVOT_A = (A_X + A_W / 2, A_Y + A_H / 2)
PIVOT_A_REG = (PIVOT_A[0] - sb.REGIONS["A"][0], PIVOT_A[1] - sb.REGIONS["A"][1])
crop = INFO["A-card1"]["crop"]
old_card1 = by_id(sb.A, "A-card1")
A_GROUP = {
    "type": "group", "id": "A-generic", "x": A_X - sb.REGIONS["A"][0], "y": A_Y - sb.REGIONS["A"][1], "width": A_W, "height": round(A_H, 2),
    "rotate": A_ROT, "style": {"transformOrigin": "50% 50%"},
    "children": [
        shadow("A-generic-shadow", "A-browser", A_W),
        img("A-generic-print", f"{NEW}/A-browser.png", 0, 0, A_W),
        tape("kraft", -40, 6, 124, -38, id="A-generic-tape1", z=4),
        tape("sage-flat", -34, round(A_H - 74), 116, 34, id="A-generic-tape2", z=4),
        {"type": "group", "id": "A-generic-label", "x": 596, "y": 46, "rotate": 4, "z": 5, "children": [
            img("A-generic-label-paper", f"{NEW}/label-plain.png", 0, 0, INFO["label-plain"]["display"][0]),
            tape("cream", 88, -6, 74, -4, z=1)]},
    ],
}
cards = [a_canvas(x, y) + a_canvas(x + w, y + h) for x, y, w, h in INFO["A-browser"]["cards"]]
L, T, R_, B = cards[0][0] - 4, cards[0][1] - 5, cards[2][2] + 4, cards[0][3] + 5


def guide(x1, x2, y):
    return f"M{x1:.1f} {y - 12:.1f} L{x1:.1f} {y + 12:.1f} {sb.dashed(x1, y, x2, y)} M{x2:.1f} {y - 12:.1f} L{x2:.1f} {y + 12:.1f}"


old = {e["id"]: e for e in sb.A}
A_NEW = [
    # 返修 1：v11 的咖啡渍是一团糊边圆圈，半压在纸下看不出是什么。换成一眼认得出的杯底印（规范 D3、K4），整圈放在开场页左下的底纸上，
    # 首帧里在屏幕（148–318，660–830），P22 推近时圈也整个在画内
    img("A-coffee", f"{NEW}/coffee-stain.png", *sb.at("A", 290, 1050), 170, rotate=-12),
    # 珊瑚色索引标签从开场页左缘底下伸出来（规范 D3、L1），压在页下面
    img("A-tab", f"{V11}/props/tab-coral.png", *sb.at("A", 493, 857), 42, rotate=90),
    A_GROUP,
    rotated(sb.canvas_path("A", "A-guide", [(guide(L, R_, T - 4), {"draw": sb.draw(0, 0.6)}), (guide(L, R_, B + 4), {"draw": sb.draw(0, 0.6)})],
                           at=old["A-guide"]["at"], show=old["A-guide"]["show"]), A_ROT, PIVOT_A_REG),
]
for k, seed in enumerate((221, 222, 223)):
    x1, y1, x2, y2 = cards[k]
    rid = f"A-card{k + 1}-ring"
    A_NEW.append(rotated(sb.canvas_path("A", rid, [(sb.hand_rect(x1 - 3, y1 - 3, x2 + 3, y2 + 3, seed), {"draw": sb.draw(0, 0.5)})],
                                        at=old[rid]["at"], show=old[rid]["show"]), A_ROT, PIVOT_A_REG))
# 第 1 张卡的裁切层要压在珊瑚框上面（同 v3 的层叠）：单独一个和开场页同框、同角度的组，放在最后
A_NEW.append({"type": "group", "id": "A-card1-wrap", "x": A_GROUP["x"], "y": A_GROUP["y"], "width": A_W, "height": round(A_H, 2),
              "rotate": A_ROT, "style": {"transformOrigin": "50% 50%"}, "children": [
                  img("A-card1", f"{NEW}/A-card1.png", crop[0] * KA, crop[1] * KA, (crop[2] - crop[0]) * KA,
                      at=old_card1["at"], scale=old_card1["scale"], style={"transformOrigin": "50% 50%"})]})

# ================================================================ C 检查清单（规范 P4、F2、S1、S3、R2、D1、D3、D4）
NOTE = INFO["note-1"]["pad"]
PINS = {1: "coral", 2: "navy", 3: "yellow", 4: "sage"}
ROTS = {1: -2.2, 2: 1.6, 3: -1.4, 4: 2.0}


def journal_sticky(old_el, n, y0, text):
    el = copy.deepcopy(old_el)
    w = INFO[f"note-{n}"]["display"][0]
    children = [
        {"type": "group", "x": NOTE + 36, "y": NOTE + 30, "width": 187, "children": [
            {"type": "text", "text": str(n), "font": {"family": "marker", "size": 24, "color": "coral", "lineHeight": 1.15}},
            {"type": "text", "text": text, "font": {"family": "hand", "size": 24, "color": "navy", "lineHeight": 1.2}, "style": {"marginTop": 8}}]},
        img(f"{old_el['id']}-pin", f"{NEW}/pin-{PINS[n]}.png", NOTE + 126 - 18, NOTE - 8, 40),
    ]
    if n == 1:  # 第一条检查讲过了：便签右缘一个勾（规范 D1）
        children.append(img("C-l-rest-1-check", f"{V11}/props/check.png", NOTE + 214, NOTE + 42, 50, rotate=8))
    el["params"] = {"src": f"{NEW}/note-{n}.png", "width": w, "children": children}
    el["x"], el["y"] = sb.at("C", 1480 - NOTE, y0 - NOTE)
    el["rotate"] = ROTS[n]
    return el


rest = copy.deepcopy(by_id(sb.C, "C-l-rest"))
# 返修 3（协调者）：AI 功能区那一镜（取景上沿 1050）左上露出一截板子下沿。板子改矮到 430–1018，便签改矮（字号不变），纸上沿间隔 8
texts = {1: (450, "Does what it looks like"), 2: (594, "One clear hero"), 3: (718, "Nothing without a job"), 4: (862, "Made for these people")}
rest["children"] = [journal_sticky(ch, n, *texts[n]) for ch, n in zip(rest["children"], (1, 3, 4))]
l2 = journal_sticky(by_id(sb.C, "C-l2"), 2, *texts[2])
# v3 在 P22 把 3、4 号便签往右滑出结尾取景，让小炸身后是空白纸面。现在便签钉在软木板上，板子下半截露在结尾取景右上角、正在小炸身后。
# 所以把软木板和 4 CHECKS 标签放进 C-l-rest 这一组（板在最底下、标签在最上面），滑动从 3、4 号便签上挪到整组上：
# 同一刻（P22:page）、同样往右 360，板子连同上面的便签一起出画。画面事件从 v3 的两条（3、4 号各一条）变成一条，不另起节拍。
# 2 号便签是单独的分镜对象，不动：它在 594–728，推近途中和结尾取景（上沿 735）里都看不到
SLIDE = sb.keys(("P22:page", 0), ("P22:page+0.6", 360))
for ch in rest["children"]:
    ch.pop("translateX", None)
BX, BY = 1461, 430                    # 软木板（1461, 430）–（1751, 1018），四张便签在板内；首帧取景上沿 390，AI 功能区一镜上沿 1050，两头都不出画
bx, by = sb.at("C", BX, BY)
board = {"type": "group", "id": "C-l-rest-board", "x": bx, "y": by, "width": INFO["cork-board"]["display"][0], "height": INFO["cork-board"]["display"][1],
         "rotate": 0.5, "style": {"transformOrigin": "50% 50%"}, "children": [
             shadow("C-board-shadow", "cork-board", INFO["cork-board"]["display"][0]),
             img("C-board-cork", f"{NEW}/cork-board.png", 0, 0, INFO["cork-board"]["display"][0]),
             img("C-board-star", f"{V11}/props/sticker-star-coral.png", -14, INFO["cork-board"]["display"][1] - 50, 46, rotate=12, z=6)]}
label = img("C-l-rest-label", f"{NEW}/label-checks.png", *sb.at("C", 1628, 420), INFO["label-checks"]["display"][0], rotate=5)
rest["children"] = [board] + rest["children"] + [label]
rest["translateX"] = SLIDE
C_NEW = [rest, l2]
# 原则板：作者名、小字、Contrast 写在一张横线索引卡上（规范 P2、F1、S2）。
# 返修 2（协调者）：报纸那一镜（29 秒，取景左缘约 2355）左边露出半张 Contrast 卡和一个藏青小方块。
# 原则板整体左移 180（书封、索引卡、作者名、小字、Contrast 和圈），报纸那一镜里全都出画；C 站和原则板那一镜里仍完整。
# 两个方块夹在 C 站小炸（歪头时头发到 2052）和报纸一镜的左缘（2355）之间：右边方块挪近（组内 250 → 182，变小后两块仍隔 22），
# 整组从 2063 起，大方块左缘离头发 11，小方块右缘 2345
DXP, SQ_X, SQ_R = -180, 2063, 182
WCX, WCY = 2214 + DXP, 430            # 索引卡左上（画布）
# 书封：动画挪到外层组（同一套 at、opacity、scale），里面加投影和一条胶带（规范 F1、S2）。
# 空白索引卡也放进这一组，和书封同一刻弹出（P19:nondesigner's），1.7 秒后作者名再写上去：先有纸、后写字，不单独算一个画面事件
cover = copy.deepcopy(by_id(sb.C, "williams-cover"))
CX, CY = cover["x"] + DXP, cover["y"]  # 书封组左上（站内坐标）；组绕书封中心转 1.5°，卡在组里再转 -2.7°，合起来仍是 -1.2°
cx_reg, cy_reg = sb.at("C", WCX, WCY)
card = {"type": "group", "id": "williams-name-card", "x": cx_reg - CX, "y": cy_reg - CY - 6, "width": 284, "height": 244,
        "rotate": -2.7, "style": {"transformOrigin": "50% 50%"},
        "children": [shadow("williams-name-card-shadow", "card-lined", 284), img("williams-name-card-paper", f"{NEW}/card-lined.png", 0, 0, 284),
                     tape("sage", 96, -18, 104, -6, z=4)]}
C_NEW.append({"type": "group", "id": "williams-cover", "x": CX, "y": CY, "width": 180, "height": 240,
              "at": cover["at"], "show": cover["show"], "opacity": cover["opacity"], "scale": cover["scale"], "rotate": 1.5,
              "style": {"transformOrigin": "50% 50%"}, "children": [
                  card,
                  shadow("williams-cover-shadow", "williams-cover", 180),
                  img("williams-cover-art", cover["src"], 0, 0, 180),
                  tape("kraft", -26, -14, 96, -30, z=4)]})
for e in sb.C:
    if e.get("id") in ("C-l-rest", "C-l2", "williams-cover"):
        continue
    e = copy.deepcopy(e)
    if e.get("id") in ("williams-name", "williams-note", "williams-contrast"):
        e["x"] += DXP
    if e.get("id") == "williams-contrast":
        # 组上的 show 和里面 Contrast 字的擦出同一刻生效，是重复的开关：字在擦出前本来就全遮着，圈在描线前也看不见。去掉后画面不变
        e.pop("show", None)
    elif e.get("id") == "C-squares":
        e["x"], e["width"] = sb.at("C", SQ_X, 880)[0], SQ_R + 100
        by_id(e["children"], "C-square-R")["x"] = SQ_R
    C_NEW.append(e)

# ================================================================ E 报纸（规范 P5、F1、F3、S2、R1、L1、D2）
old_sheet = by_id(sb.E, "news-sheet")
old_head = by_id(sb.E, "news-headline")
old_small = by_id(old_sheet["children"], "news-small")
NX, NY = sb.at("E", 2800, 470)
NEWS = copy.deepcopy(old_sheet)
NEWS.update({"x": NX, "y": NY, "rotate": 1.2, "style": {"transformOrigin": "50% 50%"}})
head = copy.deepcopy(old_head)
head.update({"x": 20, "y": 75, "src": f"{NEW}/news-headline.png"})
NEWS["children"] = [
    {"type": "group", "id": "news-back", "x": -48, "y": 166, "rotate": -5, "children": [
        shadow("news-back-shadow", "news-back", 420), img("news-back-paper", f"{NEW}/news-back.png", 0, 0, 420)]},
    shadow("news-sheet-shadow", "news-sheet", 540),
    img("news-sheet-base", f"{NEW}/news-sheet.png", 0, 0, 540),
    old_small,
    head,
    # 返修 1 同一条标准（规范 K4）：v11 的糊边咖啡渍在报纸上也只是一团淡圈，换成新画的杯底印，压在下半栏的灰色字块上（不压字，规范 L2）
    img("news-coffee", f"{NEW}/coffee-stain.png", 250, 286, 130, opacity=0.85, rotate=34),
    {"type": "path", "id": "news-star", "x": 452, "y": 12, "width": 34, "height": 34, "viewBox": "0 0 34 34",
     "paths": [{"d": STAR, "stroke": "coral", "strokeWidth": 3, "linecap": "round", "linejoin": "round"}]},
    tape("cream", 26, -16, 112, -10, id="news-tape1", z=4),
    tape("kraft", 404, -20, 114, 8, id="news-tape2", z=4),
    img("news-clip", f"{V11}/props/paperclip.png", -22, 286, 34, rotate=-6, z=5),
    # 返修 4（协调者）：对照第一期补手绘点缀。都跟报纸一起出现（规范 D6），坐标是报纸组内的
    # 左边空底纸上手写 the biggest（稿件「The top story is always the biggest」），箭头指向头条（规范 D7）
    hand("news-note", "the biggest", -312, 82, size=40, width=230, rotate=-4, z=6),
    mark("news-note-arrow", "M4 34 C 40 46, 84 40, 112 18 M96 12 L113 17 L106 33", -116, 92, 120, 52, stroke=4, z=6),
    # 头条第二行下面一道波浪线
    mark("news-underline", "M4 7 Q 40 2 76 7 T 148 7 T 220 7 T 290 6", 22, 160, 296, 14, stroke=3.5, z=6),
    # 第二叠报纸左下角一枚黄星星贴纸
    img("news-sticker", f"{V11}/props/sticker-star-yellow.png", -66, 404, 48, rotate=-14, z=6),
]
E_NEW = [NEWS] + [e for e in sb.E if e.get("id") not in ("news-sheet", "news-headline")]

# ================================================================ E′ AI 功能区（规范 M1、P1、F1、S2、R1、D4）
EX, EY = 1760, 1065                   # 浏览器窗口左上；页面区从 1099 起，Features 标题仍在 1105–1140，三张卡仍在 y 1150
GX, GY, GW, GH = 1680, 990, 1040, 760  # 组的框：包住印纸、投影、胶带和标签（组上的 wipe 按这个框揭开，框外的会被裁掉）
# 返修 3（协调者）：小炸压在浏览器框右下角。只往左挪，印纸左缘又会露在 P22 结尾取景的右边缘（取景右缘 1778）。
# 所以整个功能区（印纸和上面的珊瑚色记号）绕组中心缩到 0.86 再左移 10：印纸在 1792–2491，右缘离小炸的手（2508）17，左缘在结尾取景外。
# 镜头、小炸都不动；记号和印纸同一个转轴、同一个缩放，仍套准
SE, DXE = 0.86, -10
E_ROT = -0.8
PIVOT_E_REG = (GX + GW / 2 - sb.REGIONS["E-ai"][0], GY + GH / 2 - sb.REGIONS["E-ai"][1])
old_frame = by_id(sb.EAI, "E-frame")
eb = INFO["E-browser"]
ew = eb["size"][0] / 2
pad = eb["window"]["x"] / 2
children = [shadow("E-frame-shadow", "E-browser", ew, EX - pad - GX, EY - pad - GY),
            img("E-frame-print", f"{NEW}/E-browser.png", EX - pad - GX, EY - pad - GY, ew)]
cpad = INFO["E-card1"]["pad"]
for k, x in enumerate((1800, 2040, 2280), 1):
    o = by_id(sb.EAI, f"E-card{k}")
    children.append({**o, "src": f"{NEW}/E-card{k}.png", "x": x - cpad - GX, "y": 1150 - cpad - GY, "width": INFO[f"E-card{k}"]["display"][0]})
for k, x in enumerate((1810, 2050, 2290), 1):
    o = by_id(sb.EAI, f"E-title{k}")
    children.append({**o, "x": x - GX, "y": 1165 - GY})
children += [
    tape("cream", 1716 - GX, 1058 - GY, 116, -36, id="E-frame-tape1", z=4),  # 往右 22：缩放后左端仍在 P22 结尾取景外
    tape("kraft", 2440 - GX, 1054 - GY, 116, 32, id="E-frame-tape2", z=4),
    img("E-frame-label", f"{NEW}/label-typical.png", 2468 - GX, 1180 - GY, INFO["label-typical"]["display"][0], rotate=-5, z=5),
    # 返修 4：补手绘点缀，坐标是组内的（框原点 GX, GY）。标签右端一颗珊瑚色手绘星，标签左下一支短箭头指向印纸（规范 D1、D7）
    mark("E-frame-star", STAR, 2676 - GX, 1150 - GY, 34, 34, stroke=3, z=6),
    mark("E-frame-arrow", "M58 6 C 50 30, 34 44, 8 52 M10 38 L7 53 L22 56", 2436 - GX, 1262 - GY, 64, 62, stroke=3.5, z=6),
    # 印纸左下角一枚黄星星贴纸
    img("E-frame-sticker", f"{V11}/props/sticker-star-yellow.png", 1716 - GX, 1648 - GY, 46, rotate=-12, z=6),
    # 尺寸线上方手写 all the same size（稿件「Three cards, all the same size」）：和尺寸线同一刻写出来（P21:same，0.6 秒），不另起节拍
    hand("E-guides-note", "all the same size", 2052 - GX, 1100 - GY, size=28, width=240, at="P21:same", show=[{"from": 0}],
         wipe={"keys": [{"t": 0, "v": 0}, {"t": 0.6, "v": 1, "ease": "cubic"}]}, z=6),
]
E_FRAME = {"type": "group", "id": "E-frame", "x": GX + DXE - sb.REGIONS["E-ai"][0], "y": GY - sb.REGIONS["E-ai"][1], "width": GW, "height": GH,
           "at": old_frame["at"], "show": old_frame["show"], "wipe": old_frame["wipe"], "rotate": E_ROT, "scale": SE, "style": {"transformOrigin": "50% 50%"},
           "children": children}
EAI_NEW = [E_FRAME]
for e in sb.EAI:
    if e.get("type") == "path":
        e = rotated(copy.deepcopy(e), E_ROT, PIVOT_E_REG)
        e["x"] += DXE  # 记号和印纸一起缩放、左移；转轴写在元素自己的框里，跟着走
        e["scale"] = SE
        EAI_NEW.append(e)

# ================================================================ 组装、编译、渲染
REGIONS = sb.REGIONS  # 站点区域不变（元素坐标都相对它算）；印纸的撕边、胶带略出区域左上，不影响检查工具判断到站


def station(sid, elements):
    x, y, w, h = REGIONS[sid]
    return {"id": sid, "title": sb.TITLES[sid], "region": {"x": x, "y": y, "width": w, "height": h}, "elements": elements}


def write_sources():
    layout = copy.deepcopy(sb.LAYOUT)
    layout["stations"] = [station("A", A_NEW), station("C", C_NEW), station("E", E_NEW), station("E-ai", EAI_NEW)]
    src = JOURNAL / "source"
    src.mkdir(exist_ok=True)
    (src / "layout.src.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1) + "\n")
    shutil.copyfile(SAMPLE / "source" / "route.src.json", src / "route.src.json")
    script = src / "script.txt"
    if not script.is_symlink():
        script.unlink(missing_ok=True)
        script.symlink_to("../../../source/script.txt")


def npm(*args):
    r = subprocess.run(["npm", "run", "--silent", *args], cwd=STAGE, text=True)
    if r.returncode:
        raise SystemExit(r.returncode)


def compile_data():
    data = JOURNAL / "data"
    words = data / "words.json"
    if words.is_symlink():
        words.unlink()
    npm("anchors", "--", "compile", "--episode", str(JOURNAL), "--words", str(EPISODE / "data/words.json"), "--out", str(data))
    words.unlink()
    words.symlink_to("../../../data/words.json")


def manifest(work: Path) -> Path:
    """渲染前核对的素材清单：样片 v3 的素材 + 本目录新做的素材（不含样片和静帧）"""
    lines = [ln for p in (SAMPLE / "media.sha256", JOURNAL / "media.sha256") for ln in p.read_text().splitlines()
             if ln and not ln.endswith(".mp4") and f"{REL}/stills/" not in ln]
    out = work / "assets.sha256"
    out.write_text("\n".join(lines) + "\n")
    return out


def render():
    root = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
    work = Path(tempfile.mkdtemp(prefix="ep02-journal-", dir=root))
    stills = MEDIA / REL / "stills"
    stills.mkdir(parents=True, exist_ok=True)
    man = manifest(work)
    try:
        for name, t in STILLS:
            f = round((FROM + t) * 60)
            out = work / name
            npm("render", "--", "--data", str(JOURNAL / "data"), "--assets", str(MEDIA), "--manifest", str(man),
                "--frames", f"{f}-{f}", "--sequence", "--out", str(out))
            png = next(out.glob("*.png"))
            shutil.copyfile(png, stills / f"{name}.png")
            print(f"{name}: 样片 {t:.2f} 秒 = 全片 {FROM + t:.2f} 秒（帧 {f}）→ {stills / (name + '.png')}")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    import hashlib
    rows = []
    for p in sorted(stills.glob("*.png")):
        rows.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(MEDIA)}")
    man_path = JOURNAL / "media.sha256"
    keep = [ln for ln in man_path.read_text().splitlines() if ln and f"{REL}/stills/" not in ln]
    man_path.write_text("\n".join(keep + rows) + "\n")


def peek(times):
    """检查用：按全片秒数渲几帧到临时目录（不进大文件库），打印路径"""
    root = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
    work = Path(tempfile.mkdtemp(prefix="ep02-journal-peek-", dir=root))
    man = manifest(work)
    for t in times:
        f = round(float(t) * 60)
        npm("render", "--", "--data", str(JOURNAL / "data"), "--assets", str(MEDIA), "--manifest", str(man),
            "--frames", f"{f}-{f}", "--sequence", "--out", str(work / f"f{f}"))
        png = next((work / f"f{f}").glob("*.png"))
        print(f"{t} 秒 → {png.rename(work / f'{t}.png')}")


def main():
    if "--peek" in sys.argv:  # build.py --peek 257.9,262：只渲这几帧看，不重写数据
        peek(sys.argv[sys.argv.index("--peek") + 1].split(","))
        return
    write_sources()
    compile_data()
    npm("validate", "--", "--data", str(JOURNAL / "data"), "--assets", str(MEDIA))
    if "--no-render" not in sys.argv:
        render()


if __name__ == "__main__":
    main()
