"""本地 HTML 素材批量截图；每次 flush 对应一份完整出生证，不复用脱离 DOM 的 PNG 缓存。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[3] / 'tools/workdir'))
from workroot import work_root

JOBS = []
BASE_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:transparent;overflow:hidden;-webkit-font-smoothing:antialiased}
.ui{font-family:-apple-system,'SF Pro Text','Helvetica Neue',sans-serif}
.mono{font-family:'SF Mono',Menlo,monospace;white-space:pre}
.marker{font-family:'Permanent Marker';white-space:nowrap}
.kalam{font-family:'Kalam';font-weight:700;white-space:nowrap}
.anton{font-family:'Anton';white-space:nowrap}
.a{position:absolute}
"""
if os.environ.get('RAYCHUI_MEDIA_ROOT'):
    fonts = (Path(os.environ['RAYCHUI_MEDIA_ROOT']) / 'stage/fonts').as_uri()
    for family, name, weight in [('Permanent Marker', 'PermanentMarker-Regular', 400),
                                 ('Kalam', 'Kalam-Bold', 700), ('Anton', 'Anton-Regular', 400)]:
        BASE_CSS += f"@font-face{{font-family:'{family}';font-weight:{weight};src:url('{fonts}/{name}.ttf')}}"


def job(name: str, w: float, h: float, body: str, out_dir: Path, css: str = '', frames: int = 1,
        script: str = '', *, kind: str = 'ui', brand_id: str | None = None) -> dict:
    w, h = round(w), round(h)
    html = (f"<!doctype html><meta charset='utf-8'><style>{BASE_CSS}"
            f"body{{width:{w}px;height:{h}px;position:relative}}{css}</style>"
            f"<body>{body}<script>{script}</script></body>")
    out = out_dir / (f'{name}/f-%03d.png' if frames > 1 else f'{name}.png')
    JOBS.append(dict(html=html, w=w, h=h, out=str(out.resolve()), root=str(out_dir.resolve()),
                     frames=frames, kind=kind, brand_id=brand_id))
    return dict(w=w, h=h)


def flush(assets: Path | None = None) -> int:
    if not JOBS:
        return 0
    root = assets or Path(os.path.commonpath([j['root'] for j in JOBS]))
    with tempfile.TemporaryDirectory(dir=work_root(), prefix='matkit-') as tmp:
        jobs = []
        for i, j in enumerate(JOBS):
            page = Path(tmp) / f'{i}.html'
            page.write_text(j['html'], encoding='utf-8')
            jobs.append({**j, 'html': str(page)})
        spec = Path(tmp) / 'jobs.json'
        spec.write_text(json.dumps(jobs), encoding='utf-8')
        subprocess.run(['node', str(Path(__file__).with_name('shoot.cjs')), str(spec), str(root.resolve())],
                       check=True, env={**os.environ, 'TMPDIR': tmp, 'RAYCHUI_TMP': tmp})
    JOBS.clear()
    return len(jobs)
