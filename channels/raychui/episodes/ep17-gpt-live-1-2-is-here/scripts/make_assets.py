"""渲染本期全部 HTML 素材（一批一份出生证），可选拼一张检视图：python make_assets.py [--sheet out.png]"""
import json
import os
import sys
from pathlib import Path

EP = Path(__file__).resolve().parents[1]
CH = EP.parents[1]
os.environ.setdefault("RAYCHUI_MEDIA_ROOT", "/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media")
sys.path[:0] = [str(Path(__file__).parent), str(CH)]
from matkit import html_kit as hk  # noqa: E402
import assets  # noqa: E402

SLUG = EP.name
ROOT = EP / "data/assets"
PRE = f"episodes/{SLUG}/assets/"


COPY = dict(stamp_hit="episodes/12-grok-bot-advisors/assets/stamp_hit.wav", card_slide="episodes/12-grok-bot-advisors/assets/card_slide.wav",
            page_turn="episodes/12-grok-bot-advisors/assets/page_turn.wav", card_place="episodes/12-grok-bot-advisors/assets/card_place.wav",
            pencil="episodes/12-grok-bot-advisors/assets/pencil.wav", bell="sfx/made/bell-ding.wav", graphPaper="episodes/12-grok-bot-advisors/assets/graphPaper.png",
            plane_back="episodes/02-impeccable/assets/plane/back.png", plane_front="episodes/02-impeccable/assets/plane/front.png",
            whoosh="reference/v11/assets/sfx/whoosh.wav")


def build():
    import shutil
    media = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
    for n, s in COPY.items():
        dst = ROOT / PRE / f"{n}{Path(s).suffix}"
        if not dst.exists():
            shutil.copyfile(media / s, dst)
    A = assets.build(hk.job, ROOT / PRE, PRE)
    n = hk.flush(ROOT)
    (ROOT / PRE / "index.json").write_text(json.dumps(A, ensure_ascii=False, indent=1))
    return A, n


if __name__ == "__main__":
    A, n = build()
    print("rendered", n, "assets", len(A))
    if "--sheet" in sys.argv:
        from PIL import Image
        out = Path(sys.argv[sys.argv.index("--sheet") + 1])
        ims = [(k, Image.open(ROOT / a["src"].replace("%03d", "000"))) for k, a in A.items()]
        W, x, y, row, pos = 2400, 0, 0, 0, []
        for k, im in ims:
            im.thumbnail((560, 560))
            if x + im.width > W:
                x, y, row = 0, y + row + 20, 0
            pos.append((im, x, y)); x += im.width + 20; row = max(row, im.height)
        sheet = Image.new("RGB", (W, y + row), "#f3eee3")
        for im, px, py in pos:
            sheet.paste(im, (px, py), im)
        sheet.save(out)
