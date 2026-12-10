"""快轨出图工序：按 `npm run fasttrack -- build` 写出的 props.json，把本期要用的纸张、示意网页、道具图做出来，写进素材根。

    cd channels/raychui/fasttrack
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I tools/make_props.py <数据目录>/props.json --props <素材根下的目录>

- 纸张（sheet）：牛皮纸、新闻纸、横线索引卡、奶油卡纸，带撕口，单独一张 S2 投影图
  （颜色 40,30,20，最浓 42%，模糊 12，比纸四周各大 30，摆在 (−24, −20)，即向右下偏 (6, 10)；手帐材质规范 S2、P1–P6）。
- 示意网页（mockup）：按模板 5 的格子画网页（浏览器框、地址 example.com），印成双色印（中黑 → 暖白，T4；
  旁边的淡复印件墨色 (150,144,133)），再用部件库的撕边工序印在相纸上（P1）。不是真实截图，是按稿件重画的示意。
- 换名翻牌（flip）、卡片翻面（cardflip）：序列帧，横向压扁再展开。
- 道具图（image）：从现成的图里居中裁成要摆的宽高比；或按预设画设计风格小样（swatch）。

图都按画面像素的 SCALE 倍出（画布显示时停住 1.2 倍、推近 1.32 倍都不糊）。同名文件已存在且参数没变就跳过。
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SCALE = 2
MEDIA = Path(os.environ.get("RAYCHUI_MEDIA_ROOT", ""))
HERE = Path(__file__).resolve().parent
PARTS = HERE.parents[1] / "parts" / "parts"
FONTS = MEDIA / "reference/v11/assets/fonts"

INK = (38, 35, 31)  # 中黑 #26231F
PAPER = (245, 240, 228)
FADED = (150, 144, 133)
SHADOW = (40, 30, 20)

PAPERS = {
    "kraft": dict(color=(211, 182, 138), grain=0.09, torn=4.0, fiber=True),
    "kraft-board": dict(color=(203, 172, 126), grain=0.09, torn=2.0, fiber=True),
    "news": dict(color=(239, 233, 216), grain=0.05, torn=2.6, fiber=False),
    "lined": dict(color=(250, 247, 238), grain=0.025, torn=0.8, fiber=False),
    "cream": dict(color=(252, 249, 240), grain=0.025, torn=1.0, fiber=False),
}

# 模板 5 的网页格子：和 stage/scripts/lib/fasttrack/templates.ts 的 MOCKUP 一致（内容 780×456，浏览器框 34）
MOCK_W, MOCK_H, BAR, EDGE = 780, 456, 34, 36


def work_root() -> Path:
    root = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
    if len(root.parts) > 2 and root.parts[1] == "Volumes" and not Path("/", root.parts[1], root.parts[2]).is_dir():
        raise SystemExit(f"工作目录所在的盘没挂载：{root}")
    root.mkdir(parents=True, exist_ok=True)
    return root


def chrome() -> str:
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    base = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "/Volumes/MySSD/80-Runtime/dev-cache/playwright")
    hits = sorted(glob.glob(f"{base}/chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell"))
    if not hits:
        raise SystemExit("找不到 chrome-headless-shell（设 CHROME 或 PLAYWRIGHT_BROWSERS_PATH）")
    return hits[-1]


def rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


# ---------------------------------------------------------------- 纸张

def edge_poly(w: int, h: int, amp: float, seed: int) -> list[tuple[float, float]]:
    """撕口：沿四边取点，每点向内抖一点（amp 是画面像素）"""
    r = rng(seed)
    a = amp * SCALE
    pts = []
    step = 7 * SCALE
    def jit():
        return float(r.uniform(0, a))
    for x in np.arange(0, w, step):
        pts.append((x, jit()))
    for y in np.arange(0, h, step):
        pts.append((w - jit(), y))
    for x in np.arange(w, 0, -step):
        pts.append((x, h - jit()))
    for y in np.arange(h, 0, -step):
        pts.append((jit(), y))
    return pts


def stamp_label(img: Image.Image, label: dict) -> None:
    """把角标（如 Illustration）直接写进纸张贴图的右下角：手写体 Kalam Bold，和纸是一件东西。"""
    from PIL import ImageDraw, ImageFont
    font = ImageFont.truetype(str(MEDIA / "stage/fonts/Kalam-Bold.ttf"), label["size"] * SCALE)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = d.textbbox((0, 0), label["text"], font=font)
    x = img.width - label["right"] * SCALE - (x1 - x0) - x0
    y = img.height - label["bottom"] * SCALE - (y1 - y0) - y0
    d.text((x, y), label["text"], font=font, fill=label["color"])


def sheet(paper: str, width: int, height: int, seed: int) -> tuple[Image.Image, Image.Image]:
    p = PAPERS[paper]
    w, h = width * SCALE, height * SCALE
    r = rng(seed)
    base = np.ones((h, w, 3), np.float32) * np.array(p["color"], np.float32)
    noise = r.normal(0, 1, (h // 2 + 1, w // 2 + 1)).astype(np.float32)
    noise = np.kron(noise, np.ones((2, 2), np.float32))[:h, :w]
    base *= 1 + p["grain"] * 0.35 * noise[..., None]
    if p["fiber"]:
        for _ in range(int(w * h / 9000)):
            x, y = r.integers(0, w), r.integers(0, h)
            ln = r.integers(6, 22) * SCALE
            ang = r.uniform(0, np.pi)
            xs = np.clip((x + np.cos(ang) * np.arange(ln)).astype(int), 0, w - 1)
            ys = np.clip((y + np.sin(ang) * np.arange(ln)).astype(int), 0, h - 1)
            base[ys, xs] *= r.uniform(0.86, 0.94)
    # 四边略暗（纸的边缘）
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / (10 * SCALE)
    base *= (0.94 + 0.06 * np.clip(d, 0, 1))[..., None]
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    if paper == "lined":
        dr = ImageDraw.Draw(img)
        gap = 34 * SCALE
        for y in range(int(70 * SCALE), h - 10, gap):
            dr.line([(0, y), (w, y)], fill=(160, 190, 214, 150), width=2 * SCALE // 2 + 1)
        dr.line([(int(58 * SCALE), 0), (int(58 * SCALE), h)], fill=(217, 119, 87, 170), width=2 * SCALE)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(edge_poly(w, h, p["torn"], seed), fill=255)
    img.putalpha(mask)
    # S2 投影：四周各大 30，模糊 12，最浓 42%
    pad = 30 * SCALE
    sh = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    sh.paste(mask, (pad, pad))
    sh = sh.filter(ImageFilter.GaussianBlur(12 * SCALE))
    alpha = (np.asarray(sh, np.float32) * 0.42).astype(np.uint8)
    shadow = Image.new("RGBA", sh.size, SHADOW + (0,))
    shadow.putalpha(Image.fromarray(alpha, "L"))
    return img, shadow


# ---------------------------------------------------------------- 示意网页（模板 5）

def font_css() -> str:
    faces = [f"@font-face{{font-family:Inter;src:url('file://{FONTS}/Inter-{w}.ttf');font-weight:{w}}}" for w in (400, 500, 600, 700, 800)]
    return "\n".join(faces)


# 浏览器框左上角的三个窗口按钮：照 macOS（关闭 / 最小化 / 全屏），填色 + 一圈略深的描边；
# 按钮直径 12、间距 8、离左边 12（macOS 标题栏 28 高里按钮 12、圆心间距 20）。所有浏览器框都用这一份。
LIGHTS = [("#FF5F57", "#E0443E"), ("#FEBC2E", "#DEA123"), ("#28C840", "#1AAB29")]
LIGHT = {"left": 12, "size": 12, "gap": 8}


def lights_html(k: float = 1.0) -> str:
    """三个窗口按钮的 HTML（k 按比例缩放，小样里的浏览器框用）。"""
    d, g = LIGHT["size"] * k, LIGHT["gap"] * k
    return "".join(
        f"<i style='display:inline-block;flex:none;box-sizing:border-box;width:{d:.1f}px;height:{d:.1f}px;border-radius:50%;"
        f"background:{fill};border:{max(0.5, k):.1f}px solid {edge};margin-right:{g if i < 2 else 0:.1f}px'></i>"
        for i, (fill, edge) in enumerate(LIGHTS)
    )


def keep_lights(toned: Image.Image, page: Image.Image) -> Image.Image:
    """双色印会把窗口按钮也印成灰的：印完把按钮按原色贴回去（圆形蒙版，边缘抗锯齿），再核对颜色。"""
    s = SCALE
    big = 4
    mask = Image.new("L", (toned.width * big, BAR * s * big), 0)
    dr = ImageDraw.Draw(mask)
    r = LIGHT["size"] / 2 * s * big
    for i in range(3):
        cx = (LIGHT["left"] + LIGHT["size"] / 2 + i * (LIGHT["size"] + LIGHT["gap"])) * s * big
        cy = BAR / 2 * s * big
        dr.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    mask = mask.resize((toned.width, BAR * s), Image.LANCZOS)
    out = toned.copy()
    out.paste(page.crop((0, 0, toned.width, BAR * s)), (0, 0), mask)
    for i, (fill, _) in enumerate(LIGHTS):
        cx = round((LIGHT["left"] + LIGHT["size"] / 2 + i * (LIGHT["size"] + LIGHT["gap"])) * s)
        got = out.getpixel((cx, round(BAR / 2 * s)))[:3]
        want = tuple(int(fill[j:j + 2], 16) for j in (1, 3, 5))
        if sum((a - b) ** 2 for a, b in zip(got, want)) ** 0.5 > 40:
            raise SystemExit(f"窗口按钮 {i + 1} 颜色 {got} 和 macOS 的 {fill} 对不上（浏览器框的格子改了？）")
    return out


def mockup_html(m: dict, brand: str, blank: bool) -> str:
    feats = "".join(
        f"<div class='card'><div class='ic'></div><div class='ft'>{'' if blank else t}</div><div class='ln'></div><div class='ln s'></div></div>" for t in m["features"]
    )
    prices = "".join(f"<div class='pc{' hi' if i == 1 else ''}'><div class='dl'>{'' if blank else '$'}</div><div class='ln'></div><div class='ln s'></div></div>" for i in range(3))
    head = "" if blank else f"{m['headline'][0]}<br><span class='acc'>{m['headline'][1] if len(m['headline']) > 1 else ''}</span>"
    phone = "" if blank else f"<div class='tm'>{m['phone']['time']}</div><div class='nm'>{brand.upper()}</div><div class='ic2'>INCOMING CALL</div><div class='dn'>{m['phone']['line']}</div><div class='bt'><i class='r'></i><i class='g'></i></div>"
    return f"""<!doctype html><html><head><meta charset='utf-8'><style>{font_css()}
*{{box-sizing:border-box}}html,body{{margin:0;background:transparent}}
body{{width:{MOCK_W}px;height:{MOCK_H + BAR}px;overflow:hidden;font-family:Inter}}
.bar{{height:{BAR}px;background:#ECEEF2;border-bottom:1px solid #D5D9DF;display:flex;align-items:center;padding:0 0 0 {LIGHT['left']}px}}
.ar{{font:600 15px Inter;color:#8A8F99;margin-left:16px}}
.url{{flex:1;margin:0 70px 0 30px;height:22px;border-radius:11px;background:#fff;border:1px solid #D5D9DF;font:500 13px/20px Inter;color:#4B5563;text-align:center}}
.pg{{position:relative;width:{MOCK_W}px;height:{MOCK_H}px;background:radial-gradient(circle at 60% 0,#2F2766 0,#141833 45%,#0C1022 100%);color:#fff;overflow:hidden}}
.nav{{position:absolute;left:18px;top:6px;height:34px;display:flex;align-items:center;gap:10px;font:700 19px Inter}}
.logo{{width:24px;height:24px;border-radius:6px;background:linear-gradient(135deg,#7C6CF6,#38BDF8)}}
.nb{{position:absolute;top:18px;height:8px;border-radius:4px;background:#3A3F5C}}
.kick{{position:absolute;left:18px;top:62px;border:1px solid #6D5DD3;border-radius:14px;padding:4px 12px;font:700 11px Inter;letter-spacing:.08em;color:#C4B8FF}}
.h1{{position:absolute;left:18px;top:94px;width:480px;font:800 34px/1.12 Inter;letter-spacing:-.01em}}
.acc{{background:linear-gradient(90deg,#A78BFA,#38BDF8);-webkit-background-clip:text;color:transparent}}
.btn{{position:absolute;top:200px;height:36px;border-radius:9px}}
.ph{{position:absolute;left:520px;top:54px;width:212px;height:188px;border-radius:26px;border:2px solid #39407A;background:#161B3A;text-align:center;padding-top:16px}}
.tm{{font:300 40px Inter}}.nm{{font:700 12px Inter;letter-spacing:.15em;margin-top:6px}}.ic2{{font:600 9px Inter;letter-spacing:.14em;color:#9AA0C8;margin-top:4px}}
.dn{{font:600 11px Inter;color:#F59E9E;margin-top:8px}}.bt{{display:flex;justify-content:center;gap:56px;margin-top:12px}}.bt i{{width:30px;height:30px;border-radius:50%}}.r{{background:#EF4444}}.g{{background:#22C55E}}
.row{{position:absolute;left:18px;display:flex;gap:12px}}
.card,.pc{{width:240px;border:1px solid #2E3458;border-radius:12px;background:#171C38;padding:10px 12px}}
.card{{height:80px}}.pc{{height:92px}}.pc.hi{{border-color:#8B5CF6}}
.ic{{width:20px;height:20px;border-radius:6px;background:linear-gradient(135deg,#7C6CF6,#38BDF8)}}
.ft{{font:700 13.5px Inter;margin-top:6px;height:18px}}.ln{{height:6px;border-radius:3px;background:#3A3F5C;margin-top:7px;width:70%}}.ln.s{{width:45%}}
.dl{{font:800 22px Inter;height:28px}}
</style></head><body>
<div class='bar'>{lights_html()}<span class='ar'>‹ ›</span><div class='url'>🔒 example.com</div></div>
<div class='pg'>
 <div class='nav'><div class='logo'></div><span>{brand}</span></div>
 <div class='nb' style='left:470px;width:56px'></div><div class='nb' style='left:540px;width:62px'></div><div class='nb' style='left:616px;width:48px'></div>
 <div style='position:absolute;left:684px;top:10px;width:78px;height:26px;border:1px solid #4A507A;border-radius:7px'></div>
 {'' if blank else f"<div class='kick'>{m['kicker']}</div>"}
 <div class='h1'>{head}</div>
 {'' if blank else "<div class='btn' style='left:18px;width:130px;background:linear-gradient(90deg,#7C3AED,#6366F1)'></div><div class='btn' style='left:160px;width:110px;border:1px solid #4A507A'></div>"}
 <div class='ph'>{phone}</div>
 <div class='row' style='top:258px'>{feats}</div>
 <div class='row' style='top:348px'>{prices}</div>
</div></body></html>"""


def shoot(html: str, w: int, h: int, out: Path) -> Image.Image:
    work = Path(tempfile.mkdtemp(dir=work_root(), prefix="a05-props-"))
    src = work / "page.html"
    src.write_text(html, encoding="utf-8")
    png = work / "shot.png"
    cmd = [chrome(), "--headless", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", f"--force-device-scale-factor={SCALE}",
           f"--window-size={w},{h}", "--default-background-color=00000000", "--virtual-time-budget=2000", f"--screenshot={png}", f"file://{src}"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not png.exists():
        raise SystemExit(f"截图失败 {out.name}：{r.stderr[-400:]}")
    im = Image.open(png).convert("RGBA")
    for f in work.iterdir():
        f.unlink()
    work.rmdir()
    return im


def two_tone(im: Image.Image, ink: tuple[int, int, int], lift: float = 0.18) -> Image.Image:
    """双色印（T4）：灰度 → 从墨色印到暖白纸。lift 把最暗处提一点，深色主角不压出死黑（T3 深色上限）"""
    a = np.asarray(im.convert("RGB"), np.float32)
    g = (a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114) / 255
    g = lift + (1 - lift) * g
    out = np.array(ink, np.float32) + (np.array(PAPER, np.float32) - np.array(ink, np.float32)) * g[..., None]
    out *= 1.03
    res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    res.putalpha(im.getchannel("A"))
    return res


def torn_print(im: Image.Image, out: Path, seed: int) -> None:
    flat = Image.new("RGB", im.size, PAPER)
    flat.paste(im, (0, 0), im)
    work = Path(tempfile.mkdtemp(dir=work_root(), prefix="a05-edge-"))
    src = work / "in.png"
    flat.save(src)
    env = dict(os.environ)
    env.setdefault("UV_CACHE_DIR", "/Volumes/MySSD/80-Runtime/dev-cache/uv")
    r = subprocess.run([str(PARTS), "make", "edge", "--style", "torn", "--in", str(src), "--scale", str(SCALE), "--seed", str(seed), "--width", str(MOCK_W), "--out", str(out)],
                       capture_output=True, text=True, env=env)
    src.unlink()
    work.rmdir()
    if r.returncode != 0:
        raise SystemExit(f"parts make edge 失败：{r.stderr[-600:]}")
    info = json.loads(r.stdout.strip().splitlines()[-1])
    want = [(MOCK_W + 2 * EDGE) * SCALE, (MOCK_H + BAR + 2 * EDGE) * SCALE]
    if list(info["size"]) != want:
        raise SystemExit(f"撕边印纸尺寸 {info['size']} 和模板的格子 {want} 对不上（EDGE 改了？）")


def make_mockup(spec: dict, out: Path) -> None:
    m = spec["mockup"]
    page = shoot(mockup_html(m, spec["brand"], bool(spec.get("blank"))), MOCK_W, MOCK_H + BAR, out)
    page = page.resize(((MOCK_W) * SCALE, (MOCK_H + BAR) * SCALE))
    ink = FADED if spec.get("print") == "faded" else INK
    torn_print(keep_lights(two_tone(page, ink, 0.18 if ink == INK else 0.0), page), out, 7)


def make_flip(spec: dict, out_dir: Path) -> None:
    """换名翻牌：网页抬头的品牌名横向压扁再展开成新名字（8 帧）"""
    m = spec["mockup"]
    a = two_tone(shoot(mockup_html(m, spec["from"], False), MOCK_W, MOCK_H + BAR, out_dir / "a.png"), INK)
    b = two_tone(shoot(mockup_html(m, spec["to"], False), MOCK_W, MOCK_H + BAR, out_dir / "b.png"), INK)
    x, y, w, h = 18, 6, 190, 34
    box = (x * SCALE, (BAR + y) * SCALE, (x + w) * SCALE, (BAR + y + h) * SCALE)
    ca, cb = a.crop(box), b.crop(box)
    bg = a.getpixel((box[0] + 2, box[1] + 2))
    n = spec["frames"]
    out_dir.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        p = i / (n - 1)
        src = ca if p < 0.5 else cb
        k = abs(np.cos(p * np.pi))
        fr = Image.new("RGBA", src.size, bg)
        ww = max(1, int(src.width * k))
        fr.paste(src.resize((ww, src.height)), ((src.width - ww) // 2, 0))
        fr.save(out_dir / f"f-{i:02d}.png")


def make_cardflip(spec: dict, media: Path, out_dir: Path) -> None:
    """卡片翻面：牛皮纸背面压扁 → 正面（卡纸 + 图）展开（含投影，帧比卡片四周大 30）"""
    w, h = spec["width"] * SCALE, spec["height"] * SCALE
    back = Image.open(media / spec["back"]).convert("RGBA").resize((w, h))
    front = Image.open(media / spec["front"]).convert("RGBA").resize((w, h))
    face = Image.open(media / spec["face"]).convert("RGBA").resize((w - 28 * SCALE, h - 28 * SCALE))
    front.alpha_composite(face, (14 * SCALE, 14 * SCALE))
    pad = 30 * SCALE
    n = spec["frames"]
    out_dir.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        p = i / (n - 1)
        src = back if p < 0.5 else front
        k = max(0.02, abs(np.cos(p * np.pi)))
        ww = max(1, int(w * k))
        card = src.resize((ww, h))
        fr = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
        m = Image.new("L", fr.size, 0)
        m.paste(card.getchannel("A"), (pad + (w - ww) // 2 + 6 * SCALE, pad + 10 * SCALE))
        m = m.filter(ImageFilter.GaussianBlur(12 * SCALE))
        sh = Image.new("RGBA", fr.size, SHADOW + (0,))
        sh.putalpha(Image.fromarray((np.asarray(m, np.float32) * 0.42).astype(np.uint8)))
        fr.alpha_composite(sh)
        fr.alpha_composite(card, (pad + (w - ww) // 2, pad))
        fr.save(out_dir / f"f-{i:02d}.png")


SWATCH = {
    "neon-gradient": "background:linear-gradient(120deg,#3B0A7A,#7E22CE 55%,#C026D3);color:#fff;font:800 24px/1.1 Inter;padding:22px;"
                     "box-shadow:inset 0 0 60px rgba(232,121,249,.6)",
    "cream-italic": "background:#F3EBDD;color:#2B2622;font:italic 400 25px/1.15 Georgia,serif;padding:22px;border-top:1px solid #8C7F6E",
    "brutalist": "background:#FFF7E0;color:#111;font:900 23px/1.1 'Arial Black',Inter;padding:18px;",
    # 「用了设计技能」的成品页：深色抬头条、粗衬线大字、珊瑚色按钮，和深色示意网页小样一样醒目
    "studio": "background:#F3EBDD;color:#F3EBDD;font:700 30px/1.05 Georgia,serif;padding:22px;",
}


def make_swatch(spec: dict, out: Path) -> Image.Image:
    w, h = spec["width"], spec["height"]
    extra = ""
    if spec["swatch"] == "brutalist":
        extra = ("<div style='position:absolute;left:14px;top:14px;right:70px;height:62px;border:4px solid #111;box-shadow:6px 6px 0 #111;background:#fff'></div>"
                 "<div style='position:absolute;right:16px;top:20px;width:40px;height:40px;border-radius:50%;background:#FACC15;border:3px solid #111'></div>"
                 "<div style='position:absolute;right:22px;bottom:18px;width:54px;height:30px;background:#F472B6;border:3px solid #111;transform:rotate(9deg);box-shadow:4px 4px 0 #111'></div>"
                 "<div style='position:absolute;left:14px;bottom:22px;width:96px;height:30px;background:#111;box-shadow:5px 5px 0 #F472B6'></div>")
    if spec["swatch"] == "neon-gradient":
        extra = "<div style='position:absolute;left:22px;bottom:20px;width:110px;height:16px;border-radius:8px;background:#F0ABFC;box-shadow:0 0 18px #F0ABFC'></div>"
    if spec["swatch"] == "studio":
        # 成品网页：装同一种浏览器框（标题栏 + 三个窗口按钮 + example.com），按小样宽度等比缩小
        k = w / MOCK_W * 2.2
        bar = round(BAR * k)
        extra = (f"<div style='position:absolute;left:0;top:0;right:0;height:{bar}px;background:#ECEEF2;border-bottom:1px solid #D5D9DF;display:flex;align-items:center;padding-left:{LIGHT['left'] * k:.1f}px;z-index:2'>"
                 f"{lights_html(k)}<div style='flex:1;margin:0 {30 * k:.0f}px 0 {24 * k:.0f}px;height:{22 * k:.1f}px;border-radius:{11 * k:.1f}px;background:#fff;border:1px solid #D5D9DF;font:500 {13 * k:.1f}px/{20 * k:.1f}px Inter;color:#4B5563;text-align:center'>example.com</div></div>"
                 f"<div style='position:absolute;left:0;top:{bar}px;right:0;height:52%;background:#1F1B16'></div>"
                 f"<div style='position:absolute;left:22px;top:{bar + 10}px;font:600 10px Inter;letter-spacing:.2em;color:#E4572E'>UPTIME · ON CALL</div>"
                 "<div style='position:absolute;left:22px;bottom:46px;width:60%;height:8px;background:#2B2622'></div>"
                 "<div style='position:absolute;left:22px;bottom:30px;width:42%;height:8px;background:#8C7F6E'></div>"
                 "<div style='position:absolute;right:22px;bottom:24px;width:84px;height:30px;border-radius:6px;background:#E4572E'></div>")
    if spec["swatch"] == "cream-italic":
        extra = "<div style='position:absolute;left:22px;top:10px;font:600 10px Inter;letter-spacing:.2em;color:#8C7F6E'>VOL. III · ESSAYS</div>"
    html = (f"<!doctype html><html><head><meta charset='utf-8'><style>{font_css()}html,body{{margin:0}}body{{width:{w}px;height:{h}px;overflow:hidden}}"
            f".s{{position:relative;width:{w}px;height:{h}px;{SWATCH[spec['swatch']]}}}</style></head><body><div class='s'>{extra}"
            f"<div style='position:absolute;left:22px;top:{30 if spec['swatch']=='brutalist' else (round(BAR * w / MOCK_W * 2.2) + 30 if spec['swatch']=='studio' else 34)}px;width:{w - 44 - (70 if spec['swatch']=='brutalist' else 0)}px'>{spec['text']}</div></div></body></html>")
    return shoot(html, w, h, out)


def check_contrast(spec: dict, out: Path) -> None:
    """模板要求醒目的图（记分板选手卡）：出图后亮度标准差不够就报错，说清差多少。"""
    need = spec.get("minContrast")
    if need is None:
        return
    lum = np.asarray(Image.open(out).convert("L"), dtype=float)
    got = float(lum.std())
    if got < need:
        out.unlink(missing_ok=True)
        raise SystemExit(f"{out.name}：图太淡，亮度标准差 {got:.0f}，模板要求至少 {need}（和示意网页小样一样醒目）；换一张深浅对比更强的图或风格小样")


def make_image(spec: dict, out: Path) -> None:
    w, h = spec["width"] * SCALE, spec["height"] * SCALE
    if "swatch" in spec:
        make_swatch(spec, out).resize((w, h)).save(out)
        check_contrast(spec, out)
        return
    src = Image.open(MEDIA / spec["src"]).convert("RGBA")
    x, y, cw, ch = spec["crop"]
    im = src.crop((x, y, x + cw, y + ch))
    want = w / h
    if im.width / im.height > want:
        nw = int(im.height * want)
        im = im.crop(((im.width - nw) // 2, 0, (im.width - nw) // 2 + nw, im.height))
    else:
        nh = int(im.width / want)
        im = im.crop((0, (im.height - nh) // 2, im.width, (im.height - nh) // 2 + nh))
    im.resize((w, h), Image.LANCZOS).save(out)
    check_contrast(spec, out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("props")
    ap.add_argument("--props-dir", required=True, help="素材根下放贴图的目录（spec.json 的 props）")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if not MEDIA.is_dir():
        raise SystemExit("缺少 RAYCHUI_MEDIA_ROOT，或目录不存在（MySSD 没挂载？）")
    items = json.loads(Path(a.props).read_text())
    out_root = MEDIA / a.props_dir
    out_root.mkdir(parents=True, exist_ok=True)
    stamp_file = out_root / ".props.json"
    done = json.loads(stamp_file.read_text()) if stamp_file.exists() else {}
    # 卡片翻面要用到别的贴图，排在最后
    order = sorted(items.items(), key=lambda kv: kv[1]["kind"] == "cardflip")
    made = 0
    CODE = hashlib.sha256(Path(__file__).read_bytes()).digest()
    for name, spec in order:
        # 画法改了（本文件变了）也要重出：把本文件的校验值算进去
        # 引用的源图（卡片图、翻面的正反面）内容改了也要重出：同名换内容时只看 spec 会误用旧贴图
        srcs = b"".join(hashlib.sha256((MEDIA / spec[k]).read_bytes()).digest() for k in ("src", "back", "front", "face")
                        if isinstance(spec.get(k), str) and (MEDIA / spec[k]).is_file())
        key = hashlib.sha256(json.dumps(spec, sort_keys=True).encode() + CODE + srcs).hexdigest()
        target = out_root / (name if spec["kind"] in ("flip", "cardflip") else f"{name}.png")
        if not a.force and done.get(name) == key and target.exists():
            continue
        kind = spec["kind"]
        if kind == "sheet":
            img, sh = sheet(spec["paper"], spec["width"], spec["height"], spec["seed"])
            if spec.get("label"):
                stamp_label(img, spec["label"])
            img.save(out_root / f"{name}.png")
            sh.save(out_root / f"{name}-shadow.png")
        elif kind == "mockup":
            make_mockup(spec, target)
        elif kind == "flip":
            make_flip(spec, target)
        elif kind == "cardflip":
            make_cardflip(spec, MEDIA, target)
        elif kind == "image":
            make_image(spec, target)
        else:
            raise SystemExit(f"不认识的贴图类型 {kind}（{name}）")
        done[name] = key
        made += 1
        print(f"做好 {name}", flush=True)
    stamp_file.write_text(json.dumps(done, indent=1))
    print(f"共 {len(items)} 张，这次做了 {made} 张，放在 {out_root}")


if __name__ == "__main__":
    sys.exit(main())
