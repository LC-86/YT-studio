"""HTML/CSS 素材渲染（沿用第 14、15 期的规格：2x 透明 PNG、双层字体、按内容哈希缓存）。

本期把逐张启动 Chrome 换成一次启动、批量截图（shoot.cjs），并支持逐帧序列（翻页、3D 小场景修正）。
界面、机器、纸张一律 HTML/CSS/SVG，不用 PIL 画。
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
FONTS = MEDIA / "stage" / "fonts"
PAPER = MEDIA / "paper"
WORK = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep16-html"

BASE_CSS = f"""
@font-face{{font-family:'Permanent Marker';src:url('file://{FONTS}/PermanentMarker-Regular.ttf')}}
@font-face{{font-family:'Kalam';font-weight:700;src:url('file://{FONTS}/Kalam-Bold.ttf')}}
@font-face{{font-family:'Anton';src:url('file://{FONTS}/Anton-Regular.ttf')}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{background:transparent;overflow:hidden;-webkit-font-smoothing:antialiased}}
.ui{{font-family:-apple-system,'SF Pro Text','Helvetica Neue',sans-serif}}
.mono{{font-family:'SF Mono',Menlo,monospace;white-space:pre}}
.marker{{font-family:'Permanent Marker';white-space:nowrap}}
.kalam{{font-family:'Kalam';font-weight:700;white-space:nowrap}}
.anton{{font-family:'Anton';white-space:nowrap}}
.a{{position:absolute}}
"""
JOBS: dict[str, dict] = {}


def job(name: str, w: float, h: float, body: str, out_dir: Path, css: str = "", frames: int = 1, script: str = "") -> dict:
    W, H = int(round(w)), int(round(h))
    html = (f"<!doctype html><html><head><meta charset='utf-8'><style>{BASE_CSS}body{{width:{W}px;height:{H}px;position:relative}}{css}</style></head>"
            f"<body>{body}<script>{script}</script></body></html>")
    out = out_dir / (f"{name}/f-%03d.png" if frames > 1 else f"{name}.png")
    JOBS[name] = dict(html=html, w=W, h=H, out=str(out), frames=frames)
    return dict(w=W, h=H)


def flush() -> int:
    (WORK / "cache").mkdir(parents=True, exist_ok=True)
    todo, stamps = [], []
    for name, j in JOBS.items():
        digest = hashlib.sha256(f"{j['w']}x{j['h']}|{j['frames']}|{j['html']}".encode()).hexdigest()
        stamp, last = WORK / "cache" / f"{name}.sha", Path(j["out"].replace("%03d", f"{j['frames'] - 1:03d}"))
        if last.exists() and stamp.exists() and stamp.read_text() == digest:
            continue
        last.parent.mkdir(parents=True, exist_ok=True)
        page = WORK / f"{name}.html"
        page.write_text(j["html"], encoding="utf-8")
        todo.append(dict(j, html=str(page)))
        stamps.append((stamp, digest))
    if todo:
        (WORK / "jobs.json").write_text(json.dumps(todo), encoding="utf-8")
        env = dict(os.environ, PLAYWRIGHT_BROWSERS_PATH="/Volumes/MySSD/80-Runtime/dev-cache/playwright", TMPDIR=str(WORK))
        subprocess.run(["node", str(Path(__file__).with_name("shoot.cjs")), str(WORK / "jobs.json")], check=True, env=env)
        for s, d in stamps:
            s.write_text(d)
    return len(todo)
