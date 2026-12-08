"""第二期样片 P18–P22：按《样片制作卡.md》第 2、3 节做新图层和两个新音效，写进大文件库，改写本目录的 media.sha256。

    cd channels/raychui/episodes/02-impeccable/sample-p18-p22
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I scripts/make_assets.py

图层的画法同本期第 07 步（scripts/make07_lib.py）：HTML + 内联 SVG，无头 Chrome 按 2 倍像素截图；
报纸底版另用纸面部件库加撕边和投影。都是示意，屏显英文照稿件和《素材交接.md》。
输出：$RAYCHUI_MEDIA_ROOT/episodes/02-impeccable/sample-p18-p22/assets/*.png、sfx/made/*.wav、assets/info.json。
"""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SAMPLE = HERE.parent
sys.path.insert(0, str(SAMPLE.parent / "scripts"))
from make07_lib import EDGE_PAD, MEDIA, SCALE, edge, html_doc, sha256, shoot, work_root  # noqa: E402

REL = "episodes/02-impeccable/sample-p18-p22"
OUT = MEDIA / REL / "assets"
SFX = MEDIA / REL / "sfx" / "made"
V4 = MEDIA / "episodes/02-impeccable/assets"
SR = 48000

NAVY = "#1B2A4A"


def svg(w, h, inner):
    return f"<svg width='{w}' height='{h}' viewBox='0 0 {w} {h}' xmlns='http://www.w3.org/2000/svg' style='position:absolute;left:0;top:0'>{inner}</svg>"


TAG = "<div class='tag {pos}' style='{extra}'>Illustration</div>"

# ---------------------------------------------------------------- 秒表指针（表盘是布局里的 path，见 build.py 的 DIAL）
# 表盘 160×180：圆心 (80, 102)，半径 66；12 格刻度，一秒走一格（30°）
DIAL_C, DIAL_R = (80, 102), 66


def hand(k):
    a = math.radians(k * 30)
    x, y = DIAL_C[0] + 50 * math.sin(a), DIAL_C[1] - 50 * math.cos(a)
    return svg(160, 180, f"<line x1='{DIAL_C[0]}' y1='{DIAL_C[1]}' x2='{x:.1f}' y2='{y:.1f}' stroke='#D97757' stroke-width='5' stroke-linecap='round'/>"
                         f"<circle cx='{DIAL_C[0]}' cy='{DIAL_C[1]}' r='6' fill='{NAVY}'/>")


LAYERS: dict[str, tuple[float, float, str]] = {f"stopwatch-hand-{k}": (160, 180, hand(k)) for k in range(4)}

# ---------------------------------------------------------------- 原则板：书封、名字、小字、Contrast
LAYERS["williams-cover"] = (180, 240, f"""<div class='abs' style='left:0;top:0;width:180px;height:240px;border-radius:3px 8px 8px 3px;background:#F2C14E;box-shadow:inset 8px 0 0 rgba(0,0,0,.12);padding:16px 14px 0 20px'>
 <div style='font:800 20px/1.08 Inter;color:{NAVY}'>The Non-Designer's Design Book</div>
 <div class='abs' style='left:20px;top:122px;width:54px;height:54px;background:{NAVY}'></div><div class='abs' style='left:82px;top:156px;width:20px;height:20px;background:{NAVY}'></div>
 <div class='abs' style='left:20px;top:188px;font:600 13px Inter;color:{NAVY}'>Robin Williams</div>
 {TAG.format(pos='bl', extra='left:20px;bottom:8px;font-size:9.5px;padding:3px 5px')}</div>""")
LAYERS["williams-name"] = (240, 60, f"<div class='abs' style='left:0;top:0;height:60px;display:flex;align-items:center;font:800 28px/1 Inter;color:{NAVY};white-space:nowrap'>Robin Williams</div>")
LAYERS["williams-note"] = (240, 30, "<div class='abs' style='left:0;top:0;height:30px;display:flex;align-items:center;font:500 16.5px/1 Inter;color:#6B7280;white-space:nowrap'>the designer, not the actor</div>")
LAYERS["williams-contrast"] = (240, 70, "<div class='abs' style='left:0;top:0;height:70px;display:flex;align-items:center;font:800 48px/1 Inter;color:#272B33;white-space:nowrap'>Contrast</div>")


# ---------------------------------------------------------------- 报纸：底版（撕边另加）、头条、三栏小新闻
def bars(widths, color, h=7, gap=9):
    return "".join(f"<div style='width:{w}px;height:{h}px;border-radius:{h / 2}px;background:{color};margin-top:{gap}px'></div>" for w in widths)


LAYERS["news-sheet"] = (540, 420, f"""<div style='position:absolute;inset:0;background:#F4F1E8'></div>
<div class='abs' style='left:20px;right:20px;top:12px;text-align:center;font:400 34px/1 Slab;color:#1A1A1A'>DAILY NEWS</div>
<div class='abs' style='left:20px;right:20px;top:56px;border-top:3px double #1A1A1A;border-bottom:1px solid #1A1A1A;height:12px'></div>
<div class='abs' style='left:20px;right:20px;top:275px;border-top:1px solid #8D877A'></div>
<div class='tag br' style='right:6px;bottom:3px;font-size:9px;padding:2px 5px'>Illustration</div>""")
TYPHOON = ("<path d='M82 95 m-46 0 a46 46 0 1 1 46 46 M82 95 m-28 0 a28 28 0 1 1 28 28 M82 95 m-11 0 a11 11 0 1 1 11 11' "
           "fill='none' stroke='#6E6A60' stroke-width='5' stroke-linecap='round'/>"
           "<path d='M24 52 q10 -12 22 -6 M128 150 q-8 12 -22 8' fill='none' stroke='#8D877A' stroke-width='3' stroke-linecap='round'/>")
LAYERS["news-headline"] = (500, 190, f"""<div class='abs' style='left:0;top:6px;width:336px;font:800 32px/1.04 Georgia,serif;letter-spacing:-.01em;color:#111'>Typhoon makes landfall tomorrow</div>
<div class='abs' style='left:0;top:88px;width:320px'>{bars([316, 290, 316, 300, 230], '#B9B4A8', 7, 10)}</div>
<div class='abs' style='left:336px;top:6px;width:164px;height:180px;background:#D9D5CA'>{svg(164, 180, TYPHOON)}</div>""")
LAYERS["news-small"] = (500, 120, "".join(
    f"<div class='abs' style='left:{x}px;top:4px;width:150px'><div style='width:{w}px;height:11px;border-radius:2px;background:#8D877A'></div>{bars(b, '#B9B4A8', 6, 9)}</div>"
    for x, w, b in [(0, 110, [150, 140, 150, 120, 90]), (175, 96, [150, 146, 130, 150, 80]), (350, 120, [146, 150, 136, 150, 104])]))

# ---------------------------------------------------------------- AI 功能区：框、三张无标题卡、三个标题
LAYERS["E-frame"] = (770, 565, """<div class='abs' style='left:2px;top:2px;right:2px;bottom:2px;border:2px solid #D5D9DF;border-radius:18px;background:#F6F7F9'></div>
<div class='abs' style='left:30px;top:10px;height:35px;display:flex;align-items:center;font:800 26px/1 Inter;color:#272B33'>Features</div>
<div class='tag br' style='right:12px;bottom:8px;font-size:10px;padding:3px 6px'>Illustration</div>""")
ICONS = {
    "bolt": "<path d='M14 2 L5 14 h6 l-2 8 9-12 h-6 z' fill='none' stroke='#fff' stroke-width='2' stroke-linejoin='round'/>",
    "shield": "<path d='M12 2 L20 5 v6 c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5z' fill='none' stroke='#fff' stroke-width='2' stroke-linejoin='round'/>",
    "layers": "<path d='M12 3 2 8l10 5 10-5z M2 13l10 5 10-5 M2 17l10 5 10-5' fill='none' stroke='#fff' stroke-width='2' stroke-linejoin='round'/>",
}
for k, ic in enumerate(("bolt", "shield", "layers"), 1):
    LAYERS[f"E-card{k}"] = (200, 475, f"""<div class='abs' style='left:1px;top:1px;right:1px;bottom:1px;border:1.5px solid #DDE1E7;border-radius:16px;background:#fff'></div>
<div class='abs' style='left:76px;top:91px;width:48px;height:48px;border-radius:13px;background:linear-gradient(135deg,#6366F1,#06B6D4);display:flex;align-items:center;justify-content:center'>
 <svg width='26' height='26' viewBox='0 0 24 24'>{ICONS[ic]}</svg></div>
<div class='abs' style='left:22px;top:166px'>{bars([150, 132, 156, 140, 112, 150, 128, 96], '#DFE2E7', 8, 13)}</div>
<div class='abs' style='left:20px;right:20px;bottom:30px;height:44px;border-radius:11px;border:1.5px solid #C7CCF5'></div>""")
for k, title in enumerate(("Lightning Fast", "Enterprise Secure", "Built to Scale"), 1):
    LAYERS[f"E-title{k}"] = (180, 45, f"<div class='abs' style='left:0;top:0;width:180px;height:45px;display:flex;align-items:center;justify-content:center;font:800 17.5px/1 Inter;color:#272B33;white-space:nowrap'>{title}</div>")

# ---------------------------------------------------------------- 开场页第 1 张功能卡：从 A-generic.png 裁出，与底图逐像素对齐
A_DISPLAY_W = 1090  # A-generic.png 在画布上的显示宽度（制作卡第 1 节）
A_CROP = (120, 964, 568, 1227)  # A-generic.png 原图像素：第 1 张卡（124, 968）–（563, 1222）四周各多留几像素


def crop_card1():
    from PIL import ImageDraw
    src = Image.open(V4 / "A-generic.png").convert("RGBA")
    card = src.crop(A_CROP)
    # 只留卡片本身（圆角矩形），放大时不带出四周的页面底色
    mask = Image.new("L", card.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((3, 3, card.width - 4, card.height - 4), radius=22, fill=255)
    card.putalpha(mask)
    out = OUT / "A-card1.png"
    card.save(out)
    return out


# ---------------------------------------------------------------- 音效


def save_wav(a, path, peak_db=-1.0):
    a = a / np.abs(a).max() * 10 ** (peak_db / 20)
    st = np.stack([a, a], 1).astype(np.float32)
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s16le", str(path)],
                   input=st.tobytes(), check=True)


def load(path, af=None):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path)] + (["-af", af] if af else []) + ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()


def stopwatch_tick3():
    """机械秒表三下滴答（0、1.0、2.0 秒），干、近、无回声：每下是一声短促的金属咔（几个高频衰减共振）+ 18 毫秒后一声更轻的回弹"""
    rng = np.random.default_rng(7)
    t = np.arange(int(0.06 * SR)) / SR

    def click(gain, shift):
        burst = rng.standard_normal(len(t)) * np.exp(-t / 0.0012)
        ring = sum(a * np.sin(2 * np.pi * f * shift * t + p) * np.exp(-t / d)
                   for f, a, d, p in [(3150, 1.0, .007, 0), (4870, .7, .005, .9), (7330, .45, .003, 1.7), (1780, .35, .010, .4)])
        return gain * (0.35 * burst + ring) * np.minimum(1, t / 0.0004)

    tick = click(1.0, 1.0)
    tock = click(0.45, 1.06)
    one = np.zeros(int(0.09 * SR))
    one[: len(tick)] += tick
    i = int(0.018 * SR)
    one[i: i + len(tock)] += tock
    out = np.zeros(int(2.2 * SR))
    for s in (0.0, 1.0, 2.0):
        j = int(round(s * SR))
        out[j: j + len(one)] += one
    save_wav(out, SFX / "stopwatch-tick3.wav")


def cards_drop3():
    """三张纸卡依次轻落：取频道库的轻纸张拍落 card-place-2（主击 191 毫秒），一下比一下高一个半音，
    主击落在 0.45、0.60、0.75 秒（卡片从 0、0.15、0.30 秒起滑落 0.45 秒，落到位那一下出声）；高频收一点，更轻更软"""
    base = MEDIA / "sfx/kenney/card-place-2.wav"
    hit = 0.191
    out = np.zeros(int(0.9 * SR))
    for k, land in enumerate((0.45, 0.60, 0.75)):
        rate = 2 ** (k / 12)
        x = load(base, f"asetrate={SR * rate:.0f},aresample={SR},lowpass=f=6500,highpass=f=120") * (0.8 + 0.1 * k)
        j = int(round((land - hit / rate) * SR))
        n = min(len(x), len(out) - j)
        out[j: j + n] += x[:n]
    f = int(0.01 * SR)
    out[-f:] *= np.linspace(1, 0, f)
    save_wav(out, SFX / "cards-drop3.wav")


# ---------------------------------------------------------------- 出图


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    work = work_root() / "yt-ep02-sample-p18-p22"
    info = {"display": "成图像素 ÷ 2 = 显示像素（画布像素）", "files": {}}
    for name, (w, h, body) in LAYERS.items():
        raw = work / "raw" / f"{name}.png"
        shoot(html_doc(w, h, body, clear=name != "news-sheet"), w, h, raw, work / "html")
        out = OUT / f"{name}.png"
        if name == "news-sheet":
            rec = edge(raw, out, "torn", 241)
            info["files"][name] = {"file": out.name, "size": rec["size"], "window": rec["window"], "display": [rec["size"][0] / SCALE, rec["size"][1] / SCALE],
                                   "content": [w, h], "edge_pad": EDGE_PAD, "edge": f"parts make edge --style torn --scale {SCALE} --seed 241"}
        else:
            shutil.copyfile(raw, out)
            info["files"][name] = {"file": out.name, "size": list(Image.open(out).size), "display": [w, h]}
    card = crop_card1()
    s = A_DISPLAY_W / Image.open(V4 / "A-generic.png").size[0]
    info["files"]["A-card1"] = {"file": card.name, "crop_of": "episodes/02-impeccable/assets/A-generic.png", "crop": list(A_CROP), "display_scale": s,
                                "display": [round((A_CROP[2] - A_CROP[0]) * s, 3), round((A_CROP[3] - A_CROP[1]) * s, 3)]}
    stopwatch_tick3()
    cards_drop3()
    (OUT / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n")
    shutil.rmtree(work, ignore_errors=True)
    files = sorted(p for d in (OUT, SFX) for p in d.iterdir() if p.is_file())
    lines = [f"{sha256(p)}  {p.relative_to(MEDIA)}" for p in files]
    (SAMPLE / "media.sha256").write_text("\n".join(lines) + "\n")
    print(f"{len(files)} 个文件，清单写进 {SAMPLE / 'media.sha256'}")


if __name__ == "__main__":
    main()
