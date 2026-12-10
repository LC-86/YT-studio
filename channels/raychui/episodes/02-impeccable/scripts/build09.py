"""卡 09：按全片分镜一键重做第二期画面和音效（口播、字幕不动）。

    cd channels/raychui/episodes/02-impeccable
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow --with numpy python -I scripts/build09.py [--no-write]

做的事（全片制作卡 + storyboard.json，不用 camera08 的镜头规划）：
1. 路线：照制作卡 4.1 节排镜头、走路、纸飞机；分镜动作时间和航线对不上的，按协调者 12-09 的办法改动作时间并写回 storyboard.json，
   重出 分镜页.html（改了哪些见 整片制作记录.md v5）。
2. 布局：build09_layout（全部素材上画布，样片四站、开头拼贴原样接入）。
3. 音效：分镜每拍的音效（E 段用样片 v9 的 s01–s05），电平照频道声音的 rel_db 算；结束语和它的按钮音效照旧。
4. 写 source/layout.src.json、source/route.src.json，编译到 data/（words.json 不动），把出场序列帧要的帧号文件复制进大文件库。
5. 自查：storyboard lint / verify、底座 validate。
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build09_common import BOARD, EP, MEDIA, REPO, STAGE, ex, tsec  # noqa: E402
import build09_frame as FR  # noqa: E402
import build09_layout as L  # noqa: E402
import build09_route as R  # noqa: E402

sys.path.insert(0, str(EP / "sound"))
import soundlib as S  # noqa: E402

TOOLS = REPO / "tools" / "storyboard"
TMP = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp"))
SFX_JSON = MEDIA / "episodes/02-impeccable/assets-v5/sfx/sfx.json"


def run(cmd, cwd, check=True):
    p = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True)
    if check and p.returncode != 0:
        sys.stdout.write(p.stdout[-8000:])
        sys.stderr.write(p.stderr[-8000:])
        raise SystemExit(f"命令失败（{p.returncode}）：{' '.join(map(str, cmd))}")
    return p


def board_sfx(board, old_route):
    """分镜每拍的音效 → 路线 sfx。E 段（U-E）照样片，由 build_route 搬进来。"""
    cues = json.loads(SFX_JSON.read_text())["cues"]
    new_file = {c["beat"]: c["file"] for c in cues if c.get("new")}
    comp = json.loads((EP / "data" / "route.json").read_text())
    audio = [a for a in comp["audio"] if "narration" in a["src"]]
    ref, lift = S.levels(MEDIA, audio, comp["duration"])
    cache = {}
    out = []
    for u in board["units"]:
        if u["id"] == "U-E":
            continue
        for b in u["beats"]:
            for i, s in enumerate(b["sfx"]):
                src = s["src"]
                if not src.startswith("sfx/") and not src.startswith("episodes/"):
                    src = new_file[b["id"]]
                if src not in cache:
                    x = S.load(MEDIA / src, ch=2)
                    cache[src] = (S.hit_seconds(x), S.peak_db(x))
                hit, pk = cache[src]
                vol = 10 ** ((ref + s["relDb"] - pk) / 20) / 10 ** (lift / 20)
                out.append({"id": f"s{b['id']}{i}", "src": src, "at": s["at"], "volume": round(float(vol), 4)})
    return out, round(float(ref), 2), round(float(lift), 2)


def add_h02_sfx(board):
    """H02（G3→G1）起飞补一个起飞音效：制作卡 §3 的表在 402.5–431.4 秒空了 28.9 秒，观感检查上限 25 秒；
    其余六次起飞都有这一下，同文件、同电平、同样挂在起飞后 0.05 秒（协调者 12-09 定 A）。"""
    for u in board["units"]:
        for b in u["beats"]:
            if b["id"] == "H02" and not b["sfx"]:
                take = next(z for z in b["zig"] if z["action"] == "plane_takeoff")
                b["sfx"].append({"at": ex(take["at"], 0.05), "tier": "轻声", "kind": "短促上扬的嗖：起飞",
                                 "src": "sfx/kenney/maximize-2.wav", "relDb": -22})
    # 加了这一下 U-H（34.3 秒）就有 3 个音效＝5.26 个/分钟，超过分镜检查上限 5；协调者 12-09 定 A：
    # H05 的重拍挪到 H06 渐层块堆上来那一下（P34:fake，前后空档 15.8 / 24.0 秒），删掉 H09 的轻按键。
    for u in board["units"]:
        for b in u["beats"]:
            if b["id"] == "H05" and b["sfx"]:
                heavy = b["sfx"].pop()
                heavy.update(at="P34:fake-0.05", kind="纸张拍落（重）：渐层块和假按钮堆满顶点")
                next(x for x in u["beats"] if x["id"] == "H06")["sfx"].append(heavy)
            if b["id"] == "H09":
                b["sfx"] = []


def build(write=True):
    board = json.loads(BOARD.read_text())
    add_h02_sfx(board)
    moves, fixes, acts = R.plan_moves(board)
    sfx_shift = {m["beat"]: m["sfx_shift"] for m in moves if "sfx_shift" in m}
    board = R.apply_fixes(board, fixes, sfx_shift)
    layout, logs = L.build_layout(board)
    FR.fit_station_a(layout, MEDIA)  # 卡 09e：开场页 A 纸面收小，字幕胶带下不压内容
    FR.compact_stations(layout)  # 卡 09e：I2、中心右 N 段内容收拢
    layout["canvas"] = {"width": 12160, "height": 6840, "color": "paper",
                        "paper": {"src": "reference/v11/assets/paper/lab-notes-canvas.png", "tile": {"width": 3192, "height": 1800}}}
    old = json.loads((EP / "source" / "route.src.json").read_text())
    body = R.build_route(board, moves, acts, None)
    sfx, ref, lift = board_sfx(board, old)
    outro_sfx = [s for s in old["sfx"] if s["id"].startswith("s0")]
    actions = body["actions"]
    actions[-1]["end"] = "@outro"
    source = old["zig"]["source"]
    route = {"version": 1, "duration": old["duration"], "events": old["events"], "frame": old["frame"],
             "camera": {"segments": body["segments"]},
             "zig": {"height": 500, "path": body["path"], "actions": actions, "holds": body["holds"], "source": source},
             "audio": old["audio"], "sfx": sorted(sfx + body["sfx"], key=lambda s: tsec_safe(s["at"])) + outro_sfx,
             "front": old["front"]}
    report = dict(fixes=fixes, sfx_shift=sfx_shift, logs=logs, voice_ref=ref, lift=lift, seq_copies=len(L.SEQ_COPIES))
    if write:
        BOARD.write_text(json.dumps(board, ensure_ascii=False, indent=2) + "\n")
        (EP / "source" / "layout.src.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1) + "\n")
        (EP / "source" / "route.src.json").write_text(json.dumps(route, ensure_ascii=False, indent=1) + "\n")
        for dst, src in L.SEQ_COPIES.items():
            d = MEDIA / dst
            d.parent.mkdir(parents=True, exist_ok=True)
            if not d.exists() or d.read_bytes() != (MEDIA / src).read_bytes():
                shutil.copyfile(MEDIA / src, d)
    return report


def tsec_safe(expr):
    try:
        return tsec(expr)
    except Exception:
        return 1e9  # 挂在事件上的（@…），排在后面；顺序不影响编译


def compile_data():
    work = TMP / "build09"
    work.mkdir(parents=True, exist_ok=True)
    out = work / "data"
    if out.exists():
        shutil.rmtree(out)
    p = run(["npm", "run", "-s", "anchors", "--", "compile", "--episode", EP, "--out", out, "--report", work / "report"], STAGE)
    for name in ("layout.json", "route.json"):
        shutil.copyfile(out / name, EP / "data" / name)
    shutil.rmtree(work)
    return p.stdout


def checks():
    sb = [sys.executable, "-B", TOOLS / "storyboard"]
    res = {}
    res["page"] = run(sb + ["page", BOARD, "--script", EP / "source/script.txt", "--words", EP / "data/words.json",
                            "--out", EP / "storyboard/分镜页.html"], EP, check=False).stdout.strip()
    p = run(sb + ["lint", BOARD, "--script", EP / "source/script.txt", "--words", EP / "data/words.json"], EP, check=False)
    res["lint"] = (p.returncode, p.stdout.strip().splitlines()[-3:])
    p = run(sb + ["verify", BOARD, "--script", EP / "source/script.txt", "--data", EP / "data"], EP, check=False)
    res["verify"] = (p.returncode, p.stdout.strip().splitlines())
    p = run(["npm", "run", "-s", "validate", "--", "--data", EP / "data"], STAGE, check=False)
    res["validate"] = (p.returncode, (p.stdout + p.stderr).strip().splitlines()[-15:])
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--report", type=Path)
    a = ap.parse_args()
    rep = build(write=not a.no_write)
    print(f"改动作时间 {len(rep['fixes'])} 处；序列帧文件 {rep['seq_copies']} 个；布局提示 {len(rep['logs'])} 条")
    for x in rep["logs"]:
        print("  ", x)
    if a.report:
        a.report.write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n")
    if a.no_write:
        return
    print(compile_data()[-2000:])
    if a.no_check:
        return
    res = checks()
    print(res["page"])
    print("lint", res["lint"][0], *res["lint"][1], sep="\n  ")
    print("verify", res["verify"][0], f"{len(res['verify'][1])} 行", *res["verify"][1][:400], sep="\n  ")
    print("validate", res["validate"][0], *res["validate"][1], sep="\n  ")


if __name__ == "__main__":
    main()
