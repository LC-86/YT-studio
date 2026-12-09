"""第二期样片 P18–P22 美术升级（spec-07）：两个方向各出 5 张静帧，全部用画布底座单帧渲染。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22/art
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I scripts/build.py [a|b|b2 ...] [--no-render] [--sample] [--peek 257.9,262]

- --sample（只对 b2）：把 B2 的画面布局写进样片 ../source/layout.src.json 并编译样片 ../data/（样片 v4 起的默认美术）。

- 路线、镜头、小炸、分镜节拍和动画时间全部照抄样片 v3（路线文件原样复制；元素 id 和 at、show、动画关键帧沿用手帐版）。
  只改纸面：摆放、大小、改色、新增的大字、强调笔画和前景物件。
- 方向 A「编辑台」（a/）：单色墨印 + 一个强调色朱红；每画面一个前景物件；大字用 Kalam 手写。
- 方向 B「复印拼贴」（b/）：复印机黑白 + 一个强调色荧光黄；黑卡纸衬底、撕边纸条、贴纸、胶带更密；每画面两三件前景物件；大字用 Permanent Marker。
- 开头 3 秒（a-open/、b-open/）：全片第一句（0.04–3.44 秒）时的画面，单独一套数据：一个站点、一段停住的镜头、小炸原地「思考」。
- 静帧写到大文件库 art/stills/{a,b}/，登记进 art/media.sha256。
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import ImageFont

HERE = Path(__file__).resolve().parent
ART = HERE.parent
SAMPLE = ART.parent
JOURNAL = SAMPLE / "journal"
EPISODE = SAMPLE.parent
STAGE = EPISODE.parent.parent / "stage"
MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
REL = "episodes/02-impeccable/sample-p18-p22/art"
AS = f"{REL}/assets"
AS2 = f"{REL}/assets-b2"      # 方向 B2 的素材（scripts/make_b2.py）


def _info(rel):
    p = MEDIA / rel / "info.json"
    return {k: {**v, "_rel": rel} for k, v in json.loads(p.read_text())["files"].items()} if p.exists() else {}


INFO = {**_info(AS), **_info(AS2)}

spec = importlib.util.spec_from_file_location("journal_build", JOURNAL / "scripts" / "build.py")
jb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jb)  # 只执行模块顶层（手帐版的各站元素），不跑它的 main()
sb = jb.sb                   # 样片 v3 的构建模块（站点区域、关键帧写法、画布路径）

STILLS = [("01-open", 231.0), ("02-checklist", 235.4), ("03-newspaper", 260.0), ("04-ai-cards", 271.0)]
OPEN = ("00-hook", 2.2)       # 全片第一句「In one public test, someone gave an AI a short brief.」0.04–3.44 秒

# 4 张静帧时的镜头（npm run where 实测）：画面坐标 → 画布坐标
CAM = {"01": (1102, 930, 1.0), "02": (1760, 840, 1.2), "03": (3155.334, 840, 1.199038), "04": (2250, 1500, 1.2), "00": (960, 540, 1.0)}


def cv(k, sx, sy):
    cx, cy, z = CAM[k]
    return cx + (sx - 960) / z, cy + (sy - 540) / z


def cz(k, n):
    return n / CAM[k][2]


# ---------------------------------------------------------------- 两个方向
STY = {
    "a": {"name": "编辑台", "accent": "#E03A2F", "ink": "#26231F", "soft": "#8A847A", "key": "hand", "note": "hand"},
    "b": {"name": "复印拼贴", "accent": "#FFD23F", "ink": "#1A1918", "soft": "#4A4640", "key": "marker", "note": "marker"},
    # B2「剪报拼贴」：黑一律用 A 的中黑；纸是上一版报纸的新闻纸；手绘记号用上一版的珊瑚色，红栏标用上一版报纸的红
    "b2": {"name": "剪报拼贴", "accent": "#FFD23F", "ink": "#26231F", "soft": "#6B645C", "key": "marker", "note": "marker",
           "mark": "#D97757", "tag": "#B23A2B", "tag_fg": "#FAF6EC"},
}
# B 和 B2 同一套构图，换的素材
KIT = {
    "b": {"strip": "b-strip", "strip-name": "b-strip", "strip-wide": "b-strip-wide", "strip-brief": "b-strip-brief", "strip-key": "b-strip-key",
          "back-page": "b-black-page", "back-list": "b-black-list", "back-news": "b-black-news", "back-eprint": "b-black-eprint", "back-open": "b-black-open",
          "star": "b-star", "pencil": "fg-pencil", "clip": "fg-clip"},
    "b2": {"strip": "b2-strip", "strip-name": "b2-strip-name", "strip-wide": "b2-strip-wide", "strip-brief": "b2-strip-brief", "strip-key": "b2-strip-key",
           "back-page": "b2-kraft-page", "back-list": "b2-kraft-list", "back-news": None, "back-eprint": "b2-kraft-eprint", "back-open": "b2-kraft-open",
           "star": "b2-star", "pencil": "b2-fg-pencil", "clip": "b2-fg-clip"},
}
FONTFILES = {"hand": MEDIA / "stage/fonts/Kalam-Bold.ttf", "marker": MEDIA / "stage/fonts/PermanentMarker-Regular.ttf"}


def tw(text, fam, size):
    """字宽（画布像素），定下划线、荧光笔和纸条长度用"""
    return ImageFont.truetype(str(FONTFILES[fam]), round(size * 4)).getlength(text) / 4


# ---------------------------------------------------------------- 元素小工具（坐标是站点区域内的）
def img(eid, src, x, y, width, **extra):
    el = {"type": "image", "src": src, "x": round(x, 2), "y": round(y, 2), "width": round(width, 2), **extra}
    if eid:
        el["id"] = eid
    return el


def asset(name):
    return f"{INFO[name]['_rel']}/{INFO[name]['file']}"


def paper(eid, name, x, y, w, **extra):
    """纸 + 规范 S2 投影（投影图按显示宽度等比缩放，向右下偏 6、10）"""
    obj, sh = INFO[name], INFO[f"{name}-shadow"]
    f = w / obj["display"][0]
    return [img(f"{eid}-shadow" if eid else None, asset(f"{name}-shadow"), x - 30 * f + 6, y - 30 * f + 10, sh["display"][0] * f),
            img(eid, asset(name), x, y, w, **extra)]


def prop(eid, name, cx, cy, w, rot, **extra):
    """前景物件：物件和投影各自绕自己的中心转同样角度，投影中心固定往画面右下偏（16、26）× 缩放，所以不管物件怎么转，光都从左上来"""
    obj, sh = INFO[name], INFO[f"{name}-shadow"]
    f = w / obj["display"][0]
    ow, oh = obj["display"][0] * f, obj["display"][1] * f
    sw, shh = sh["display"][0] * f, sh["display"][1] * f
    common = {"rotate": rot, "style": {"transformOrigin": "50% 50%"}}
    out = [img(f"{eid}-shadow", asset(f"{name}-shadow"), cx - sw / 2 + 16 * f, cy - shh / 2 + 26 * f, sw, **common, **extra),
           img(eid, asset(name), cx - ow / 2, cy - oh / 2, ow, **copy.deepcopy(common), **copy.deepcopy(extra))]
    return out


def text(eid, t, x, y, fam, size, color, width=None, lh=1.05, **extra):
    el = {"type": "text", "text": t, "x": round(x, 2), "y": round(y, 2), "font": {"family": fam, "size": round(size, 2), "color": color, "lineHeight": lh}, **extra}
    if eid:
        el["id"] = eid
    if width:
        el["width"] = round(width, 2)
    return el


def path(eid, d, x, y, w, h, color, sw, draw=None, opacity=None, **extra):
    p = {"d": d, "stroke": color, "strokeWidth": sw, "linecap": "round", "linejoin": "round"}
    if draw:
        p["draw"] = draw
    if opacity is not None:
        p["opacity"] = opacity
    el = {"type": "path", "x": round(x, 2), "y": round(y, 2), "width": round(w, 2), "height": round(h, 2), "viewBox": f"0 0 {w:.2f} {h:.2f}", "paths": [p], **extra}
    if eid:
        el["id"] = eid
    return el


def underline(eid, x, y, w, color, sw=5, draw=None, **extra):
    """手绘下划线：一笔略带起伏、末端微微上挑"""
    d = f"M4 9 C {w * .3:.1f} 5, {w * .62:.1f} 11, {w - 4:.1f} 4"
    return path(eid, d, x, y - 7, w, 16, color, sw, draw=draw, **extra)


def highlight(eid, x, y, w, h, color, draw=None, opacity=0.82, **extra):
    """荧光笔：一道粗笔，两端平头、略歪"""
    d = f"M2 {h / 2 + 2:.1f} C {w * .35:.1f} {h / 2 - 1:.1f}, {w * .7:.1f} {h / 2 + 3:.1f}, {w - 2:.1f} {h / 2 - 1:.1f}"
    el = path(eid, d, x, y, w, h + 4, color, h, draw=draw, opacity=opacity, **extra)
    el["paths"][0]["linecap"] = "butt"
    return el


def arrow(eid, pts, color, sw=4.5, draw=None, head=22, **extra):
    """手绘箭头：一条三次曲线 + 箭头两撇。pts：起点、两个控制点、终点（站点区域内坐标）；元素框按笔画范围自动算"""
    import math
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts
    a = math.atan2(y3 - y2, x3 - x2)
    h1 = (x3 - head * math.cos(a - 0.45), y3 - head * math.sin(a - 0.45))
    h2 = (x3 - head * math.cos(a + 0.45), y3 - head * math.sin(a + 0.45))
    allp = [*pts, h1, h2]
    bx, by = min(q[0] for q in allp) - 12, min(q[1] for q in allp) - 12
    bw, bh = max(q[0] for q in allp) + 12 - bx, max(q[1] for q in allp) + 12 - by
    f = lambda q: f"{q[0] - bx:.1f} {q[1] - by:.1f}"  # noqa: E731
    d = f"M{f(pts[0])} C {f(pts[1])}, {f(pts[2])}, {f(pts[3])} M{f(h1)} L{f(pts[3])} L{f(h2)}"
    return path(eid, d, bx, by, bw, bh, color, sw, draw=draw, **extra)


def tag_box(eid, label, x, y, bg, fg, size=15, **extra):
    """实心小栏标（TOP STORY）：底色是方向的强调色"""
    w = tw(label, "marker", size) * 1.1 + 16
    return {"type": "group", "id": eid, "x": round(x, 2), "y": round(y, 2), "width": round(w, 2), "height": round(size * 1.5, 2), "background": bg, **extra,
            "children": [text(None, label, 8, size * 0.18, "marker", size, fg, lh=1.0, style={"whiteSpace": "nowrap"})]}


def keys_at(event, *pairs, ease="cubic"):
    """以事件为零点的绝对关键帧：[(秒, 值), …] → {"keys": [{"t": "事件+秒", …}]}"""
    out = []
    for i, (t, v) in enumerate(pairs):
        k = {"t": f"{event}+{t}" if t else event, "v": v}
        if i:
            k["ease"] = ease
        out.append(k)
    return {"keys": out}


def R(sid, x, y):
    return sb.at(sid, x, y)


def bundle(eid, parts, boxes, pad=16, **extra):
    """几个元素合成一组：出场、擦出挂在组上，组里的元素不再各自动（画面事件只算一次）。boxes 是各元素的（x, y, w, h），用来定组框"""
    x0 = min(b[0] for b in boxes) - pad
    y0 = min(b[1] for b in boxes) - pad
    x1 = max(b[0] + b[2] for b in boxes) + pad
    y1 = max(b[1] + b[3] for b in boxes) + pad
    kids = []
    for el in parts:
        el = copy.deepcopy(el)
        el["x"] = round(el["x"] - x0, 2)
        el["y"] = round(el["y"] - y0, 2)
        kids.append(el)
    return {"type": "group", "id": eid, "x": round(x0, 2), "y": round(y0, 2), "width": round(x1 - x0, 2), "height": round(y1 - y0, 2), **extra, "children": kids}


def box(el, h=None):
    return (el["x"], el["y"], el["width"], h if h is not None else el["height"])


def walk_all(els):
    for e in els:
        yield e
        if e.get("type") == "group":
            yield from walk_all(e.get("children", []))


def recolor(el, color):
    for p in el.get("paths", []):
        p["stroke"] = color
    return el


# ================================================================ A 开场页（01：0 秒）
def station_A(d):
    s = STY[d]
    pc = INFO[f"{d}-page-crop"]
    # 开场页右缘不过画布 960：下一镜（C 站，取景左缘 960）里一点都不露（规范 K1），顺带解决上一版留给主编的「3.65 秒左边缘露半页」
    # B2（样片 v5）：页宽 744 → 660，右缘仍在 954，左缘往右收 84。P22 结尾镜头停在（1040, 1150）× 1.3，取景左缘 302；
    # 744 宽时第一张卡左缘在 267，停稳就裁掉左框和字，放大 1.25 倍裁得更多（v4 独立检查返修第 1 条）。660 宽时卡框左缘约 341，放大后约 319
    # B2（样片 v6，主编 v5 意见第 3 条）：页宽 660 → 760、上沿 506 → 427.5，数值在样片路线脚本的 A_PAGE（结尾镜头和小炸站位按它算）
    PW, AY, ROT = {"a": (770, 518, -0.8), "b": (744, 506, -2.0), "b2": (sb.A_PAGE["PW"], sb.A_PAGE["AY"], sb.A_PAGE["ROT"])}[d]
    AX = 954 - PW
    K = PW / pc["size"][0]
    PH = pc["size"][1] * K
    AWX, AWY = pc["window"]["x"], pc["window"]["y"]

    def a_canvas(cx, cy):
        return AX + (AWX + 2 * cx) * K, AY + (AWY + 2 * cy) * K

    rx, ry = sb.REGIONS["A"][:2]
    pivot_reg = (AX + PW / 2 - rx, AY + PH / 2 - ry)
    page = {"type": "group", "id": "A-generic", "x": AX - rx, "y": AY - ry, "width": PW, "height": round(PH, 2), "rotate": ROT,
            "style": {"transformOrigin": "50% 50%"}, "children": paper("A-generic-print", f"{d}-page-crop", 0, 0, PW)}
    els = []
    if d != "a":
        # 衬底（B 黑卡纸、B2 牛皮纸）：比网页大一圈、往左下错开、歪得更多，白边把深色网页和衬底隔开
        kb = KIT[d]["back-page"]
        f = PW / 744                     # 衬底跟网页一起缩（B 仍是 1，数据逐字不变）
        bk = [v * f for v in INFO[kb]["display"]]
        ox, oy = (66, 22) if f == 1 else (round(66 * f, 2), round(22 * f, 2))
        els += [{"type": "group", "id": "A-backing", "x": AX - ox - rx, "y": AY + oy - ry, "width": bk[0], "height": bk[1], "rotate": -4.2,
                 "style": {"transformOrigin": "50% 50%"}, "children": paper(None, kb, 0, 0, bk[0] * 0.98)}]
    els.append(page)
    # 关键词（这一刻的口播「So that page already fails the first check.」），落在 fails 一词上写出，镜头离开后收起（P22 回到这页时不再出现）
    # v8：B2 结尾一镜改成整页入画（上沿提到 A_TOP 424）后，压在页上沿的这张纸条会露下半截，跟前景铅笔以外的开场物件一样，
    # 镜头去报纸那一路（P20:walk）就收起；B 照旧不收（取景在 P22 结尾以上）
    key_show = [{"from": "P17:fails", "to": "P20:walk"}] if d == "b2" else [{"from": "P17:fails"}]
    if d == "a":
        kx, ky, ks = AX + 6, 416, 84
        els += [text("A-key", "fails the first check", *R("A", kx, ky), "hand", ks, s["ink"], lh=1.0, at="P17:fails", show=key_show,
                     wipe=sb.keys((0, 0), (0.55, 1), ease="linear"), style={"whiteSpace": "nowrap"}),
                underline("A-key-mark", *R("A", kx, ky + ks * 1.0), tw("fails", "hand", ks), s["accent"], sw=6,
                          at="P17:fails", show=key_show, draw=sb.keys((0.45, 0), (0.8, 1)))]
    else:
        st = INFO[KIT[d]["strip-wide"]]["display"]
        ks = 58
        sx0 = 26
        ky = AY - 96 if d == "b2" else 410   # 纸条压在页的上沿（v6 起 B2 跟着页走）
        els.append({"type": "group", "id": "A-key", "x": AX - 40 - rx, "y": ky - ry, "width": st[0], "height": st[1], "rotate": -3.5, "z": 6,
                    "at": "P17:fails", "show": key_show, "scale": sb.keys((0, 1.12), (0.22, 0.97), (0.36, 1.0)),
                    "style": {"transformOrigin": "50% 50%"}, "children": [
                        *paper(None, KIT[d]["strip-wide"], 0, 0, st[0]),
                        highlight(None, sx0 - 6, 26, tw("fails", "marker", ks) + 12, 46, s["accent"]),
                        text(None, "fails the first check", sx0, 16, "marker", ks, s["ink"], lh=1.0, style={"whiteSpace": "nowrap"}),
                        jb.tape("kraft", -30, 36, 92, -62, z=2), jb.tape("cream", st[0] - 60, 30, 92, 58, z=2)]})
    # 前景物件：只在开场这一镜停住时出现（镜头 P18:now 起离开）
    first = [{"to": "P20:walk"}]
    if d == "a":
        els += prop("A-fg-pencil", "fg-pencil", *R("A", *cv("01", 205, 860)), 560, -21, show=first)
    else:
        # B2 的铅笔常驻（P22 回到开场页时还在桌上），不另起退场事件；B 照旧在镜头离开后收起
        # v6：B2 的页放大、结尾三卡居中后，铅笔挪到页的左下外侧：开场一镜在左下角（胶带左端 x 460 以左），结尾在左下、笔尖停在页底边外
        # v8：结尾一镜上沿提到 424、页往下移约 52 像素后，笔杆末端压进两行字幕胶带的左上角（check_tape 63.22–66.65 秒不过，
        # x 496–590 最深约 30 像素）。B2 的铅笔往左上各挪 30（画面约 37 像素），离胶带上沿约 15 像素；开场一镜里也是离胶带更远
        pen = (10, 1120, -15) if d == "b2" else (*cv("01", 190, 905), -14)
        els += prop("A-fg-pencil", KIT[d]["pencil"], *R("A", *pen[:2]), 560, pen[2], **({} if d == "b2" else {"show": first}))
        # v8：B2 结尾整页入画（上沿 A_TOP 424）后，夹在页上沿的长尾夹上半截（约 58 像素）落在画外，黑色半个夹子挂在上框很扎眼；
        # 夹子中心就在页上沿，整个收进来要再提约 70 像素，页底就压进字幕。改成和关键词纸条一起，镜头去报纸那一路（P20:walk）收起，
        # 开头和开场一镜照旧有
        els += prop("A-fg-clip", KIT[d]["clip"], *R("A", AX + PW * 0.80, AY - 6), 96, 2, **({"show": [{"to": "P20:walk"}]} if d == "b2" else {}))
        els.append(img("A-star", asset(KIT[d]["star"]), *R("A", AX - 52, AY + PH - 30), 64, rotate=-12, z=5))

    # P22（A′）用的尺寸线、三张卡的圈框、来电卡放大层：同手帐版的算法，换成新开场页的位置
    old = {e["id"]: e for e in sb.A}
    cards = [a_canvas(x, y) + a_canvas(x + w, y + h) for x, y, w, h in pc["cards"]]
    L, T, R_, B = cards[0][0] - 4, cards[0][1] - 5, cards[2][2] + 4, cards[0][3] + 5
    # 分镜：等大虚线、三个框都是珊瑚色（B2 v4 误用中黑，深色网页上看不出，v4 独立检查返修第 6 条）
    mark_c = {"a": s["accent"], "b": s["ink"], "b2": s.get("mark")}[d]
    guide = jb.guide
    if d == "b2":
        # 页脚示意角标「Illustration · recreated from a public test」在内容 y 615–633（连底框到约 637）、右对齐。下尺寸线挪到角标下面的页边上
        # （内容 y 654），两端竖线从 ± 12 缩到 ± 6，连线宽的一半算进去，右端竖线上沿离角标底框还有约 6 像素（v4 独立检查返修第 1 条）
        B = a_canvas(0, 654)[1] - 4

        def guide(x1, x2, y, t=6):
            return f"M{x1:.1f} {y - t:.1f} L{x1:.1f} {y + t:.1f} {sb.dashed(x1, y, x2, y)} M{x2:.1f} {y - t:.1f} L{x2:.1f} {y + t:.1f}"
    els.append(recolor(jb.rotated(sb.canvas_path("A", "A-guide", [(guide(L, R_, T - 4), {"draw": sb.draw(0, 0.6)}), (guide(L, R_, B + 4), {"draw": sb.draw(0, 0.6)})],
                                                at=old["A-guide"]["at"], show=old["A-guide"]["show"]), ROT, pivot_reg), mark_c))
    for k, seed in enumerate((221, 222, 223)):
        x1, y1, x2, y2 = cards[k]
        rid = f"A-card{k + 1}-ring"
        if d == "b2" and k == 0:
            continue                     # v7：来电卡的框放进下面的卡层（a_card1_mark），念到 the phone call 时落下
        # B2：卡片下缘和示意角标之间只有约 4 像素，放不下 5 宽的线，框底边收到卡片下缘以内 3，不碰角标
        yb = y2 - 3 if d == "b2" else y2 + 3
        # v7：B2 另两张卡的框 5 → 3.5，让来电卡的框（5，卡层放大 1.25 后画面上约 6.3）明显更重，又都在规范 T6 的 3～5 里
        extra_p = {"draw": sb.draw(0, 0.5), **({"strokeWidth": A_RING_W} if d == "b2" else {})}
        els.append(recolor(jb.rotated(sb.canvas_path("A", rid, [(sb.hand_rect(x1 - 3, y1 - 3, x2 + 3, yb, seed), extra_p)],
                                                    at=old[rid]["at"], show=old[rid]["show"]), ROT, pivot_reg), mark_c))
    crop = INFO[f"{d}-page-card1"]["crop"]
    oc = jb.old_card1
    card1 = img("A-card1", asset(f"{d}-page-card1"), crop[0] * K, crop[1] * K, (crop[2] - crop[0]) * K,
                at=oc["at"], scale=oc["scale"], style={"transformOrigin": f"{A1_ORIGIN * 100:.0f}% 50%" if d == "b2" else "50% 50%"})
    extra = a_card1_mark(cards, crop, K, AX, AY, mark_c, s) if d == "b2" else ([], [])
    els.append({"type": "group", "id": "A-card1-wrap", "x": page["x"], "y": page["y"], "width": PW, "height": round(PH, 2), "rotate": ROT,
                "style": {"transformOrigin": "50% 50%"}, "children": [*extra[0], card1, *extra[1]]})
    return els


# 样片 v7（v6 独立复检第 1 条，协调者定的指法）：小炸照分镜站在卡排右端、顺着这一排往左指；念到「the phone call」（P22:phone#2）时，
# 来电卡的珊瑚框在这一刻落下，比另两个框重：线宽 5（另两个 3.5，都守规范 T6 的 3～5；框跟着卡层放大 1.25，画面上约 6.3 对 4.4），
# 同一刻起再手画一圈强调（4.5）；另两张卡（连同它们的框）略压暗。
# 分镜原来把来电卡的框放在 B18「A phone call」（P22:phone），协调者准许挪到 the phone call（分镜同步改了，见制作记录）。
# 框和强调圈放在来电卡这一层、和卡同一个缩放（P22:best 放大 1.25，P22:same#2+0.06 缩回）：卡放大时框在卡外圈，不被卡盖住；
# 小炸一盖，卡带着框缩回原位。
# 压暗：两块中黑填色画在框这个元素里（路径各自的不透明度），不另起元素——观感检查按元素数画面事件，另起两层会让密度超过 36 个/分钟。
# 它们跟着框一起放大 1.25，所以位置、大小先按 1.25 倒算回去，落到第 2、3 张卡上正好盖住（四周各多 4）。小炸一盖（P22:same#2+0.06）
# 时 0.1 秒淡回，卡缩回才走了约 6%，压暗块跟着挪不到 2 像素；分镜对照把这次变化并进来电卡「缩小」那一下
A1_AT = "P22:phone#2"
A1_SCALE = {"keys": [{"t": "P22:best", "v": 1}, {"t": "P22:best+0.5", "v": 1.25, "ease": "cubic"},
                     {"t": "P22:same#2+0.06", "v": 1.25}, {"t": "P22:same#2+0.46", "v": 1, "ease": "cubic"}]}
A1_S = 1.25     # 框落下时（P22:phone#2）来电卡层的缩放
A1_W, A_RING_W = 5, 3.5   # 来电卡框线宽、另两张卡框线宽（v7 第一版是 8 对 5，8 超出规范 T6）
A1_DIM = 0.3    # 压暗不透明度（中黑）：卡面灰度在 80 上下，一压暗就掉到 70 以下、算进深色面积（0.25 和 0.36 差不到 0.2 个百分点），取 0.3，卡字仍清楚
# v7：放大以卡宽 85% 处为轴（v6 是正中）：往左长、右边只多出约 8 像素（画布），加上框也不压第二张卡的 “Checks every 30 seconds”
#     （v7 第一版按正中放大、框在卡外 26 像素，292.4 秒压掉了 “Ch” 和 “se”）；框和强调圈也收紧到卡边，右边不往外扩
A1_ORIGIN = 0.85


def a_card1_mark(cards, crop, K, AX, AY, color, s):
    """来电卡的重框（框 + 强调圈 + 另两张卡的压暗），一个路径元素，放在来电卡上面"""
    cx0, cy0 = (crop[0] + A1_ORIGIN * (crop[2] - crop[0])) * K, (crop[1] + crop[3]) / 2 * K   # 来电卡层的缩放中心（页内坐标）
    x1, y1, x2, y2 = (v - o for v, o in zip(cards[0], (AX, AY, AX, AY)))
    pad = 30
    lx, ly, w, h = x1 - pad, y1 - pad, x2 - x1 + 2 * pad, y2 - y1 + 2 * pad
    ox, oy = cx0 - lx, cy0 - ly                       # 缩放中心（元素内坐标）
    box = sb.hand_rect(pad - 7, pad - 7, w - pad + 2, h - pad + 7, 221)
    loop = sb.hand_rect(pad - 16, pad - 15, w - pad + 1, h - pad + 14, 231)
    dim_op = {"keys": [{"t": 0, "v": 0}, {"t": 0.3, "v": A1_DIM, "ease": "cubic"},
                       {"t": "P22:same#2+0.06", "v": A1_DIM}, {"t": "P22:same#2+0.16", "v": 0, "ease": "cubic"}]}
    dims = []
    for k in (1, 2):
        a1, b1, a2, b2_ = (v - o for v, o in zip(cards[k], (AX + lx + 4, AY + ly + 4, AX + lx - 4, AY + ly - 4)))
        qx1, qy1, qx2, qy2 = ox + (a1 - ox) / A1_S, oy + (b1 - oy) / A1_S, ox + (a2 - ox) / A1_S, oy + (b2_ - oy) / A1_S
        dims.append({"d": f"M{qx1:.1f} {qy1:.1f}H{qx2:.1f}V{qy2:.1f}H{qx1:.1f}Z", "stroke": s["ink"], "strokeWidth": 0.5, "fill": s["ink"],
                     "opacity": copy.deepcopy(dim_op)})
    ring = {"type": "path", "id": "A-card1-ring", "x": round(lx, 2), "y": round(ly, 2), "width": round(w, 2), "height": round(h, 2),
            "viewBox": f"0 0 {w:.2f} {h:.2f}", "at": A1_AT, "show": [{"from": 0}], "scale": A1_SCALE,
            "style": {"transformOrigin": f"{ox:.1f}px {oy:.1f}px"},
            "paths": [*dims,
                      {"d": box, "stroke": color, "strokeWidth": A1_W, "linecap": "round", "linejoin": "round", "draw": sb.draw(0, 0.45)},
                      {"d": loop, "stroke": color, "strokeWidth": 4.5, "linecap": "round", "linejoin": "round",
                       "draw": {"keys": [{"t": 0, "v": 0}, {"t": 0.7, "v": 1, "ease": "cubic"}]}}]}
    return [], [ring]


# ================================================================ C 检查清单（02：235.6 秒，第 2 条拍大之后）
# 小炸上衣的橙：动作库角色「Z」的 shirt（channels/raychui/zig/engine/canvas/kids.py 的 CLAUDE = (217, 119, 87)），
# 库里渲好的帧（如 point:right 第 0 帧）上衣像素同为 (217, 119, 87)。和 B2 的珊瑚色记号 mark 正好同值
ZIG_ORANGE = "#D97757"
C_PENCIL = (2555, 700, 340, 176)  # B2 清单一镜的铅笔：中心（画布，右移前）、长、转角，见 station_C
NX, NW, NH = 1500, 252, 116
NY = {1: 470, 2: 604, 3: 738, 4: 872}
TEXTS = {1: "Does what it looks like", 2: "One clear hero", 3: "Nothing without a job", 4: "Made for these people"}
ROTS = {"a": {1: -1.2, 2: 0.8, 3: -0.6, 4: 1.0}, "b": {1: -2.6, 2: 1.8, 3: -1.6, 4: 2.4}, "b2": {1: -2.6, 2: 1.8, 3: -1.6, 4: 2.4}}
HERO = {"a": 2.3, "b": 2.5, "b2": 2.5}   # 分镜 1.3 倍；这里放大到 2.3 / 2.5 倍、改成以右缘为轴往左长（不改时间）


def note(d, n, **extra):
    s = STY[d]
    hero = n == 2
    kids = []
    if d == "a":
        kids += paper(None, "a-card", 0, 0, NW)
        ts = 26 if hero else 22
        kids += [text(None, str(n), 18, 14, "hand", ts, s["accent"] if hero else s["ink"], lh=1.0),
                 text(None, TEXTS[n], 44, 14 if not hero else 40, "hand", ts, s["ink"], width=196, lh=1.15)]
        if hero:  # 拍大的同时一笔朱红下划线（P18:matters，和放大同一刻，不另起节拍）
            kids.append(underline("C-l2-mark", 44, 40 + ts * 1.2, tw(TEXTS[2], "hand", ts), s["accent"], sw=3.5,
                                  draw=keys_at("P18:matters", (0.15, 0), (0.5, 1))))
            kids += prop("C-l2-clip", "fg-clip", 104, 2, 58, -4)
    else:
        st = INFO[KIT[d]["strip"]]["display"]
        kids += paper(None, KIT[d]["strip"], -8, -2, st[0])
        ts = 25 if hero else 19
        if hero and d == "b2":
            # 荧光笔做成换图（空 → 画满，6 格，matters 后 0.15–0.45 秒），算在便签「长大」这一次变化里（分镜对照不多出事件）
            steps = [{"t": 0, "v": asset("b2-hero-hl-0")}] + [{"t": f"P18:matters+{0.15 + 0.06 * (k - 1):.2f}", "v": asset(f"b2-hero-hl-{k}")} for k in range(1, 7)]
            kids.append({"type": "image", "id": "C-l2-mark", "src": {"steps": steps}, "x": 42, "y": 44, "width": round(INFO["b2-hero-hl-0"]["display"][0], 2)})
        elif hero:
            kids.append(highlight("C-l2-mark", 42, 44, tw(TEXTS[2], "marker", ts) + 8, 26, s["accent"], draw=keys_at("P18:matters", (0.15, 0), (0.45, 1))))
        kids += [text(None, str(n), 14, 8, "marker", 34, s["ink"], lh=1.0),
                 text(None, TEXTS[n], 46, 14 if not hero else 42, "marker", ts, s["ink"], width=200, lh=1.12)]
        kids.append(jb.tape("cream" if n % 2 else "kraft", 90 + 20 * (n % 3), -12, 76, -8 + 5 * n, z=2))
        if hero:
            kids += prop("C-l2-clip", "fg-paperclip", 238, -4, 30, 8)
    return {"type": "group", "x": R("C", NX, NY[n])[0], "y": R("C", NX, NY[n])[1], "width": NW, "height": NH, "rotate": ROTS[d][n], "children": kids, **extra}


def station_C(d):
    s = STY[d]
    rest_old = jb.by_id(sb.C, "C-l-rest")
    rest = {k: v for k, v in rest_old.items() if k != "children"}
    olds = {ch["id"]: ch for ch in rest_old["children"]}
    notes = []
    for n in (1, 3, 4):
        o = olds[f"C-l-rest-{n}"]
        notes.append(note(d, n, id=f"C-l-rest-{n}"))
    kids = []
    if d != "a":  # 衬底（B 黑卡纸、B2 牛皮纸），跟清单一起在 P22 滑出
        bk = INFO[KIT[d]["back-list"]]["display"]
        kids.append({"type": "group", "id": "C-l-rest-board", "x": R("C", 1476, 446)[0], "y": R("C", 1476, 446)[1], "width": bk[0], "height": bk[1],
                     "rotate": -1.2, "style": {"transformOrigin": "50% 50%"}, "children": [
                         *paper(None, KIT[d]["back-list"], 0, 0, bk[0] * 0.88),
                         img("C-l-rest-board-star", asset(KIT[d]["star"]), -20, 500, 58, rotate=14, z=6)]})
    rest["children"] = kids + notes
    rest["translateX"] = jb.SLIDE
    # 分镜：其余三条在 P18:most 缩到 0.75、淡到 0.55。手帐版挂在每张便签上（三个事件），这里挂在整列上，同一时刻同样的值，算一个动作
    rest["scale"] = copy.deepcopy(olds["C-l-rest-1"]["scale"])
    rest["opacity"] = copy.deepcopy(olds["C-l-rest-1"]["opacity"])
    rest["style"] = {**rest.get("style", {}), "transformOrigin": "0% 50%"}
    l2_old = jb.by_id(sb.C, "C-l2")
    l2 = note(d, 2, id="C-l2", at=l2_old["at"], scale=sb.keys((0, 1), (0.5, HERO[d])), style={"transformOrigin": "100% 50%"})
    if d == "b2":
        # 样片 v7（v6 独立复检第 3 项“右上角还露着半张纸条”）：放大的第 2 条留在原处，片尾整页取景时露在右上角。
        # 套一层和其余便签同时、同距离往右滑的外层（id 归到 C-l-rest，分镜对照算同一次移位），移出片尾取景
        l2 = {"type": "group", "id": "C-l-rest-l2", "x": 0, "y": 0, "translateX": copy.deepcopy(rest["translateX"]), "children": [l2]}
    els = [rest, l2]
    # 前景物件：只在 C 站这一镜停住时出现
    if d == "a":  # 画布（2427, 448）：② 压右上角、③ 压左上角；① 取景（右缘 2062）、④ 和 P22（上缘 1050 / 735 且右缘 1778）都看不到
        els += prop("C-fg-pencil", "fg-pencil", *R("C", 2427, 448), 560, 168)
    elif d == "b2":
        # 样片 v6（主编 v5 意见第 2 条）：铅笔原先横在两个方块底边（画布 y 975），23.87 秒压着方块、抢眼。挪到方块右上方：
        # 笔尖朝左，从清单这一镜的右缘伸进来（画面约 x 1710–1920、y 372），在 Contrast 卡右下、方块（大方块放大后上沿约 456）右上，都不碰。
        # 缩短到 340，报纸前一段停镜（FCE）里停在报纸左缘外、小炸头顶上方，报纸那一镜里横在左缘、THE BIGGEST 纸条下面。
        # 一直在纸上（不加出场窗口：分镜对照和观感检查都会算成多出的画面事件）。它在主体第一镜（F0）右缘外，开头这页正好占着那块纸，
        # 开头只冻结 F0 里的主体元素（write_open），所以开头和第一镜都不多一支铅笔
        cx, cy, ln, rot = C_PENCIL
        els += prop("C-fg-pencil", KIT[d]["pencil"], *R("C", cx, cy), ln, rot)
    else:
        els += prop("C-fg-pencil", KIT[d]["pencil"], *R("C", 2368, 975), 560, 176)
    # 原则板（书封、作者名、Contrast、两个方块、秒表）照手帐版，这一刻还没出场
    rest_new = [copy.deepcopy(e) for e in jb.C_NEW if e.get("id") not in ("C-l-rest", "C-l2")]
    # 画布底座的路径在 draw=0 时，圆头笔帽仍露一个点（手帐版 02 画面右上那个红点）；这里给还没画的圈加出场窗口绕开，底座本身没改
    for e in walk_all(rest_new):
        if e.get("id") == "williams-contrast-ring":
            e["show"] = [{"from": "P19:core"}]
        if d == "b2":  # B2 不用藏青墨（规范 T3）：秒表表盘换成中黑；书封、作者名卡是实物示意，保留原色
            # 样片 v6（主编 v5 意见第 2 条）：两个方块从中黑换成小炸上衣的橙 ZIG_ORANGE
            if e.get("background") == "navy":
                e["background"] = ZIG_ORANGE if e.get("id", "").startswith("C-square-") else s["ink"]
            for p in e.get("paths", []):
                if p.get("stroke") == "navy":
                    p["stroke"] = s["ink"]
            if e.get("font", {}).get("color") == "navy":
                e["font"]["color"] = s["ink"]
    els += rest_new
    return els


# ================================================================ E 报纸（03：260.0 秒，小炸走过报纸）
NEWS_X, NEWS_Y = 2790, 424       # 竖版小报 540×620：左缘离小炸在原则板一镜的站位（2680）100，下缘不进 AI 功能区一镜（取景上沿 1050）
HEAD_LOCAL = (20, 100)


def station_E(d):
    s = STY[d]
    old_sheet = jb.by_id(sb.E, "news-sheet")
    old_head = jb.by_id(sb.E, "news-headline")
    old_small = jb.by_id(old_sheet["children"], "news-small")
    nx, ny = R("E", NEWS_X, NEWS_Y)
    kids = []
    if d == "b":
        bk = INFO["b-black-news"]["display"]
        kids.append({"type": "group", "x": -22, "y": -34, "width": bk[0], "height": bk[1], "rotate": -2.5, "children": paper(None, "b-black-news", 0, 0, bk[0] * 0.92)})
    # B2 不垫衬底（上一版报纸也没有），第二叠报纸往左下多错开一点，露出叠压
    bx, by, brot = (-40, 34, -4.0) if d == "b2" else (-12, -16, -2.2)
    kids.append({"type": "group", "id": "news-back", "x": bx, "y": by, "rotate": brot, "children": paper(None, f"{d}-news-tab-back", 0, 0, 480)})
    kids += paper("news-sheet-base", f"{d}-news-tab", 0, 0, 540)
    small = {**old_small, "src": asset(f"{d}-news-small"), "x": 20, "y": 512, "width": 500}
    kids.append(small)
    hx, hy = HEAD_LOCAL
    if d == "b":  # 头条三行底下的荧光笔，跟头条同一刻擦出
        rows = [(hx - 6, hy + 30 + 64 * i + 12, lw + 12) for i, lw in enumerate((262, 476, 318))]
        x0, y0 = rows[0][0], rows[0][1]
        W, H = max(r[2] for r in rows), rows[-1][1] - y0 + 48
        paths = []
        for i, (rx_, ry_, rw) in enumerate(rows):
            yy = ry_ - y0 + 24
            paths.append({"d": f"M2 {yy + 2:.1f} C {rw * .35:.1f} {yy - 1:.1f}, {rw * .7:.1f} {yy + 3:.1f}, {rw - 2:.1f} {yy - 1:.1f}", "stroke": s["accent"], "strokeWidth": 44,
                          "linecap": "butt", "linejoin": "round", "opacity": 0.85, "draw": keys_at("P20:top", (0.1 + 0.15 * i, 0), (0.3 + 0.15 * i, 1))})
        kids.append({"type": "path", "id": "news-headline-hl", "x": x0, "y": y0, "width": W, "height": H, "viewBox": f"0 0 {W} {H}", "paths": paths})
    head = {**old_head, "src": asset(f"{d}-news-head"), "x": hx, "y": hy, "width": 500}
    head.pop("id")
    if d == "b2":   # 上一版报纸的红栏标；头条底下一道珊瑚色波浪线（上一版的画法），跟头条一起擦出
        tag = tag_box("news-headline-tag", "TOP STORY", hx, hy - 8, s["tag"], s["tag_fg"])
        wave = "M4 9 Q 30 2 56 9 T 108 9 T 160 9 T 212 9 T 264 9 T 316 8"
        extra = [path(None, wave, hx, hy + 210, 330, 18, s["mark"], 5)]
    else:
        tag = tag_box("news-headline-tag", "TOP STORY", hx, hy - 8, s["accent"], "#FFFFFF" if d == "a" else s["ink"])
        extra = []
    kids.append({"type": "group", "id": "news-headline", "x": 0, "y": 0, "width": 540, "height": 620,
                 "at": old_head["at"], "show": old_head["show"], "wipe": old_head["wipe"], "children": [
                     tag, {k: v for k, v in head.items() if k not in ("at", "show", "wipe", "scale", "style")}, *extra]})
    # 头条变大（P20:hero）挂在组上：组框就是整张报纸，以上沿中点为轴
    kids[-1]["scale"] = old_head["scale"]
    kids[-1]["style"] = {"transformOrigin": f"{hx + 250}px {hy}px"}
    if d == "b":
        kids += [jb.tape("kraft", 30, -18, 110, -9, z=4), jb.tape("cream", 410, -16, 104, 7, z=4),
                 img("news-star", asset("b-star"), 486, 560, 66, rotate=10, z=5)]
        kids += prop("news-clip", "fg-clip", 120, -24, 92, -3)
    elif d == "b2":  # 胶带、杯底咖啡渍、珊瑚色星星照上一版报纸；长尾夹换成中黑
        kids += [jb.tape("kraft", 30, -18, 110, -9, z=4), jb.tape("cream", 410, -16, 104, 7, z=4),
                 img("news-coffee", f"{jb.NEW}/coffee-stain.png", 118, 470, 120, opacity=0.8, rotate=34),
                 {"type": "path", "id": "news-star", "x": 470, "y": 22, "width": 36, "height": 36, "viewBox": "0 0 34 34",
                  "paths": [{"d": jb.STAR, "stroke": s["mark"], "strokeWidth": 3, "linecap": "round", "linejoin": "round"}]}]
        kids += prop("news-clip", KIT[d]["clip"], 120, -24, 92, -3)
    news = {**{k: v for k, v in old_sheet.items() if k != "children"}, "x": nx, "y": ny, "width": 540, "height": 620,
            "rotate": 0.8 if d == "a" else -1.2, "style": {"transformOrigin": "50% 50%"}, "children": kids}
    els = [news]
    # 视线虚线：从小炸眼睛连到新头条第二行字底
    sb.HEADLINE = (NEWS_X + hx + 240, NEWS_Y + hy + 30 + 128)
    old_eye = jb.by_id(sb.E, "eye-line")
    els.append(recolor(sb.canvas_path("E", "eye-line", sb.eye_paths(), at=old_eye["at"], show=old_eye["show"], opacity=old_eye["opacity"]),
                       s["accent"] if d == "a" else s.get("mark", s["ink"])))
    # 关键词 the biggest（稿件「The top story is always the biggest」），和头条同一刻写出来
    kx, ky = cv("03", 1236, 54)
    wipe = keys_at("P20:top", (0.2, 0), (0.9, 1))
    if d == "a":
        ks = cz("03", 108)
        kw = tw("the biggest", "hand", ks)
        t_el = text(None, "the biggest", *R("E", kx, ky), "hand", ks, s["ink"], lh=1.0, style={"whiteSpace": "nowrap"})
        a_el = arrow(None, [R("E", 3410, 552), R("E", 3392, 600), R("E", 3360, 624), R("E", 3302, 638)], s["accent"], sw=5)
        els.append(bundle("news-headline-key", [t_el, a_el], [(t_el["x"], t_el["y"], kw, ks * 1.35), box(a_el)],
                          at="P20:top", show=[{"from": 0}], wipe=sb.keys((0.2, 0), (1.0, 1), ease="linear")))
    elif d == "b2":
        # 样片 v5：纸条原先在报纸右边（画布 x 3365 起），念 biggest（257.56）时镜头还停在（2560, 840）× 1.16，取景右缘 3388，
        # 纸条要等 258.2 镜头往右移才进画，31.95 秒（全片 259.5）才读全（v4 独立检查返修第 3 条）。改贴到报纸左上的空处：
        # 画布 x 2395–2755、y 404–568，两段停镜（右缘 3388；左缘 2370）和中间的平移都整条在画内，头条擦出（256.22）后 0.2–1.0 秒写出，
        # 念 biggest 前就能读。两行（THE / BIGGEST），写法同 E-guides-note；箭头从纸条右下指到头条左缘，
        # 终点停在头条放大 1.15 倍后的左缘（约 2773）外面；线宽 6 → 4.5（规范 T6：珊瑚线 3–5，返修第 5 条）
        sw_, ks = 360, 62
        sh_ = INFO[KIT[d]["strip-brief"]]["display"][1] * sw_ / INFO[KIT[d]["strip-brief"]]["display"][0]
        sx, sy = R("E", 2395, 404)
        strip = {"type": "group", "x": sx, "y": sy, "width": sw_, "height": round(sh_, 2), "rotate": -3.0, "style": {"transformOrigin": "50% 50%"},
                 "children": [*paper(None, KIT[d]["strip-brief"], 0, 0, sw_),
                              highlight(None, 22, 104, tw("biggest", "marker", ks) + 14, 44, s["accent"]),
                              text(None, "the\nbiggest", 30, 16, "marker", ks, s["ink"], lh=1.06, style={"whiteSpace": "pre-line"}),
                              jb.tape("kraft", -26, 30, 84, -66, z=2)]}
        a_el = arrow(None, [R("E", 2700, 576), R("E", 2712, 600), R("E", 2734, 612), R("E", 2764, 612)], s["mark"], sw=4.5)
        els.append(bundle("news-headline-key", [strip, a_el], [box(strip), box(a_el)], pad=40,
                          at="P20:top", show=[{"from": 0}], wipe=sb.keys((0.2, 0), (1.0, 1), ease="linear")))
    else:
        st = INFO[KIT[d]["strip-key"]]["display"]
        ks = 76
        strip = ({"type": "group", "x": R("E", kx - 20, ky - 10)[0], "y": R("E", kx - 20, ky - 10)[1], "width": st[0], "height": st[1],
                    "rotate": 3.0, "style": {"transformOrigin": "50% 50%"},
                    "children": [*paper(None, KIT[d]["strip-key"], 0, 0, st[0]),
                                 highlight(None, 22, 50, tw("the biggest", "marker", ks) + 16, 58, s["accent"]),
                                 text(None, "the biggest", 30, 28, "marker", ks, s["ink"], lh=1.0, style={"whiteSpace": "nowrap"}),
                                 jb.tape("kraft", -26, 40, 84, -70, z=2)]})
        a_el = arrow(None, [R("E", 3420, 580), R("E", 3400, 620), R("E", 3364, 640), R("E", 3304, 648)], s.get("mark", s["ink"]), sw=6)
        els.append(bundle("news-headline-key", [strip, a_el], [box(strip), box(a_el)], pad=40,
                          at="P20:top", show=[{"from": 0}], wipe=sb.keys((0.2, 0), (1.0, 1), ease="linear")))
    # 前景物件：只在小炸走过报纸这一段出现（P20:walk 起，下一拍 P20:it 前收）
    # 前景物件：C 站那支常驻铅笔（A 在左上角、B 在左下角露出一段），这里不再另放
    return els


# ================================================================ E′ AI 功能区（04：271.0 秒，三张一样大的卡）
EX, EY = 1795, 1080              # 印纸左上；右缘 2470（小炸指过来的手在 2492），左缘在 P22 结尾取景（右缘 1778）外
SE = 675 / 720                   # 印纸贴着三张卡裁，卡宽 200 × 0.9375 = 187.5（手帐版 172）


def station_EAI(d):
    s = STY[d]
    ep = INFO[f"{d}-eprint"]
    PWD, PHD = ep["display"][0] * SE, ep["display"][1] * SE
    M = 70                                                   # 组框比印纸四周大 70：胶带、夹子在框里，擦出时不被裁掉
    gx, gy = R("E-ai", EX - M, EY - M)
    kids = []
    if d != "a":
        bk = INFO[KIT[d]["back-eprint"]]["display"]
        # 往右上错开：下方那条尺寸线（墨色）落在白纸上，不落在黑卡纸上；左缘不过 1780（P22 结尾取景右缘 1778）
        kids.append({"type": "group", "x": M + 20, "y": M - 24, "width": bk[0], "height": bk[1], "rotate": 1.2, "children": paper(None, KIT[d]["back-eprint"], 0, 0, PWD + 8)})
    kids += paper("E-frame-print", f"{d}-eprint", M, M, PWD)
    cy0 = ep["cards_y"]
    for k, cx in enumerate(ep["cards_x"], 1):
        o = jb.by_id(sb.EAI, f"E-card{k}")
        kids.append({**o, "src": asset(f"{d}-ecard{k}"), "x": round(M + (cx - 14) * SE, 2), "y": round(M + (cy0 - 14) * SE, 2), "width": round(228 * SE, 2)})
    for k, cx in enumerate(ep["cards_x"], 1):
        o = jb.by_id(sb.EAI, f"E-title{k}")
        kids.append({**o, "x": round(M + (cx + 10) * SE, 2), "y": round(M + (cy0 + 15) * SE, 2), "width": round(180 * SE, 2)})
    if d != "a":
        kids += [jb.tape("kraft", M - 30, M - 10, 104, -38, z=4), jb.tape("cream", M + PWD - 80, M - 14, 104, 34, z=4),
                 img("E-frame-star", asset(KIT[d]["star"]), M + PWD - 34, M + PHD * 0.40, 62, rotate=-10, z=5)]
        kids += prop("E-frame-clip", KIT[d]["clip"], M + 70, M - 10, 92, -6, z=6)
    old = jb.by_id(sb.EAI, "E-frame")
    frame = {"type": "group", "id": "E-frame", "x": gx, "y": gy, "width": round(PWD + 2 * M, 2), "height": round(PHD + 2 * M, 2),
             "at": old["at"], "show": old["show"], "wipe": old["wipe"], "rotate": -0.6 if d == "a" else 0.8, "style": {"transformOrigin": "50% 50%"},
             "children": kids}
    els = [frame]
    # 卡上的记号（等大虚线、图标圈、等号、视线、问号）：样片按卡在（1800, 1150）、宽 200 画的，整体等比缩到新卡上
    ox, oy = EX + ep["cards_x"][0] * SE, EY + cy0 * SE
    rx, ry = sb.REGIONS["E-ai"][:2]
    # 分镜：等大虚线、图标圈、等号、视线、问号都是珊瑚色（B2 v4 误用中黑，v4 独立检查返修第 6 条）。
    # B2 的等大虚线不再加粗到 6：珊瑚线规范 T6 为 3–5，用原来的 5
    mark_c = {"a": s["accent"], "b": s["ink"], "b2": s.get("mark")}[d]
    for e in sb.EAI:
        if e.get("type") != "path":
            continue
        e = recolor(copy.deepcopy(e), mark_c)
        if e["id"] == "E-guides" and d == "b":
            for p in e["paths"]:
                p["strokeWidth"] = 6
        e["scale"] = SE
        e["style"] = {"transformOrigin": f"{1800 - rx}px {1150 - ry}px"}
        e["x"] = round(e["x"] + ox - 1800, 2)
        e["y"] = round(e["y"] + oy - 1150, 2)
        els.append(e)
    # 关键词 all the same size（稿件「Three cards, all the same size」），和尺寸线同一刻写出（P21:same）
    kx, ky = cv("04", 1296, 40)
    if d == "a":
        ks = cz("04", 96)
        t_el = text(None, "all the\nsame size", *R("E-ai", kx, ky), "hand", ks, s["ink"], lh=1.02, style={"whiteSpace": "pre-line"})
        a_el = arrow(None, [R("E-ai", 2524, 1120), R("E-ai", 2500, 1124), R("E-ai", 2474, 1132), R("E-ai", 2446, 1158)], s["accent"], sw=4.5)
        kw = max(tw("all the", "hand", ks), tw("same size", "hand", ks))
        els.append(bundle("E-guides-note", [t_el, a_el], [(t_el["x"], t_el["y"], kw, ks * 2.4), box(a_el)],
                          at="P21:same", show=[{"from": 0}], wipe=sb.keys((0, 0), (0.6, 1), ease="linear")))
        els += prop("E-fg-ruler", "fg-ruler", *R("E-ai", *cv("04", 560, 812)), cz("04", 1080), -1.5)
    else:
        st = INFO[KIT[d]["strip-brief"]]["display"]
        ks = 62
        els.append({"type": "group", "id": "E-guides-note", "x": R("E-ai", kx - 10, ky - 4)[0], "y": R("E-ai", kx - 10, ky - 4)[1], "width": st[0], "height": st[1],
                    "rotate": -3.0, "at": "P21:same", "show": [{"from": 0}], "wipe": sb.keys((0, 0), (0.6, 1), ease="linear"), "style": {"transformOrigin": "50% 50%"},
                    "children": [*paper(None, KIT[d]["strip-brief"], 0, 0, st[0]),
                                 highlight(None, 22, 118, tw("same size", "marker", ks) + 14, 50, s["accent"]),
                                 text(None, "all the\nsame size", 30, 24, "marker", ks, s["ink"], lh=1.12, style={"whiteSpace": "pre-line"}),
                                 jb.tape("cream", st[0] - 70, -8, 96, 24, z=2)]})
        if d == "b2":
            # 样片 v4：横在左下的长尺在三行字幕和镜头移动时会压进字幕胶带（check_tape 报 3 段），改成一把短尺平放在网页左下：
            # 04 静帧坐标 x 84–420、y 640–670。躲开三处：字幕区（规范 D5，含 283 秒往开场页平移时字幕的路径）、
            # 原则板和报纸停住时的取景（画布 y ≤ 1306）、P22 结尾开场页停住时的取景（画布 y ≤ 1565）（规范 K1）
            els += prop("E-fg-ruler", "fg-ruler", *R("E-ai", *cv("04", 252, 655)), cz("04", 336), -2.0)
        else:
            els += prop("E-fg-ruler", "fg-ruler", *R("E-ai", *cv("04", 560, 814)), cz("04", 1080), -2.0)
    return els


# ================================================================ 开头 3 秒（单独一个站点 O）
BRIEF = "A website monitor for solo engineers: if your site fails two checks in a row, it calls your phone."
O_OFF = 200                      # 方向 A、B：开头站点离画布左上角 200（前景秒表伸出取景左缘，仍要在画布内）
ZIG_OPEN = (O_OFF + 1724, O_OFF + 884)
ZIG_WALK = 320                   # 方向 B：开头小炸从右缘外走进来的距离
# 样片 v6（主编 v5 意见第 1 条）：B2 开头和主体一镜到底。开头这页摆在主体第一页（开场页那一镜 F0）正右边一屏宽（同一张纸、同一高度），
# 镜头先停在开头这页，最后约 0.48 秒（2.95 秒起，到第 206 帧止）沿纸面往左平移一屏，落到 F0；主体第 0 帧（231.0 秒）接着从 F0 开始，
# 不切、不淡。平移经过的主体内容按 231.0 秒那一刻的样子冻结摆进开头数据（freeze），和主体同一张画布、同一块纸纹。
B2_F0 = (sb.F0[0] + sb.DX, sb.F0[1])          # 主体第一镜的镜头中心（右移后的画布坐标）
# 样片 v7（v6 独立复检第 3 条）：v6 开头这页紧挨 F0 右边一屏，两张深色网页（F0 的开场页右缘约 1360、开头 Nightowl 左缘约 3066）
# 只隔 1700，比一屏 1920 窄，平移到第 192 帧时左右各露一条深页（规范 T2）。开头这页再往右挪 280（隔约 1980）：
# 右边的 Nightowl 先出右缘，左边的开场页才从左缘进来，中间几帧两张深页都不在画里
B2_GAP = 280
B2_OCAM = (B2_F0[0] + 1920 + B2_GAP, B2_F0[1])  # 开头这页的镜头中心：F0 右边一屏再加 B2_GAP
B2_OREG = (B2_OCAM[0] - 960, B2_OCAM[1] - 540, 1920, 1080)
# 样片 v7（v6 独立复检第 2 条）：v6 起点的脚点只在开头取景右缘外 4 像素（镜头中心 3220、右缘 4180，起点 4184），身体左半边
# 第 0 帧起就露在右缘（v5 修过的又回来了）。v7 脚点起在右缘外 124（镜头中心 3500、右缘 4460，起点 4584），整个人在画外；
# 1.95 秒起步，走 280、0.7 秒（400 像素/秒），站定在右缘内 156（4304）。成片第 0–129 帧右侧进场区 0 像素，第 130 帧（2.17 秒）才进画
# 样片 v8：起点、站位、距离不变，起步和站定各提前（见 OPEN_T 的 v8 说明），好让托腮问号赶在平移前冒出来
B2_ZIG_OPEN = (B2_OREG[0] + 1764, B2_OREG[1] + 884)
B2_ZIG_WALK = 280
# 平移的起止帧（2.883 秒 → 3.433 秒，开头最后一帧）。v7 平移距离 1920 → 2200，多 4 帧，峰值速度和 v6 一样约 100 像素/帧
B2_PAN = (173, 206)


def station_open(d):
    s = STY[d]
    els = []
    if d == "a":
        # 一个主角：AI 两分钟交出的整页（单色墨印）；冲突：左边小小一张需求卡 → 右边一整页成品；问题：哪里露了馅
        pg = INFO["a-page-nightwatch"]
        PW = 742
        PH = pg["display"][1] * PW / pg["display"][0]
        els.append({"type": "group", "id": "O-page", "x": 758, "y": 64, "width": PW, "height": round(PH, 2), "rotate": 1.2, "style": {"transformOrigin": "50% 50%"},
                    "children": paper(None, "a-page-nightwatch", 0, 0, PW)})
        ks = 108
        els += [text("O-q1", "So what", 78, 52, "hand", ks, s["ink"], lh=1.0, style={"whiteSpace": "nowrap"}),
                text("O-q2", "gives it away?", 78, 52 + ks * 1.05, "hand", ks, s["ink"], lh=1.0, style={"whiteSpace": "nowrap"}),
                underline("O-q-mark", 84, 52 + ks * 2.1, tw("gives it away", "hand", ks), s["accent"], sw=7)]
        bw, bh = INFO["a-card-brief"]["display"]
        els.append({"type": "group", "id": "O-brief", "x": 96, "y": 384, "width": bw, "height": bh, "rotate": -3, "style": {"transformOrigin": "50% 50%"},
                    "children": [*paper(None, "a-card-brief", 0, 0, bw), text(None, BRIEF, 26, 22, "hand", 25, s["ink"], width=bw - 48, lh=1.18)]})
        els += [arrow("O-arrow", [(530, 500), (590, 470), (650, 480), (726, 510)], s["ink"], sw=3.5),
                text("O-arrow-note", "under two minutes", 520, 436, "hand", 26, s["soft"], lh=1.0, rotate=-4, style={"whiteSpace": "nowrap"})]
        els += prop("O-fg-stopwatch", "fg-stopwatch", 118, 868, 300, -16)
    elif d == "b2":
        els += station_open_b2(s)
    else:
        # 一个主角：同一张页换了三个名字还照样成立（稿件「Nightwatch becomes PingPal, then Nightowl」）；问题压在左上
        bk = INFO["b-black-open"]["display"]
        els.append({"type": "group", "id": "O-backing", "x": 700, "y": 36, "width": bk[0], "height": bk[1], "rotate": 2.2, "children": paper(None, "b-black-open", 0, 0, bk[0] * 0.92)})
        pages = [("nightwatch", 728, 70, 548, -7.5), ("pingpal", 930, 104, 548, 5.5), ("nightowl", 806, 188, 590, -1.0)]
        for name, x, y, w, rot in pages:
            pg = INFO[f"b-page-{name}"]
            h = pg["display"][1] * w / pg["display"][0]
            els.append({"type": "group", "id": f"O-page-{name}", "x": x, "y": y, "width": w, "height": round(h, 2), "rotate": rot, "style": {"transformOrigin": "50% 50%"},
                        "children": paper(None, f"b-page-{name}", 0, 0, w)})
        # 名字条：前两个划掉，最后一个上荧光笔
        for i, (name, x, y, rot, strike) in enumerate((("Nightwatch", 712, 44, -8, True), ("PingPal", 1236, 70, 6, True), ("Nightowl", 1040, 790, -3, False))):
            w = tw(name, "marker", 40) + 40
            kids = [*paper(None, "b-strip", 0, 0, w)]
            if not strike:
                kids.append(highlight(None, 14, 22, w - 28, 38, s["accent"]))
            kids.append(text(None, {"text": name, "strike": 1} if strike else name, 20, 18, "marker", 40, s["ink"], lh=1.0, style={"whiteSpace": "nowrap"}))
            els.append({"type": "group", "id": f"O-name{i + 1}", "x": x, "y": y, "width": round(w, 2), "height": 84, "rotate": rot, "z": 6, "style": {"transformOrigin": "50% 50%"},
                        "children": kids})
        ks = 100
        els += [highlight("O-q-mark", 66, 60 + ks * 1.12 * 2 + 18, tw("away?", "marker", ks) + 20, 70, s["accent"], opacity=0.9),
                text("O-q", "So what\ngives it\naway?", 74, 52, "marker", ks, s["ink"], lh=1.12, style={"whiteSpace": "pre-line"})]
        bw, bh = INFO["b-strip-brief"]["display"]
        els.append({"type": "group", "id": "O-brief", "x": 70, "y": 418, "width": bw, "height": bh, "rotate": 3.5, "style": {"transformOrigin": "50% 50%"},
                    "children": [*paper(None, "b-strip-brief", 0, 0, bw), text(None, BRIEF, 26, 26, "marker", 21, s["ink"], width=bw - 50, lh=1.2),
                                 jb.tape("kraft", bw - 74, -10, 96, 30, z=2)]})
        els += prop("O-brief-clip", "fg-paperclip", 420, 408, 34, 8)
        sw = "M60 14 L60 4 M48 2 L72 2 M60 22 a42 42 0 1 1 -0.1 0 M60 64 L60 36 M60 64 L82 76"
        els += [path("O-watch", sw, 470, 650, 130, 120, s["ink"], 4),
                text("O-watch-note", "under two minutes", 340, 778, "marker", 24, s["ink"], lh=1.0, rotate=-3, style={"whiteSpace": "nowrap"}),
                img("O-star1", asset("b-star"), 1500, 120, 70, rotate=12, z=7), img("O-star2", asset("b-star"), 640, 720, 58, rotate=-14, z=7)]
        els += prop("O-fg-pencil", "fg-pencil", 1690, 70, 560, 158)
        els += prop("O-fg-clip", "fg-clip", 1150, 196, 96, 3)
    return els


# 开头出场（全片秒数，开头这段 = 样片 0–3.45 秒）。顺序：问题大字落下 → 网页（牛皮纸、两张淡复印件、主角页） → 荧光笔（珊瑚色划名字、
# NIGHTOWL、AWAY? 压轴） → 小炸走进来。样片 v5：v4 里小炸 1.36 秒起步、第 92 帧（1.53 秒）就在右缘露出，早于两道荧光笔（1.60、1.85 秒起）
# （v4 独立检查返修第 2 条）。改成两道荧光笔提前、1.95 秒前都画完，小炸 1.90 秒才从右缘外起步（起步后约 0.17 秒才露出第一像素，
# 首次可见约 2.07 秒，以成片逐帧为准），2.70 秒站到静帧的位置开始托腮；之后只有星星贴纸轻转、小炸托腮问号浮动
# 样片 v6：小炸 1.95 秒（两道荧光笔都画完）从右缘起步、走 200 像素，2.45 秒站定托腮（约 0.3 秒后冒问号），2.95 秒镜头开始往左平移
# 样片 v7：起点挪到右缘外 124（v6 只在右缘外 4，第 0 帧起右缘就露半个人），1.95 秒起步、2.65 秒站定托腮，2.883 秒镜头开始平移
# 样片 v8（v7 独立复检第 2 条）：v7 托腮 2.65 秒才开始，问号要再过 0.3 秒（2.95 秒）才冒，那时镜头已开始平移（2.883 秒），
# 问号一次都没在画里出现。平移时刻不动（动了平移变快），改成：两道划线和两道荧光笔各提前约 0.1 秒，1.81 秒都画完；
# 小炸 1.68 秒在画外起步（同样 280 像素，约 406 像素/秒，没超走路上限 420），约 1.87 秒（第 112 帧）才露第一像素，
# 2.37 秒站定托腮，2.67 秒冒问号，到平移开始已托腮 0.51 秒（v6 是 0.50 秒，问号看得见）
OPEN_T = {"q": 0.00, "backing": 0.30, "nightwatch": 0.45, "pingpal": 0.60, "nightowl": 0.75, "pencil": 0.95, "name1": 1.00, "brief": 1.05,
          "fg-clip": 1.05, "name2": 1.08, "watch": 1.15, "name3": 1.16, "star1": 1.20, "brief-clip": 1.25, "note": 1.30, "star2": 1.30,
          "strike1": 1.25, "strike2": 1.35, "nightowl-hl": 1.45, "q-mark": 1.56, "zig": 1.68, "zig-in": 2.37, "end": 3.45}


def ks(*pairs, ease="cubic"):
    """绝对时间关键帧：[(秒, 值), …] → {"keys": [{"t": "=秒", …}]}"""
    return {"keys": [{"t": f"={t:.2f}", "v": v, **({"ease": ease} if i else {})} for i, (t, v) in enumerate(pairs)]}


def fade_in(t, dur=0.08):
    return ks((t, 0), (t + dur, 1))


def drop(t, dy=-70, dur=0.38):
    """落下：从上方掉下、略过头 5 像素再回位"""
    return {"translateY": ks((t, dy), (t + dur * 0.75, 5), (t + dur, 0)), "opacity": fade_in(t, 0.1)}


def slap(t, s0=1.06, dur=0.22):
    """拍下：略大一点直接压到 1"""
    return {"scale": ks((t, s0), (t + dur, 1)), "opacity": fade_in(t, 0.06)}


def lay(t, dy=-36, dur=0.25):
    """叠上：从上方一点滑下、微微缩回 1"""
    return {"translateY": ks((t, dy), (t + dur, 0)), "scale": ks((t, 1.03), (t + dur, 1)), "opacity": fade_in(t)}


def land(t):
    """主角页落下：1.10 倍压下来，先超出 3%（0.97）再回到 1"""
    return {"scale": ks((t, 1.10), (t + 0.25, 0.97), (t + 0.40, 1)), "opacity": fade_in(t)}


def pop(t, s0=1.18, dur=0.2):
    return {"scale": ks((t, s0), (t + dur, 1)), "opacity": fade_in(t, 0.06)}


def slide(t, dx=0, dy=0, dur=0.3):
    out = {"opacity": fade_in(t)}
    if dx:
        out["translateX"] = ks((t, dx), (t + dur, 0))
    if dy:
        out["translateY"] = ks((t, dy), (t + dur, 0))
    return out


def draw(t, dur):
    return ks((t, 0), (t + dur, 1))


def station_open_b2(s):
    """B2 开头 3 秒：构图同 B（同一张页换三个名字），但只有主角 Nightowl 是深色印；换掉的两张印成淡复印件退到后面，
    黑卡纸换成牛皮纸，名字条用新闻纸、珊瑚色笔划掉；画面里的黑只剩主角网页、问题大字和中黑小物件。
    样片 v4 起开头接进样片，按 OPEN_T 依次出场（只用底座已有的位移、缩放、透明度、描线、擦出）"""
    k = KIT["b2"]
    T = OPEN_T
    els = []
    bk = INFO[k["back-open"]]["display"]
    els.append({"type": "group", "id": "O-backing", "x": 716, "y": 50, "width": bk[0], "height": bk[1], "rotate": 2.2,
                "children": paper(None, k["back-open"], 0, 0, bk[0] * 0.88), **slap(T["backing"])})
    pages = [("nightwatch", "b2-page-nightwatch-faded", 728, 70, 548, -7.5), ("pingpal", "b2-page-pingpal-faded", 930, 104, 548, 5.5),
             ("nightowl", "b2-page-nightowl", 806, 188, 590, -1.0)]
    for name, src, x, y, w, rot in pages:
        pg = INFO[src]
        h = pg["display"][1] * w / pg["display"][0]
        els.append({"type": "group", "id": f"O-page-{name}", "x": x, "y": y, "width": w, "height": round(h, 2), "rotate": rot, "style": {"transformOrigin": "50% 50%"},
                    "children": paper(None, src, 0, 0, w), **(land(T[name]) if name == "nightowl" else lay(T[name]))})
    # 名字条：前两个用珊瑚色笔划掉，最后一个上荧光笔（条先贴上，笔后画）
    for i, (name, x, y, rot, strike) in enumerate((("Nightwatch", 712, 44, -8, True), ("PingPal", 1236, 70, 6, True), ("Nightowl", 1040, 790, -3, False))):
        w = tw(name, "marker", 40) + 40
        kids = [*paper(None, k["strip-name"], 0, 0, w)]
        if not strike:
            kids.append(highlight(None, 14, 22, w - 28, 38, s["accent"], draw=draw(T["nightowl-hl"], 0.3)))
        kids.append(text(None, name, 20, 18, "marker", 40, s["ink"], lh=1.0, style={"whiteSpace": "nowrap"}))
        if strike:
            kids.append(path(None, f"M4 16 C {w * .3:.1f} 10, {w * .6:.1f} 20, {w - 34:.1f} 8", 14, 24, w - 28, 26, s["mark"], 4,
                             draw=draw(T[f"strike{i + 1}"], 0.2)))
        # 样片 v5：名字条要看得见固定物（规范 T8，v4 独立检查返修第 4 条）。一段胶带斜压住纸条一角，跟纸条一起弹出；
        # 两张划掉的压右上角（避开左起的字和划线起笔；底下是牛皮纸衬底，用奶油色胶带才分得出），Nightowl 压左上角（底下是浅底纸，用牛皮色）
        kids.append(jb.tape("kraft", -24, -14, 76, -36, z=2) if i == 2 else jb.tape("cream", w - 52, -14, 76, 36 if i == 0 else 30, z=2))
        els.append({"type": "group", "id": f"O-name{i + 1}", "x": x, "y": y, "width": round(w, 2), "height": 84, "rotate": rot, "z": 6, "style": {"transformOrigin": "50% 50%"},
                    "children": kids, **pop(T[f"name{i + 1}"], 1.15)})
    qs = 100
    els += [highlight("O-q-mark", 66, 60 + qs * 1.12 * 2 + 18, tw("away?", "marker", qs) + 20, 70, s["accent"], opacity=0.9, draw=draw(T["q-mark"], 0.25)),
            text("O-q", "So what\ngives it\naway?", 74, 52, "marker", qs, s["ink"], lh=1.12, style={"whiteSpace": "pre-line"}, **drop(T["q"]))]
    bw, bh = INFO[k["strip-brief"]]["display"]
    els.append({"type": "group", "id": "O-brief", "x": 70, "y": 418, "width": bw, "height": bh, "rotate": 3.5, "style": {"transformOrigin": "50% 50%"},
                "children": [*paper(None, k["strip-brief"], 0, 0, bw), text(None, BRIEF, 26, 26, "marker", 21, s["ink"], width=bw - 50, lh=1.2),
                             jb.tape("kraft", bw - 74, -10, 96, 30, z=2)], **slide(T["brief"], dx=-80)})
    els += prop("O-brief-clip", "fg-paperclip", 420, 408, 34, 8, **pop(T["brief-clip"], 1.3))
    sw = "M60 14 L60 4 M48 2 L72 2 M60 22 a42 42 0 1 1 -0.1 0 M60 64 L60 36 M60 64 L82 76"
    spin = lambda base: {"value": base, "wave": {"fn": "sin", "freq": 0.5, "amp": 4, "from": f"={T['zig-in']:.2f}", "to": f"={T['end']:.2f}"}}
    els += [path("O-watch", sw, 470, 650, 130, 120, s["mark"], 4.5, draw=draw(T["watch"], 0.3)),
            text("O-watch-note", "under two minutes", 340, 778, "marker", 24, s["ink"], lh=1.0, rotate=-3, style={"whiteSpace": "nowrap"},
                 wipe=ks((T["note"], 0), (T["note"] + 0.25, 1), ease="linear")),
            img("O-star1", asset(k["star"]), 1500, 120, 70, rotate=spin(12), z=7, **pop(T["star1"], 1.3)),
            img("O-star2", asset(k["star"]), 640, 720, 58, rotate=spin(-14), z=7, **pop(T["star2"], 1.3))]
    els += prop("O-fg-pencil", k["pencil"], 1690, 70, 560, 158, **slide(T["pencil"], dx=90, dy=-60, dur=0.35))
    els += prop("O-fg-clip", k["clip"], 1150, 196, 96, 3, **pop(T["fg-clip"], 1.2))
    return els


# ================================================================ 组装、编译、渲染
def station(sid, elements, region=None, title=None):
    x, y, w, h = region or sb.REGIONS[sid]
    return {"id": sid, "title": title or sb.TITLES[sid], "region": {"x": x, "y": y, "width": w, "height": h}, "elements": elements}


def write_sources(d):
    out = ART / d
    src = out / "source"
    src.mkdir(parents=True, exist_ok=True)
    layout = copy.deepcopy(sb.LAYOUT)
    layout["stations"] = [station("A", station_A(d)), station("C", station_C(d)), station("E", station_E(d)), station("E-ai", station_EAI(d))]
    sb.world(layout)   # v6：整体右移、AI 功能区左移（样片路线脚本的 DX、DX_EAI）
    (src / "layout.src.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1) + "\n")
    shutil.copyfile(SAMPLE / "source" / "route.src.json", src / "route.src.json")
    link(src / "script.txt", "../../../../source/script.txt")


def write_open(d):
    """开头 3 秒：同一张纸、同样的字幕，只换路线。方向 A、B 是一段停住的镜头、小炸原地思考；
    B2（v6）先停在开头这页、最后平移到主体第一镜，要在主体编译好（ART/b2/data）之后写"""
    o = ART / f"{d}-open" / "source"
    o.mkdir(parents=True, exist_ok=True)
    lo = copy.deepcopy(sb.LAYOUT)
    route = json.loads((SAMPLE / "source" / "route.src.json").read_text())
    if d != "b2":
        lo["stations"] = [station("O", station_open(d), region=(O_OFF, O_OFF, 1920, 1080), title="开头 3 秒")]
        route["camera"] = {"segments": [{"kind": "hold", "id": "c00", "drift": [[0, O_OFF + 960, O_OFF + 540, 1.0], [1, O_OFF + 960, O_OFF + 540, 1.0]]}]}
        route["zig"]["path"] = [{"id": "k00", "t": "=0", "x": ZIG_OPEN[0], "y": ZIG_OPEN[1]}]
        route["zig"]["actions"] = [{"id": "a00", "action": "think", "facing": "left", "start": "=0", "end": "=8"}]
    else:
        main = json.loads((ART / d / "data" / "layout.json").read_text())
        lo["canvas"] = copy.deepcopy(main["canvas"])
        # v7：开头这页右挪 B2_GAP 后，小炸起点（x 4584）超出主体画布右边（4560）。只给开头这份数据把画布往右加宽，
        # 纸纹从左上角平铺，和主体重合的部分逐像素一样
        lo["canvas"]["width"] = max(lo["canvas"]["width"], B2_OREG[0] + B2_OREG[2] + 200)
        t0 = 231.0                                   # 主体第 0 帧
        # 只冻结落点那一镜（F0）里的主体元素：起点在 F0 右缘以右的不要。F0 右边那一屏纸在开头是开头这页（和 C 站同一块纸，
        # 两边从不同时入画），主体在那里的东西（如 C 站铅笔）不进开头
        f0_right = B2_F0[0] + 960
        in_f0 = lambda st, e: not isinstance(e.get("x"), (int, float)) or st["region"]["x"] + e["x"] < f0_right  # noqa: E731
        frozen = [{**{k: v for k, v in st.items() if k != "elements"},
                   "elements": [e for e in (freeze(el, t0) for el in st["elements"]) if e and in_f0(st, e)]}
                  for st in main["stations"]]
        lo["stations"] = [station("O", station_open(d), region=B2_OREG, title="开头 3 秒"), *frozen]
        cam, zig_main, f_tp = b2_pan(route)
        route["camera"] = {"segments": cam}
        z0, z1 = f"={OPEN_T['zig']:.2f}", f"={OPEN_T['zig-in']:.2f}"
        zx, zy = B2_ZIG_OPEN
        # 小炸：两道荧光笔画完后从取景右缘外 200 像素走进来，站定托腮；平移时先跟着这页出右缘，等主体那边的小炸也还在左缘外的一帧换到
        # 主体第 0 帧的站位（两边都在画外，看不到换位），接着照主体开头的样子朝左讲话，随平移从左缘进画
        route["zig"]["path"] = [{"id": "k00", "t": "=0", "x": zx + B2_ZIG_WALK, "y": zy},
                                {"id": "k01", "t": z0, "x": zx + B2_ZIG_WALK, "y": zy},
                                {"id": "k02", "t": z1, "x": zx, "y": zy, "ease": "linear"},
                                {"id": "k03", "t": f"={(f_tp - 1) / 60:.4f}", "x": zx, "y": zy},
                                {"id": "k04", "t": f"={f_tp / 60:.4f}", "x": zig_main[0], "y": zig_main[1], "ease": "linear"}]
        route["zig"]["actions"] = [{"id": "a00", "action": "think", "facing": "left", "start": "=0"},
                                   {"id": "a01", "action": "walk", "facing": "left", "start": "@k01"},
                                   {"id": "a02", "action": "think", "facing": "left", "start": "@k02"},
                                   {"id": "a03", "action": "talk", "facing": "left", "start": "@k04", "end": "=8"}]
    if d == "b":
        # 小炸最后出场：两道荧光笔画完后，从取景右缘外 ZIG_WALK（320）像素走进来（走路上限 420 像素/秒，这里 400），2.70 秒站到静帧的位置开始托腮
        z0, z1 = "=1.90", "=2.70"
        route["zig"]["path"] = [{"id": "k00", "t": "=0", "x": ZIG_OPEN[0] + ZIG_WALK, "y": ZIG_OPEN[1]},
                                {"id": "k01", "t": z0, "x": ZIG_OPEN[0] + ZIG_WALK, "y": ZIG_OPEN[1]},
                                {"id": "k02", "t": z1, "x": ZIG_OPEN[0], "y": ZIG_OPEN[1], "ease": "linear"}]
        route["zig"]["actions"] = [{"id": "a00", "action": "think", "facing": "left", "start": "=0"},
                                   {"id": "a01", "action": "walk", "facing": "left", "start": "@k01"},
                                   {"id": "a02", "action": "think", "facing": "left", "start": "@k02", "end": "=8"}]
    route["sfx"] = []
    (o / "layout.src.json").write_text(json.dumps(lo, ensure_ascii=False, indent=1) + "\n")
    (o / "route.src.json").write_text(json.dumps(route, ensure_ascii=False, indent=1) + "\n")
    link(o / "script.txt", "../../../../source/script.txt")


def b2_pan(route):
    """B2 开头的镜头：停在开头这页 → 第 B2_PAN 帧之间逐帧采样、缓入缓出往左平移一屏 → 停在主体第一镜（F0）。
    返回（镜头分段, 主体第 0 帧小炸脚点, 换位的那一帧）：换位帧是开头这页的小炸已出右缘、主体那边的小炸还在左缘外的第一帧"""
    f0, f1 = B2_PAN
    (ox, oy), (fx, fy) = B2_OCAM, B2_F0
    ease = lambda u: u * u * (3 - 2 * u)  # noqa: E731  # 两头速度为 0、中段峰值 1.5 倍平均速度（三次缓入缓出要 3 倍，一帧跳近 200 像素）
    xs = {f: ox + (fx - ox) * ease((f - f0) / (f1 - f0)) for f in range(f0, f1 + 1)}
    samples = [[round((f - f0) / 60, 5), round(xs[f], 2), oy, 1.0] + (["linear"] if f > f0 else []) for f in range(f0, f1 + 1)]
    cam = [{"kind": "hold", "id": "c00", "drift": [[0, ox, oy, 1.0], [1, ox, oy, 1.0]]},
           {"kind": "move", "id": "c01", "start": f"={f0 / 60:.5f}", "samples": samples},
           {"kind": "hold", "id": "c02", "drift": [[0, fx, fy, 1.0], [1, fx, fy, 1.0]]}]
    k0 = route["zig"]["path"][0]
    zig_main = (k0["x"], k0["y"])
    for f in range(f0, f1 + 1):
        left = xs[f] - 960
        if B2_ZIG_OPEN[0] - 104 - left > 1920 and zig_main[0] + 116 - left < 0:
            return cam, zig_main, f
    raise SystemExit("开头平移：找不到两边小炸都在画外的帧，换位会被看见")


FREEZE_TRACKS = ("x", "y", "opacity", "wipe", "scale", "rotate", "translateX", "translateY", "background", "src")


def _ease(p, kind):
    if kind == "cubic":
        return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2
    return p


def _value(track, t):
    """编译后的轨道在 t 秒的值（只用到 keys、steps 两种）"""
    if not isinstance(track, dict):
        return track
    if "keys" in track:
        ks_ = track["keys"]
        if t <= ks_[0]["t"]:
            return ks_[0]["v"]
        for a, b in zip(ks_, ks_[1:]):
            if t <= b["t"]:
                if isinstance(a["v"], (int, float)) and isinstance(b["v"], (int, float)):
                    return a["v"] + _ease((t - a["t"]) / (b["t"] - a["t"]), b.get("ease")) * (b["v"] - a["v"])
                return a["v"]
        return ks_[-1]["v"]
    if "steps" in track:
        return next((st["v"] for st in reversed(track["steps"]) if st["t"] <= t), track["steps"][0]["v"])
    raise SystemExit(f"冻结：不认识的轨道 {sorted(track)}")


def freeze(el, t):
    """主体元素冻结成 t 秒那一刻的样子：看不见的去掉，动画轨道换成当时的值，出场窗口去掉"""
    el = copy.deepcopy(el)
    shows = el.pop("show", None)
    if shows and not any(w.get("from", 0) <= t < w.get("to", float("inf")) for w in shows):
        return None
    for key in FREEZE_TRACKS:
        if isinstance(el.get(key), dict):
            el[key] = _value(el[key], t)
    if any(isinstance(el.get(k), (int, float)) and el[k] <= 1e-9 for k in ("opacity", "wipe", "scale")):
        return None
    if el.get("paths") is not None:
        keep = []
        for p in el["paths"]:
            for key in ("draw", "opacity"):
                if isinstance(p.get(key), dict):
                    p[key] = _value(p[key], t)
            if p.get("draw", 1) > 1e-9 and p.get("opacity", 1) > 1e-9:
                keep.append(p)
        if not keep:
            return None
        el["paths"] = keep
    if "children" in el:
        el["children"] = [c for c in (freeze(ch, t) for ch in el["children"]) if c]
    return el


def link(p: Path, target: str):
    if p.is_symlink() or p.exists():
        p.unlink()
    p.symlink_to(target)


def npm(*args):
    r = subprocess.run(["npm", "run", "--silent", *args], cwd=STAGE, text=True)
    if r.returncode:
        raise SystemExit(r.returncode)


def compile_data(ep: Path, depth: str):
    data = ep / "data"
    words = data / "words.json"
    if words.is_symlink():
        words.unlink()
    npm("anchors", "--", "compile", "--episode", str(ep), "--words", str(EPISODE / "data/words.json"), "--out", str(data))
    words.unlink()
    words.symlink_to(f"{depth}/data/words.json")


def manifest(work: Path) -> Path:
    lines = [ln for p in (SAMPLE / "media.sha256", JOURNAL / "media.sha256", ART / "media.sha256") for ln in p.read_text().splitlines()
             if ln and not ln.endswith(".mp4") and "/stills/" not in ln and not ln.endswith(".html")]
    out = work / "assets.sha256"
    out.write_text("\n".join(lines) + "\n")
    return out


def tmp(prefix):
    root = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
    return Path(tempfile.mkdtemp(prefix=prefix, dir=root))


def render_one(data: Path, t: float, out_png: Path, man: Path, work: Path):
    f = round(t * 60)
    out = work / f"f{f}-{data.parent.name}"
    npm("render", "--", "--data", str(data), "--assets", str(MEDIA), "--manifest", str(man), "--frames", f"{f}-{f}", "--sequence", "--out", str(out))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(next(out.glob("*.png")), out_png)


def render(d):
    work = tmp(f"ep02-art-{d}-")
    stills = MEDIA / REL / "stills" / d
    try:
        man = manifest(work)
        for name, t in STILLS:
            render_one(ART / d / "data", t, stills / f"{name}.png", man, work)
            print(f"{d}/{name}: 全片 {t:.2f} 秒 → {stills / (name + '.png')}")
        render_one(ART / f"{d}-open" / "data", OPEN[1], stills / f"{OPEN[0]}.png", man, work)
        print(f"{d}/{OPEN[0]}: 全片 {OPEN[1]:.2f} 秒 → {stills / (OPEN[0] + '.png')}")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    rows = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(MEDIA)}" for p in sorted(stills.glob("*.png"))]
    man_path = ART / "media.sha256"
    keep = [ln for ln in man_path.read_text().splitlines() if ln and f"{REL}/stills/{d}/" not in ln]
    man_path.write_text("\n".join(keep + rows) + "\n")


def peek(d, times):
    """检查用：按全片秒数渲几帧到临时目录（不进大文件库），打印路径"""
    work = tmp(f"ep02-art-peek-{d}-")
    man = manifest(work)
    for t in times:
        data = ART / (f"{d}-open" if float(t) < 10 else d) / "data"
        p = work / f"{d}-{t}.png"
        render_one(data, float(t), p, man, work)
        print(f"{d} {t} 秒 → {p}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dirs = [a for a in args if a in STY] or list(STY)
    if "--peek" in sys.argv:
        times = sys.argv[sys.argv.index("--peek") + 1].split(",")
        for d in dirs:
            peek(d, times)
        return
    for d in dirs:
        write_sources(d)
        compile_data(ART / d, "../../../..")
        write_open(d)
        compile_data(ART / f"{d}-open", "../../../..")
        for ep in (ART / d, ART / f"{d}-open"):
            npm("validate", "--", "--data", str(ep / "data"), "--assets", str(MEDIA))
        if "--sample" in sys.argv and d == "b2":
            to_sample()
        if "--no-render" not in sys.argv:
            render(d)


def to_sample():
    """样片 v4 起用 B2：把 b2 的画面布局写进样片自己的 source/layout.src.json，编译出样片 data/。
    路线（镜头、小炸、音效、节拍）是样片 scripts/build.py 写的 source/route.src.json，这里不碰，所以时间一处不变"""
    src = SAMPLE / "source"
    shutil.copyfile(ART / "b2" / "source" / "layout.src.json", src / "layout.src.json")
    compile_data(SAMPLE, "../..")
    npm("validate", "--", "--data", str(SAMPLE / "data"), "--assets", str(MEDIA))


if __name__ == "__main__":
    main()
