"""卡 08：全片分镜要的新素材一次出齐，写进大文件库 episodes/02-impeccable/assets-v5/，改写期目录 media.sha256 里 assets-v5 那几行。

    cd channels/raychui/episodes/02-impeccable
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I scripts/make08_v5.py [--only A-brief,B2-q] [--no-manifest]

素材清单和层见《全片制作卡.md》第 2 节；每个素材一个目录 assets-v5/<id>/，层的说明、尺寸、屏显英文写进 assets-v5/info.json。
新音效另由 scripts/make08_sfx.py 出（assets-v5/sfx/），自检总览由 scripts/overview08_v5.py 出（assets-check/08-v5-总览.html）。
一条命令重出全部：不带 --only 跑本脚本，它出完素材后接着跑 make08_sfx.py（新音效 + sfx.json）和 overview08_v5.py（自检总览），
和 handoff08_v5.py（《素材交接.md》的 v5 一节），再改写 media.sha256 里 assets-v5 和 assets-check/08-v5 那几行（其余行不动）。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import v5_lib as L  # noqa: E402
import v5_spec_ad  # noqa: E402,F401
import v5_spec_eg  # noqa: E402,F401
import v5_spec_hj  # noqa: E402,F401
import v5_spec_kn  # noqa: E402,F401
import v5_spec_reuse  # noqa: E402,F401

MANIFEST = L.EP / "media.sha256"


def update_manifest(prefixes: list[str]):
    """media.sha256 里以这些前缀开头的行换成大文件库里的现状（其余行不动）"""
    keep = [ln for ln in MANIFEST.read_text().splitlines() if ln and not any(ln.split("  ", 1)[1].startswith(p) for p in prefixes)]
    new = []
    for p in prefixes:
        root = L.MEDIA / (p if p.endswith("/") else str(Path(p).parent))
        files = sorted(x for x in root.rglob("*") if x.is_file() and str(x.relative_to(L.MEDIA)).startswith(p))
        new += [f"{L.sha256(f)}  {f.relative_to(L.MEDIA)}" for f in files]
    MANIFEST.write_text("\n".join(keep + new) + "\n")
    return len(new)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--no-manifest", action="store_true")
    args = ap.parse_args()
    ids = [x for x in args.only.split(",") if x] or None
    if ids:
        bad = [i for i in ids if i not in L.ASSETS]
        if bad:
            raise SystemExit(f"没有这些素材：{bad}")
    res = L.run(ids)
    info_p = L.OUT / "info.json"
    info = json.loads(info_p.read_text()) if (ids and info_p.exists()) else {}
    info.setdefault("about", {
        "display": "每层成图像素 ÷ 2 = 画布上的显示像素（A-generic 一组例外：成图同样片 b2-page-crop 1626×1424，显示 760×666）",
        "layers": "同一素材的各层同大、左上角对齐（另带 at 的层除外，at 是它在素材框里的摆位）；-shadow 是纸面投影（规范 S2），按 offset 摆",
        "groups": "base 底；layer 叠层；frame:<组> 序列帧，同组一次只显示一张；state 换图态（整张替换）",
        "art": "B2 剪报拼贴：中黑 #26231F、新闻纸 + 牛皮纸、荧光黄只划关键词、珊瑚批注、色块用小炸橘 #D97757（手帐材质规范 第 0 节）",
    })
    info.setdefault("assets", {})
    for r in res:
        info["assets"][r["id"]] = r
    info["assets"] = {k: info["assets"][k] for k in L.ASSETS if k in info["assets"]}
    info_p.write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n")
    n_layers = sum(len(r["layers"]) for r in res)
    print(f"{len(res)} 个素材、{n_layers} 层，写进 {L.OUT}")
    for r in res:
        for ly in r["layers"]:
            if "dark_share" in ly and ly.get("ink") == "dark":
                print(f"  深色印样 {r['id']}/{ly['name']}: {ly['dark_share'] * 100:.1f}%")
    if ids:
        return
    # 整套重出：清掉已不在清单里的旧素材目录，接着出音效和总览
    import shutil
    import subprocess
    for d in L.OUT.iterdir():
        if d.is_dir() and d.name != "sfx" and d.name not in L.ASSETS:
            shutil.rmtree(d)
    here = Path(__file__).resolve().parent
    subprocess.run([sys.executable, str(here / "make08_sfx.py")], check=True)
    subprocess.run([sys.executable, str(here / "handoff08_v5.py")], check=True)
    if not args.no_manifest:
        n = update_manifest([f"{L.REL}/"])
        print(f"media.sha256：assets-v5 共 {n} 行")
    subprocess.run([sys.executable, str(here / "overview08_v5.py")] + (["--no-manifest"] if args.no_manifest else []), check=True)


if __name__ == "__main__":
    main()
