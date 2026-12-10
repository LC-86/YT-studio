"""第 08 期快轨模板数据：站点内容写在这里，换站时刻、小炸表演和音效按逐词时间表算好，写成 fasttrack/spec.json。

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
import os
WORDS = Path(os.environ.get("EP08_WORDS", EP / "逐词时间表.json"))
OUT = EP / "fasttrack/spec.json"
PAUSE_MAX, PAUSE_KEEP = 0.7, 0.5  # 同生成器默认 NARRATION_PAUSE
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
            if w["start"] - spoken > PAUSE_MAX + 1e-6:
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
    w, h = (567, 882) if n.startswith(("pop", "q-", "git", "note")) else (780, 516) if n.startswith("sb-") else (816, 546)
    return {"src": f"episodes/08-make-n8n-or-code/cards/{n}.png", "crop": [0, 0, w, h]}

MOCKUPS = {
    "boxflow": {
        "brand": "Boxflow",
        "kicker": "VISUAL AUTOMATION",
        "headline": ["Automate anything.", "No code needed."],
        "phone": {"time": "9:00", "line": "flow finished"},
        "features": ["Drag boxes", "Connect apps", "Watch it run"],
        "pricing": 3,
    }
}

STATIONS = [
    {"id": "H", "template": "hook", "data": {
        "title": "SKIP THE CANVAS?", "highlight": "CANVAS?",
        "hero": {"mockup": "boxflow", "revealAt": "P01:Make"},
        "slip": {"title": "MAKE · N8N", "lines": ["Should you still", "learn them?"], "linesAt": ["P01:starting", "P01:2026"]},
        "notes": [{"target": "cards", "at": "P01:bad"}],
        "grow": "P01:changed",
        "key": {"text": "WHO RUNS IT?", "at": "P01:keeps"},
        "twist": {"text": "AN AI AGENT", "at": "P01:agent", "shrinkAt": "P02:By"},
        "mark": {"at": "P02:know"},
        "question": {"text": "LEAVE WHICH ALONE?", "highlight": "ALONE?", "at": "P02:leave", "highlightAt": "P02:alone"},
    }},
    # 第 1 章：为什么大家爱方框
    steps("C1", None, ("CONNECT TWO APPS", "P03:popular"), "P03:place",
          [st("1", "APIs", "c-api", "P03:connecting", "P03:doors", "pop"),
           st("2", "PERMISSIONS", "c-perm", "P03:permissions", "P03:data", "slide"),
           st("3", "FAILURES", "c-fail", "P03:formats", "P03:failures", "flip")],
          chapter=(1, "WHY BOXES WON", "P03:So", "P03:tools")),
    steps("C1b", "上一站四件麻烦事：被方框和连线包起来", ("BOXES AND LINES", "P04:node"), "P04:Someone",
          [st("1", "FORM FILLED", "n-form", "P04:fills", "P04:form", "pop"),
           st("2", "ROW ADDED", "n-sheet", "P04:answers", "P04:spreadsheet", "slide"),
           st("3", "NOTIFICATION", "n-notify", "P04:notification", "P04:out", "flip")],
          ring={"at": "P04:check"},
          quote={"variant": "number", "source_kind": "history", "title": "FIRST FLOW", "number": "1",
                 "attribution": "— one afternoon", "at": "P05:No", "attributionAt": "P05:afternoon", "numberAt": "P05:One"}),
    steps("C1c", "上一站三格流程：真实工作里长出例外分支", ("REAL WORK", "P06:Someone"), "P06:skips",
          [st("1", "SKIPPED FIELD", "x-field", "P06:field", "P06:field+0.4", "pop"),
           st("2", "WRONG FORMAT", "x-date", "P06:date", "P06:format", "slide"),
           st("3", "API DROPPED", "x-api", "P06:API", "P06:retry", "flip")],
          ring={"at": "P06:Each"},
          next={"arrowAt": "P06:branch", "stack": {"text": "A SPIDERWEB", "at": "P06:spiderweb"},
                "fan": {"images": [f"pop{i}" for i in range(1, 6)], "at": "P07:pop-up", "focusAt": "P07:breaks"}},
          ask=ask("WHICH FIELD?", "WHICH", "P07:mapping", "P07:node")),
    # 第 2 章：变了的前提
    steps("C2", None, ("TWO OPTIONS", "P08:two"), "P08:options",
          [st("1", "CODE + SERVERS", "o-code", "P08:Learn", "P08:servers", "pop"),
           st("2", "DRAG BOXES", "o-drag", "P08:drag", "P08:boxes", "slide"),
           st("3", "OBVIOUS PICK", "o-pick", "P08:most", "P08:obvious", "flip")],
          chapter=(2, "THE ASSUMPTION", "P08:why", "P08:up"),
          ask=ask("A HUMAN?", "HUMAN?", "P09:babysitting", "P09:human"),
          ring={"at": "P08:choice"}),
    {"id": "S2", "template": "scoreboard", "links": "上一站的「人来搭」：换成编程代理来比", "data": {
        "title": "THEN VS NOW", "evidence": "REPORTED", "at": "P10:changed",
        "contestants": [
            {"name": "OLDER AI", "value": "LINES", "at": "P10:Older", "image": "sb-old"},
            {"name": "CODING AGENT", "value": "WHOLE", "at": "P10:Today's", "image": "sb-agent"},
        ],
        "vsAt": "P10:Codex",
    }},
    steps("C2c", "上一站的编程代理：把那团缠住的流程说成一句话", ("ONE SENTENCE", "P11:tangled"), "P11:Often",
          [st("1", "DESCRIBE IT", "a-say", "P11:describe", "P11:sentence", "pop"),
           st("2", "AGENT BUILDS", "a-build", "P11:builds", "P11:builds+0.4", "slide"),
           st("3", "AGENT TESTS", "a-test", "P11:tests", "P11:tests+0.4", "flip")],
          ring={"at": "P11:builds"}),
    # 第 3 章：五个问题
    steps("C3", None, ("CANVAS OR CODE?", "P12:Less"), "P12:think",
          [st("1", "BOXES", "b-boxes", "P12:Underneath", "P12:both", "pop"),
           st("2", "CODE", "b-code", "P12:describe", "P12:logic", "slide"),
           st("3", "ANY TOOL", "b-any", "P12:Every", "P12:tool", "flip")],
          chapter=(3, "FIVE QUESTIONS", "P12:canvas", "P12:Less"),
          next={"arrowAt": "P12:answers", "stack": {"text": "5 QUESTIONS", "at": "P12:five"},
                "fan": {"images": ["q-trigger", "q-data", "q-decide", "q-action", "q-error"], "at": "P13:When", "focusAt": "P13:trigger"}}),
    {"id": "S3", "template": "scoreboard", "links": "上一站的五个问题：同一张五步蓝图分到方框和代码两边", "data": {
        "title": "SAME BLUEPRINT", "evidence": "REPORTED", "at": "P14:error",
        "contestants": [
            {"name": "AS BOXES", "value": "5 STEPS", "at": "P14:boxes", "image": "sb-bp-boxes"},
            {"name": "AS CODE", "value": "5 STEPS", "at": "P14:code", "image": "sb-bp-code"},
        ],
        "vsAt": "P14:blueprint",
    }},
    steps("C3c", "上一站方框底下的代码：这层包装对人和对代理不一样", ("THE WRAPPER", "P15:wrapper"), "P15:valuable",
          [st("1", "HUMANS: EASIER", "w-human", "P15:Boxes", "P15:glance", "pop"),
           st("2", "AGENTS: HARDER", "w-agent", "P16:hand", "P16:obstacle", "slide"),
           st("3", "CODE = NATIVE", "w-native", "P16:native", "P16:foreign", "flip")],
          revisit={"index": 2, "growAt": "P17:Point", "strikeAt": "P17:platform", "shrinkAt": "P17:detour"},
          ask=ask("DOCS VAGUE?", "VAGUE?", "P17:docs", "P17:vague")),
    # 第 4 章：同一个故障，两种语言
    steps("C4", None, ("THE DAILY DIGEST", "P19:built"), "P19:Make",
          [st("1", "WATCH + TEXT", "d-check", "P19:morning", "P19:new", "pop"),
           st("2", "AI SUMMARY", "d-sum", "P19:transcript", "P19:summarize", "slide"),
           st("3", "EMAIL ME", "d-mail", "P19:emails", "P19:summary", "flip")],
          chapter=(4, "SAME BUG", "P19:when", "P19:breaks"),
          ring={"at": "P20:One"},
          revisit={"index": 2, "growAt": "P20:email", "strikeAt": "P20:last", "shrinkAt": "P20:failed"}),
    {"id": "S4", "template": "scoreboard", "links": "上一站划掉的发邮件那一步：分别在 Make 和代码里修", "data": {
        "title": "SAME BUG, TWO VIEWS", "evidence": "REPORTED", "at": "P21:exported",
        "contestants": [
            {"name": "IN MAKE", "value": "DECODE", "at": "P21:exported", "image": "sb-export"},
            {"name": "IN CODE", "value": "LINE 6", "at": "P22:plain", "image": "sb-line6"},
        ],
        "vsAt": "P22:Same",
    }},
    steps("C4c", "上一站的平台那一边：平台也加了 AI", ("AI BUILT IN?", "P23:built"), "P23:They",
          [st("1", "CHAT → FLOW", "p-chat", "P23:chat", "P23:basic", "pop"),
           st("2", "3–5 STEPS", "p-small", "P23:prototype", "P23:handy", "slide"),
           st("3", "MONTHS LATER", "p-big", "P24:grows", "P24:months", "flip")],
          ring={"at": "P24:months+0.6"},
          ask=ask("WHICH BREAKS?", "BREAKS?", "P24:Which", "P24:one")),
    # 第 5 章：谁更不容易坏
    steps("C5", None, ("IS THERE A NODE?", "P25:platform"), "P25:every",
          [st("1", "NEW MODEL", "m-model", "P25:model", "P25:ships", "pop"),
           st("2", "NO NODE YET", "m-nonode", "P25:official", "P25:caught", "slide"),
           st("3", "HTTP NODE", "m-http", "P26:HTTP", "P26:requests", "flip")],
          ring={"at": "P26:requests+0.5"},
          chapter=(5, "WHO BREAKS LESS", "P25:want", "P25:new"),
          ask=ask("NO CODE?", "CODE?", "P26:Congratulations", "P26:hand-writing")),
    {"id": "S5", "template": "scoreboard", "links": "上一站手写的 HTTP 节点：代理不用等节点", "data": {
        "title": "A NEW MODEL SHIPS", "evidence": "REPORTED", "at": "P26:connect",
        "contestants": [
            {"name": "PLATFORM", "value": "WAIT", "at": "P26:directly", "image": "sb-wait"},
            {"name": "AGENT", "value": "NOW", "at": "P26:grab", "image": "sb-connect"},
        ],
        "vsAt": "P26:GitHub",
    }},
    steps("C5c", "上一站代理这一边：出错之后怎么查", ("DEBUGGING", "P27:habits"), "P27:agent",
          [st("1", "RUN TESTS", "g-tests", "P27:tests", "P27:tests+0.4", "pop"),
           st("2", "READ LOGS", "g-logs", "P27:logs", "P27:error", "slide"),
           st("3", "FIX, RETEST", "g-fix", "P27:fixes", "P27:again", "flip")],
          ring={"at": "P27:again+0.5"},
          next={"arrowAt": "P28:record", "stack": {"text": "GIT HISTORY", "at": "P28:Git"},
                "fan": {"images": ["git1", "git2", "git3", "git4", "git5"], "at": "P28:version", "focusAt": "P28:compare"}}),
    steps("C5d", "上一站的修复循环：看不懂代码的人怎么用", ("CAN'T READ CODE?", "P29:read"), "P29:boxes",
          [st("1", "JUST ASK", "h-ask", "P29:need", "P30:English", "pop"),
           st("2", "IT READS LOGS", "h-read", "P30:reads", "P30:results", "slide"),
           st("3", "GMAIL EXPIRED", "h-gmail", "P30:Gmail", "P30:blocked", "flip")],
          ring={"at": "P30:works"},
          ask=ask("CHARTS DEAD?", "DEAD?", "P31:Diagrams", "P31:dead")),
    # 第 6 章：平台做得更好的地方
    steps("C6", None, ("DEPLOYMENT", "P32:do"), "P32:better",
          [st("1", "ON SCHEDULE", "y-sched", "P32:schedule", "P32:schedule+0.4", "pop"),
           st("2", "RETRIES", "y-retry", "P32:crashes", "P32:retries", "slide"),
           st("3", "RUN RECORD", "y-log", "P32:Every", "P32:record", "flip")],
          chapter=(6, "PLATFORMS DO BETTER", "P32:fair", "P32:make"),
          ring={"at": "P32:wonder"},
          revisit={"index": 0, "growAt": "P33:Switch", "strikeAt": "P33:job", "shrinkAt": "P33:technical"}),
    steps("C6b", "上一站的三样部署：换成代码就归你", ("IN THE CLOUD", "P33:cloud"), "P33:clock",
          [st("1", "LAPTOP SLEEPS", "y-laptop", "P34:laptop", "P34:sleep", "pop"),
           st("2", "GITHUB ACTIONS", "y-actions", "P34:Actions", "P34:emails", "slide"),
           st("3", "NETLIFY · VERCEL", "y-host", "P34:Netlify", "P34:sign", "flip")],
          ring={"at": "P34:account"}),
    # 第 7 章：要不要搬
    steps("C7", None, ("IF IT WORKS…", "P35:one"), "P35:should#2",
          [st("1", "RUNS NORMALLY", "k-normal", "P36:normally", "P36:normally+0.4", "pop"),
           st("2", "RARELY FAILS", "k-rare", "P36:rarely", "P36:fails", "slide"),
           st("3", "TEAM KNOWS IT", "k-team", "P36:team", "P36:maintain", "flip")],
          chapter=(7, "SHOULD YOU MOVE IT?", "P35:built", "P35:no"),
          ask=ask("REBUILD IT?", "REBUILD", "P36:Rebuilding", "P36:newer")),
    {"id": "S7", "template": "scoreboard", "links": "上一站那条跑得顺的旧线：和该搬的新线并排", "data": {
        "title": "TWO CONVEYOR BELTS", "evidence": "REPORTED", "at": "P37:only",
        "contestants": [
            {"name": "RUNS FINE", "value": "LEAVE", "at": "P37:reasons", "image": "sb-belt-old"},
            {"name": "BREAKS, CHANGES", "value": "AGENT", "at": "P37:breaks", "image": "sb-belt-new"},
        ],
        "vsAt": "P37:breaks",
    }},
    steps("C7c", "上一站常坏的那条新线：拆开看", ("① BREAKS A LOT", "P37:Maybe"), "P37:stuffed",
          [st("1", "CUSTOM JS", "r-js", "P37:JavaScript", "P37:fix", "pop"),
           st("2", "3 MORE BREAK", "r-break", "P37:three", "P37:break", "slide"),
           st("3", "STANDARD CODE", "r-std", "P37:rebuild", "P37:standard", "flip")],
          ring={"at": "P37:firefighting"},
          ask=ask("BIG REDESIGN?", "REDESIGN?", "P38:big", "P38:redesign")),
    steps("C7d", "上一站「现在就重建」：怎么搬", ("MOVING A FLOW", "P39:simpler"), "P39:sounds",
          [st("1", "EXPORT", "v-export", "P39:Export", "P39:n8n", "pop"),
           st("2", "PASTE", "v-paste", "P39:paste", "P39:chat", "slide"),
           st("3", "REQUIREMENTS", "v-doc", "P39:requirements", "P39:rebuild", "flip")],
          ring={"at": "P39:hand"},
          next={"arrowAt": "P40:wasted", "stack": {"text": "CORE QUESTIONS", "at": "P40:questions"},
                "fan": {"images": ["q-trigger", "q-data", "q-decide", "q-action", "q-error"], "at": "P40:trigger", "focusAt": "P40:errors"}}),
    # 第 8 章：到底打什么字
    steps("C8", None, ("LEARN INSTEAD", "P41:instead"), "P41:if",
          [st("1", "SKIP DRAGGING", "l-skip", "P41:drag", "P41:skip", "pop"),
           st("2", "CLAUDE CODE", "l-cc", "P41:build", "P41:Claude", "slide"),
           st("3", "CODEX", "l-codex", "P41:or#2", "P41:Codex", "flip")],
          chapter=(8, "WHAT TO TYPE", "P41:So", "P41:beginner")),
    steps("C8a", "上一站改学的代理：打字时一次说清三件事", ("TELL IT 3 THINGS", "P41:Cover"), "P41:go",
          [st("1", "WHY · WHEN", "t-why", "P42:First", "P42:run", "pop"),
           st("2", "BY HAND TODAY", "t-hand", "P42:Second", "P42:hand", "slide"),
           st("3", "DONE MEANS", "t-done", "P42:Third", "P42:done", "flip")],
          ring={"at": "P43:Then"}),
    steps("C8b", "上一站的三件事：再加一句话", ("ONE MORE LINE", "P43:Add"), "P43:line",
          [st("1", "WALK ME THROUGH", "t-walk", "P43:walk", "P43:step#2", "pop"),
           st("2", "API KEY", "t-key", "P43:key#2", "P43:password", "slide"),
           st("3", "CODE · TESTS", "t-code", "P43:write", "P43:setup", "flip")],
          ring={"at": "P43:setup+0.5"},
          next={"arrowAt": "P44:example", "stack": {"text": "YOUR NOTE", "at": "P44:note"},
                "fan": {"images": ["note1", "note2", "note3", "note4", "note5"], "at": "P44:Every", "focusAt": "P44:email#2"}}),
    steps("C8c", "上一站的需求便条：写便条的人现在是系统主人", ("SYSTEM OWNER", "P45:owner"), "P45:system",
          [st("1", "WHAT TO AUTOMATE", "j-what", "P45:decide", "P45:automated", "pop"),
           st("2", "SAFETY LIMITS", "j-safe", "P45:safety", "P45:touch", "slide"),
           st("3", "WHAT'S DONE", "j-done", "P45:touch", "P45:touch+0.5", "flip")],
          ring={"at": "P45:touch"}),
    # 收尾
    steps("E1", "开场那张需求纸的问题：三句答案", ("STILL LEARN THEM?", "P46:learn"), "P46:n8n",
          [st("1", "STARTING? SKIP", "e-skip", "P46:starting", "P46:skip", "pop"),
           st("2", "RUNS FINE? LEAVE", "e-leave", "P46:smoothly", "P46:alone", "slide"),
           st("3", "NEW? AGENT-FIRST", "e-agent", "P46:new", "P46:agent-first", "flip")],
          ring={"at": "P46:build"},
          ask=ask("WHICH FIRST?", "FIRST?", "P47:breaking", "P47:changing")),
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
        if "mark" in d:
            ev.append((d["mark"]["at"], "nod"))
    elif s["template"] == "scoreboard":
        ev += [(d["at"], "point")] + [(c["at"], "slap") for c in d["contestants"]] + [(d["vsAt"], "surprise")]
        ev += [(v["at"], "push") for v in d.get("bar", {}).get("values", [])]
    else:
        if "chapter" in d:
            ev += [(d["chapter"]["at"], "slap"), (d["chapter"]["titleAt"], "point")]
        ev += [(d["label"]["at"], "point"), (d["rulerAt"], "present")]
        for x in d["steps"]:
            # 第 1 章两站（C1b、C1c）指与展示偏多，标签擦出改成边说边点头
            lab = "nod" if s["id"] in ("C1b", "C1c") else "point"
            ev += [(x["at"], {"pop": "slap", "slide": "present", "flip": "flip"}[x["enter"]]), (x["labelAt"], lab)]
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
    sub_at = W.t("P18:like") - 0.2
    sub_until = min(W.t("P18:subscribe~") + 0.4, sub_at + 7.9)
    moves, walks, bad = [], [], []
    for i in range(1, n):
        a, b = pos[STATIONS[i - 1]["id"]], pos[STATIONS[i]["id"]]
        dur = math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) * 1.5 * HOLD / PEAK) / FPS
        lo, hi = st_ev[i - 1][-1][0] + 0.5, st_ev[i][0][0] - 0.15 - dur
        if hi < lo:
            bad.append(f"换站到 {STATIONS[i]['id']} 差 {lo - hi:.2f} 秒：上一站最后出场 {st_ev[i - 1][-1]}，本站第一个 {st_ev[i][0]}，走一次 {dur:.2f} 秒")
            continue
        start = round(max(lo, hi - 1.5), 3)
        if start < sub_until + 0.05 and start + dur > sub_at:  # 订阅贴纸在屏上时镜头不动：先试贴纸出现前走完，不行再等贴纸收起
            before = round(sub_at - 1.0 - dur, 3)
            # 先试贴纸收起后再走（到站后不干等着空站点），不行再在贴纸出现前走完
            after = round(sub_until + 0.1, 3)
            start = after if after <= hi else before if before >= lo else after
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

    # 片中订阅句（结构 5）：P12 "like" 起，小炸 point 朝上引出
    zig = [z for z in zig if not (sub_at - 0.9 <= float(z["at"][1:]) <= sub_at + 0.6)]
    zig.append({"action": "point", "facing": "left", "at": f"={round(sub_at - 0.4, 3)}"})
    zig.sort(key=lambda z: float(z["at"][1:]))

    # 音效：重音给章节页签、记分板决胜、问题卡、数字卡；轻音给其余出场。间隔 ≥ 1.6 秒、每分钟约 4 个
    heavy_ev, light_ev, chap_ev = [], [], set()
    for s, ev in zip(STATIONS, st_ev):
        d = s["data"]
        heavy_keys = set()
        if s["template"] == "hook":
            heavy_keys = {d["hero"]["revealAt"]}
        elif s["template"] == "scoreboard":
            # S2 和第 2 章页签同在 46 秒的 U2 里，两个重音超过 2.5 个/分钟，S2 决胜改轻音
            heavy_keys = set() if s["id"] == "S2" else {d["vsAt"]}
        else:
            if "chapter" in d and d["chapter"]["no"] != 1:  # 第 1 章页签紧跟冷开场的重音，改轻音（U0 重音 ≤ 2.5 个/分钟）
                heavy_keys.add(d["chapter"]["at"])
            if "ask" in d and "chapter" not in d:
                heavy_keys.add(d["ask"]["at"])
        for t, act, a in ev:
            (heavy_ev if a in heavy_keys else light_ev).append(t)
            if a in heavy_keys and "chapter" in d and a == d["chapter"]["at"]:
                chap_ev.add(t)
    sfx, hi_i, lo_i = [], 0, 0
    # 先放重音（每站至多 1 个），再把空档按约 14 秒一个补轻音
    chosen = []
    # 章节页签优先：和别的重音相距不到 8 秒时留页签
    for t in sorted(heavy_ev, key=lambda t: (t not in chap_ev, t)):
        if all(abs(t - c[0]) >= 8.0 for c in chosen):
            chosen.append((t, "H"))
    light_ev.sort()
    edges = [0.0] + [c[0] for c in sorted(chosen)] + [end]
    for x, y in zip(edges, edges[1:]):
        k = max(0, round((y - x) / 13.5) - 1)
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
        "name": "ep08-make-n8n-or-code",
        "script": "../英文配音稿.txt",
        "words": "../逐词时间表.json",
        "window": {"from": 0, "to": round(W.raw_end + 1.0, 3)},
        "audio": {"src": "episodes/08-make-n8n-or-code/narration/full.wav"},
        "props": "fasttrack/ep08",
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
