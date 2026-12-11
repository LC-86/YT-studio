"""第二期样片 P18–P22 美术方向 B2「剪报拼贴」的素材，写进大文件库 art/assets-b2/，改写 art/media.sha256 里 assets-b2 那几行。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22/art
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I scripts/make_b2.py

B2 在 B「复印拼贴」上重新设计，主编的两条要求：
- 不用死黑：所有黑都用 A「编辑台」的中黑 #26231F（make_art.py 的 INK_A、build.py 里 A 的 ink）。
- 报纸回到上一版（手帐版）的配色：新闻纸底 #EFE9D8 + 颗粒 + 泛黄、红栏标、灰字块，只把字的黑换成中黑。
其余素材跟着报纸统一成一套：
- 网页、AI 功能区印在暖白纸上：v8 起保留网页自己的配色（T4 灰白双色印已废除），只加纸色、轻颗粒，暗部抬到中黑不出死黑。
- 只有主角网页是深色；开头 3 秒背后两张换掉名字的网页印成淡印（颜色仍在，降饱和、提亮），退到后面。
- B 的黑卡纸衬底换成牛皮纸，纸条换成新闻纸，长尾夹、铅笔、星星贴纸换成中黑。
底图 HTML、撕边、投影都沿用 make_art.py 和手帐版的画法，只改颜色。
"""

from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
ART = HERE.parent

spec = importlib.util.spec_from_file_location("make_art", HERE / "make_art.py")
ma = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ma)  # 只取它的底图画法和改色函数，不跑它的 main()
jm = ma.jm

from make07_lib import MEDIA, SCALE, sha256, work_root  # noqa: E402  (ma 已把路径加进 sys.path)

REL = ma.REL
OUT = MEDIA / REL / "assets-b2"

# ---------------------------------------------------------------- 一套颜色
INK = (38, 35, 31)            # 中黑 #26231F
INK_HEX = "#26231F"
PAPER = (245, 240, 228)       # 印网页的暖白纸（比新闻纸亮一档，深色网页印上去边框仍是白的）
FADED = (150, 144, 133)       # 淡复印件的「黑」：深色网页印出来是中灰，退到主角后面
KRAFT = "#D3B68A"             # 牛皮纸衬底


def print_b2(im: Image.Image, seed: int, ink=INK, paper=PAPER, grain=0.035) -> Image.Image:
    """彩色印样（v8 起，T4 灰白双色印已废除）：保留网页自己的配色，只做手帐纸感——
    每个通道乘暖白纸色、暗部抬到中黑（不出死黑，颜色略带纸的暖），再加轻颗粒、大块浓淡和零星墨粉点。
    ink=FADED 时是「退到后面」的淡印：颜色仍在，只降一点饱和度、往纸色提亮，绝不抽成灰。"""
    rng = np.random.default_rng(seed)
    a = np.asarray(im.convert("RGBA"), np.float32)
    rgb, alpha = a[..., :3] / 255, im.split()[-1]
    faded = tuple(ink) == tuple(FADED)
    lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2])[..., None]
    sat = 0.72 if faded else 0.97
    rgb = np.clip(lum + (rgb - lum) * sat, 0, 1)
    if faded:
        rgb = 0.22 + 0.78 * rgb
    h, w = rgb.shape[:2]
    blot = Image.fromarray((rng.random((h // 8 + 1, w // 8 + 1)) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)
    blot = (np.asarray(blot.filter(ImageFilter.GaussianBlur(24)), np.float32) / 255 - 0.5) * 0.06
    n = (rng.normal(0, grain * 0.8, (h, w)) + blot)[..., None]
    rgb = np.clip(rgb + n, 0, 1)
    sp = rng.random((h, w))
    ink_, paper_ = np.array(INK, np.float32), np.array(paper, np.float32)
    lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2])[..., None]
    out = rgb * paper_ + ink_ * (1 - lum) ** 3   # 白落在暖白纸上；只有暗部抬到中黑，饱和色（红黄绿三点）基本不变
    out[sp < 0.0004] = ink_                     # 零星墨粉点（中黑）
    o = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    o.putalpha(alpha)
    return o.filter(ImageFilter.GaussianBlur(0.45))


def inked(body: str) -> str:
    """报纸 HTML 里的黑（#1A1A1A、#111）换成中黑，其余颜色照手帐版"""
    return body.replace("#1A1A1A", INK_HEX).replace("#111", INK_HEX)


KRAFT_CSS = (f".kr{{position:absolute;inset:0;background:{KRAFT}}}.kr .grain{{position:absolute;inset:0;opacity:.6;mix-blend-mode:multiply}}"
             ".kr .fib{position:absolute;inset:0;opacity:.35;mix-blend-mode:multiply}")
KRAFT_GRAIN = ("<svg class='grain' width='100%' height='100%' xmlns='http://www.w3.org/2000/svg'><filter id='g'><feTurbulence type='fractalNoise' baseFrequency='.8' numOctaves='3' seed='{seed}'/>"
               "<feColorMatrix values='0 0 0 0 .50  0 0 0 0 .38  0 0 0 0 .22  0 0 0 .45 0'/></filter><rect width='100%' height='100%' filter='url(#g)'/></svg>"
               "<svg class='fib' width='100%' height='100%' xmlns='http://www.w3.org/2000/svg'><filter id='f'><feTurbulence type='fractalNoise' baseFrequency='.012 .35' numOctaves='2' seed='{seed}'/>"
               "<feColorMatrix values='0 0 0 0 .55  0 0 0 0 .42  0 0 0 0 .26  0 0 0 .5 0'/></filter><rect width='100%' height='100%' filter='url(#f)'/></svg>")


def newsprint_body(w, h, seed):
    """新闻纸纸条：和报纸同一张纸（手帐版 NEWS_CSS：#EFE9D8 + 颗粒 + 四周泛黄）"""
    return f"<div class='np'>{jm.GRAIN.format(seed=seed)}<div class='age'></div></div>"


def pencil_svg():
    """铅笔：杆子从 B 的亚光黑换成中黑（最暗处不低于 #26231F 太多）"""
    s = ma.pencil_svg()
    for a, b in (("#4A4743", "#5C5751"), ("#2A2826", "#3B3732"), ("#1C1B19", "#2E2B27"), ("#34312E", "#46423C"),
                 ("#151413", "#28251F"), ("#0C0B0A", "#211E1B"), ("#2E2D2B", "#3A3632")):
        s = s.replace(a, b)
    return s


def clip_svg():
    s = ma.clip_svg()
    for a, b in (("#3A3836", "#4C4843"), ("#1A1918", "#2F2C28"), ("#0E0D0C", "#26231F")):
        s = s.replace(a, b)
    return s


def star_svg():
    return ma.star_sticker_svg().replace("#1A1918", INK_HEX)


HERO_TEXT, HERO_SIZE, HERO_H = "One clear hero", 25, 26     # ② 主角便签上的字和荧光笔（同 build.py 的 note()）
HERO_STEPS = 6                                               # 荧光笔扫过分 6 格换图，第 0 张是空的


def hero_highlight_svg(frac: float) -> tuple[float, float, str]:
    """② 主角便签的荧光笔，画到 frac（0–1）。路径、粗细、透明度同 build.py 的 highlight()；用 stroke-dasharray 截出前一段"""
    from PIL import ImageFont
    font = ImageFont.truetype(str(MEDIA / "stage/fonts/PermanentMarker-Regular.ttf"), HERO_SIZE * 4)
    w = font.getlength(HERO_TEXT) / 4 + 8
    h = HERO_H
    d = f"M2 {h / 2 + 2:.1f} C {w * .35:.1f} {h / 2 - 1:.1f}, {w * .7:.1f} {h / 2 + 3:.1f}, {w - 2:.1f} {h / 2 - 1:.1f}"
    dash = f"stroke-dasharray='{frac:.4f} 2'" if frac < 1 else ""
    return w, h + 4, ma.svg(w, h + 4, f"<path d='{d}' fill='none' stroke='#FFD23F' stroke-opacity='.82' stroke-width='{h}' stroke-linecap='butt' pathLength='1' {dash}/>")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    work = work_root() / "yt-ep02-sample-art-b2"
    shutil.rmtree(work, ignore_errors=True)
    info: dict = {"display": "成图像素 ÷ 2 = 显示像素（画布像素）", "ink": INK_HEX, "files": {}}
    F = info["files"]

    def save(name, im: Image.Image, shadow=None, **rec):
        im.save(OUT / f"{name}.png")
        F[name] = {"file": f"{name}.png", "size": list(im.size), "display": [im.width / SCALE, im.height / SCALE], **rec}
        if shadow == "paper":
            F[f"{name}-shadow"] = jm.shadow_of(im, OUT / f"{name}-shadow.png")
        elif shadow == "fg":
            F[f"{name}-shadow"] = ma.fg_shadow(im, OUT / f"{name}-shadow.png")

    def torn(name, w, h, body, css, seed):
        raw = jm.shot(name, w, h, body, css, work, clear=False)
        (work / "torn").mkdir(parents=True, exist_ok=True)
        rec = ma.edge(raw, work / "torn" / f"{name}.png", "torn", seed)
        return Image.open(work / "torn" / f"{name}.png").convert("RGBA"), {"window": rec["window"], "content": [w, h]}

    # 网页：卖点卡和手机描边同 A（A_PAGE_BOOST），印在暖白纸上
    im, rec = torn("page-crop", ma.A_PAGE_W, ma.CROP_H + 34, ma.page_body("Nightwatch", True), ma.CROP_CSS + ma.A_PAGE_BOOST, 201)
    rec["cards"] = jm.A_CARDS
    save("b2-page-crop", print_b2(im, 11), "paper", **rec)
    wx, wy = rec["window"]["x"], rec["window"]["y"]
    x, y, w, h = jm.A_CARDS[0]
    box = (wx + (x - 3) * SCALE, wy + (y - 3) * SCALE, wx + (x + w + 3) * SCALE, wy + (y + h + 3) * SCALE)
    card = Image.open(OUT / "b2-page-crop.png").convert("RGBA").crop(box)
    m = Image.new("L", card.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((3 * SCALE, 3 * SCALE, card.width - 3 * SCALE - 1, card.height - 3 * SCALE - 1), radius=14 * SCALE, fill=255)
    card.putalpha(m)
    save("b2-page-card1", card, crop_of="b2-page-crop.png", crop=list(box))
    # 开头 3 秒：主角 Nightowl 深色印；换掉的 Nightwatch、PingPal 印成淡复印件
    for k, name in enumerate(("Nightwatch", "PingPal", "Nightowl")):
        im, rec = torn(f"page-{name.lower()}", ma.A_PAGE_W, ma.A_PAGE_H + 34, ma.page_body(name, False), jm.A_CSS + ma.A_PAGE_BOOST, 201 + k)
        if name == "Nightowl":
            save(f"b2-page-{name.lower()}", print_b2(im, 12 + k), "paper", **rec)
        else:
            save(f"b2-page-{name.lower()}-faded", print_b2(im, 12 + k, ink=FADED, grain=0.03), "paper", **rec)

    # AI 功能区印纸和三张卡
    raw = jm.shot("eprint", ma.EP_W, ma.EP_H, ma.EP_BODY, jm.BROWSER_CSS, work)
    t = jm.torn_news(raw, work / "eprint.png", 266, jag=4)
    save("b2-eprint", print_b2(Image.open(work / t["file"]).convert("RGBA"), 21), "paper",
         content=[ma.EP_W, ma.EP_H], cards_x=list(ma.EP_CARDS_X), cards_y=ma.EP_TOP + ma.EP_CARDS_Y)
    for k, ic in enumerate(("bolt", "shield", "layers"), 1):
        raw = jm.shot(f"ecard{k}", 200 + 2 * jm.CARD_PAD, 475 + 2 * jm.CARD_PAD, ma.art_card_body(ic), "", work)
        save(f"b2-ecard{k}", print_b2(Image.open(raw).convert("RGBA"), 30 + k), pad=jm.CARD_PAD)

    # 报纸：手帐版的新闻纸配色原样，只把黑换成中黑；不再复印
    raw = jm.shot("news-tab", ma.NEWS_W, ma.NEWS_H, inked(ma.news_tab_body()), jm.NEWS_CSS, work, clear=False)
    t = jm.torn_news(raw, work / "news-tab.png", 241)
    save("b2-news-tab", Image.open(work / t["file"]).convert("RGBA"), "paper")
    raw = jm.shot("news-tab-back", 480, 560, inked(ma.news_back_body()), jm.NEWS_CSS, work, clear=False)
    t = jm.torn_news(raw, work / "news-tab-back.png", 77, jag=5)
    save("b2-news-tab-back", Image.open(work / t["file"]).convert("RGBA"), "paper")
    raw = jm.shot("news-head", ma.HEAD_W, ma.HEAD_H, inked(ma.news_head_body()), "", work, clear=True)
    save("b2-news-head", Image.open(raw).convert("RGBA"))
    raw = jm.shot("news-small", ma.SMALL_W, ma.SMALL_H, inked(ma.news_small_body()), "", work, clear=True)
    save("b2-news-small", Image.open(raw).convert("RGBA"))

    # 新闻纸纸条（清单四张、关键词条、开头的需求条、名字条）
    for name, w, h, seed in (("b2-strip", 270, 112, 71), ("b2-strip-wide", 640, 100, 72), ("b2-strip-brief", 440, 200, 73),
                             ("b2-strip-key", 560, 150, 74), ("b2-strip-name", 250, 84, 75)):
        raw = jm.shot(name, w, h, newsprint_body(w, h, seed), jm.NEWS_CSS, work, clear=False)
        t = jm.torn_news(raw, work / f"{name}.png", seed, jag=4)
        save(name, Image.open(work / t["file"]).convert("RGBA"), "paper")
    # 牛皮纸衬底（替换 B 的黑卡纸）
    for name, w, h, seed in (("b2-kraft-page", 780, 640, 81), ("b2-kraft-list", 330, 640, 82), ("b2-kraft-eprint", 760, 640, 84), ("b2-kraft-open", 980, 820, 85)):
        raw = jm.shot(name, w, h, f"<div class='kr'>{KRAFT_GRAIN.format(seed=seed)}</div>", KRAFT_CSS, work, clear=False)
        t = jm.torn_news(raw, work / f"{name}.png", seed, jag=7)
        save(name, Image.open(work / t["file"]).convert("RGBA"), "paper")
    raw = jm.shot("b2-star", 76, 76, star_svg(), "", work, clear=True)
    save("b2-star", Image.open(raw).convert("RGBA"))
    # ② 主角便签的荧光笔：做成便签自己的换图（7 张，空 → 画满），这样它算在便签「长大」这一次变化里，不另起一个画面事件
    for k in range(HERO_STEPS + 1):
        w, h, body = hero_highlight_svg(k / HERO_STEPS)
        raw = jm.shot(f"b2-hero-hl-{k}", w, h, body, "", work, clear=True)
        save(f"b2-hero-hl-{k}", Image.open(raw).convert("RGBA"), frac=round(k / HERO_STEPS, 4))

    # 前景物件：中黑铅笔、中黑长尾夹（回形针、钢尺、秒表是金属，用 assets/ 里原来的）
    for name, w, h, body, blur in (("b2-fg-pencil", 560, 44, pencil_svg(), 1.4), ("b2-fg-clip", 132, 120, clip_svg(), 1.0)):
        raw = jm.shot(name, w, h, body, "", work, clear=True)
        save(name, Image.open(raw).convert("RGBA").filter(ImageFilter.GaussianBlur(blur)), "fg", blur=blur)

    info["files"] = dict(sorted(F.items()))
    (OUT / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n")
    shutil.rmtree(work, ignore_errors=True)
    lines = [f"{sha256(p)}  {p.relative_to(MEDIA)}" for p in sorted(OUT.iterdir()) if p.is_file()]
    man = ART / "media.sha256"
    keep = [ln for ln in man.read_text().splitlines() if ln and f"{REL}/assets-b2/" not in ln]
    man.write_text("\n".join(keep + lines) + "\n")
    print(f"{len(lines)} 个素材，清单写进 {man}")


if __name__ == "__main__":
    main()
