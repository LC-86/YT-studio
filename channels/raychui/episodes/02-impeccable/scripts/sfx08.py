"""第 08 步音效方案（build08.py 调用）：按频道档案「频道声音」挑时刻、定电平，写进路线的 sfx。

- 片头第一下：简报卡贴上纸（book-place-2，−14）。
- 重点：每章最关键的那张卡拍上纸（四种纸张拍落轮换，−16），主击对准卡落定（显现后 0.3 秒）。
- 章节转场：8 次纸飞机离地（翻页、滑过、whoosh 轮换，−15），主击对准离地；片尾拉远一次转场 + 纸面风声（−16）。
- 片尾按钮一串（s000–s010）随结束语带来，不动。
时刻都写成表达式（挂在卡的 id、动作 id 上），重录、改时间后跟着走。音量 = 让音效最响的 50 毫秒比人声说话电平低 rel_db，
再扣掉处理链让人声响的那部分（底座里人声不过处理链；sound/mix.py 合成时一起抬回来）。
"""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sound"))
import soundlib as S

HIGHLIGHT = ["sfx/kenney/card-place-3.wav", "sfx/kenney/book-place-1.wav", "sfx/kenney/card-place-4.wav", "sfx/kenney/card-place-2.wav"]
TRANSITION = ["reference/v11/assets/sfx/whoosh.wav", "sfx/kenney/book-flip-1.wav", "sfx/kenney/card-shove-1.wav"]
INTRO = ("A-brief", "简报卡贴上纸（第一件东西）")
KEYS = [  # 每章最关键的那张卡
    ("A-generic", "一般版页面 Nightwatch 拍出"),
    ("B1-67", "67 条 AI 设计痕迹（计数屏显）"),
    ("B2-ai", "“也是 AI”揭晓"),
    ("C-def", "好设计的一句话定义"),
    ("D-afford", "affordance"),
    ("E-same", "一样重要 = 都不重要"),
    ("F-del", "删掉以后的产品页"),
    ("G-both", "都是袋子，长得相反"),
    ("C-r34", "三问回访：MISSING 盖章"),
    ("I-track", "三步进度标"),
    ("J-dice", "掷骰 → #4"),
    ("I-detect", "impeccable detect"),
    ("A-impec", "Impeccable 版页面"),
    ("M-cost", "2 分钟 vs 1 小时以上"),
    ("C-r63", "钟形曲线 · 两道防线"),
]
LAND = 0.3  # 拍上纸 0.3 秒落定
MIN_GAP = 1.5


def fmt(base, off):
    off = round(off, 3)
    return f"@{base}+{off:g}" if off >= 0 else f"@{base}-{-off:g}"


def apply(route, data_dir, work):
    media = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
    data_dir = Path(data_dir)
    lay = json.loads((data_dir / "layout.json").read_text())
    comp = json.loads((data_dir / "route.json").read_text())
    reveal = {}
    for st in lay["stations"]:
        for el in st["elements"]:
            if el.get("show"):
                reveal[el["id"]] = el["show"][0].get("from", 0.0)
    act_t = {sa["id"]: ca["start"] for sa, ca in zip(route["zig"]["actions"], comp["zig"]["actions"]) if sa.get("id")}
    sounds = {}

    def snd(src):
        if src not in sounds:
            x = S.load(media / src, ch=2)
            sounds[src] = (x, S.hit_seconds(x), S.peak_db(x))
        return sounds[src]

    plan = []
    eid, what = INTRO
    src = "sfx/kenney/book-place-2.wav"
    plan.append(dict(kind="片头", src=src, rel_db=-14, base=eid, off=LAND - snd(src)[1], t=reveal[eid] + LAND - snd(src)[1], what=what))
    for i, (eid, what) in enumerate(KEYS):
        src = HIGHLIGHT[i % len(HIGHLIGHT)]
        h = snd(src)[1]
        plan.append(dict(kind="重点", src=src, rel_db=-16, base=eid, off=LAND - h, t=reveal[eid] + LAND - h, what=what))
    takeoffs = [a for a in route["zig"]["actions"] if a["action"] == "plane_takeoff"]
    for i, a in enumerate(takeoffs):
        src = TRANSITION[i % len(TRANSITION)]
        h = snd(src)[1]
        plan.append(dict(kind="章节转场", src=src, rel_db=-15, base=a["id"], off=0.9 - h, t=act_t[a["id"]] + 0.9 - h, what="纸飞机离地"))
    wave = next(a for a in route["zig"]["actions"] if a["action"] == "wave")
    src = TRANSITION[len(takeoffs) % len(TRANSITION)]
    h = snd(src)[1]
    plan.append(dict(kind="章节转场", src=src, rel_db=-15, base=wave["id"], off=0.9 - h, t=act_t[wave["id"]] + 0.9 - h, what="说完拉远到全景"))
    src = "sfx/made/zoom-air.wav"
    h = snd(src)[1]
    plan.append(dict(kind="拉远铺底", src=src, rel_db=-16, base=wave["id"], off=1.5 - h, t=act_t[wave["id"]] + 1.5 - h, what="拉远时的纸面风声（拉得最快时最响）"))
    plan.sort(key=lambda p: p["t"])
    # 太挤的：重点让给转场
    dropped = []
    keep = []
    for p in plan:
        if keep and p["t"] - keep[-1]["t"] < MIN_GAP and not (p["kind"] == "拉远铺底" or keep[-1]["kind"] == "拉远铺底"):
            loser = p if p["kind"] == "重点" else keep[-1]
            dropped.append(dict(t=round(loser["t"], 2), what=loser["what"]))
            if loser is keep[-1]:
                keep[-1] = p
            continue
        keep.append(p)
    ref, lift = S.levels(media, comp["audio"], comp["duration"])
    out = []
    for i, p in enumerate(keep):
        x, h, pk = snd(p["src"])
        g = 10 ** ((ref + p["rel_db"] - pk) / 20)
        p["volume"] = round(float(g / 10 ** (lift / 20)), 4)
        p["at"] = fmt(p["base"], p["off"])
        out.append({"id": f"s1{i:02d}", "src": p["src"], "at": p["at"], "volume": p["volume"]})
    outro = [s for s in route.get("sfx", []) if s["id"].startswith("s0")]
    route["sfx"] = out + outro
    dur_min = comp["duration"] / 60
    doc = dict(note="第 08 步音效方案（scripts/sfx08.py 生成，已写进 source/route.src.json 的 sfx，s000–s010 是结束语自带的按钮一串）。"
                    "rel_db：音效最响 50 毫秒比人声说话电平低多少（K 加权，频道档案「频道声音」）。t：编译后的秒数，供查对。",
               voice_speech_dbfs=round(float(ref), 2), chain_lift_db=round(float(lift), 2),
               stats=dict(body=len(out), outro=len(outro), per_min=round((len(out) + len(outro)) / dur_min, 2),
                          body_per_min=round(len(out) / (comp["events"]["outro"] / 60) if isinstance(comp.get("events"), dict) and "outro" in comp["events"] else len(out) / dur_min, 2)),
               dropped=dropped,
               sfx=[dict(id=o["id"], t=round(p["t"], 3), at=p["at"], kind=p["kind"], src=p["src"], rel_db=p["rel_db"], volume=p["volume"], what=p["what"])
                    for o, p in zip(out, keep)])
    (Path(work) / "sfx_plan.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    return dict(body=len(out), dropped=dropped, per_min=doc["stats"]["per_min"])
