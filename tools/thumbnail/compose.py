# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow==13.0.0"]
# ///
"""缩略图叠字：在无字底图上按频道模板叠两行大字和一个高亮框，自动排版并自检。

两个子命令（用法见同目录 README.md）：

    uv run tools/thumbnail/compose.py text    --template T --base B --line1 '…' --line2 '… [框] …' --out-dir D --name a
    uv run tools/thumbnail/compose.py compare --template T --out-dir D

把缩略图放进真实搜索结果页对比，用 tools/youtube-research/research.mjs mock。

版式、颜色、字体、高亮框的参数都在频道模板 JSON 里，本脚本不含任何频道的设定。
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageStat

BADGE_RE = re.compile(r"^(?P<pre>[^\[\]]*)\[(?P<badge>[^\[\]]+)\](?P<post>[^\[\]]*)$")


class Fail(Exception):
    pass


# ---------- 模板 ----------

def load_template(path: Path) -> dict:
    try:
        t = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise Fail(f"读不出模板 {path}：{e}") from e
    font = (path.parent / t["font"]).resolve()
    if not font.is_file():
        raise Fail(f"模板里的字体不存在：{font}")
    t["_font"] = font
    t["_dir"] = path.parent.resolve()
    return t


def rgb(value: str) -> tuple[int, int, int]:
    return ImageColor.getrgb(value)[:3]


# ---------- 量字 ----------

class Typeset:
    """某个字号、某个字距下的一行字：宽度和逐字位置（保留字偶距）。"""

    def __init__(self, font_path: Path, size: int, tracking: float):
        self.font = ImageFont.truetype(str(font_path), size)
        self.size = size
        self.tracking = tracking
        box = self.font.getbbox("H")
        self.cap_top = box[1]
        self.cap = box[3] - box[1]

    def width(self, s: str) -> float:
        if not s:
            return 0.0
        return self.font.getlength(s) + self.tracking * (len(s) - 1)

    def draw(self, layer: Image.Image, s: str, x: float, cap_top_y: float, color) -> None:
        d = ImageDraw.Draw(layer)
        for i, ch in enumerate(s):
            cx = x + self.font.getlength(s[:i]) + self.tracking * i
            d.text((cx, cap_top_y - self.cap_top), ch, font=self.font, fill=color)


def size_for_cap(font_path: Path, cap: float) -> int:
    lo, hi = 10, 600
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if Typeset(font_path, mid, 0).cap <= cap:
            lo = mid
        else:
            hi = mid - 1
    return lo


# ---------- 底图里的“墨”：角色、道具，字不能压上去 ----------

def ink_mask(base: Image.Image, t: dict) -> Image.Image:
    rule = t["ink"]
    rgbim = base.convert("RGB")
    r, g, b = rgbim.split()
    lum = Image.eval(rgbim.convert("L"), lambda v: 255 if v < rule["max_luminance"] else 0)
    warm = ImageChops.subtract(r, b)
    sat = Image.eval(warm, lambda v: 255 if v > rule["min_red_minus_blue"] else 0)
    mask = ImageChops.lighter(lum, sat)
    grow = rule.get("grow", 0)
    if grow:
        mask = mask.filter(ImageFilter.MaxFilter(grow * 2 + 1))
    return mask


def free_right(mask: Image.Image, x0: int, y0: int, y1: int, limit: int) -> int:
    """从 x0 往右，在 y0–y1 这条带里第一处有墨的 x；没有就是 limit。"""
    box = mask.crop((x0, max(0, y0), limit, min(mask.height, y1))).getbbox()
    return limit if box is None else x0 + box[0]


# ---------- 排版 ----------

def plan(t: dict, line1: str, line2: str, mask: Image.Image, logo: Image.Image | None = None) -> dict:
    m = BADGE_RE.match(line2)
    if not m or "[" in line1 or "]" in line1:
        raise Fail("第 2 行要有且只有一个 [高亮框]，第 1 行不能有方括号，例如 --line2 'TRY [0.2s]'")
    pre, badge, post = m["pre"].rstrip(), m["badge"].strip(), m["post"].lstrip()
    text = t["text"]
    box_t = t["badge"]
    font = t["_font"]
    W, H = t["canvas"]
    left = text["left"]

    cap_target = text["cap_height"]
    size = size_for_cap(font, cap_target)
    min_size = size_for_cap(font, text["min_cap_height"])
    tracking_floor = text["min_tracking_em"]

    def layout(size: int, tracking: float) -> dict:
        ts = Typeset(font, size, tracking)
        cap = ts.cap
        gap = round(cap * box_t["gap_cap"])
        pad_x = round(cap * box_t["pad_x_cap"])
        pad_y = round(cap * box_t["pad_y_cap"])
        pitch = cap * text["line_pitch_cap"]
        top1 = text["line1_cap_top"]  # 第 1 行顶固定；字变小时往下留空，不往道具那里沉
        top2 = top1 + pitch
        logo_w = round(cap * logo.width / logo.height) if logo is not None else 0
        logo_gap = gap if logo is not None else 0
        w1 = logo_w + logo_gap + ts.width(line1)
        x = left
        segs = []
        if pre:
            segs.append(("text", pre, x, ts.width(pre)))
            x += ts.width(pre) + gap
        bw = ts.width(badge) + 2 * pad_x
        box = (x, top2 - pad_y, x + bw, top2 + cap + pad_y)
        segs.append(("badge", badge, x + pad_x, ts.width(badge)))
        x += bw
        if post:
            x += gap
            segs.append(("text", post, x, ts.width(post)))
            x += ts.width(post)
        shadow = box_t["shadow"]
        line2_right = max(x, box[2] + shadow)
        # 每行允许到哪：模板上限和底图里第一处墨（留出间隙）取小者
        g, v = text["ink_gap"], text["ink_gap_vertical"]
        lim1 = min(text["max_right"], free_right(mask, left, int(top1 - v), int(top1 + cap + v), W) - g)
        lim2 = min(text["max_right"], free_right(mask, left, int(box[1] - v), int(box[3] + shadow + v), W) - g)
        return dict(ts=ts, cap=cap, top1=top1, top2=top2, w1=w1, segs=segs, box=box, logo_w=logo_w, logo_gap=logo_gap,
                    line2_right=line2_right, lim1=lim1, lim2=lim2,
                    fits=(left + w1 <= lim1 and line2_right <= lim2))

    tracking = 0.0
    lay = layout(size, tracking)
    steps = []
    while not lay["fits"]:
        floor = tracking_floor * size
        if tracking > floor + 1e-9:
            tracking = max(floor, tracking - 1)
        elif size > min_size:
            size -= 2
            tracking = 0.0
        else:
            raise Fail(
                f"文案太长：字高降到下限 {text['min_cap_height']} px、字距缩到 {tracking_floor} em 仍放不下"
                f"（第 1 行需 {left + lay['w1']:.0f}/{lay['lim1']:.0f} px，第 2 行需 {lay['line2_right']:.0f}/{lay['lim2']:.0f} px）。请缩短文案"
            )
        lay = layout(size, tracking)
        steps.append((size, tracking))
    lay.update(size=size, tracking=tracking, pre=pre, badge=badge, post=post, line1=line1, line2=line2,
               adjusted=len(steps))
    return lay


# ---------- 画 ----------

def render(t: dict, base: Image.Image, lay: dict, logo: Image.Image | None = None) -> tuple[Image.Image, Image.Image, Image.Image]:
    W, H = t["canvas"]
    bt = t["badge"]
    ts: Typeset = lay["ts"]
    out = base.convert("RGBA")
    ink = rgb(t["colors"]["ink"])
    x0, y0, x1, y1 = lay["box"]

    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    edge = rgb(bt["edge"])
    s = bt["shadow"]
    d.rounded_rectangle((x0 + s, y0 + s, x1 + s, y1 + s), bt["radius"], fill=edge)
    d.rounded_rectangle((x0, y0, x1, y1), bt["radius"], fill=rgb(bt["fill"]), outline=edge, width=bt["outline"])
    hatch = bt.get("hatch")
    if hatch:
        h = y1 - y0
        stripes = Image.new("L", (W, H))
        sd = ImageDraw.Draw(stripes)
        for x in range(int(x0 - h), int(x1) + 1, hatch["spacing"]):
            sd.line((x, y1, x + h, y0), fill=hatch["alpha"], width=hatch["width"])
        inside = Image.new("L", (W, H))
        o = bt["outline"]
        ImageDraw.Draw(inside).rounded_rectangle((x0 + o, y0 + o, x1 - o, y1 - o), max(1, bt["radius"] - o), fill=255)
        hink = Image.new("RGBA", (W, H), rgb(hatch["color"]))
        hink.putalpha(ImageChops.multiply(stripes, inside))
        layer.alpha_composite(hink)
    glyphs = Image.new("RGBA", (W, H))
    for kind, s_, x, _w in lay["segs"]:
        if kind == "badge":
            ts.draw(glyphs, s_, x, lay["top2"], rgb(bt["text"]))
    layer.alpha_composite(glyphs)
    center = ((x0 + x1) / 2, (y0 + y1) / 2)
    angle = bt["rotate_deg"]
    layer = layer.rotate(angle, resample=Image.Resampling.BICUBIC, center=center)
    glyphs = glyphs.rotate(angle, resample=Image.Resampling.BICUBIC, center=center)
    out.alpha_composite(layer)

    words = Image.new("RGBA", (W, H))
    x1_text = t["text"]["left"]
    if logo is not None:
        mark = logo.resize((lay["logo_w"], lay["cap"]), Image.Resampling.LANCZOS)
        words.alpha_composite(mark, (int(x1_text), int(round(lay["top1"]))))
        x1_text += lay["logo_w"] + lay["logo_gap"]
    ts.draw(words, lay["line1"], x1_text, lay["top1"], ink)
    for kind, s_, x, _w in lay["segs"]:
        if kind == "text":
            ts.draw(words, s_, x, lay["top2"], ink)
    out.alpha_composite(words)
    return out.convert("RGB"), layer, ImageChops.lighter(words.getchannel("A"), glyphs.getchannel("A"))


# ---------- 自检 ----------

def lum(c) -> float:
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b) -> float:
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mean_color(img: Image.Image, mask: Image.Image):
    if mask.getbbox() is None:
        return (0, 0, 0)
    return tuple(ImageStat.Stat(img.convert("RGB"), mask.point(lambda v: 255 if v > 127 else 0)).mean[:3])


def count_on(mask: Image.Image) -> int:
    return sum(mask.point(lambda v: 255 if v else 0).histogram()[1:])


def checks(t: dict, base: Image.Image, final: Image.Image, badge_layer: Image.Image,
           glyph_alpha: Image.Image, lay: dict, mask: Image.Image) -> list[dict]:
    W, H = t["canvas"]
    c = t["checks"]
    res = []

    def add(name, ok, detail, level="fail"):
        res.append({"check": name, "ok": bool(ok), "level": "ok" if ok else level, "detail": detail})

    cap = lay["cap"]
    lo, hi = t["text"]["cap_range"]
    hard = t["text"]["min_cap_height"]
    if cap < hard:
        add("字高", False, f"{cap} px，低于下限 {hard} px")
    else:
        add("字高", lo <= cap <= hi, f"{cap} px（范围 {lo}–{hi}，下限 {hard}）；字号 {lay['size']}，字距 {lay['tracking']:+.0f} px",
            level="warn")

    occupied = ImageChops.lighter(glyph_alpha, badge_layer.getchannel("A")).point(lambda v: 255 if v > 24 else 0)
    bbox = occupied.getbbox()
    m = c["edge_margin"]
    inside = bbox and bbox[0] >= m and bbox[1] >= m and bbox[2] <= W - m and bbox[3] <= H - m
    add("出界：画面边", inside, f"字和框占 {bbox}，离画面边至少 {m} px")
    dz = c["duration_zone"]
    zone = occupied.crop(tuple(dz)).getbbox()
    add("出界：时长标签区", zone is None, f"时长标签区 {dz} {'无字' if zone is None else '有字或框'}")
    overlap = ImageChops.multiply(occupied, mask.point(lambda v: 255 if v else 0))
    n = count_on(overlap)
    add("出界：压到角色或道具", n <= c["max_ink_overlap_px"], f"字和框压到底图里角色或道具的像素 {n} 个（允许 {c['max_ink_overlap_px']}）")

    # 框内对比度：框里去掉字的部分取平均色，和框内字色比
    x0, y0, x1, y1 = lay["box"]
    o = t["badge"]["outline"] + 2
    inner = Image.new("L", (W, H))
    ImageDraw.Draw(inner).rectangle((x0 + o, y0 + o, x1 - o, y1 - o), fill=255)
    inner = inner.rotate(t["badge"]["rotate_deg"], center=((x0 + x1) / 2, (y0 + y1) / 2))
    bg_only = ImageChops.subtract(inner, glyph_alpha.point(lambda v: 255 if v > 8 else 0).filter(ImageFilter.MaxFilter(5)))
    bg = mean_color(final, bg_only)
    cr = contrast(bg, rgb(t["badge"]["text"]))
    add("框内对比度", cr >= c["min_badge_contrast"], f"框底平均色 #{''.join(f'{round(v):02X}' for v in bg)} 对框内字 {t['badge']['text']}：{cr:.2f}:1（要求 ≥ {c['min_badge_contrast']}）")

    # 大字对纸底
    words_band = Image.new("L", (W, H))
    ImageDraw.Draw(words_band).rectangle((t["text"]["left"], int(lay["top1"]), int(t["text"]["left"] + lay["w1"]), int(lay["top1"] + cap)), fill=255)
    paper = ImageChops.subtract(words_band, glyph_alpha.point(lambda v: 255 if v > 8 else 0).filter(ImageFilter.MaxFilter(5)))
    pc = mean_color(final, paper)
    cr2 = contrast(pc, rgb(t["colors"]["ink"]))
    add("大字对比度", cr2 >= c["min_text_contrast"], f"第 1 行字周围纸底对大字：{cr2:.2f}:1（要求 ≥ {c['min_text_contrast']}）")
    return res


# ---------- 子命令 ----------

def save_png_under(img: Image.Image, path: Path, limit: int) -> Path:
    img.save(path, optimize=True)
    if path.stat().st_size <= limit:
        return path
    jpg = path.with_suffix(".jpg")
    for q in (92, 88, 84, 80):
        img.save(jpg, quality=q, optimize=True)
        if jpg.stat().st_size <= limit:
            path.unlink()
            return jpg
    raise Fail(f"{path.name} 压到 JPG 80 仍超过 {limit} 字节")


def cmd_text(a) -> int:
    t = load_template(a.template)
    W, H = t["canvas"]
    with Image.open(a.base) as src:
        base = ImageOps.fit(src.convert("RGB"), (W, H), Image.Resampling.LANCZOS)
    mask = ink_mask(base, t)
    logo = None
    if a.logo:
        with Image.open(a.logo) as src:
            logo = src.convert("RGBA")
            logo = logo.crop(logo.getchannel("A").getbbox() or (0, 0, logo.width, logo.height))
    lay = plan(t, a.line1.strip(), a.line2.strip(), mask, logo)
    final, badge_layer, glyph_alpha = render(t, base, lay, logo)
    res = checks(t, base, final, badge_layer, glyph_alpha, lay, mask)

    a.out_dir.mkdir(parents=True, exist_ok=True)
    full = save_png_under(final, a.out_dir / f"{a.name}.png", t["checks"]["max_bytes"])
    sw, sh = t["small"]
    final.resize((sw, sh), Image.Resampling.LANCZOS).save(a.out_dir / f"{a.name}-{sw}.png", optimize=True)
    report = {
        "name": a.name, "file": full.name, "small": f"{a.name}-{sw}.png", "base": str(Path(a.base).resolve()),
        "line1": lay["line1"], "line2": lay["line2"], "logo": str(Path(a.logo).resolve()) if a.logo else None,
        "bytes": full.stat().st_size,
        "font_size": lay["size"], "tracking_px": lay["tracking"], "cap_height_px": lay["cap"],
        "badge_box": [round(v) for v in lay["box"]], "limits": {"line1": lay["lim1"], "line2": lay["lim2"]},
        "checks": res,
    }
    (a.out_dir / f"{a.name}-check.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    write_compare(a.out_dir, t)

    failed = [r for r in res if r["level"] == "fail"]
    print(f"已写出 {full}（{full.stat().st_size / 1e6:.2f} MB）和 {a.name}-{sw}.png")
    print(f"  字号 {lay['size']}、字高 {lay['cap']} px、字距 {lay['tracking']:+.0f} px；高亮框 {report['badge_box']}；"
          f"可用右边界 第 1 行 {lay['lim1']}、第 2 行 {lay['lim2']}")
    for r in res:
        mark = {"ok": "通过", "warn": "提醒", "fail": "不通过"}[r["level"]]
        print(f"  {mark}　{r['check']}：{r['detail']}")
    print(f"  对比页：{(a.out_dir / 'compare.html').resolve()}")
    return 1 if failed else 0


def write_compare(out_dir: Path, t: dict) -> None:
    reports = []
    for p in sorted(out_dir.glob("*-check.json")):
        try:
            reports.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            continue
    sw, sh = t["small"]
    dur = t.get("preview", {}).get("duration_label", "10:37")

    def card(r, w, h):
        src = html.escape(r["file"] if w > sw else r["small"])
        return (f'<div class="th" style="width:{w}px;height:{h}px"><img src="{src}" width="{w}" height="{h}" alt="">'
                f'<span class="dur">{html.escape(dur)}</span></div>')

    rows = []
    for r in reports:
        status = "".join(
            f'<li class="{c["level"]}">{html.escape(c["check"])}：{html.escape(c["detail"])}</li>' for c in r["checks"])
        rows.append(f"""
<section>
 <h2>{html.escape(r['name'])}　<code>{html.escape(r['line1'])}</code> / <code>{html.escape(r['line2'])}</code></h2>
 <img class="full" src="{html.escape(r['file'])}" alt="">
 <div class="pair">
  <div class="bg light"><b>YouTube 浅色</b>{card(r, sw, sh)}{card(r, 360, 202)}</div>
  <div class="bg dark"><b>YouTube 深色</b>{card(r, sw, sh)}{card(r, 360, 202)}</div>
 </div>
 <ul>{status}</ul>
</section>""")
    page = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>缩略图对比</title>
<style>
:root{{color-scheme:light;font:15px/1.5 system-ui,sans-serif;background:#f4f1ea;color:#141414}}
body{{margin:0}} main{{max-width:1320px;margin:auto;padding:20px 16px 48px}}
section{{margin:0 0 36px}} h2{{font-size:17px;margin:0 0 8px}} code{{background:#fff;padding:1px 5px;border-radius:4px}}
.full{{width:100%;max-width:1280px;height:auto;display:block;border-radius:8px}}
.pair{{display:flex;flex-wrap:wrap;gap:12px;margin-top:10px}}
.bg{{display:flex;align-items:flex-end;gap:16px;padding:14px;border-radius:10px;flex:1 1 560px;overflow-x:auto}}
.bg b{{writing-mode:vertical-rl;font-size:12px;font-weight:600}}
.light{{background:#fff;color:#0f0f0f}} .dark{{background:#0f0f0f;color:#f1f1f1}}
.th{{position:relative;flex:0 0 auto;border-radius:8px;overflow:hidden}} .th img{{display:block}}
.dur{{position:absolute;right:4px;bottom:4px;background:rgba(0,0,0,.8);color:#fff;font:600 12px/1 system-ui;padding:3px 4px;border-radius:4px}}
ul{{margin:8px 0 0;padding-left:18px}} .ok{{color:#1a7f37}} .warn{{color:#9a6700}} .fail{{color:#cf222e;font-weight:600}}
</style>
<main><h1 style="font-size:20px">缩略图对比（{sw}×{sh} 与 360×202，浅色 / 深色）</h1>
<p>右下角的时长标签按 YouTube 的样子叠上去，看它是不是只盖到衣服。</p>
{''.join(rows) if rows else '<p>还没有出图。</p>'}
</main></html>"""
    (out_dir / "compare.html").write_text(page, encoding="utf-8")


def cmd_compare(a) -> int:
    t = load_template(a.template)
    write_compare(a.out_dir, t)
    print(f"已写出 {(a.out_dir / 'compare.html').resolve()}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("text", help="叠字、出 168 小图、自检、更新对比页")
    p.add_argument("--template", type=Path, required=True, help="频道模板 JSON")
    p.add_argument("--base", type=Path, required=True, help="无字底图")
    p.add_argument("--line1", required=True, help="第 1 行文字")
    p.add_argument("--line2", required=True, help="第 2 行，高亮框里的字用方括号括起，如 'TRY [0.2s]'")
    p.add_argument("--logo", type=Path, help="可选：工具的官方标志（透明底 PNG），放在第 1 行字前，高度等于字高")
    p.add_argument("--out-dir", type=Path, required=True)
    p.add_argument("--name", required=True, help="输出文件名前缀，如 a")
    p.set_defaults(fn=cmd_text)
    p = sub.add_parser("compare", help="按输出目录里已有的出图重写对比页")
    p.add_argument("--template", type=Path, required=True)
    p.add_argument("--out-dir", type=Path, required=True)
    p.set_defaults(fn=cmd_compare)
    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except Fail as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
