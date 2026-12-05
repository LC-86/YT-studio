"""parts make <edge|stamp|sticky|tape|clip|plane> ... | parts media <verify|sync>   (run through channels/raychui/parts/parts; see README.md)"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import clip, media, plane, recipes


def _rgb(value: str, named: dict) -> tuple:
    if value in named:
        return tuple(named[value])
    v = value.lstrip("#")
    if len(v) != 6:
        raise argparse.ArgumentTypeError(f"颜色写库里的名字（{'、'.join(named)}）或 #RRGGBB：{value}")
    return tuple(int(v[i : i + 2], 16) for i in (0, 2, 4))


def _size(value: str) -> tuple[int, int]:
    w, _, h = value.partition("x")
    return int(w), int(h)


def _box(value: str) -> tuple[int, int, int, int]:
    x, y, w, h = (int(n) for n in value.split(","))
    return x, y, x + w, y + h


def _save(im, out: Path) -> dict:
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    return {"out": str(out), "size": list(im.size)}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="parts")
    sub = ap.add_subparsers(dest="cmd", required=True)

    mk = sub.add_parser("make", help="按 v11 的工序做贴图（写进本期素材根）")
    rs = mk.add_subparsers(dest="recipe", required=True)

    e = rs.add_parser("edge", help="撕边与投影：给一张图加纸边、撕边或剪边和投影")
    e.add_argument("--style", choices=["torn", "scissor", "diecut"], required=True,
                   help="torn 撕边照片（v11 earth 照片）；scissor 剪边照片加衬纸（v11 电视）；diecut 抠好的物件加奶油色贴纸边（v11 手机）")
    e.add_argument("--in", dest="src", type=Path, required=True)
    e.add_argument("--width", type=float, help="torn/scissor：照片内容宽（像素），默认原图宽")
    e.add_argument("--height", type=float, default=560, help="diecut：物件高（像素），默认 560")
    e.add_argument("--crop", type=_box, help="先裁原图：x,y,宽,高")
    e.add_argument("--seed", type=int, help="撕口形状，换一个数换一种")
    e.add_argument("--scale", type=float, default=1.0,
                   help="出图放大倍数，默认 1（输出与不加这个参数时逐字节相同）。大于 1 时：撕口、纸边、留白、投影按原尺寸的数字生成再放大 scale 倍"
                        "（同一个 seed 形状不变），--in 应是原尺寸图的 scale 倍像素；--width/--height 仍写原尺寸的数，不写时 torn/scissor 取 图宽÷scale。"
                        "输出的 size、window 是放大后的像素")
    e.add_argument("--out", type=Path, required=True)

    st = rs.add_parser("stamp", help="印章：方章（一行字）或椭圆章（一到几行字）")
    st.add_argument("--text", action="append", required=True, help="一行字；椭圆章可写多次")
    st.add_argument("--shape", choices=["rect", "oval"], default="rect")
    st.add_argument("--ink", default="navy", help=f"{'、'.join(recipes.INKS)} 或 #RRGGBB")
    st.add_argument("--size", type=int, help="字号（像素），方章默认 28、椭圆章默认 24")
    st.add_argument("--rotate", type=float, help="盖歪的角度，方章默认 -3、椭圆章默认 4")
    st.add_argument("--seed", type=int, default=1, help="墨色缺口的样子")
    st.add_argument("--out", type=Path, required=True)

    sk = rs.add_parser("sticky", help="便签纸：任意颜色和大小（库里已有 v11 的五种，见部件目录）")
    sk.add_argument("--color", default="yellow", help=f"{'、'.join(recipes.STICKIES)} 或 #RRGGBB")
    sk.add_argument("--width", type=int, default=220)
    sk.add_argument("--height", type=int, default=200)
    sk.add_argument("--lined", action="store_true", help="画横线")
    sk.add_argument("--seed", type=int, default=1)
    sk.add_argument("--out", type=Path, required=True)

    tp = rs.add_parser("tape", help="胶带：任意颜色、长短和角度（库里已有 v11 的七种，见部件目录）")
    tp.add_argument("--color", default="sage", help=f"{'、'.join(recipes.TAPES)} 或 #RRGGBB")
    tp.add_argument("--length", type=int, default=170)
    tp.add_argument("--thickness", type=int, default=38)
    tp.add_argument("--angle", type=float, default=0, help="度，逆时针为正（PIL 的转法）")
    tp.add_argument("--seed", type=int, default=1)
    tp.add_argument("--out", type=Path, required=True)

    cp = rs.add_parser("clip", help="会动的贴纸里的画面：视频转成无声循环的序列帧")
    cp.add_argument("--in", dest="src", type=Path, required=True)
    cp.add_argument("--size", type=_size, required=True, help="宽x高，等于贴纸窗口的原始像素大小")
    cp.add_argument("--seconds", type=float, required=True, help="要播多久（贴纸的 clip.end − clip.start）")
    cp.add_argument("--fps", type=int, default=60)
    cp.add_argument("--fit", choices=["stretch", "cover"], default="cover", help="cover 等比铺满后居中裁切；stretch 拉伸")
    cp.add_argument("--mask", type=Path, help="窗口形状的灰度图（白=显示），用于不规则的屏幕")
    cp.add_argument("--loop-fade", type=int, default=12, help="视频比要播的短时，循环接缝处交叉淡化的帧数")
    cp.add_argument("--out", type=Path, required=True, help="输出目录，写 f-000.png …")

    pl = rs.add_parser("plane", help="纸飞机道具（01-page-three）：方格纸折的纸飞机，前后两层，小炸站在里面飞")
    pl.add_argument("--width", type=int, default=1400, help="出图宽（像素），默认 1400（1080 高画面里最大显示约 700 的两倍）")
    pl.add_argument("--zig-height", type=float, default=500, help="按小炸显示高（画布像素，route.json 的 zig.height）算道具的挂法，默认 500")
    pl.add_argument("--seed", type=int, default=13, help="笔触抖动")
    pl.add_argument("--out", type=Path, required=True, help="输出目录：front.png、back.png、preview.png")

    md = sub.add_parser("media", help="部件库贴图（频道大文件库 paper/）")
    md.add_argument("action", choices=["verify", "sync"])

    a = ap.parse_args(argv)
    if a.cmd == "media":
        problems = media.sync() if a.action == "sync" else media.verify()
        for p in problems:
            print(p, file=sys.stderr)
        if problems:
            sys.exit(1)
        print(f"{media.MANIFEST.name}：{len(media.read_manifest())} 个文件与频道大文件库一致")
        return

    if a.recipe == "edge":
        from PIL import Image

        src = Image.open(a.src)
        if a.crop:
            src = src.crop(a.crop)
        k = a.scale
        if k <= 0:
            sys.exit("--scale 要大于 0")
        if a.style == "torn":
            if k == 1:
                w = int(a.width) if a.width else src.width
                im = recipes.torn_photo(src, w, border=18, seed=a.seed if a.seed is not None else 5, jag=8)
                h = int(w * src.height / src.width)
                info = _save(im, a.out) | {"window": {"x": 18 + 18, "y": 18 + 18, "width": w, "height": h}}
            else:
                w = a.width or src.width / k
                im = recipes.torn_photo(src, w, border=18, seed=a.seed if a.seed is not None else 5, jag=8, scale=k)
                pad = recipes._px(18, k)
                cw = recipes._px(w, k)
                info = _save(im, a.out) | {"window": {"x": pad + pad, "y": pad + pad, "width": cw, "height": round(cw * src.height / src.width)}}
        elif a.style == "scissor":
            w = a.width or (src.width if k == 1 else src.width / k)
            w = int(w) if k == 1 else w
            im = recipes.photo_cutout(src, w, seed=a.seed if a.seed is not None else 8, border=12, backer=10, jag=6, scale=k)
            info = _save(im, a.out) | {"window": recipes.cutout_window(w, src.width, src.height, border=12, backer=10, scale=k)}
        else:
            if src.mode != "RGBA" or src.getextrema()[3][0] == 255:
                sys.exit("diecut 要一张抠好背景（带透明）的图")
            info = _save(recipes.diecut(src, int(a.height) if k == 1 else a.height, seed=a.seed if a.seed is not None else 4, scale=k), a.out)
    elif a.recipe == "stamp":
        ink = _rgb(a.ink, recipes.INKS)
        font = media.font("PermanentMarker-Regular.ttf")
        if a.shape == "rect":
            if len(a.text) != 1:
                sys.exit("方章只写一行字（--text 一次）；多行用 --shape oval")
            im = recipes.rect_stamp(a.text[0], font, ink=ink, size=a.size or 28, pad=(14, 8), seed=a.seed,
                                    rotate=-3 if a.rotate is None else a.rotate)
        else:
            im = recipes.oval_stamp(a.text, font, ink=ink, size=a.size or 24, seed=a.seed, rotate=4 if a.rotate is None else a.rotate)
        info = _save(im, a.out)
    elif a.recipe == "sticky":
        rgb = _rgb(a.color, {k: v[:3] for k, v in recipes.STICKIES.items()})
        info = _save(recipes.sticky(rgb + (255,), a.width, a.height, lined=a.lined, seed=a.seed), a.out)
    elif a.recipe == "tape":
        rgb = _rgb(a.color, recipes.TAPES)
        info = _save(recipes.tape(rgb, w=a.length, h=a.thickness, rot=a.angle, seed=a.seed), a.out)
    elif a.recipe == "plane":
        front, back, meta = plane.paper_plane(a.width, seed=a.seed)
        a.out.mkdir(parents=True, exist_ok=True)
        for name, im in (("front", front), ("back", back), ("preview", plane.preview(front, back))):
            im.save(a.out / f"{name}.png")
        info = {"out": str(a.out), **meta, "items": {"zigHeight": a.zig_height, **plane.item_params(meta, a.zig_height)}}
    else:
        info = clip.make(a.src, a.out, a.size, a.seconds, fps=a.fps, fit=a.fit, mask=a.mask, loop_fade=a.loop_fade)
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
