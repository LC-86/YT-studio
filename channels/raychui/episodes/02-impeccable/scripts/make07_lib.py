"""第 07 步出图的公用部分：HTML 外壳、无头浏览器截图、部件库贴图工序。

画面都是按稿件自己画的示意（HTML + CSS + 内联 SVG），用无头 Chrome 按 2 倍像素截图，
再交给纸面部件库的贴图工序（`parts make edge|stamp|sticky`）加撕边、投影，或做印章、便签纸。
印刷体用 v11 素材里的 Inter（SIL OFL），手写体用 Kalam、Permanent Marker（同在 v11 字体目录）。
"""

from __future__ import annotations

import glob
import hashlib
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
EPISODE = "episodes/02-impeccable"
OUT_REL = f"{EPISODE}/assets"
OUT = MEDIA / OUT_REL
FONTS = MEDIA / "reference/v11/assets/fonts"
REPO_CH = Path(__file__).resolve().parents[3]  # channels/raychui
PARTS = REPO_CH / "parts" / "parts"
SCALE = 2  # 截图倍数：显示 1 像素 = 成图 2 像素（1080P 下镜头最大放大 1.5 倍，2 倍够用）
EDGE_PAD = 36  # parts make edge --style torn 在内容四周多出的显示像素（成图里是 72）


def work_root() -> Path:
    root = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
    parts = root.parts
    if len(parts) > 2 and parts[1] == "Volumes" and not Path("/", parts[1], parts[2]).is_dir():
        raise SystemExit(f"工作目录所在的盘没挂载：{root}")
    return root


def chrome() -> str:
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    base = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "/Volumes/MySSD/80-Runtime/dev-cache/playwright")
    hits = sorted(glob.glob(f"{base}/chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell"))
    if not hits:
        raise SystemExit("找不到 chrome-headless-shell（设 CHROME 或 PLAYWRIGHT_BROWSERS_PATH）")
    return hits[-1]


FONT_CSS = "\n".join(
    [
        *[
            f"@font-face{{font-family:Inter;src:url('file://{FONTS}/Inter-{w}.ttf');font-weight:{w}}}"
            for w in (400, 500, 600, 700, 800)
        ],
        f"@font-face{{font-family:Kalam;src:url('file://{FONTS}/Kalam-Bold.ttf');font-weight:700}}",
        f"@font-face{{font-family:Marker;src:url('file://{FONTS}/PermanentMarker-Regular.ttf')}}",
        f"@font-face{{font-family:Caveat;src:url('file://{FONTS}/Caveat-Bold.ttf')}}",
        f"@font-face{{font-family:Slab;src:url('file://{FONTS}/AlfaSlabOne-Regular.ttf')}}",
        f"@font-face{{font-family:Elite;src:url('file://{FONTS}/SpecialElite-Regular.ttf')}}",
        f"@font-face{{font-family:Anton;src:url('file://{FONTS}/Anton-Regular.ttf')}}",
        f"@font-face{{font-family:Archivo;src:url('file://{FONTS}/ArchivoBlack-Regular.ttf')}}",
    ]
)

BASE_CSS = """
:root{--navy:#1B2A4A;--coral:#D97757;--coralD:#B0543A;--ink:#272B33;--grey:#6B7280;--light:#9CA3AF;
--rule:#D9DCE1;--paper:#FDFCF8;--bar:#DFE2E7;--green:#2F8F5B;--red:#D9443A}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:transparent}
body{font-family:Inter,sans-serif;color:var(--ink);-webkit-font-smoothing:antialiased}
.root{position:relative;overflow:hidden;background:var(--paper)}
.clear{background:transparent}
.abs{position:absolute}
.row{display:flex;align-items:center}
.col{display:flex;flex-direction:column}
.bar{height:8px;border-radius:4px;background:var(--bar)}
.hand{font-family:Kalam;font-weight:700}
.marker{font-family:Marker}
.mono{font-family:Menlo,Monaco,monospace}
.tag{position:absolute;font:600 11px/1 Inter;letter-spacing:.01em;color:#5B6270;background:rgba(255,255,255,.9);
 border:1px solid #CDD1D7;border-radius:4px;padding:4px 7px;white-space:nowrap}
.tag.dark{color:#B8BEC9;background:rgba(10,12,18,.75);border-color:#3A404C}
.tag.br{right:8px;bottom:8px}.tag.bl{left:8px;bottom:8px}.tag.tr{right:8px;top:8px}.tag.tl{left:8px;top:8px}
.chrome{height:30px;background:#ECEEF2;border-bottom:1px solid #D5D9DF;display:flex;align-items:center;padding:0 10px;gap:6px}
.chrome .d{width:9px;height:9px;border-radius:50%}
.chrome .url{flex:1;margin:0 12px;height:19px;border-radius:10px;background:#fff;border:1px solid #D5D9DF;
 font:500 11.5px/17px Inter;color:#4B5563;padding:0 10px;white-space:nowrap;overflow:hidden}
.chrome.dark{background:#20232A;border-color:#2E323A}.chrome.dark .url{background:#14161B;border-color:#2E323A;color:#9AA1AD}
"""


def html_doc(w: float, h: float, body: str, css: str = "", clear: bool = False) -> str:
    bg = "clear" if clear else ""
    return (
        "<!doctype html><html><head><meta charset='utf-8'><style>"
        + FONT_CSS
        + BASE_CSS
        + css
        + f"body{{width:{w}px;height:{h}px;overflow:hidden}}"
        + f".root{{width:{w}px;height:{h}px}}"
        + "</style></head><body>"
        + f"<div class='root {bg}'>{body}</div></body></html>"
    )


def shoot(html: str, w: float, h: float, out: Path, work: Path) -> Path:
    """截一张 2 倍图。w、h 是显示像素。"""
    work.mkdir(parents=True, exist_ok=True)
    src = work / (out.stem + ".html")
    src.write_text(html, encoding="utf-8")
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        chrome(),
        "--headless",
        "--disable-gpu",
        "--in-process-gpu",
        "--hide-scrollbars",
        "--allow-file-access-from-files",
        f"--force-device-scale-factor={SCALE}",
        f"--window-size={round(w)},{round(h)}",
        "--default-background-color=00000000",
        "--virtual-time-budget=2000",
        f"--screenshot={out}",
        f"file://{src}",
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not out.exists():
        raise SystemExit(f"截图失败 {out.name}：{r.stderr[-400:]}")
    return out


def parts(*args: str) -> dict:
    env = dict(os.environ)
    env.setdefault("UV_CACHE_DIR", "/Volumes/MySSD/80-Runtime/dev-cache/uv")
    r = subprocess.run([str(PARTS), *args], capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise SystemExit(f"parts {' '.join(args)} 失败：{r.stderr[-600:]}")
    return json.loads(r.stdout.strip().splitlines()[-1])


def edge(src: Path, out: Path, style: str, seed: int) -> dict:
    return parts("make", "edge", "--style", style, "--in", str(src), "--scale", str(SCALE), "--seed", str(seed), "--out", str(out))


def pmap(fn, items, workers: int = 6):
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(fn, items))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
