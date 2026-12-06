"""第 07 步（#13 全片）主制作者自己做的素材：两把带单位的时间尺（P09、P31）。

    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow python -I scripts/make13_main.py

输出到 $RAYCHUI_MEDIA_ROOT/episodes/01-page-three/assets/full/main/，打印 shasum 格式的清单行（相对 RAYCHUI_MEDIA_ROOT）。
刻度和单位的画法取自试验品母版 templates/time-comparison（一把尺子上比较几个同单位的时长），只取图形，不取它的舞台、镜头和角色。
尺子是一条浅木色的硬纸尺（圆角、深投影），刻度和单位印在上面；旗子（数值卡）由布局用便签部件插上去。

- ruler-2h.png    P09：0 → 2 h，每 15 分钟一格，标 0 / 30 min / 1 h / 1 h 30 / 2 h（示意：讲者假设的例子）
- ruler-10s.png   P31：0 → 10 s，每 1 秒一格，标 0 s / 2 s … 10 s，0–1 秒之间加 0.1 秒细刻度（200 ms 落在第二格）
- *-shadow.png    深投影（同 make12_assets.py 的 deep_shadow）
- stamp-candidate-coral.png  P39：ikl 区 stamp-candidate（藏青）换成珊瑚红，透明度照旧——盖在深色星图上藏青看不见
"""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make12_assets as m  # noqa: E402
from PIL import ImageDraw  # noqa: E402

OUT_REL = "episodes/01-page-three/assets/full/main"
OUT = m.MEDIA / OUT_REL
WOOD = (236, 214, 166, 255)
WOOD_EDGE = (196, 168, 118, 255)
INK = (34, 34, 34, 255)
MARGIN = 40  # 尺子两端 0 和满格离尺边的距离（显示像素）
H = 96  # 尺子高（显示像素）
SAVE = m.HD_K  # 存图倍数（1080P 成片按 2.0 存；原来 1.25）
SAVE0 = 1.25  # 旧倍数：深投影仍按它存（投影不要高清）


def ruler(path: Path, length: int, total: float, major: list[tuple[float, str]], minor_step: float, fine: tuple[float, float] | None = None):
    """length：尺子显示长；total：满格的数值（秒）；major：[(数值, 标签)]；minor_step：小刻度间隔；fine：(到多少, 间隔) 的细刻度。"""
    m.SAVE_K = SAVE
    c = m.Canvas(length, H, bg=(0, 0, 0, 0))
    c.rect(2, 2, length - 2, H - 2, fill=WOOD, outline=WOOD_EDGE, width=2, radius=10)
    # 木纹：几条淡线
    d: ImageDraw.ImageDraw = c.d
    for i, y in enumerate((22, 47, 71)):
        d.line([(10 * m.SS, (y + (i % 2)) * m.SS), ((length - 10) * m.SS, (y - (i % 2)) * m.SS)], fill=(226, 200, 150, 255), width=m.SS)
    x0, x1 = MARGIN, length - MARGIN

    def X(v):
        return x0 + (x1 - x0) * v / total

    v = 0.0
    while v <= total + 1e-9:
        c.line(X(v), 4, X(v), 22, INK, 2)
        v += minor_step
    if fine:
        v = 0.0
        while v <= fine[0] + 1e-9:
            c.line(X(v), 4, X(v), 14, INK, 1)
            v += fine[1]
    for val, label in major:
        c.line(X(val), 4, X(val), 34, INK, 3)
        c.text((X(val), 60), label, m.font(700, 21), INK, anchor="mm")
    c.save(path)
    return {"total": total, "x0": x0, "x1": x1, "length": length, "height": H}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    info = {}
    info["ruler-2h"] = ruler(OUT / "ruler-2h.png", 760, 7200, [(0, "0"), (1800, "30 min"), (3600, "1 h"), (5400, "1 h 30"), (7200, "2 h")], 900)
    info["ruler-10s"] = ruler(OUT / "ruler-10s.png", 900, 10, [(v, f"{v} s" if v else "0 s") for v in range(0, 11, 2)], 1, fine=(1, 0.1))
    for name in ("ruler-2h", "ruler-10s"):
        m.deep_shadow(OUT / f"{name}.png", OUT / f"{name}-shadow.png", shrink=SAVE / SAVE0)
        im = m.Image.open(OUT / f"{name}.png")
        info[name].update({"file": f"{name}.png", "size": list(im.size), "display_width": info[name]["length"],
                           "window": {"x": 0, "y": 0, "width": im.size[0], "height": im.size[1]},
                           "nature": "illustration", "note": "x0、x1 是 0 和满格在显示宽里的位置（显示像素）"})
    src = m.MEDIA / "episodes/01-page-three/assets/full/ikl/stamp-candidate.png"
    im = m.Image.open(src).convert("RGBA")
    a = im.getchannel("A")
    out = m.Image.new("RGBA", im.size, (239, 111, 83, 0))
    out.putalpha(a.point(lambda v: min(255, int(v * 1.15))))
    out.save(OUT / "stamp-candidate-coral.png")
    info["stamp-candidate-coral"] = {"file": "stamp-candidate-coral.png", "size": list(im.size), "display_width": 303.2,
                                     "window": {"x": 0, "y": 0, "width": im.size[0], "height": im.size[1]}, "nature": "illustration",
                                     "segments": ["P39"], "text": ["PLANET CANDIDATE", "FOLLOW-UP NEEDED"],
                                     "note": "ikl/stamp-candidate.png 换成珊瑚红（239,111,83），透明度 ×1.15；盖在深色星图上用"}
    (OUT / "info.json").write_text(json.dumps(info, indent=1) + "\n")
    for p in sorted(OUT.glob("*.png")):
        print(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {OUT_REL}/{p.name}")


if __name__ == "__main__":
    main()
