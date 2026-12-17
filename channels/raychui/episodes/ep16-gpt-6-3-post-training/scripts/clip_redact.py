"""CL04（HN 帖正文）底部的仓库链接里带着发帖人的用户名，截图时没被打码。裁掉链接那一段，红框坐标不动。

只裁 clip_manifest.json 里登记的 png 和它的预览图，重复运行不会再裁。隐私审批不在这里做，由协调者定。
"""
import json
from pathlib import Path

from PIL import Image

RUN = Path("/Volumes/MySSD/80-Runtime/studio-b/runs/ep16-gpt-6-3-post-training/v3/ep16-gpt-6-3-post-training")
CUT = 320  # 2x 像素；引语红框在 184–214

mf = RUN / "clip_manifest.json"
man = json.loads(mf.read_text())
c = next(c for c in man["clips"] if c["clip_id"] == "CL04")
assert all(b["y"] + b["h"] < CUT for b in c["highlight_boxes"])
for p in (Path(c["png_path"]), RUN / "preview-browser-CL04.png"):
    im = Image.open(p)
    if im.height > CUT:
        im.crop((0, 0, im.width, CUT)).save(p)
    assert Image.open(p).size == (c["width"], CUT)
c["height"] = CUT
mf.write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n")
print("CL04", c["width"], c["height"])
