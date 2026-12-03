"""Paper textures, ported from the v11 project's scripts so new episodes get the same look.

Every function here is a v11 recipe with its numbers unchanged; only the inputs (text,
colours, sizes, source images) became parameters and the result is returned instead of
being written into the v11 tree. Sources:
  make_journal_props.py  paper_noise, scissor_mask, drop_shadow, photo_cutout, sticker_border,
                         stamp_texture, make_rect_stamp, make_oval_stamp, make_sticky
  make_props.py          paper_noise (torn variant), torn_mask, make_torn_photo
  make_paper.py          irregular_rect, tape
"""
from __future__ import annotations

import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

CREAM = (255, 253, 248, 255)
INKS = {
    "navy": (35, 52, 90),
    "coral": (180, 78, 55),
    "red": (176, 42, 36),
}
TAPES = {
    "sage": (168, 181, 150),
    "kraft": (196, 154, 96),
    "cream": (210, 200, 170),
}
STICKIES = {
    "yellow": (255, 241, 150, 255),
    "kraft": (244, 222, 186, 255),
    "mint": (222, 232, 214, 255),
    "lined": (255, 252, 245, 255),
    "wide": (255, 250, 235, 255),
}


# ---------- shared (make_journal_props.py) ----------

def paper_noise(im: Image.Image, seed=1, amp=6) -> Image.Image:
    arr = np.array(im.convert("RGBA"))
    rng = np.random.default_rng(seed)
    g = rng.integers(-amp, amp + 1, arr.shape[:2])
    mask = arr[..., 3] > 0
    for c in range(3):
        ch = arr[..., c].astype(np.int16)
        ch[mask] = np.clip(ch[mask] + g[mask], 0, 255)
        arr[..., c] = ch.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def scissor_mask(w, h, seed=3, jag=7, segs_x=16, segs_y=10):
    """Slightly jagged scissor-cut rectangle, not a soft tear."""
    rng = random.Random(seed)
    pts = []

    def edge(count, fn):
        for i in range(count):
            j = jag * (2.6 if rng.random() < 0.16 else 1.0)
            pts.append(fn(i, rng.uniform(-j, j)))

    x0, y0, x1, y1 = 1, 1, w - 2, h - 2
    edge(segs_x, lambda i, r: (x0 + (x1 - x0) * i / segs_x + r * 0.25, y0 + r))
    edge(segs_y, lambda i, r: (x1 + r, y0 + (y1 - y0) * i / segs_y + r * 0.25))
    edge(segs_x, lambda i, r: (x1 - (x1 - x0) * i / segs_x + r * 0.25, y1 + r))
    edge(segs_y, lambda i, r: (x0 + r, y1 - (y1 - y0) * i / segs_y + r * 0.25))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m.filter(ImageFilter.GaussianBlur(0.35)), pts


def drop_shadow(fg: Image.Image, pad=14, ox=4, oy=5, blur=4, alpha=55) -> Image.Image:
    canvas = Image.new("RGBA", (fg.width + pad * 2, fg.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", fg.size, (40, 30, 20, alpha))
    sh.putalpha(ImageChops.multiply(fg.split()[-1], Image.new("L", fg.size, alpha)))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    canvas.paste(sh, (pad + ox, pad + oy), sh)
    canvas.paste(fg, (pad, pad), fg)
    return canvas


# ---------- 撕边与投影 ----------

def photo_cutout(src: Image.Image, content_w, seed=5, border=10, backer=8, jag=6) -> Image.Image:
    """Scissor-cut photo on a slightly larger cream paper backer, with a drop shadow (v11 TV card)."""
    src = src.convert("RGBA")
    h = int(content_w * src.height / src.width)
    photo = src.resize((content_w, h), Image.Resampling.LANCZOS)
    pw, ph = photo.width + border * 2, photo.height + border * 2
    photo_sheet = Image.new("RGBA", (pw, ph), CREAM)
    photo_sheet.paste(photo, (border, border), photo)
    photo_sheet = paper_noise(photo_sheet, seed=seed, amp=5)
    pmask, _ = scissor_mask(pw, ph, seed=seed, jag=jag)
    photo_sheet.putalpha(ImageChops.multiply(photo_sheet.split()[-1], pmask))

    bw, bh = pw + backer * 2 + 6, ph + backer * 2 + 4
    backer_im = paper_noise(Image.new("RGBA", (bw, bh), (255, 250, 240, 255)), seed=seed + 3, amp=7)
    bmask, _ = scissor_mask(bw, bh, seed=seed + 11, jag=jag + 2, segs_x=14, segs_y=9)
    backer_im.putalpha(ImageChops.multiply(backer_im.split()[-1], bmask))

    sheet = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    sheet.alpha_composite(backer_im, (0, 0))
    sheet.alpha_composite(photo_sheet, (backer + 2, backer + 1))
    return drop_shadow(sheet, pad=16, ox=5, oy=6, blur=4.5, alpha=60)


def cutout_window(content_w: int, src_w: int, src_h: int, border=10, backer=8) -> dict:
    """Where the photo sits inside photo_cutout's output (pixels), for a live sticker's window."""
    h = int(content_w * src_h / src_w)
    pad = 16
    return {"x": pad + backer + 2 + border, "y": pad + backer + 1 + border, "width": content_w, "height": h}


def sticker_border(cut: Image.Image, border=7, color=CREAM, seed=2) -> Image.Image:
    """Die-cut sticker: expand alpha, fill with cream, paste original on top."""
    a = cut.split()[-1]
    ring = a.filter(ImageFilter.MaxFilter(border * 2 + 1))
    rng = np.random.default_rng(seed)
    ra = np.array(ring)
    noise = rng.integers(-10, 11, ra.shape)
    ra = np.clip(ra.astype(np.int16) + noise * (ra > 0), 0, 255).astype(np.uint8)
    ring = Image.fromarray(ra, "L").filter(ImageFilter.GaussianBlur(0.6))
    base = Image.new("RGBA", cut.size, (0, 0, 0, 0))
    layer = Image.new("RGBA", cut.size, color)
    base.paste(layer, (0, 0), ring)
    base.alpha_composite(cut)
    return base


def diecut(src: Image.Image, height: int, seed=4) -> Image.Image:
    """Cut-out object (transparent background) as a die-cut sticker with a cream rim and shadow (v11 phone)."""
    phone = src.convert("RGBA")
    scale = height / phone.height
    phone = phone.resize((int(phone.width * scale), height), Image.Resampling.LANCZOS)
    pad = 18
    canvas = Image.new("RGBA", (phone.width + pad * 2, phone.height + pad * 2), (0, 0, 0, 0))
    canvas.paste(phone, (pad, pad), phone)
    sticker = sticker_border(canvas, border=8, color=CREAM, seed=seed)
    return drop_shadow(sticker, pad=18, ox=5, oy=7, blur=5, alpha=58)


def _paper_noise_torn(im: Image.Image, seed=1, amp=8):
    """make_props.py's paper_noise (accepts RGB)."""
    arr = np.array(im)
    if arr.shape[2] == 3:
        arr = np.dstack([arr, np.full(arr.shape[:2], 255, np.uint8)])
    rng = np.random.default_rng(seed)
    g = rng.integers(-amp, amp + 1, arr.shape[:2])
    mask = arr[..., 3] > 0
    for c in range(3):
        ch = arr[..., c].astype(np.int16)
        ch[mask] = np.clip(ch[mask] + g[mask], 0, 255)
        arr[..., c] = ch.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def torn_mask(w, h, seed=1, jag=10, border=0):
    rng = random.Random(seed)
    pts = []
    segs_x, segs_y = 14, 10

    def edge(count, fn):
        for i in range(count):
            j = jag * (2.4 if rng.random() < 0.12 else 1)
            pts.append(fn(i, rng.uniform(-j, j)))

    x0, y0, x1, y1 = border, border, w - 1 - border, h - 1 - border
    edge(segs_x, lambda i, r: (x0 + (x1 - x0) * i / segs_x + r * 0.3, y0 + r))
    edge(segs_y, lambda i, r: (x1 + r, y0 + (y1 - y0) * i / segs_y + r * 0.3))
    edge(segs_x, lambda i, r: (x1 - (x1 - x0) * i / segs_x + r * 0.3, y1 + r))
    edge(segs_y, lambda i, r: (x0 + r, y1 - (y1 - y0) * i / segs_y + r * 0.3))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(0.6))
    return mask, pts


def torn_photo(src: Image.Image, content_w: int, border=22, seed=3, jag=9) -> Image.Image:
    """Photo on cream photo paper with a torn edge and a drop shadow (v11 photo-earth/split/standalone)."""
    src = src.convert("RGBA")
    src = src.resize((content_w, int(content_w * src.height / src.width)), Image.Resampling.LANCZOS)
    bw, bh = src.width + border * 2, src.height + border * 2
    paper = Image.new("RGBA", (bw, bh), CREAM)
    paper = _paper_noise_torn(paper, seed=seed, amp=6)
    paper.paste(src, (border, border), src)
    mask, _ = torn_mask(bw, bh, seed=seed, jag=jag)
    paper.putalpha(ImageChops.multiply(paper.split()[-1], mask))
    pad = 18
    canvas = Image.new("RGBA", (bw + pad * 2, bh + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", paper.size, (40, 30, 20, 70))
    sh.putalpha(ImageChops.multiply(paper.split()[-1], Image.new("L", paper.size, 70)))
    sh = sh.filter(ImageFilter.GaussianBlur(4))
    canvas.paste(sh, (pad + 5, pad + 6), sh)
    canvas.paste(paper, (pad, pad), paper)
    return canvas


# ---------- 印章 ----------

def stamp_texture(base: Image.Image, ink_rgb, seed=1) -> Image.Image:
    """Worn rubber-stamp: missing patches, grain, uneven pressure."""
    arr = np.array(base.convert("RGBA"))
    rng = np.random.default_rng(seed)
    h, w = arr.shape[:2]
    noise = rng.normal(0, 1, (h, w)).astype(np.float32)
    nimg = Image.fromarray(((noise - noise.min()) / (np.ptp(noise) + 1e-6) * 255).astype(np.uint8), "L")
    nimg = nimg.filter(ImageFilter.GaussianBlur(7))
    pressure = np.array(nimg).astype(np.float32) / 255.0
    pressure = 0.62 + 0.5 * pressure
    grain = rng.random((h, w))
    drop = grain < 0.045
    for _ in range(5):
        cx, cy = rng.integers(0, w), rng.integers(0, h)
        rad = rng.uniform(4, 11)
        yy, xx = np.ogrid[:h, :w]
        drop |= (xx - cx) ** 2 + (yy - cy) ** 2 < rad ** 2
    a = arr[..., 3].astype(np.float32)
    a *= pressure
    a[drop] *= 0.15
    arr[..., 0] = ink_rgb[0]
    arr[..., 1] = ink_rgb[1]
    arr[..., 2] = ink_rgb[2]
    arr[..., 3] = np.clip(a, 0, 230).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def rect_stamp(text, font_path: Path, ink=INKS["navy"], size=42, pad=(18, 12), seed=1, rotate=-3) -> Image.Image:
    f = ImageFont.truetype(str(font_path), size)
    tmp = Image.new("L", (8, 8), 0)
    d = ImageDraw.Draw(tmp)
    bbox = d.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    w, h = tw + pad[0] * 2, th + pad[1] * 2 + 8
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rng = random.Random(seed)

    def rect(inset, width):
        x0, y0, x1, y1 = inset, inset, w - 1 - inset, h - 1 - inset
        pts = []
        for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
            pts.append((x + rng.uniform(-1.4, 1.4), y + rng.uniform(-1.4, 1.4)))
        pts.append(pts[0])
        d.line(pts, fill=ink + (255,), width=width)

    rect(3, 4)
    rect(8, 2)
    d.text((pad[0] - bbox[0], pad[1] - bbox[1] + 2), text, font=f, fill=ink + (255,))
    im = stamp_texture(im, ink, seed=seed)
    if rotate:
        im = im.rotate(rotate, expand=True, resample=Image.Resampling.BICUBIC)
    return im


def oval_stamp(lines, font_path: Path, ink=INKS["coral"], size=28, seed=2, rotate=4) -> Image.Image:
    f = ImageFont.truetype(str(font_path), size)
    tmp = Image.new("L", (8, 8), 0)
    d = ImageDraw.Draw(tmp)
    widths, heights = [], []
    for line in lines:
        b = d.textbbox((0, 0), line, font=f)
        widths.append(b[2] - b[0])
        heights.append(b[3] - b[1])
    tw, th = max(widths), sum(heights) + 6 * (len(lines) - 1)
    w, h = tw + 48, th + 36
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((3, 3, w - 4, h - 4), outline=ink + (255,), width=4)
    d.ellipse((9, 9, w - 10, h - 10), outline=ink + (255,), width=2)
    y = (h - th) // 2
    for line, lw, lh in zip(lines, widths, heights):
        d.text(((w - lw) // 2, y), line, font=f, fill=ink + (255,))
        y += lh + 6
    im = stamp_texture(im, ink, seed=seed)
    if rotate:
        im = im.rotate(rotate, expand=True, resample=Image.Resampling.BICUBIC)
    return im


# ---------- 便签 ----------

def sticky(color, w=220, h=200, lined=False, seed=1) -> Image.Image:
    rng = random.Random(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [
        (2 + rng.uniform(-1, 1), 2 + rng.uniform(0, 2)),
        (w - 3 + rng.uniform(-1, 1), 2 + rng.uniform(0, 2)),
        (w - 2 + rng.uniform(-1, 1), h - 2),
        (3 + rng.uniform(-1, 1), h - 2),
    ]
    d.polygon(pts, fill=color)
    im = paper_noise(im, seed=seed, amp=5)
    if lined:
        d = ImageDraw.Draw(im)
        for y in range(36, h - 12, 22):
            d.line((12, y, w - 12, y + rng.uniform(-0.6, 0.6)), fill=(170, 184, 196, 110), width=1)
    arr = np.array(im)
    strip = int(h * 0.09)
    arr[:strip, :, 3] = (arr[:strip, :, 3].astype(np.float32) * 0.88).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")
    return drop_shadow(im, pad=14, ox=3, oy=4, blur=3.5, alpha=48)


# ---------- 胶带 (make_paper.py) ----------

def irregular_rect(d, x, y, w, h, fill, rng, jagged=3):
    pts = []
    for i in range(8):
        pts.append((x + w * i / 7 + rng.uniform(-jagged, jagged), y + rng.uniform(-jagged, jagged)))
    for i in range(1, 6):
        pts.append((x + w + rng.uniform(-jagged, jagged), y + h * i / 6 + rng.uniform(-jagged, jagged)))
    for i in range(7, -1, -1):
        pts.append((x + w * i / 7 + rng.uniform(-jagged, jagged), y + h + rng.uniform(-jagged, jagged)))
    for i in range(5, 0, -1):
        pts.append((x + rng.uniform(-jagged, jagged), y + h * i / 6 + rng.uniform(-jagged, jagged)))
    d.polygon(pts, fill=fill)
    return pts


def tape(color, w=160, h=42, rot=0, seed=0) -> Image.Image:
    rng = random.Random(seed)
    canvas = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    irregular_rect(d, 10, 10, w, h, tuple(color) + (210,), rng, jagged=2)
    arr = np.array(canvas)
    g = np.random.default_rng(seed + 3).integers(-12, 12, arr.shape[:2])
    for c in range(3):
        ch = arr[..., c].astype(np.int16)
        ch += (g * (arr[..., 3] > 0)).astype(np.int16)
        arr[..., c] = np.clip(ch, 0, 255).astype(np.uint8)
    a = arr[..., 3].astype(np.int16)
    a = np.clip(a + g // 2, 0, 230)
    arr[..., 3] = a.astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")
    if rot:
        im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    return im
