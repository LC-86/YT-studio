"""第七期分镜：从站点表（gen_spec.py）和生成器排好的数据（data/）导出 storyboard/storyboard.json 和每拍一张构图草图。

    python3 -I make_storyboard.py

一拍 = 同一站里 3–6 秒内的一组出场。草图按 layout.json 里本站各件纸的位置画方框：这一拍新出场的描珊瑚色，已在纸上的描灰，
小炸站在取景右侧。时刻一律写成「段号:[第几个词]±秒」，按录音时刻（逐词时间表）对回。
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EP = HERE.parent
spec_mod = importlib.util.spec_from_file_location("gen_spec", HERE / "gen_spec.py")
G = importlib.util.module_from_spec(spec_mod)
spec_mod.loader.exec_module(G)

DATA = EP / "data"
FINAL = EP / "data-final"
sys.path.insert(0, str(EP.parents[3] / "tools/storyboard"))
_vspec = importlib.util.spec_from_file_location("sb_verify", EP.parents[3] / "tools/storyboard/verify.py")
V = importlib.util.module_from_spec(_vspec)
_vspec.loader.exec_module(V)


def station_events(layout: dict, sid: str) -> list:
    """渲染用数据（data-final）里这一站各元素的出场和变化，和 storyboard verify 同一套算法；分镜的元素编号取这里的。"""
    lay = {"stations": [s if s["id"] == sid else {**s, "elements": []} for s in layout["stations"]]}
    events, _ = V.layout_events(lay, set())
    return sorted((e for e in events if not e.inherited), key=lambda e: e.time)
OUT = EP / "storyboard"
UNITS = [
    ("U0", "冷开场：写了规则，测试照样被跳过", ["H"], "CLAUDE.md 里写了「总是跑测试」，Claude Code 还是跳过；便签会被忽略，hook 让规则每次都发生，而且只要告诉 Claude 两件事就能做出来。预告两个 hook：拦密钥文件、判文风但脚本本身不判断。"),
    ("U1", "第 1 章：便签和自动门", ["C1", "C1b", "C1c", "S1"], "CLAUDE.md 是便签，模型尽力但不保证；便利店自动门每次都开；一句话前半是时机（事件）后半是动作，hook 把两半绑在一起；关键在谁来启动。"),
    ("U2", "第 2 章：什么时候该用 hook", ["C2", "C2b"], "说一次、写进 CLAUDE.md、做成 hook 三分法；hook 是项目 .claude/settings.json 里几行 JSON，只要读懂三层。"),
    ("U3", "第 3 章：何时、哪些、做什么", ["C3"], "以语法检查为例：事件 PostToolUse 定何时，匹配器 Edit|Write 定哪些，处理器 npm run lint 定做什么。"),
    ("U4", "第 4 章：一条时间线", ["C4", "C4b"], "2026 年 8 月时有 31 个事件，先记 4 个：SessionStart、PreToolUse、PostToolUse、Stop 的先后顺序；脚本里还能再加一道过滤；处理器当时有 5 种，常用 command。"),
    ("U5", "第 5 章：说两件事就能建", ["C5", "C5b", "S5", "C5c"], "一段请求做出提交前的密钥门卫：全局设置、PreToolUse + Bash、脚本只查 git commit；实测带 .env 的提交被拦、去掉后放行；规则清楚时脚本就够。"),
    ("U6", "第 6 章：门卫不是评委", ["C6", "C6b", "S6", "C6c"], "文风这种品味问题写不成规则：Stop hook 的脚本只点名哪些文章还没过，再叫一个 Agent 来评；第一轮 7 处同一句式判不过，第二轮通过盖章；交给第二个模型评审另有一期。"),
    ("U7", "第 7 章：能不能撑几个月", ["C7", "C7b"], "两项检查：范围要窄（先匹配器、再脚本细查），Stop hook 要知道何时停（印章放行、三轮不过交给人）。"),
    ("U8", "第 8 章：换成 Codex", ["C8", "S8", "C8b"], "思路相同但事件和处理器不同：2026 年 8 月时 31 对 11 个事件、5 种对 1 种处理器；两个 hook 都能搬，把问题告诉 Codex 让它按自己的格式重建，不要粘配置。"),
    ("U9", "收尾：便签请求，hook 让它发生", ["E1", "E2"], "回到被跳过的测试：何时、哪些、做什么；从每次都要提醒 AI 的一件事开始，先做第一版再查范围和停止条件；问观众先把哪条提醒交给 hook。"),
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
        ev += [(d["hero"]["revealAt"], "hero", "Tasklane 示意页"), (d["slip"]["linesAt"][0], "slip", " / ".join(d["slip"]["lines"][:2])),
               (d["slip"]["linesAt"][1], "slip2", d["slip"]["lines"][-1]), (d["key"]["at"], "key", d["key"]["text"])]
        ev += [(n["at"], "note", n["target"]) for n in d.get("notes", [])]
        ev += [(d["grow"], "grow", ""), (d["twist"]["at"], "twist", d["twist"]["text"]), (d["twist"]["shrinkAt"], "shrink", ""), (d["question"]["at"], "question", d["question"]["text"])]
    elif s["template"] == "scoreboard":
        ev += [(d["at"], "sb-title", d["title"])] + [(c["at"], "sb-card", f'{c["name"]} {c["value"]}') for c in d["contestants"]] + [(d["vsAt"], "sb-vs", "")]
        ev += [(v["at"], "sb-bar", f'{v["value"]} {d["bar"]["unit"]}') for v in d.get("bar", {}).get("values", [])]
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
            if sid == "C4":  # 片中订阅贴纸（结构 5）算本站的一个画面事件
                ev = sorted(ev + [(float(spec["subscribe"]["at"][1:]), "subscribe", "Subscribe", "P14:saving")], key=lambda e: e[0])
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
            st_beats = [{"sid": sid, "t0": grp[0][0], "events": [e[:3] for e in grp], "move": False, "tmpl": s["template"]} for grp in groups]
            if mv_t is not None:  # 换站单独一拍：小炸 walk 引出镜头跟走（订阅贴纸在换站前弹出时排在它前面）
                st_beats.append({"sid": sid, "t0": mv_t, "events": [], "move": True, "tmpl": s["template"]})
            beats += sorted(st_beats, key=lambda b: (b["t0"], not b["move"]))
        # 角色：开头一拍铺垫（有问题的提问），记分板对比，步骤举例/拆开，最后一拍结论
        for i, b in enumerate(beats):
            keys = {e[1] for e in b["events"]}
            if i == 0:
                b["role"] = "提问" if uid == "U0" else "铺垫"
            elif i == len(beats) - 1:
                b["role"] = "结论" if uid != "U9" else "回扣"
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

    final_layout = json.loads((FINAL / "layout.json").read_text())
    pools = {sid: station_events(final_layout, sid) for sid in stations}
    allbeats = [b for _, _, _, bs in units for b in bs]
    for i, b in enumerate(allbeats):
        b["t1"] = allbeats[i + 1]["t0"] if i + 1 < len(allbeats) else W.end + 1.0
    # 小炸动作归属：每个动作只记进一拍（先到先得）；没分到动作的拍，从前面动作多于一个的拍里借最近的一个
    owner: dict[int, int] = {}
    for ai, a in enumerate(acts):
        if a["action"] == "idle":
            continue
        k = next((k for k, b in enumerate(allbeats) if b["t0"] - 0.6 <= a["start"] < b["t1"] - 0.05), None)
        if k is not None:
            owner[ai] = k
    for k, b in enumerate(allbeats):
        if k in owner.values():
            continue
        cands = [ai for ai, kk in owner.items() if acts[ai]["start"] < b["t1"] and acts[ai]["start"] >= b["t0"] - 1.5
                 and list(owner.values()).count(kk) >= 2]
        if cands:
            owner[max(cands, key=lambda ai: acts[ai]["start"])] = k
            continue
        # 前一拍只有一个动作、再前一拍有多个：顺次往后挪一个（前一拍拿再前一拍的最后一个）
        mine = lambda kk: sorted((ai for ai, o in owner.items() if o == kk), key=lambda ai: acts[ai]["start"])
        p1, p2 = mine(k - 1), mine(k - 2)
        if len(p1) == 1 and len(p2) >= 2 and acts[p1[0]]["start"] >= b["t0"] - 1.5 and acts[p2[-1]]["start"] >= allbeats[k - 1]["t0"] - 3.0:
            owner[p1[0]], owner[p2[-1]] = k, k - 1
    beat_no = {id(b): k for k, b in enumerate(allbeats)}
    placed = []  # (分镜里的拍, 内部拍)
    out_units, n_sketch = [], 0
    for uid, title, takeaway, beats in units:
        ub, logic = [], []
        for b in beats:
            bid = f"{b['sid']}-{len([x for x in ub if x['id'].startswith(b['sid'] + '-')]) + 1:02d}"
            at, para = anchor(b["t0"])
            zig = []
            for ai, a in enumerate(acts):
                if owner.get(ai) == beat_no[id(b)]:
                    zig.append({"id": f"z{len(zig) + 1}", "action": a["action"], "facing": a["facing"], "at": anchor(a["start"])[0], "_t": a["start"]})
            if not zig:
                prev = [a for a in acts if a["start"] <= b["t0"] and a["action"] != "idle"][-1]
                zig.append({"id": "z1", "action": prev["action"], "facing": prev["facing"], "at": anchor(prev["start"])[0], "_t": prev["start"]})
            visuals = []
            pool = pools[b["sid"]]
            for j, (t, key, extra) in enumerate(b["events"]):
                change, how, dur, what = KIND[key]
                hit = min((e for e in pool if e.kind != "退场"), key=lambda e: abs(e.time - t), default=None)
                if hit is None or abs(hit.time - t) > 0.25:  # 固定在取景上的件（订阅贴纸）挂在别的站下面
                    pool = next((pl for pl in pools.values() for e in pl if e.kind != "退场" and abs(e.time - t) <= 0.25), pool)
                    hit = min((e for e in pool if e.kind != "退场"), key=lambda e: abs(e.time - t), default=None)
                vid = f"{b['sid']}-{key}-{j + 1}"
                if hit is not None and abs(hit.time - t) <= 0.25:
                    pool.remove(hit)
                    vid, t = hit.name, hit.time
                    if not (change == "变化" and hit.kind == "出场" and how in V.MARKS) and hit.kind != change:
                        # 数据里这一下的类型和站点表写法不同（例如主角网页第 0 帧已在，0.2 秒是换上内容）：照数据记，方式取同类里最贴近的
                        change, how = hit.kind, {"出场": "弹出", "变化": "换图"}[hit.kind]
                trig = [z for z in zig if z["_t"] <= t + 0.05]
                trig = trig[-1] if trig else zig[0]
                visuals.append({"id": vid, "what": f"{what}{('：' + extra) if extra else ''}", "change": change, "how": how,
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
                same = next((z for z in zig if z["action"] == "walk" and abs(z["_t"] - w["start"]) < 0.05), None)
                if same is None:
                    same = {"id": "zw", "action": "walk", "facing": w["facing"], "at": anchor(w["start"])[0], "_t": w["start"]}
                    zig.insert(0, same)
                camera, moved = "跟走", same["id"]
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
            placed.append((ub[-1], b))
            logic.append(f"{b['role']}（{bid}：{what}）")
        out_units.append({"id": uid, "title": title, "paras": sorted({x["para"] for x in ub}, key=lambda p: int(p[1:])),
                          "takeaway": takeaway, "logic": " → ".join(logic), "beats": ub})
    # 生成器排出、站点表没单独写的那几下（部件跟着主件出场、回看放大、旧卡退到旁边、退场）：照数据补进所在的拍
    HOW = {"出场": "滑入", "退场": "淡出"}
    for sid, pool in pools.items():
        for e in pool:
            hit = next(((sb, b) for sb, b in placed if b["sid"] == sid and b["t0"] - 0.6 <= e.time < b["t1"]), None) \
                or next(((sb, b) for sb, b in placed if b["t0"] - 0.6 <= e.time < b["t1"]), None)
            if hit is None:
                continue
            sb, b = hit
            how = HOW.get(e.kind) or ("长大" if "grow" in e.name else "缩小" if any(w in e.name for w in ("recede", "fade", "shrink")) else "换图")
            trig = [z for z in sb["zig"] if True]
            sb["visuals"].append({"id": e.name, "what": f"生成器排出的部件 {e.name}（{e.kind}）", "change": e.kind, "how": how,
                                  "at": anchor(e.time)[0], "dur": 0.4, "trigger": sb["zig"][-1]["id"],
                                  "asset": "现有：快轨模板（生成器按站点表排出）", "note": "随主件或模板动作一起出现，时刻取自 data-final"})
    # 段落覆盖：每段都要落在某个单元里
    used = {p for u in out_units for p in u["paras"]}
    allp = [f"P{i:02d}" for i in range(1, len(paras) + 1)]
    for u in out_units:
        for b in u["beats"]:
            pass
    missing = [p for p in allp if p not in used]
    board = {
        "version": 1, "episode": "07-hooks",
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
