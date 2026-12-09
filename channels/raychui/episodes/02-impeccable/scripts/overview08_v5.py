"""卡 08 自检总览：每个 v5 素材的合成样子和每一层，写进大文件库 assets-check/08-v5-总览.html（图在 assets-check/08-v5/），
另出每单元一张拼图 08-v5-<单元>.png；量深色主角页的印样深色（制作卡 1.7 节的上限），改写 media.sha256 里 assets-check/08-v5 那几行。

    cd channels/raychui/episodes/02-impeccable
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I scripts/overview08_v5.py
"""

from __future__ import annotations

import html
import json
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make08_v5  # noqa: E402
import v5_lib as L  # noqa: E402

CHECK = L.MEDIA / "episodes/02-impeccable/assets-check"
OUTD = CHECK / "08-v5"
PAGE = CHECK / "08-v5-总览.html"
BG = (247, 243, 234, 255)

# 制作卡 1.7 节：深色页的印样深色上限（%）；量法同 v5_lib.dark_share（样片 b2-page-crop 量得 53.4%）
DARK_LIMIT = {("A-generic", "nightwatch"): 54, ("A-generic", "pingpal"): 54, ("A-generic", "nightowl"): 54, ("A-generic", "covered"): 54,
              ("A-generic", "wakecall"): 54, ("F-lumina", "page"): 62, ("F-lumina", "after"): 62, ("F-lumina", "+deco"): 62,
              ("G-medai", "page"): 62, ("G-medai", "+body+banner"): 62, ("J-night", "night"): 100, ("I-page", "page"): 49, ("I-page", "covered"): 49}

UNITS = [("A", "U-A"), ("B", "U-B"), ("C", "U-C"), ("D", "U-D"), ("E", "U-E"), ("F", "U-F"), ("G", "U-G"), ("H", "U-H"), ("I", "U-I"),
         ("J", "U-J"), ("K", "U-K"), ("L", "U-L"), ("M", "U-M"), ("N", "U-N"), ("R", "2.2 沿用")]


def unit_of(aid: str, card: str) -> str:
    """按制作卡 2.1/2.2 节里出现在哪个单元的表下归类"""
    i = card.find(f"| {aid} |")
    head = card.rfind("**U-", 0, i)
    if card.rfind("### 2.2", 0, i) > head:
        return "R"
    return card[head + 4] if head >= 0 else "R"


def on_bg(im: Image.Image) -> Image.Image:
    bg = Image.new("RGBA", im.size, BG)
    bg.alpha_composite(im)
    return bg


def dark_table(info):
    rows = []
    a = info["assets"]
    for (aid, name), lim in DARK_LIMIT.items():
        d = L.OUT / aid
        if name == "+deco":
            im = Image.open(d / "page.png").convert("RGBA")
            for ly in a[aid and "F-deco"]["layers"]:
                im.alpha_composite(Image.open(L.OUT / "F-deco" / ly["file"]).convert("RGBA"))
        elif name == "+body+banner":
            im = Image.open(d / "page.png").convert("RGBA")
            im.alpha_composite(Image.open(d / "body-1.png").convert("RGBA"))
            im.alpha_composite(Image.open(d / "banner.png").convert("RGBA"))
        else:
            im = Image.open(d / f"{name}.png").convert("RGBA")
        v = L.dark_share(im) * 100
        rows.append((aid, name, v, lim, v <= lim))
    return rows


def main():
    info = json.loads((L.OUT / "info.json").read_text())
    card = (L.EP / "storyboard/全片制作卡.md").read_text()
    shutil.rmtree(OUTD, ignore_errors=True)
    OUTD.mkdir(parents=True)
    for p in CHECK.glob("08-v5-*.png"):
        p.unlink()
    groups: dict[str, list] = {u: [] for u, _ in UNITS}
    for aid, r in info["assets"].items():
        groups[unit_of(aid, card)].append(aid)

    font = ImageFont.truetype(str(L.MEDIA / "reference/v11/assets/fonts/Inter-600.ttf"), 22)
    sections = []
    for u, title in UNITS:
        ids = groups[u]
        if not ids:
            continue
        cards, tiles = [], []
        for aid in ids:
            r = info["assets"][aid]
            a = L.ASSETS[aid]
            layer_html = []
            comp_rel = None
            if r["layers"] and a.w:
                comp = on_bg(L.composite(a, r["layers"]))
                comp.convert("RGB").save(OUTD / f"{aid}.png")
                comp_rel = f"08-v5/{aid}.png"
                t = comp.copy()
                t.thumbnail((560, 360))
                tiles.append((aid, t))
            for ly in r["layers"]:
                src = f"../assets-v5/{aid}/{ly['file']}"
                extra = f" · 深色 {ly['dark_share'] * 100:.1f}%" if "dark_share" in ly and ly.get("ink") == "dark" else ""
                layer_html.append(f"<figure><img src='{html.escape(src)}' loading='lazy'><figcaption><b>{html.escape(ly['name'])}</b>"
                                  f" <i>{html.escape(ly['group'])}</i><br>{html.escape(ly.get('role', ''))}{extra}</figcaption></figure>")
            for ref in r.get("refs", []):
                for f in ref["files"]:
                    layer_html.append(f"<figure><img src='../assets-v5/{aid}/{html.escape(f)}' loading='lazy'><figcaption><b>{html.escape(Path(f).name)}</b> <i>引用</i></figcaption></figure>")
                layer_html.append(f"<p class='ref'>引用 {html.escape(ref['source'])}：{html.escape(', '.join(ref['ids']))}（{html.escape(ref['file'])}）</p>")
                if not ref["files"]:
                    tiles.append((aid, None))
            screen = "".join(f"<span class='s'>「{html.escape(s)}」</span>" for s in r["screen"])
            note = f"<p class='note'>{html.escape(r['note'])}</p>" if r.get("note") else ""
            comp_img = f"<img class='comp' src='{comp_rel}'>" if comp_rel else ""
            cards.append(f"<section class='asset' id='{aid}'><h3>{aid} <small>{r['display'][0]:g}×{r['display'][1]:g} · {html.escape(r['nature'])}</small></h3>"
                         f"<div class='screen'>屏显：{screen or '无字'}</div>{note}{comp_img}<div class='layers'>{''.join(layer_html)}</div></section>")
        sections.append(f"<h2 id='u{u}'>{title}（{len(ids)} 项）</h2>" + "".join(cards))
        # 拼图
        real = [(i, t) for i, t in tiles if t is not None]
        if real:
            cols = 4
            W, H = 600, 420
            sheet = Image.new("RGB", (cols * W, ((len(real) + cols - 1) // cols) * H), (214, 208, 196))
            dr = ImageDraw.Draw(sheet)
            for k, (aid, t) in enumerate(real):
                x, y = (k % cols) * W, (k // cols) * H
                sheet.paste(t.convert("RGB"), (x + 20, y + 44))
                dr.text((x + 20, y + 10), aid, fill=(38, 35, 31), font=font)
            sheet.save(CHECK / f"08-v5-{u}.png")

    dark = dark_table(info)
    drows = "".join(f"<tr><td>{a}</td><td>{n}</td><td>{v:.1f}%</td><td>≤ {lim}%</td><td>{'✓' if ok else '✗ 超'}</td></tr>" for a, n, v, lim, ok in dark)
    nav = " · ".join(f"<a href='#u{u}'>{t}</a>" for u, t in UNITS if groups[u])
    n_layers = sum(len(r["layers"]) for r in info["assets"].values())
    page = f"""<!doctype html><html lang='zh'><head><meta charset='utf-8'><title>第二期 v5 素材自检</title><style>
body{{font:14px/1.5 -apple-system,'PingFang SC',sans-serif;background:#EDE8DD;color:#26231F;margin:0;padding:20px 28px}}
h1{{font-size:24px}} h2{{margin-top:40px;border-bottom:2px solid #26231F}} h3{{margin:0 0 4px}} h3 small{{font-weight:400;color:#6E675C}}
.asset{{background:#F7F3EA;border-radius:10px;padding:14px;margin:14px 0}} .comp{{max-width:720px;max-height:520px;border:1px solid #D3CBB8;background:#fff;display:block;margin:8px 0}}
.layers{{display:flex;flex-wrap:wrap;gap:10px}} figure{{margin:0;width:230px;background:#fff;border:1px solid #DDD5C3;border-radius:6px;padding:6px}}
figure img{{max-width:100%;max-height:160px;display:block;margin:auto;background:repeating-conic-gradient(#E9E4D8 0 25%,#F7F3EA 0 50%) 50%/16px 16px}}
figcaption{{font-size:12px;color:#4A443B}} figcaption i{{color:#B0543A;font-style:normal}} .s{{background:#FFF1B8;margin-right:6px}} .note,.ref{{color:#6E675C;font-size:12.5px}}
table{{border-collapse:collapse}} td,th{{border:1px solid #CFC6B2;padding:4px 10px}}
</style></head><body>
<h1>第二期全片 v5 素材自检总览（卡 08）</h1>
<p>{len(info['assets'])} 项素材（制作卡 2.1 节 196 项 + 2.2 节 34 项），{n_layers} 层。每项先是合成样子（底 + 叠层 + 每组序列帧第一张；换图态不进合成，单独列在层里），后面是每一层。
层的种类：base 底、layer 叠层、frame:组 序列帧、state 换图态。生成脚本 scripts/make08_v5.py，层的说明在 assets-v5/info.json。</p>
<p>{nav}</p>
<h2>深色主角页的印样深色（制作卡 1.7 节）</h2><table><tr><th>素材</th><th>层</th><th>印样深色</th><th>上限</th><th></th></tr>{drows}</table>
{''.join(sections)}
</body></html>"""
    PAGE.write_text(page)
    for a, n, v, lim, ok in dark:
        print(f"深色 {a}/{n}: {v:.1f}%（上限 {lim}%）{'' if ok else '  超了'}")
    if "--no-manifest" in sys.argv:
        print(f"总览：{PAGE}")
        return
    n = make08_v5.update_manifest(["episodes/02-impeccable/assets-check/08-v5"])
    print(f"总览：{PAGE}；media.sha256 assets-check/08-v5* 共 {n} 行")


if __name__ == "__main__":
    main()
