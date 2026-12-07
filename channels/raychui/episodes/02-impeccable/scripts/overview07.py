"""第 07 步自检总览：把本期新做的贴片、叠加层、印章、便签纸按站排成一页，每项标占位块编号。

    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow python -I scripts/overview07.py [--stills <目录> [--frames <frames.json>]]

写到 $RAYCHUI_MEDIA_ROOT/episodes/02-impeccable/assets-check/：07-总览.html（相对路径引用 ../assets/）和每站一张 07-总览-<站>.png。
--stills 给出底座按写法片段渲出的静帧目录（帧号.png）时，缩成 1280 宽的 JPG 一并排进页尾（便签上的字、印章、圈画都在里面）；
--frames 是 [[帧号, [占位块…]], …]，给了就在每张静帧下标出这一帧要看的占位块。
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make07_lib import MEDIA, OUT, SCALE, html_doc, shoot, work_root  # noqa: E402

CHECK = MEDIA / "episodes/02-impeccable/assets-check"
STATIONS = ["A", "B1", "B2", "C", "D", "E", "F", "G", "I", "J", "M", "stamp", "paper"]
K = 0.75  # 总览里按显示像素的 0.75 倍排


def station_of(name):
    if name.startswith("stamp-"):
        return "stamp"
    if name.startswith("paper-"):
        return "paper"
    return re.match(r"([A-Z]\d?)-", name).group(1)


def cell(name, rec, files):
    w, h = rec["size"]
    dw, dh = rec.get("display_width", w / SCALE) * K, rec.get("display_height", h / SCALE) * K
    ovs = ""
    for oname, orec in files.items():
        if orec.get("overlay_of") and (name == orec["overlay_of"] or name.startswith(orec["overlay_of"] + "-")) and rec.get("window") and not name.startswith(orec["overlay_of"] + "-ov"):
            wx, wy = rec["window"]["x"] / SCALE, rec["window"]["y"] / SCALE
            ovs += f"<img src='../assets/{orec['file']}' style='position:absolute;left:{(wx + orec['content_x']) * K}px;top:{(wy + orec['content_y']) * K}px;width:{orec['width'] * K}px;outline:1px dashed rgba(217,119,87,.7)'>"
    return (
        f"<figure><div style='position:relative;width:{dw}px;height:{dh}px'><img src='../assets/{rec['file']}' style='width:{dw}px;height:{dh}px'>{ovs}</div>"
        f"<figcaption>{name}<span>{round(dw / K)}×{round(dh / K)}</span></figcaption></figure>"
    )


CSS = """
body{margin:0;background:#FAF6EC;font:14px Inter}
section{padding:18px 22px 8px}
h2{font:800 26px Inter;color:#1B2A4A;margin:0 0 10px}
.grid{display:flex;flex-wrap:wrap;gap:14px 18px;align-items:flex-start}
figure{margin:0}
figcaption{font:700 13px Menlo,monospace;color:#B0543A;margin-top:3px}
figcaption span{color:#8A847A;font-weight:500;margin-left:8px}
.still img{width:880px;border:1px solid #D8D2C4}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--frames", default="")
    a = ap.parse_args()
    files = json.loads((OUT / "info.json").read_text())["files"]
    CHECK.mkdir(parents=True, exist_ok=True)
    groups = {s: [] for s in STATIONS}
    for name, rec in files.items():
        if rec.get("overlay_of"):
            continue
        groups[station_of(name)].append(name)
    sections = []
    for s in STATIONS:
        if not groups[s]:
            continue
        cells = "".join(cell(n, files[n], files) for n in groups[s])
        sections.append((s, f"<section id='{s}'><h2>{s}</h2><div class='grid'>{cells}</div></section>"))
    stills = ""
    if a.stills:
        from PIL import Image

        sd = CHECK / "stills"
        shutil.rmtree(sd, ignore_errors=True)
        sd.mkdir()
        ids = {int(f): i for f, i in json.loads(Path(a.frames).read_text())} if a.frames else {}
        figs = ""
        for p in sorted(Path(a.stills).glob("*.png")):
            f = int(p.stem)
            Image.open(p).convert("RGB").resize((1280, 720), Image.LANCZOS).save(sd / f"{p.stem}.jpg", quality=84)
            m, sec = divmod(f / 60, 60)
            cap = f"{int(m)}:{sec:04.1f}（第 {f} 帧）<span>{' '.join(ids.get(f, []))}</span>"
            figs += f"<figure class='still'><img src='stills/{p.stem}.jpg'><figcaption>{cap}</figcaption></figure>"
        stills = f"<section id='stills'><h2>底座静帧（按写法片段渲出）</h2><div class='grid'>{figs}</div></section>"
    html = f"<!doctype html><meta charset='utf-8'><title>第二期第 07 步素材总览</title><style>{CSS}</style>" + "".join(b for _, b in sections) + stills
    (CHECK / "07-总览.html").write_text(html)
    # 每站一张图，方便逐张看
    work = work_root() / "yt-ep02-step07" / "overview"
    work.mkdir(parents=True, exist_ok=True)
    for s, body in sections:
        n = len(groups[s])
        h = {"A": 2200, "paper": 2400, "I": 2700}.get(s, 1500)
        page = html_doc(1800, h, body.replace("../assets/", OUT.as_uri() + "/"), CSS)
        shoot(page, 1800, h, CHECK / f"07-总览-{s}.png", work)
        print(s, n)
    print(CHECK / "07-总览.html")


if __name__ == "__main__":
    main()
