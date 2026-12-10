"""第 08 期分镜：从站点表（gen_spec.py）和生成器排好的数据（data/）导出 storyboard/storyboard.json 和每拍一张构图草图。

    python3 -I make_storyboard.py

一拍 = 同一站里 3–6 秒内的一组出场。草图按 layout.json 里本站各件纸的位置画方框：这一拍新出场的描珊瑚色，已在纸上的描灰，
小炸站在取景右侧。时刻一律写成「段号:[第几个词]±秒」，按录音时刻（逐词时间表）对回。
"""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
EP = HERE.parent
spec_mod = importlib.util.spec_from_file_location("gen_spec", HERE / "gen_spec.py")
G = importlib.util.module_from_spec(spec_mod)
spec_mod.loader.exec_module(G)

DATA = EP / "data"
OUT = EP / "storyboard"
UNITS = [
    ("U0", "冷开场：Make 和 n8n 还要不要学", ["H", "C1"], "从零开始做自动化，可以跳过 Make 和 n8n；变的是谁来维护：以前是你，现在可以是 AI 编程代理。有一类流程现在先别动。"),
    ("U1", "第 1 章：大家为什么爱方框", ["C1b", "C1c"], "方框和连线替人挡住了 API、权限、格式和故障，一下午就能跑通；可真实工作的例外会把它长成蜘蛛网，逻辑藏在一个个弹窗里，出错只能一个个点开找。"),
    ("U2", "第 2 章：变了的那个前提", ["C2", "S2", "C2c"], "以前只有写代码和拖方框两条路，拖方框的前提是搭的人和看护的人都是人；现在编程代理能接下整个项目，一句话描述、它来搭、它来测。"),
    ("U3", "第 3 章：五个问题", ["C3", "S3", "C3c"], "方框和代码描述的是同一张五步蓝图（触发、数据、判断、动作、异常处理）；方框这层包装对人有用，对代理反而绕路、费 token、还要猜。"),
    ("U4", "第 4 章：同一个故障", ["C4", "S4", "C4c"], "同一个发邮件故障：在 Make 里代理要先解码平台自己的设定文件，在代码里它直接看到出错的那一行、修好、重跑测试；平台自带的 AI 适合三到五步的小原型。"),
    ("U5", "第 5 章：谁更不容易坏", ["C5", "S5", "C5c", "C5d"], "加新东西时平台要等节点，代理直接接；修错时代理跑测试、读日志、用 Git 记版本；看不懂代码也没关系，直接问它，或者让它画流程图。"),
    ("U6", "第 6 章：平台做得更好的地方", ["C6", "C6b"], "平台替你管部署：定时跑、崩了重试、每次留记录；换成代码就要自己部署，但 GitHub Actions、Netlify、Vercel 这类免费工具加上代理能办掉大半。"),
    ("U7", "第 7 章：要不要搬", ["C7", "S7", "C7c", "C7d"], "跑得顺的旧流程先别动；只有常坏或常改的才搬，搬的时候导出蓝图交给代理整理成需求文档再重建；以前学的五个问题正好用来指挥代理。"),
    ("U8", "第 8 章：到底打什么字，以及收尾", ["C8", "C8a", "C8b", "C8c", "E1"], "像对工程师一样一次说清三件事，再加一句「需要 API key 就一步步带我」；你从拖节点的人变成系统的主人。结论：新手跳过、旧的别动、新的代理优先；最后问观众先交哪一个。"),
]
# 出场的写法：(变化类型, 方式, 时长, 中文说明)
KIND = {
    "hero": ("出场", "弹出", 0.4, "主角示意网页落下"), "slip": ("出场", "擦出", 0.6, "需求纸条逐行写出"), "slip2": ("出场", "擦出", 0.6, "纸条第二行写出"),
    "key": ("出场", "弹出", 0.3, "关键结果纸条拍上"), "note": ("变化", "圈出", 0.4, "批注圈出网页上的一处"), "grow": ("变化", "长大", 0.4, "主角网页长大"), "mark": ("出场", "画出", 0.5, "珊瑚大勾画出"),
    "twist": ("出场", "滑入", 0.5, "反转纸条滑入"), "shrink": ("变化", "缩小", 0.4, "反转纸条缩小留痕"), "question": ("出场", "滑入", 0.5, "问题纸条滑入"),
    "sb-title": ("出场", "擦出", 0.6, "记分板标题条擦出"), "sb-card": ("出场", "弹出", 0.3, "选手卡拍上"), "sb-vs": ("出场", "弹出", 0.3, "VS 章弹出"),
    "sb-bar": ("出场", "画出", 1.0, "长度条从 0 长出"),
    "chapter": ("出场", "滑入", 0.5, "章节页签滑入"), "chapter-title": ("出场", "擦出", 0.6, "章节标题擦出"), "label": ("出场", "擦出", 0.5, "站标题条擦出"),
    "ruler": ("出场", "画出", 1.0, "时间尺画出"), "pop": ("出场", "弹出", 0.3, "卡片弹出"), "slide": ("出场", "滑入", 0.5, "卡片从上一张箭头尖滑入"),
    "flip": ("出场", "序列帧", 0.6, "卡片翻面落下"), "step-label": ("出场", "擦出", 0.5, "卡片标签擦出"), "ring": ("变化", "圈出", 0.4, "珊瑚框圈出当前这张"),
    "grow2": ("变化", "长大", 0.4, "旧卡长大回到焦点"), "strike": ("变化", "划掉", 0.4, "旧卡被划掉"), "shrink2": ("变化", "缩小", 0.4, "旧卡缩小变淡"),
    "quote": ("出场", "滑入", 0.5, "引文卡滑入"), "number": ("出场", "弹出", 0.3, "大数字弹出"), "attribution": ("出场", "擦出", 0.5, "署名条擦出"),
    "arrow": ("出场", "画出", 0.4, "箭头画出"), "stack": ("出场", "滑入", 0.5, "新卡一摞滑入"), "fan": ("出场", "序列帧", 0.8, "五张回顾卡扇形展开"),
    "ask": ("出场", "滑入", 0.5, "问题纸条滑入"), "subscribe": ("出场", "弹出", 0.3, "右上角订阅贴纸弹出（小炸 point 朝上引出）"), "ask-hl": ("变化", "圈出", 0.4, "荧光笔划出问题里的关键词"),
}


def tagged(s: dict) -> list[tuple[str, str, str]]:
    """(锚点, 写法键, 说明补充)"""
    d, ev = s["data"], []
    if s["template"] == "hook":
        ev += [(d["hero"]["revealAt"], "hero", "Boxflow 示意画布网页"), (d["slip"]["linesAt"][0], "slip", " / ".join(d["slip"]["lines"][:2])),
               (d["slip"]["linesAt"][1], "slip2", d["slip"]["lines"][-1]), (d["key"]["at"], "key", d["key"]["text"])]
        ev += [(n["at"], "note", n["target"]) for n in d.get("notes", [])]
        ev += [(d["grow"], "grow", ""), (d["twist"]["at"], "twist", d["twist"]["text"]), (d["twist"]["shrinkAt"], "shrink", ""), (d["question"]["at"], "question", d["question"]["text"])]
        if "mark" in d:
            ev.append((d["mark"]["at"], "mark", ""))
    elif s["template"] == "scoreboard":
        ev += [(d["at"], "sb-title", d["title"])] + [(c["at"], "sb-card", f'{c["name"]} {c["value"]}') for c in d["contestants"]] + [(d["vsAt"], "sb-vs", "")]
        ev += [(v["at"], "sb-bar", f'{v["value"]}%') for v in d.get("bar", {}).get("values", [])]
    else:
        if "chapter" in d:
            ev += [(d["chapter"]["at"], "chapter", f'第 {d["chapter"]["no"]} 章'), (d["chapter"]["titleAt"], "chapter-title", d["chapter"]["title"])]
        ev += [(d["label"]["at"], "label", d["label"]["text"]), (d["rulerAt"], "ruler", "")]
        for x in d["steps"]:
            ev += [(x["at"], x["enter"], f'{x["image"]}（{x["label"]}）'), (x["labelAt"], "step-label", x["label"])]
        if "ring" in d:
            ev.append((d["ring"]["at"], "ring", ""))
        if "revisit" in d:
            r = d["revisit"]
            ev += [(r["growAt"], "grow2", ""), (r["strikeAt"], "strike", ""), (r["shrinkAt"], "shrink2", "")]
        if "quote" in d:
            q = d["quote"]
            ev += [(q["at"], "quote", q["title"]), (q["numberAt"], "number", q["number"]), (q["attributionAt"], "attribution", q["attribution"])]
        if "next" in d:
            n = d["next"]
            ev += [(n["arrowAt"], "arrow", ""), (n["stack"]["at"], "stack", n["stack"]["text"]), (n["fan"]["at"], "fan", "")]
        if "ask" in d:
            ev += [(d["ask"]["at"], "ask", d["ask"]["question"]), (d["ask"]["highlightAt"], "ask-hl", d["ask"]["highlight"])]
    return ev


def main() -> None:
    W = G.Words()
    spec = json.loads(G.OUT.read_text())
    route = json.loads((DATA / "route.json").read_text())
    layout = json.loads((DATA / "layout.json").read_text())
    words = json.loads(G.WORDS.read_text())
    flat = sorted((w for s in words["sentences"] for l in s["lines"] for w in l), key=lambda w: w["start"])
    paras = [p.split() for p in re.split(r"\n[ \t]*\n", G.SCRIPT.read_text().strip())]
    index = []  # (shifted start, seg, i, text)
    k = 0
    for pi, p in enumerate(paras, 1):
        for i, tok in enumerate(p, 1):
            index.append((W.shift(flat[k]["start"]), f"P{pi:02d}", i, tok))
            k += 1

    def anchor(t: float) -> tuple[str, str]:
        prev = [x for x in index if x[0] <= t + 1e-6]
        x = prev[-1] if prev else index[0]
        off = round(t - x[0], 3)
        return f"{x[1]}:[{x[2]}]{'+' if off >= 0 else '-'}{abs(off):.3f}", x[1]

    def says(t0: float, t1: float) -> str:
        return " ".join(x[3] for x in index if t0 - 1e-6 <= x[0] < t1 - 1e-6) or "（这一拍没有口播，停顿里接着做动作）"

    acts = [a for a in route["zig"]["actions"]]
    moves = {m["to"]: m for m in spec["moves"]}
    stations = {s["id"]: s for s in layout["stations"]}
    OUT.mkdir(exist_ok=True)
    (OUT / "sketches").mkdir(exist_ok=True)
    for f in (OUT / "sketches").glob("*.svg"):
        f.unlink()
    sfx = [(s["at"], s) for s in route["sfx"]]
    global SUB_STATION
    sub_t = float(spec["subscribe"]["at"][1:])
    SUB_STATION = max(((float(m["start"][1:]), m["to"]) for m in spec["moves"] if float(m["start"][1:]) <= sub_t), default=(0, "H"))[1]
    units = []
    for uid, title, sids, takeaway in UNITS:
        beats = []
        for sid in sids:
            s = next(x for x in G.STATIONS if x["id"] == sid)
            ev = sorted(((W.t(a), key, extra, a) for a, key, extra in tagged(s)), key=lambda e: e[0])
            if sid == SUB_STATION:  # 片中订阅贴纸（结构 5）算本站的一个画面事件
                ev = sorted(ev + [(float(spec["subscribe"]["at"][1:]), "subscribe", "Subscribe", "P18:like")], key=lambda e: e[0])
            if sid in moves:  # 换站：小炸 walk 引出镜头跟走，算进本站第一拍
                mv_t = float(moves[sid]["start"][1:])
            else:
                mv_t = None
            groups: list[list] = []
            para_of = lambda a: a.split(":")[0]
            for e in ev:
                if groups and e[0] - groups[-1][0][0] < 4.5 and len(groups[-1]) < 5 and para_of(e[3]) == para_of(groups[-1][0][3]):
                    groups[-1].append(e)
                else:
                    groups.append([e])
            if mv_t is not None:  # 换站单独一拍：小炸 walk 引出镜头跟走
                beats.append({"sid": sid, "t0": mv_t, "events": [], "move": True, "tmpl": s["template"]})
            for gi, grp in enumerate(groups):
                beats.append({"sid": sid, "t0": grp[0][0], "events": [e[:3] for e in grp], "move": False, "tmpl": s["template"]})
        # 角色：开头一拍铺垫（有问题的提问），记分板对比，步骤举例/拆开，最后一拍结论
        for i, b in enumerate(beats):
            keys = {e[1] for e in b["events"]}
            if i == 0:
                b["role"] = "提问" if uid == "U0" else "铺垫"
            elif i == len(beats) - 1:
                b["role"] = "结论" if uid != "U8" else "回扣"
            elif b["tmpl"] == "scoreboard":
                b["role"] = "对比"
            elif keys & {"ask", "question"}:
                b["role"] = "提问"
            elif b["move"]:
                b["role"] = "过渡"
            elif keys & {"strike", "shrink2", "ring"}:
                b["role"] = "拆开"
            else:
                b["role"] = "举例"
        units.append((uid, title, takeaway, beats))

    allbeats = [b for _, _, _, bs in units for b in bs]
    for i, b in enumerate(allbeats):
        b["t1"] = allbeats[i + 1]["t0"] if i + 1 < len(allbeats) else W.end + 1.0
    out_units, n_sketch = [], 0
    for uid, title, takeaway, beats in units:
        ub, logic = [], []
        for b in beats:
            bid = f"{b['sid']}-{len([x for x in ub if x['id'].startswith(b['sid'] + '-')]) + 1:02d}"
            at, para = anchor(b["t0"])
            zig = []
            for a in acts:
                if b["t0"] - 0.6 <= a["start"] < b["t1"] - 0.05 and a["action"] != "idle":
                    zig.append({"id": f"z{len(zig) + 1}", "action": a["action"], "facing": a["facing"], "at": anchor(a["start"])[0], "_t": a["start"]})
            if not zig:
                prev = [a for a in acts if a["start"] <= b["t0"] and a["action"] != "idle"][-1]
                zig.append({"id": "z1", "action": prev["action"], "facing": prev["facing"], "at": anchor(prev["start"])[0], "_t": prev["start"]})
            visuals = []
            for j, (t, key, extra) in enumerate(b["events"]):
                change, how, dur, what = KIND[key]
                trig = [z for z in zig if z["_t"] <= t + 0.05]
                trig = trig[-1] if trig else zig[0]
                visuals.append({"id": f"{b['sid']}-{key}-{j + 1}", "what": f"{what}{('：' + extra) if extra else ''}", "change": change, "how": how,
                                "at": anchor(t)[0], "dur": dur, "trigger": trig["id"],
                                "asset": "现有：快轨模板 " + {"hook": "T1 钩子卡", "scoreboard": "T2 记分板", "steps": "T3 步骤卡"}[b["tmpl"]]
                                + ("；本期示意图卡 cards/" + extra.split("（")[0] + ".png" if key in ("pop", "slide", "flip") else ""),
                                "note": "生成器按站点表排位，时刻对齐口播；示意画面标 Illustration"})
            sounds = [{"tier": "重音" if s["volume"] > 0.1 else "轻声", "kind": Path(s["src"]).stem, "src": s["src"],
                       "relDb": -16 if s["volume"] > 0.1 else -22, "at": anchor(t)[0]} for t, s in sfx if b["t0"] <= t < b["t1"]]
            moved = None
            camera = "停住"
            if b["move"]:
                w = next(a for a in acts if a["action"] == "walk" and abs(a["start"] - b["t0"]) < 0.05)
                zig.insert(0, {"id": "zw", "action": "walk", "facing": w["facing"], "at": anchor(w["start"])[0], "_t": w["start"]})
                camera, moved = "跟走", "zw"
            sketch = f"sketches/{bid}.svg"
            (OUT / sketch).write_text(draw(stations[b["sid"]], b, visuals))
            n_sketch += 1
            what = "、".join(v["what"].split("：")[0] for v in visuals[:3])
            ub.append({"id": bid, "para": para, "at": at, "role": b["role"],
                       "says": says(b["t0"], b["t1"]),
                       "viewer": f"〔{b['role']}〕{what}" + ("；镜头随小炸走到新的一站" if b["move"] else ""),
                       "leaves": "新出的纸留在本站，后面只缩小、划掉或被盖住，不撤" if b is not beats[-1] else "本单元的结论留在纸上，下一站接着用",
                       "sketch": sketch,
                       "frame": {"station": f"{b['sid']} {b['tmpl']}", "camera": camera, "zigHeightPx": 600, "movedBy": moved},
                       "zig": [{k: v for k, v in z.items() if k != "_t"} for z in zig],
                       "visuals": visuals, "sfx": sounds})
            logic.append(f"{b['role']}（{bid}：{what}）")
        out_units.append({"id": uid, "title": title, "paras": sorted({x["para"] for x in ub}, key=lambda p: int(p[1:])),
                          "takeaway": takeaway, "logic": " → ".join(logic), "beats": ub})
    # 段落覆盖：每段都要落在某个单元里
    used = {p for u in out_units for p in u["paras"]}
    allp = [f"P{i:02d}" for i in range(1, len(paras) + 1)]
    for u in out_units:
        for b in u["beats"]:
            pass
    missing = [p for p in allp if p not in used]
    board = {
        "version": 1, "episode": "08-make-n8n-or-code",
        "window": {"from": 0.0, "to": round(flat[-1]["end"] + 1.0, 3), "paras": allp},
        "canvas": {"note": f"快轨蛇形画布 {layout['canvas']['width']}×{layout['canvas']['height']}，{len(layout['stations'])} 站一站一格（格距 1720×1020），由 fasttrack 生成器按站点表排；镜头停住 1.2，换站时小炸同向走，片尾拉远到全景接结束语。站点表见 gen_spec.py STATIONS。"},
        "units": out_units,
    }
    if missing:
        print("未覆盖的段：", missing)
    (OUT / "storyboard.json").write_text(json.dumps(board, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(out_units)} 单元，{sum(len(u['beats']) for u in out_units)} 拍，草图 {n_sketch} 张")


def draw(st: dict, b: dict, visuals: list) -> str:
    """站内各件纸的方框：本拍新出的珊瑚色，之前出过的灰色，没出的不画；右侧画小炸。"""
    t1 = b["t1"]
    t0 = b["t0"]
    rects = []
    for e in st["elements"]:
        show = e.get("show")
        start = show[0]["from"] if show else 0
        if start >= t1:
            continue
        new = start >= t0 - 0.06
        x, y, w, h = e.get("x", 0), e.get("y", 0), e.get("width", 0), e.get("height", 0)
        if w <= 0 or h <= 0:
            continue
        col = "#D97757" if new else "#9A948A"
        label = re.sub(r"^[A-Za-z0-9]+-", "", e.get("id", ""))[:22]
        rects.append(f"<rect x='{x:.0f}' y='{y:.0f}' width='{w:.0f}' height='{h:.0f}' rx='6' fill='{'#FBE3D6' if new else '#F1ECE2'}' stroke='{col}' stroke-width='{5 if new else 3}'/>"
                     f"<text x='{x + 8:.0f}' y='{y + 26:.0f}' font-size='22' font-family='sans-serif' fill='{col}'>{label}</text>")
    zx, zy = (1690 / 1.2), (950 / 1.2)
    zig = (f"<g stroke='#26231F' stroke-width='4' fill='none'><circle cx='{zx:.0f}' cy='{zy - 430:.0f}' r='55' fill='#fff'/>"
           f"<path d='M{zx:.0f} {zy - 375:.0f} L{zx:.0f} {zy - 140:.0f} M{zx - 70:.0f} {zy - 300:.0f} L{zx + 60:.0f} {zy - 300:.0f} M{zx:.0f} {zy - 140:.0f} L{zx - 45:.0f} {zy:.0f} M{zx:.0f} {zy - 140:.0f} L{zx + 45:.0f} {zy:.0f}'/></g>"
           f"<text x='{zx - 60:.0f}' y='{zy + 40:.0f}' font-size='24' font-family='sans-serif' fill='#26231F'>小炸</text>")
    cam = "镜头跟走（换站）" if b["move"] else "停住 1.2"
    head = f"<text x='20' y='880' font-size='26' font-family='sans-serif' fill='#26231F'>{b['sid']} · {b['role']} · {cam} · 珊瑚＝本拍新出</text>"
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 900' width='800' height='450'>"
            f"<rect width='1600' height='900' fill='#FBF7EC' stroke='#26231F' stroke-width='4'/>{''.join(rects)}{zig}{head}</svg>")


if __name__ == "__main__":
    main()
