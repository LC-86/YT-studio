"""HTML/CSS 素材渲染（第 15 期沿用第 14 期 v6 实战版，无头 Chrome，2x 高清透明 PNG）。

规则（studio-b storyboard.md 5.2）：产品界面、终端、报告卡、便签、演示大字一律写成 HTML/CSS，
经无头 Chrome --force-device-scale-factor=2 截成透明 PNG；不用 PIL 画任何界面或色块。
双层字体：界面 / 终端内部用原生字体（-apple-system 无衬线、SF Mono / Menlo 等宽）；
演示层只用频道字体 Permanent Marker / Anton / Kalam 700（字幕层 Caveat 由底座负责）。

用法：job(name, w, h, body_html, pad) 登记一张图并立即返回素材元数据（w/h 为画布单位）；
flush() 统一并行渲染（按 HTML 内容哈希缓存，未变的不重渲）。
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
FONTS = MEDIA / "stage" / "fonts"
PAPER = MEDIA / "paper"
CHROME = os.environ.get("EP15_HTML_CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
WORK = Path(os.environ.get("EP15_HTML_WORK", "/Volumes/MySSD/80-Runtime/tmp/ep15-scene-html"))

# 频道主题（真相源 stage/src/theme.ts）
HIGHLIGHT = "#FFD23F"
INK = "#26231F"
RED = "#C0392B"
NAVY = "#1F2A44"

BASE_CSS = f"""
@font-face{{font-family:'Permanent Marker';src:url('file://{FONTS}/PermanentMarker-Regular.ttf')}}
@font-face{{font-family:'Kalam';font-weight:700;src:url('file://{FONTS}/Kalam-Bold.ttf')}}
@font-face{{font-family:'Anton';src:url('file://{FONTS}/Anton-Regular.ttf')}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{background:transparent;overflow:hidden;-webkit-font-smoothing:antialiased}}
.ui{{font-family:-apple-system,'SF Pro Text','Helvetica Neue',sans-serif}}
.mono{{font-family:'SF Mono',Menlo,monospace}}
.marker{{font-family:'Permanent Marker'}}
.kalam{{font-family:'Kalam';font-weight:700}}
.anton{{font-family:'Anton'}}
.abs{{position:absolute}}
"""

JOBS: dict[str, tuple[str, int, int, Path]] = {}


def paper(rel: str) -> str:
    return f"file://{PAPER / rel}"


def job(name: str, w: float, h: float, body: str, out_dir: Path, css: str = "", pad: float = 0.0) -> dict:
    """登记一张 HTML 素材。w/h 含 pad（画布单位，渲染为 2 倍像素）。"""
    W, H = int(round(w)), int(round(h))
    html = (f"<!doctype html><html><head><meta charset='utf-8'><style>{BASE_CSS}"
            f"body{{width:{W}px;height:{H}px;position:relative}}{css}</style></head>"
            f"<body>{body}</body></html>")
    JOBS[name] = (html, W, H, out_dir / f"{name}.png")
    return dict(w=W, h=H, pad=pad)


SAFE = 160


def _render(item):
    name, (html, W, H, out) = item
    # v2：窗口多留 SAFE 像素再裁回 W×H，避开无头 Chrome 底部偶发的未绘制区块（第 14 期 v6 工作台左下破洞）
    digest = hashlib.sha256(f"v2|{W}x{H}|{html}".encode()).hexdigest()
    stamp = WORK / "cache" / f"{name}.sha"
    if out.exists() and stamp.exists() and stamp.read_text() == digest:
        return name, False
    d = WORK / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.html").write_text(html, encoding="utf-8")
    shot = d / "shot.png"
    for _ in range(3):
        if shot.exists():
            shot.unlink()
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                        "--no-default-browser-check", f"--user-data-dir={d / 'prof'}", "--force-device-scale-factor=2",
                        "--default-background-color=00000000", "--virtual-time-budget=1500",
                        f"--window-size={W},{H + SAFE}", f"--screenshot={shot}", f"file://{d / 'a.html'}"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
        if shot.exists() and shot.stat().st_size > 0:
            break
    else:
        raise RuntimeError(f"HTML 素材渲染失败：{name}")
    from PIL import Image
    with Image.open(shot) as im:
        im.convert("RGBA").crop((0, 0, W * 2, H * 2)).save(out)
    shot.unlink()
    shutil.rmtree(d, ignore_errors=True)
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.write_text(digest)
    return name, True


def flush(workers: int = 6) -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(workers) as ex:
        done = list(ex.map(_render, JOBS.items()))
    return sum(1 for _, fresh in done if fresh)


def cleanup():
    shutil.rmtree(WORK, ignore_errors=True)
