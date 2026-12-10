"""第三期快轨模板数据：站点内容写在这里，换站时刻、小炸表演和音效按逐词时间表算好，写成 fasttrack/spec.json。

    python3 -I gen_spec.py            # 读上一级《逐词时间表.json》《英文配音稿.txt》

站点表（站号、模板、主线物件、接上一站的什么）就是 STATIONS；画面都是按稿件生成的示意，不用原片画面。
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

EP = Path(__file__).resolve().parent.parent
SCRIPT = EP / "英文配音稿.txt"
WORDS = EP / "逐词时间表.json"
OUT = EP / "fasttrack/spec.json"
PAUSE_MAX, PAUSE_KEEP = 0.7, 0.5  # 同生成器默认 NARRATION_PAUSE
# 稿件指定的读图留白原样保留（P18 末 2 秒读 parity test，P27 “and repeat.” 后 3 秒读飞轮）：写停顿后第一个词的录音起点
PAUSE_HOLD = [299.43, 481.87]
CELL_W, CELL_H, HOLD, PEAK, FPS = 1600 + 120, 900 + 120, 1.2, 11.8, 60


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9']", "", s.lower().replace("’", "'"))


# ---------------- 逐词时间（同生成器：先压停顿，再按段号和词找） ----------------
class Words:
    def __init__(self) -> None:
        paras = [p.split() for p in re.split(r"\n[ \t]*\n", SCRIPT.read_text().strip())]
        d = json.loads(WORDS.read_text())
        flat = sorted((w for s in d["sentences"] for l in s["lines"] for w in l), key=lambda w: w["start"])
        cuts, spoken = [], flat[0]["end"]
        for w in flat[1:]:
            if w["start"] - spoken > PAUSE_MAX + 1e-6 and not any(abs(h - w["start"]) < 0.05 for h in PAUSE_HOLD):
                cuts.append((spoken + PAUSE_KEEP / 2, w["start"] - PAUSE_KEEP / 2))
            spoken = max(spoken, w["end"])
        self.cuts = cuts
        tokens = [(f"P{i:02d}", norm(t)) for i, p in enumerate(paras, 1) for t in p]
        assert len(tokens) == len(flat), (len(tokens), len(flat))
        self.seg: dict[str, list[tuple[str, float, float]]] = {}
        for (seg, tok), w in zip(tokens, flat):
            self.seg.setdefault(seg, []).append((tok, self.shift(w["start"]), self.shift(w["end"])))
        self.end = self.shift(flat[-1]["end"])
        self.raw_end = flat[-1]["end"]

    def shift(self, t: float) -> float:
        d = 0.0
        for a, b in self.cuts:
            d += (b - a) if t >= b else (t - a) if t > a else 0
        return round(t - d, 3)

    def t(self, anchor: str | float) -> float:
        if isinstance(anchor, (int, float)):
            return float(anchor)
        if anchor.startswith("="):
            return float(anchor[1:])
        m = re.fullmatch(r"(P\d\d):([^#~+\-\s]+(?:-[a-z]+)*)(?:#(\d+))?(~?)([+-]\d+(?:\.\d+)?)?", anchor)
        assert m, anchor
        seg, tok, nth, tail, off = m.group(1), norm(m.group(2)), int(m.group(3) or 1), m.group(4), float(m.group(5) or 0)
        hits = [w for w in self.seg[seg] if w[0] == tok]
        assert len(hits) >= nth, f"{anchor}：段里没有第 {nth} 个 {tok}"
        w = hits[nth - 1]
        return round((w[2] if tail else w[1]) + off, 3)

    def first(self, seg: str) -> float:
        return self.seg[seg][0][1]

    def last(self, seg: str) -> float:
        return self.seg[seg][-1][2]


# ---------------- 站点表 ----------------
def st(tick, label, image, at, label_at, enter):
    return {"tick": tick, "label": label, "image": image, "at": at, "labelAt": label_at, "enter": enter}


def ask(q, hl, at, hl_at):
    return {"question": q, "highlight": hl, "at": at, "highlightAt": hl_at}


def steps(sid, links, label, ruler, three, chapter=None, **extra):
    data = {"variant": "timeline"}
    if chapter:
        data["chapter"] = {"no": chapter[0], "title": chapter[1], "at": chapter[2], "titleAt": chapter[3]}
    data.update({"label": {"text": label[0], "at": label[1]}, "rulerAt": ruler, "steps": three})
    data.update(extra)
    s = {"id": sid, "template": "steps", "data": data}
    if links:
        s["links"] = links
    return s


def IMG(n: str) -> dict:
    w, h = (567, 882) if n.startswith("r-") else (780, 516) if n.startswith("sb-") else (816, 546)
    return {"src": f"episodes/03-state-over-action/cards/{n}.png", "crop": [0, 0, w, h]}

MOCKUPS = {
    "clipwright": {
        "brand": "Clipwright",
        "kicker": "AI VIDEO-EDITING AGENT",
        "headline": ["Edit your video", "by just asking."],
        "phone": {"time": "9:41", "line": "edit ready"},
        "features": ["Cuts on request", "Timeline actions", "Auto captions"],
        "pricing": 3,
    }
}

STATIONS = [
    {"id": "H", "template": "hook", "data": {
        "title": "SAME MODEL, LOST", "highlight": "LOST",
        "hero": {"mockup": "clipwright", "revealAt": "P01:building"},
        "slip": {"title": "SAME TEST", "lines": ["Months of agent work", "Same new model", "Same task"], "linesAt": ["P01:plugged", "P01:Same"]},
        "key": {"text": "STILL LOST", "at": "P01:Still"},
        "notes": [{"target": "headline", "at": "P02:matters"}, {"target": "cards", "at": "P02:decides"}],
        "grow": "P02:stronger",
        "twist": {"text": "1 MISSING", "at": "P01:Still+0.6", "shrinkAt": "P02:We'll"},
        "question": {"text": "WHICH ONE?", "highlight": "ONE?", "at": "P02:which", "highlightAt": "P02:which+0.4"},
    }},
    steps("C1", None, ("GENERAL AGENTS", "P03:admit"), "P03:that",
          [st("CODEX", "WON", "trophy-codex", "P03:general-purpose", "P03:fair", "pop"),
           st("CLAUDE", "WON", "trophy-cc", "P03:Claude", "P03:square", "slide"),
           st("THEIRS", "AWKWARD", "whiteflag", "P03:system", "P03:awkward", "flip")],
          chapter=(1, "BEATEN INTO AGREEMENT", "P03:answer", "P03:much"),
          revisit={"index": 2, "growAt": "P04:show", "strikeAt": "P04:glance", "shrinkAt": "P04:Months"},
          ask=ask("JUST A SKILL?", "SKILL?", "P04:Can't", "P04:skill")),
    {"id": "S1", "template": "scoreboard", "links": "上一站被划掉的白旗机器人：它的成绩换成一根长条，和模型升级比", "data": {
        "title": "60% → 70% → 90%", "evidence": "ILLUSTRATION", "at": "P05:story",
        "contestants": [
            {"name": "AGENT DESIGN", "value": "70%", "at": "P05:design", "image": "sb-design"},
            {"name": "MODEL UPDATE", "value": "90%", "at": "P05:updates", "image": "sb-upgrade"},
        ],
        "vsAt": "P05:Then",
        "bar": {"unit": "%", "max": 100, "ticks": [0, 60, 70, 90, 100],
                "values": [{"who": 0, "value": 70, "at": "P05:push"}, {"who": 1, "value": 90, "at": "P05:hits"}]},
    }},
    steps("C1c", "上一站的 90% 长条：模型外面那层壳还剩什么", ("THE HARNESS", "P06:harness"), "P06:shell",
          [st("1", "PERMISSIONS", "h-perm", "P06:Permissions", "P06:sandboxing-0.2", "pop"),
           st("2", "SANDBOX", "h-sandbox", "P06:sandboxing", "P06:managing-0.2", "slide"),
           st("3", "STATE", "h-state", "P06:managing", "P06:state", "flip")],
          ring={"at": "P06:disappear"},
          quote={"variant": "number", "source_kind": "history", "title": "WIPES MONTHS", "number": "1",
                 "attribution": "— one release", "at": "P06:racing", "attributionAt": "P06:erase", "numberAt": "P06:One"},
          ask=ask("JOIN THEM?", "JOIN", "P07:join", "P07:join+0.4")),
    steps("C2", None, ("A RUNNING APP", "P08:running"), "P08:holds",
          [st("1", "CODE = RULES", "code", "P08:One", "P08:rules", "pop"),
           st("2", "STATE = DATA", "state", "P08:other", "P08:produce", "slide"),
           st("3", "EDITOR STATE", "timeline", "P09:Picture", "P09:captions", "flip")],
          chapter=(2, "CODE VS STATE", "P08:Because", "P08:different"),
          quote={"variant": "number", "source_kind": "doc", "title": "THINGS HELD", "number": "2",
                 "attribution": "— code, state", "at": "P08:split", "attributionAt": "P08:Everything", "numberAt": "P08:mind"},
          revisit={"index": 0, "growAt": "P09:None", "strikeAt": "P09:code", "shrinkAt": "P09:state"}),
    steps("C2b", "上一站的时间线卡：编程 Agent 想进去改它", ("CODING AGENTS", "P10:coding"), "P10:files",
          [st("1", "FILES", "files", "P10:They", "P10:edit", "pop"),
           st("2", "RUN → STATE", "run", "P10:run", "P10:creates", "slide"),
           st("3", "NO PATH IN", "nopath", "P10:running", "P10:inside", "flip")],
          ring={"at": "P11:problem"},
          next={"arrowAt": "P11:read", "stack": {"text": "LIVE STATE", "at": "P11:clips"}, "fan": {"images": [f"r-st{i}" for i in range(1, 6)], "at": "P11:timeline", "focusAt": "P11:dragged"}},
          ask=ask("SMARTER AI?", "SMARTER", "P11:smarter", "P11:fix")),
    steps("C3", None, ("MCP · CLI · SDK · RPC", "P13:MCP"), "P13:command-line",
          [st("1", "A BRIDGE IN", "bridge", "P13:SDK", "P13:doors", "pop"),
           st("2", "4 BRIDGES", "defs", "P13:standard", "P13:plug", "slide"),
           st("3", "FOR HUMANS", "humans", "P14:building", "P14:humans", "flip")],
          chapter=(3, "BUILD A BRIDGE", "P13:that", "P13:answer"),
          ring={"at": "P14:solved"}),
    steps("C3b", "上一站「为人设计」那张卡：拿一个动作来试", ("MOVE ONE CLIP", "P15:drags"), "P15:timeline",
          [st("1", "FAKE A DRAG", "drag", "P15:Fake", "P15:mouse", "pop"),
           st("2", "EDIT THE DATA", "db", "P15:skip", "P15:directly", "slide"),
           st("3", "TWO LOGICS?", "twopaths", "P16:two", "P16:people", "flip")],
          ring={"at": "P15:trouble"},
          ask=ask("ONE OR TWO?", "ONE", "P16:Or", "P16:Or+0.5")),
    steps("C4", None, ("EVERY · EARLY 2026", "P17:In"), "P17:early",
          [st("1", "THE GUIDE", "every", "P17:2026", "P17:Architectures", "pop"),
           st("2", "1 PARITY", "parity", "P17:parity", "P18:idea", "slide"),
           st("3", "THE TEST", "parity-test", "P18:test", "P18:Pick", "flip")],
          chapter=(4, "AGENT NATIVE", "P17:Some", "P17:working"),
          quote={"variant": "number", "source_kind": "doc", "title": "PRINCIPLE", "number": "1",
                 "attribution": "— Dan Shipper · Claude", "at": "P18:foundational", "attributionAt": "P18:principle", "numberAt": "P18:Without"},
          ask=ask("CAN AGENTS?", "AGENTS?", "P18:Can#2", "P18:Can#2+0.5")),
    steps("C4b", "上一站的「第一原则」：工程版的落法", ("BUILDER.IO · MAY 2026", "P19:architecture"), "P19:rule",
          [st("1", "DEFINE ONCE", "builder", "P19:Their", "P19:once", "pop"),
           st("2", "REPLY ACTION", "defineaction", "P19:example", "P19:saves", "slide"),
           st("3", "SIX SURFACES", "six", "P19:six", "P19:screen", "flip")],
          quote={"variant": "number", "source_kind": "doc", "title": "SURFACES", "number": "6",
                 "attribution": "— Builder.io", "at": "P19:command", "attributionAt": "P19:MCP", "numberAt": "P19:Even"},
          ring={"at": "P19:words"}),
    steps("C4c", "上一站的「定义一次」：放回视频剪辑器", ("ONE FUNCTION", "P20:function"), "P20:moveClip",
          [st("1", "UI → moveClip", "ui-move", "P20:drags", "P20:UI", "pop"),
           st("2", "MCP → moveClip", "mcp-move", "P20:MCP", "P20:same", "slide"),
           st("3", "WRITTEN ONCE", "once", "P20:One", "P20:multiple", "flip")],
          ring={"at": "P21:bolting"},
          ask=ask("SOUNDS RIGHT?", "RIGHT?", "P21:Sounds", "P21:right")),
    steps("C5", None, ("THEIR ACTION LIST", "P22:team"), "P22:found",
          [st("1", "CUT", "act-cut", "P22:editor", "P22:cut+0.3", "pop"),
           st("2", "MOVE", "act-move", "P22:move", "P22:move+0.3", "slide"),
           st("3", "REARRANGE", "act-rearr", "P22:rearrange", "P22:timeline", "flip")],
          chapter=(5, "THE MISSING BUTTON", "P22:When", "P22:dug"),
          ring={"at": "P22:missing"},
          ask=ask("COLOR GRADE?", "COLOR", "P22:color", "P22:grading")),
    {"id": "S5", "template": "scoreboard", "links": "上一站的动作清单少了调色：两个 Agent 各自怎么办", "data": {
        "title": "SAME MODEL, TWO AGENTS", "evidence": "REPORTED", "at": "P23:nobody",
        "contestants": [
            {"name": "THEIR AGENT", "value": "STUCK", "at": "P23:looked", "image": "sb-stuck"},
            {"name": "CLAUDE CODE", "value": "PYTHON", "at": "P23:Python", "image": "sb-python"},
        ],
        "vsAt": "P23:care",
    }},
    steps("C5b", "上一站的胜负：问题出在动作层", ("ACTION LAYER", "P24:The"), "P24:difference",
          [st("1", "THE CEILING", "ceiling", "P24:Claude", "P24:ceiling", "pop"),
           st("2", "INVISIBLE GAPS", "q-gaps", "P25:gaps", "P25:invisible", "slide"),
           st("3", "TASTE?", "q-taste", "P25:Take", "P25:flat", "flip")],
          ask=ask("NO TOOL?", "TOOL?", "P25:Is", "P25:tools"),
          # V13（成片检查第 1 轮返修 6）：天花板卡之后到 INVISIBLE GAPS 之间 20 秒只有一张小卡，补一张数字卡接住“再加一个动作”
          quote={"variant": "number", "source_kind": "history", "title": "ADD ONE MORE", "number": "+1",
                 "attribution": "— every upgrade", "at": "P24:ceiling+0.3", "attributionAt": "P25:upgrade", "numberAt": "P25:add"},
          next={"arrowAt": "P26:keep", "stack": {"text": "A TREADMILL", "at": "P26:treadmill"},
                "fan": {"images": [f"r-rel{i}" for i in range(1, 6)], "at": "P26:faster", "focusAt": "P26:faster+0.65"}}),
    steps("C6", None, ("EVERY · EMERGENT", "P27:guide"), "P27:accomplishes",
          [st("1", "EMERGENT", "emergent", "P27:called", "P27:combining#2", "pop"),
           st("2", "THE FLYWHEEL", "flywheel", "P27:flywheel", "P27:parity", "slide"),
           st("3", "WRITE TOOLS", "write-tools", "P28:writes", "P28:define", "flip")],
          chapter=(6, "LET THE AGENT WRITE IT", "P27:Dan", "P27:emergent"),
          ring={"at": "P27:test"},
          revisit={"index": 0, "growAt": "P28:further", "strikeAt": "P28:combine", "shrinkAt": "P28:writes~"},
          ask=ask("STOP WHERE?", "WHERE?", "P28:Where", "P28:stop")),
    steps("C6b", "上一站的「动作」：拆成一个公式", ("NEW = f(CURRENT)", "P29:New"), "P29:equals",
          [st("1", "CUT = ONE f", "f-cut", "P29:Cut", "P29:fixed", "pop"),
           st("2", "WRITTEN AHEAD", "f-rearr", "P29:Rearranging", "P29:Developers", "slide"),
           st("3", "AGENT WRITES f", "f-agent", "P30:why", "P30:reads", "flip")],
          ring={"at": "P30:writes"},
          revisit={"index": 1, "growAt": "P30:agents", "strikeAt": "P30:Say", "shrinkAt": "P30:reads"},
          quote={"variant": "number", "source_kind": "doc", "title": "NEW STATE =", "number": "f",
                 "attribution": "— an action", "at": "P29:equals", "attributionAt": "P29:current", "numberAt": "P29:f"}),
    steps("C6c", "上一站 Agent 写出的 f：结果要过三关", ("STATE OVER ACTION", "P31:passes"), "P31:renders",
          [st("1", "3 CHECKS", "three-checks", "P31:correctly", "P31:why", "pop"),
           st("2", "THE BOUNDARY", "boundary", "P32:boundary", "P32:decides", "slide"),
           st("3", "SAFE CODE", "bricks", "P32:Permissions", "P32:undo", "flip")],
          ring={"at": "P32:scribble"},
          quote={"variant": "number", "source_kind": "doc", "title": "STAY IN CODE", "number": "4",
                 "attribution": "— the safeguards", "at": "P32:isolated", "attributionAt": "P32:checks", "numberAt": "P32:undo+0.15"}),
    steps("C7", None, ("WATCH YOUR USERS", "P33:keeps"), "P33:writing",
          [st("1", "SAME FUNCTION", "repeat", "P33:same", "P33:again", "pop"),
           st("2", "LOCK IT IN", "lockin", "P33:lock", "P33:action", "slide"),
           st("3", "FASTER", "faster", "P33:less", "P33:faster", "flip")],
          chapter=(7, "ACTIONS AS RESULTS", "P33:Watch", "P33:app"),
          ring={"at": "P34:core"},
          ask=ask("OR A RESULT?", "RESULT?", "P34:limit", "P34:result")),
    steps("C7b", "上一站「锁成动作」：未来软件里的 Agent", ("FUTURE SOFTWARE", "P35:prediction"), "P35:software",
          [st("1", "CODING AGENT", "future", "P35:general", "P35:reads", "pop"),
           st("2", "LOOP 1", "loop1", "P36:Loop", "P36:stronger", "slide"),
           st("3", "LOOP 2", "loop2", "P36:Loop#2", "P36:faster", "flip")],
          ring={"at": "P36:stop"}),
    steps("E1", "上一站的两个循环：回看这个团队走过的路", ("THE PATH", "P37:team"), "P37:walked",
          [st("1", "CUSTOM AGENT", "whiteflag", "P37:custom", "P37:agent", "pop"),
           st("2", "A BRIDGE", "bridge", "P37:bridge", "P37:app", "slide"),
           st("3", "MANY DOORS", "once", "P37:doors", "P37:doors+0.4", "flip")],
          ring={"at": "P37:limit"},
          next={"arrowAt": "P37:missing", "stack": {"text": "STATE > ACTION", "at": "P37:finally"},
                "fan": {"images": ["r-score", "r-bridge", "r-once", "r-color", "r-state"], "at": "P37:Back", "focusAt": "P37:Back+0.7"}}),
    steps("E2", "上一站回顾的最后一张「状态优先」：给你的建议", ("DON'T RACE", "P37:smart"), "P37:racing",
          [st("1", "LET THEM RACE", "race", "P37:race", "P37:pretend", "pop"),
           st("2", "CATCH UPGRADES", "catch", "P37:catches", "P37:upgrade", "slide"),
           st("3", "NO TECH DEBT", "debt", "P37:architecture", "P37:debt", "flip")],
          ring={"at": "P38:So"},
          ask=ask("YOUR BUTTON?", "BUTTON?", "P38:missing", "P38:Would")),
]

# ---------------- 每个出场配小炸的动作（模板通用 7：出场由同一拍的动作引出） ----------------
LEAD = {"slap": 0.3, "flip": 0.4, "present": 0.35, "point": 0.35, "push": 0.2, "nod": 0.0, "think": 0.0, "surprise": 0.2, "shrug": 0.1}


def events(s: dict) -> list[tuple[str, str]]:
    """站里所有带时刻的出场：(时刻, 小炸动作)"""
    d, ev = s["data"], []
    if s["template"] == "hook":
        ev += [(d["hero"]["revealAt"], "slap"), (d["slip"]["linesAt"][0], "present"), (d["slip"]["linesAt"][1], "point"), (d["key"]["at"], "slap")]
        ev += [(n["at"], "point") for n in d.get("notes", [])]
        ev += [(d["grow"], "nod"), (d["twist"]["at"], "slap"), (d["twist"]["shrinkAt"], "think"), (d["question"]["at"], "present")]
    elif s["template"] == "scoreboard":
        ev += [(d["at"], "point")] + [(c["at"], "slap") for c in d["contestants"]] + [(d["vsAt"], "surprise")]
        ev += [(v["at"], "push") for v in d.get("bar", {}).get("values", [])]
    else:
        if "chapter" in d:
            ev += [(d["chapter"]["at"], "slap"), (d["chapter"]["titleAt"], "point")]
        ev += [(d["label"]["at"], "point"), (d["rulerAt"], "present")]
        for x in d["steps"]:
            ev += [(x["at"], {"pop": "slap", "slide": "present", "flip": "flip"}[x["enter"]]), (x["labelAt"], "point")]
        if "ring" in d:
            ev.append((d["ring"]["at"], "point"))
        if "revisit" in d:
            r = d["revisit"]
            ev += [(r["growAt"], "point"), (r["strikeAt"], "shrug"), (r["shrinkAt"], "nod")]
        if "quote" in d:
            q = d["quote"]
            ev += [(q["at"], "present"), (q["numberAt"], "point"), (q["attributionAt"], "nod")]
        if "next" in d:
            n = d["next"]
            ev += [(n["arrowAt"], "point"), (n["stack"]["at"], "present"), (n["fan"]["at"], "flip")] + ([(n["fan"]["focusAt"], "point")] if "focusAt" in n["fan"] else [])
        if "ask" in d:
            ev += [(d["ask"]["at"], "present"), (d["ask"]["highlightAt"], "think")]
    return ev


FILL = ["talk", "nod", "think", "talk", "shrug", "nod", "talk", "think"]
SFX_LIGHT = ["ui-click-3", "card-shove-1", "book-flip-1", "ui-click-4", "card-place-2", "ui-click-2", "soft-thud-1", "ui-click-5"]
SFX_HEAVY = ["card-place-3", "card-place-4", "book-place-1", "book-place-2", "drop-3"]


def main() -> None:
    W = Words()
    n = len(STATIONS)
    cols = next(c for c in range(1, n + 1) if math.ceil(n / c) * CELL_H + 480 - 120 <= (c * CELL_W + 480) * 9 / 16)
    pos = {}
    for i, s in enumerate(STATIONS):
        row = i // cols
        col = cols - 1 - i % cols if row % 2 else i % cols
        pos[s["id"]] = (col * CELL_W, row * CELL_H)

    # 每站的出场时刻
    st_ev = [sorted(((W.t(a), act, a) for a, act in events(s)), key=lambda e: e[0]) for s in STATIONS]
    for i, ev in enumerate(st_ev):
        if i and ev[0][0] < st_ev[i - 1][-1][0]:
            raise SystemExit(f"{STATIONS[i]['id']} 的第一个出场 {ev[0]} 早于上一站最后一个 {st_ev[i - 1][-1]}")

    # 换站：在上一站最后一个出场之后、本站第一个出场之前走完；尽量早走（留够时间看完上一站最后一下 0.8 秒）
    sub_at = W.t("P12:like") - 0.2
    sub_until = min(W.t("P12:subscribe~") + 0.4, sub_at + 7.9)
    moves, walks, bad = [], [], []
    for i in range(1, n):
        a, b = pos[STATIONS[i - 1]["id"]], pos[STATIONS[i]["id"]]
        dur = math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) * 1.5 * HOLD / PEAK) / FPS
        lo, hi = st_ev[i - 1][-1][0] + 0.5, st_ev[i][0][0] - 0.15 - dur
        if hi < lo:
            bad.append(f"换站到 {STATIONS[i]['id']} 差 {lo - hi:.2f} 秒：上一站最后出场 {st_ev[i - 1][-1]}，本站第一个 {st_ev[i][0]}，走一次 {dur:.2f} 秒")
            continue
        start = round(max(lo, hi - 1.5), 3)
        if start < sub_until + 0.05 and start + dur > sub_at:  # 订阅贴纸在屏上时镜头不动
            start = round(sub_until + 0.1, 3)
            if start > hi:
                bad.append(f"换站到 {STATIONS[i]['id']} 要等订阅贴纸收起，差 {start - hi:.2f} 秒")
        moves.append({"id": f"to{STATIONS[i]['id']}", "to": STATIONS[i]["id"], "start": f"={start}"})
        walks.append((start, start + dur))

    if bad:
        raise SystemExit("\n".join(bad))
    # 小炸：每个出场前按动作提前量做一下；挤在一起的只留先到的；空档 > 2.6 秒补一个
    acts: list[tuple[float, str]] = []
    for ev in st_ev:
        for t, act, _ in ev:
            acts.append((round(max(0.0, t - LEAD[act]), 3), act))
    acts.sort()
    keep: list[tuple[float, str]] = []
    for t, a in acts:
        if keep and t - keep[-1][0] < 0.9:
            continue
        keep.append((t, a))
    walks.insert(0, (1.68, 2.64))  # 钩子卡开场：小炸 1.68 秒从画外走进（模板写死）
    in_walk = lambda t: any(s - 0.05 <= t <= e + 0.05 for s, e in walks)
    keep = [(t, a) for t, a in keep if not in_walk(t)]
    end = W.end
    filled, k = [], 0
    marks = sorted(keep + [(s, "_walk") for s, _ in walks] + [(e, "_walked") for _, e in walks])
    prev = 0.0
    for t, a in marks + [(end, "_end")]:
        gap_start = prev
        while t - gap_start > 2.6:
            g = gap_start + 1.3
            if not in_walk(g):
                filled.append((round(g, 3), FILL[k % len(FILL)]))
                k += 1
            gap_start = g
        prev = t
    zig = sorted(keep + filled)
    zig = [{"action": a, "facing": "left", "at": f"={t}"} for t, a in zig]
    zig.insert(0, {"action": "think", "facing": "left", "at": "=0"})

    # 稿件指定的读图留白（PAUSE_HOLD）：小炸指着卡看，留白长的中段再点一下头（V09 不干等）
    ends = sorted(w[2] for ws in W.seg.values() for w in ws)
    for h in PAUSE_HOLD:
        e = W.shift(h)
        s0 = max(x for x in ends if x < e)
        zig = [z for z in zig if not (s0 - 0.2 <= float(z["at"][1:]) <= e)]
        zig.append({"action": "point", "facing": "left", "at": f"={round(s0 + 0.2, 3)}"})
        if e - s0 > 2.2:
            zig.append({"action": "nod", "facing": "left", "at": f"={round(s0 + (e - s0) / 2 + 0.2, 3)}"})
    zig.sort(key=lambda z: float(z["at"][1:]))

    # 片中订阅句（结构 5）：P12 "like" 起，小炸 point 朝上引出
    zig = [z for z in zig if not (sub_at - 0.9 <= float(z["at"][1:]) <= sub_at + 0.6)]
    zig.append({"action": "point", "facing": "left", "at": f"={round(sub_at - 0.4, 3)}"})
    zig.sort(key=lambda z: float(z["at"][1:]))

    # 音效：重音给章节页签、记分板决胜、问题卡、数字卡；轻音给其余出场。间隔 ≥ 1.6 秒、每分钟约 4 个
    heavy_ev, light_ev = [], []
    for s, ev in zip(STATIONS, st_ev):
        d = s["data"]
        heavy_keys = set()
        if s["template"] == "hook":
            heavy_keys = {d["hero"]["revealAt"]}
        elif s["template"] == "scoreboard":
            heavy_keys = {d["vsAt"]}
        else:
            if "chapter" in d:
                heavy_keys.add(d["chapter"]["at"])
            if "ask" in d and "chapter" not in d:
                heavy_keys.add(d["ask"]["at"])
        for t, act, a in ev:
            (heavy_ev if a in heavy_keys else light_ev).append(t)
    sfx, hi_i, lo_i = [], 0, 0
    # 先放重音（每站至多 1 个），再把空档按约 14 秒一个补轻音
    chosen = []
    for t in sorted(heavy_ev):
        if all(abs(t - c[0]) >= 8.0 for c in chosen):
            chosen.append((t, "H"))
    light_ev.sort()
    edges = [0.0] + [c[0] for c in sorted(chosen)] + [end]
    for x, y in zip(edges, edges[1:]):
        k = max(0, round((y - x) / 15.5) - 1)
        for j in range(1, k + 1):
            want = x + (y - x) * j / (k + 1)
            cands = [t for t in light_ev if x + 1.6 <= t <= y - 1.6]
            if cands:
                t = min(cands, key=lambda t: abs(t - want))
                if all(abs(t - c[0]) >= 1.6 for c in chosen):
                    chosen.append((t, "L"))
    chosen.sort()
    used: list[tuple[float, str]] = []
    for t, kind in chosen:
        pool = SFX_HEAVY if kind == "H" else SFX_LIGHT
        for j in range(len(pool)):
            name = pool[(hi_i if kind == "H" else lo_i) % len(pool)]
            if kind == "H":
                hi_i += 1
            else:
                lo_i += 1
            recent = [u for u in used if t - u[0] < 60 and u[1] == name]
            if (not used or used[-1][1] != name) and len(recent) < 2:
                break
        used.append((t, name))
        db = -16 if kind == "H" else -22
        sfx.append({"at": f"={round(t, 3)}", "src": f"sfx/kenney/{name}.wav", "db": db})

    spec = {
        "version": 1,
        "name": "ep03-state-over-action",
        "script": "../英文配音稿.txt",
        "words": "../逐词时间表.json",
        "window": {"from": 0, "to": round(W.raw_end + 1.0, 3)},
        "pauses": {"max": PAUSE_MAX, "keep": PAUSE_KEEP, "hold": PAUSE_HOLD},
        "audio": {"src": "episodes/03-state-over-action/narration/full.wav"},
        "props": "fasttrack/ep03",
        "mockups": MOCKUPS,
        "images": {name: IMG(name) for name in sorted({x["image"] for s in STATIONS if s["template"] == "steps" for x in s["data"]["steps"]}
                                                      | {c["image"] for s in STATIONS if s["template"] == "scoreboard" for c in s["data"]["contestants"]}
                                                      | {i for s in STATIONS if s["template"] == "steps" and "next" in s["data"] for i in s["data"]["next"]["fan"]["images"]})},
        "stations": STATIONS,
        "moves": moves,
        "zig": zig,
        "sfx": sfx,
        "subscribe": {"at": f"={round(sub_at, 3)}", "until": f"={round(sub_until, 3)}"},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n")
    acts_n = {}
    for z in zig:
        acts_n[z["action"]] = acts_n.get(z["action"], 0) + 1
    print(f"{n} 站，{cols} 列；{len(moves)} 次换站；小炸 {len(zig)} 个动作 {acts_n}；音效 {len(sfx)} 个（重 {sum(1 for s in sfx if s['db'] == -16)}）；片长约 {end:.1f} 秒")


if __name__ == "__main__":
    main()
