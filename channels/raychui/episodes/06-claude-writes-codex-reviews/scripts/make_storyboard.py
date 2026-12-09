"""第六期分镜：从站点表（gen_spec.py）和生成器排好的数据（data/）导出 storyboard/storyboard.json 和每拍一张构图草图。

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
    ("U0", "冷开场：Codex 不点头，Claude 不许停", ["H"], "一位开发者用 Claude Code 搭的审查做法：Claude 写方案、Codex 挑错，Codex 签字前 Claude 不许停；它改掉了人肉复制和偷懒跳过两个坏习惯，最后吊出“到底什么让审查停下来”。"),
    ("U1", "第 1 章：为什么要第二个模型", ["C1", "C1b", "C1c", "S1", "C1d"], "AI 写代码总会漏边界情况；自己查自己就像自己读不出错字，所以要换一个模型来审：Claude 当主力写方案，稳的 Codex 坐审稿席。"),
    ("U2", "第 2 章：人肉复制粘贴的桥", ["C2", "C2b", "C2c", "S2"], "手动在两个聊天窗之间搬意见有用，但并行起来人成了瓶颈，还会偷懒跳过；靠自觉不行，要让审查自动发生。"),
    ("U3", "第 3 章：作者、审稿人、门卫", ["C3", "C3b", "C3c"], "用出版社打比方：作者写稿、审稿人提意见到双方同意才盖章、门卫只认章；换成真名就是 Claude、Codex、Stop Hook，章就是方案文件末尾的标记。"),
    ("U4", "第 4 章：门卫什么时候放行", ["C4", "C4b", "C4c"], "Stop Hook 在 Claude 想结束时介入：要么放行，要么拦下再给一条指令；它查三件事，自己不审，只认标记；拆成两半各自好修。"),
    ("U5", "第 5 章：审稿循环", ["C5", "C5b", "C5c", "S5", "C5d"], "skill 让 Claude 从命令行把方案交给只读的 Codex；五步循环走到双方同意、写下标记才能停；通过的标准是真的同意，不是聊够几轮。"),
    ("U6", "第 6 章：第二轮是验收", ["C6", "C6b", "S6", "C6c", "C6d", "C6e"], "模型总想挑出点毛病，新开对话会没完没了；同一个对话里第一轮抓主要问题、第二轮验收修改，再走向一致；3 轮上限反而让审查假装通过，最后只剩“一致”一个标准。"),
    ("U7", "第 7 章：第二个模型能抓到什么", ["C7", "C7c"], "假设的结账方案只写了“不许超卖”没写怎么做，第二个模型能看出这个缺口；真实审查里 Codex 第一轮就抓出 10 处基本错误，比如字段名写错。"),
    ("U8", "第 8 章：搭一个 harness", ["C8", "C8b", "C8c", "C8d", "E1"], "这套做法是给 AI 搭的工作环境：钩子管执行、skill 管方法、标记管交接；不用花哨，去掉一个烦人的步骤就值；一个人也能有一整队的检查。最后收成三个检查，问观众审稿席给谁。"),
]
# 出场的写法：(变化类型, 方式, 时长, 中文说明)
KIND = {
    "hero": ("出场", "弹出", 0.4, "主角示意网页落下"), "slip": ("出场", "擦出", 0.6, "需求纸条逐行写出"), "slip2": ("出场", "擦出", 0.6, "纸条第二行写出"),
    "key": ("出场", "弹出", 0.3, "关键结果纸条拍上"), "note": ("变化", "圈出", 0.4, "批注圈出网页上的一处"), "grow": ("变化", "长大", 0.4, "主角网页长大"),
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
        ev += [(d["hero"]["revealAt"], "hero", "ReviewLoop 示意页"), (d["slip"]["linesAt"][0], "slip", " / ".join(d["slip"]["lines"][:2])),
               (d["slip"]["linesAt"][1], "slip2", d["slip"]["lines"][-1]), (d["key"]["at"], "key", d["key"]["text"])]
        ev += [(n["at"], "note", n["target"]) for n in d.get("notes", [])]
        ev += [(d["grow"], "grow", ""), (d["twist"]["at"], "twist", d["twist"]["text"]), (d["twist"]["shrinkAt"], "shrink", ""), (d["question"]["at"], "question", d["question"]["text"])]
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
    units = []
    for uid, title, sids, takeaway in UNITS:
        beats = []
        for sid in sids:
            s = next(x for x in G.STATIONS if x["id"] == sid)
            ev = sorted(((W.t(a), key, extra, a) for a, key, extra in tagged(s)), key=lambda e: e[0])
            if sid == "C3c":  # 片中订阅贴纸（结构 5）算本站的一个画面事件
                ev = sorted(ev + [(float(spec["subscribe"]["at"][1:]), "subscribe", "Subscribe", "P16:like")], key=lambda e: e[0])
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
        "version": 1, "episode": "06-claude-writes-codex-reviews",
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
