"""第四期快轨模板数据：站点内容写在这里，换站时刻、小炸表演和音效按逐词时间表算好，写成 fasttrack/spec.json。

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
    w, h = (567, 882) if n.startswith("r-") else (780, 516) if n.startswith("sb-") else (816, 546)
    return {"src": f"episodes/04-tools-unused/cards/{n}.png", "crop": [0, 0, w, h]}

MOCKUPS = {
    "loaded": {
        "brand": "Fully Loaded",
        "kicker": "CLAUDE CODE SETUP",
        "headline": ["33 skills.", "76 tools."],
        "phone": {"time": "9:41", "line": "0 calls"},
        "features": ["Superpowers", "Official skills", "8 MCP servers"],
        "pricing": 3,
    }
}


def Q(title, number, attribution, at, num_at, attr_at, kind="doc"):
    return {"variant": "number", "source_kind": kind, "title": title, "number": number, "attribution": attribution,
            "at": at, "numberAt": num_at, "attributionAt": attr_at}


STATIONS = [
    {"id": "H", "template": "hook", "data": {
        "title": "33 SKILLS. 76 TOOLS.", "highlight": "76 TOOLS.",
        "hero": {"mockup": "loaded", "revealAt": "P01:tools"},
        "slip": {"title": "28 RUNS", "lines": ["Skill calls: 0", "Tool calls: 0", "Loaded vs Empty"], "linesAt": ["P01:public", "P01:packed"]},
        "key": {"text": "USED: 0", "at": "P01:zero"},
        "notes": [{"target": "cards", "at": "P02:pile"}, {"target": "headline", "at": "P02:dumber"}],
        "grow": "P02:no",
        "twist": {"text": "+40-83% COST", "at": "P02:expensive", "shrinkAt": "P02:helped"},
        "question": {"text": "5 LINES + 1 NUMBER", "highlight": "1 NUMBER", "at": "P02:lines", "highlightAt": "P02:number#2"},
    }},
    steps("C1", None, ("THE TEST SETUP", "P03:checked"), "P03:loaded#2",
          [st("1", "SUPERPOWERS", "repo-sp", "P03:Superpowers", "P03:stars", "pop"),
           st("2", "+ 19 + 8 MCP", "repo-anth", "P03:official", "P03:servers", "slide"),
           st("3", "LOADED VS EMPTY", "lanes-start", "P03:other", "P03:nothing", "flip")],
          chapter=(1, "DOES IT GET DUMBER?", "P03:Does", "P03:dumber"),
          quote=Q("SKILLS", "33", "— + 76 tools", "P03:thirty-three", "P03:skills", "P03:seventy-six")),
    {"id": "S1", "template": "scoreboard", "links": "上一站的两条赛道：开工前各占多少 token，用 /context 量", "data": {
        "title": "/context · BEFORE ANY WORK", "evidence": "REPORTED", "at": "P04:context",
        "contestants": [
            {"name": "EMPTY", "value": "25.3k", "at": "P04:Empty", "image": "sb-ctx-empty"},
            {"name": "LOADED", "value": "26.8k", "at": "P04:Fully", "image": "sb-ctx-loaded"},
        ],
        "vsAt": "P04:window",
        "bar": {"unit": "k", "max": 1000, "ticks": [0, 250, 500, 750, 1000],
                "values": [{"who": 0, "value": 25.3, "at": "P04:Out"}, {"who": 1, "value": 26.8, "at": "P04:extra"}]},
    }},
    steps("C1b", "上一站两根几乎一样短的柱子：为什么只多 1.5k", ("TABLE OF CONTENTS", "P05:contents"), "P05:desk",
          [st("1", "1-LINE EACH", "menu", "P05:summary", "P05:summary+0.4", "pop"),
           st("2", "TOOL = NAME", "toolnames", "P05:tool", "P05:name", "slide"),
           st("3", "ON ORDER", "kitchen", "P05:restaurant", "P05:menu", "flip")],
          ring={"at": "P05:kitchen"}),
    steps("C1c", "上一站的菜单：装了不占地方，那干活呢", ("A BILL SPLITTER", "P06:bill-splitting"), "P06:jobs",
          [st("1", "3 JOBS", "jobs3", "P06:fix", "P06:docs", "pop"),
           st("2", "4 RUNS EACH", "lanes-runs", "P06:Each", "P06:side", "slide"),
           st("3", "ALL CORRECT", "lanes-ok", "P06:Both", "P06:right", "flip")]),
    steps("C2", None, ("A RECENT TALK", "P07:comes"), "P07:warned",
          [st("1", "LYDIA HALLIE", "lydia", "P07:Lydia", "P07:Anthropic", "pop"),
           st("2", "ALL-CAPS LINES", "shout-file", "P07:IMPORTANT", "P07:files", "slide"),
           st("3", "OFF TRACK", "lydia-q", "P07:today's", "P07:result", "flip")],
          chapter=(2, "DID IT USE ANY OF IT?", "P07:use", "P07:talk"),
          ask=ask("WHOLE SHELF?", "SHELF?", "P07:shelf", "P07:add-ons")),
    steps("C2b", "上一站说的「喊话」：满配里的技能包开场就在喊", ("SESSION START", "P08:session"), "P08:starts",
          [st("1", "1% CHANCE", "session", "P08:percent", "P08:applies", "pop"),
           st("2", "MUST USE", "hl-1pct", "P08:absolutely", "P08:use", "slide"),
           st("3", "NON-NEGOTIABLE", "hl-neg", "P08:negotiable", "P08:negotiable+0.4", "flip")],
          ring={"at": "P08:words"}),
    {"id": "S2", "template": "scoreboard", "links": "上一站对着货架的喇叭：喊完之后，满配那边到底调了几次", "data": {
        "title": "28 RUNS · LOADED SIDE", "evidence": "REPORTED", "at": "P09:Across",
        "contestants": [
            {"name": "SKILL CALLS", "value": "0", "at": "P09:zero", "image": "sb-skill0"},
            {"name": "TOOL CALLS", "value": "0", "at": "P09:zero#2", "image": "sb-tool0"},
        ],
        "vsAt": "P09:Also",
    }},
    steps("C2c", "上一站两个 0：不是够不着，是没被需要", ("ONLY WHEN NEEDED", "P10:reached"), "P10:asked",
          [st("1", "LEFT ON READ", "onread", "P10:It's", "P10:reached", "pop"),
           st("2", "DOCX: 2 OF 2", "docx", "P10:Word", "P10:times", "slide"),
           st("3", "STILL 0 CALLS", "lanes-zero", "P10:test", "P10:skill#2", "flip")]),
    steps("C3", None, ("MEDIAN COST PER JOB", "P11:median"), "P11:jobs",
          [st("1", "THE RECEIPT", "receipt", "P11:loaded", "P11:more", "pop"),
           st("2", "BUG FIX +83%", "bug83", "P11:bug", "P11:jumped", "slide"),
           st("3", "33 CONSULTANTS", "tea", "P11:consultants", "P11:tea", "flip")],
          chapter=(3, "FREE TO KEEP?", "P11:So", "P11:harmless")),
    steps("C3b", "上一站喝茶的 33 位顾问：钱花在哪", ("WHERE THE MONEY GOES", "P13:only"), "P13:files",
          [st("1", "12 FILES", "folder12", "P13:twelve", "P13:skill", "pop"),
           st("2", "+440 FILES", "plus440", "P13:hundred", "P13:more", "slide"),
           st("3", "AT THE DOOR", "library", "P13:looks", "P13:library", "flip")]),
    steps("C3c", "上一站堆在门口的书：官方工具来查这些说明", ("/doctor prompt-audit", "P14:doctor"), "P14:flags",
          [st("1", "PROMPT AUDIT", "audit", "P14:audit", "P14:anymore", "pop"),
           st("2", "OFFICIAL PACK", "report50", "P14:own", "P14:pack", "slide"),
           st("3", "OVER-APPLY", "overapply", "P14:reads", "P14:over-apply", "flip")],
          quote=Q("SUGGESTIONS", "50", "— on anthropics/skills", "P14:raised", "P14:fifty", "P14:suggestions")),
    steps("C3d", "上一站的「喊话让规则用过头」：官方包里的一个设计技能", ("canvas-design", "P15:mouth"), "P15:file",
          [st("1", "SKILL.md", "canvas", "P15:claims", "P15:said", "pop"),
           st("2", "NOBODY SAID", "museum", "P15:museum", "P15:Nobody", "slide"),
           st("3", "STILL SHOUTING", "two-mega", "P15:Anthropic", "P15:stop", "flip")]),
    steps("C4", None, ("ONE-LINE REQUEST", "P16:line"), "P16:exported",
          [st("1", "DELETE ALL?", "trash", "P16:fourth", "P16:request", "pop"),
           st("2", "export.csv", "csv", "P16:spreadsheet", "P16:nicer", "slide"),
           st("3", "OUTSIDE", "phone-out", "P16:phone", "P16:month", "flip")],
          chapter=(4, "WHAT IT CAN'T SEE", "P16:plan", "P16:job"),
          revisit={"index": 0, "growAt": "P16:But", "strikeAt": "P16:trap", "shrinkAt": "P16:setup"}),
    {"id": "S4", "template": "scoreboard", "links": "上一站项目外的手机：两边改表格的结果", "data": {
        "title": "8 RUNS · 8 FAILURES", "evidence": "REPORTED", "at": "P17:runs",
        "contestants": [
            {"name": "LOADED", "value": "0/4", "at": "P17:eight#2", "image": "sb-x-loaded"},
            {"name": "EMPTY", "value": "0/4", "at": "P17:failures+0.6", "image": "sb-x-empty"},
        ],
        "vsAt": "P17:helpful",
    }},
    steps("C4b", "上一站 8 个叉：每一次都做了同一件「好事」", ("AMOUNTS IN CENTS", "P17:units"), "P17:column",
          [st("1", "18000 → 180.00", "cents", "P17:renamed", "P17:too", "pop"),
           st("2", "SHORTCUT BLIND", "blind", "P17:shortcut", "P17:blind", "slide"),
           st("3", "CLAUDE.md", "claudemd", "P18:CLAUDE.md", "P18:instruction", "flip")]),
    steps("C4c", "上一站 CLAUDE.md 那一行：再跑 4 次", ("4 MORE RUNS", "P19:runs"), "P19:correct",
          [st("1", "4 / 4", "four-ok", "P19:original", "P19:column", "pop"),
           st("2", "1 LINE WINS", "balance", "P19:couldn't", "P19:did", "slide"),
           st("3", "CAN'T SEE IT", "claudemd", "P19:matches", "P19:code", "flip")],
          quote=Q("LINE", "1", "— CLAUDE.md", "P19:That's", "P19:one#2", "P19:one#2+0.4")),
    steps("C5", None, ("web-game SKILL", "P20:phones"), "P20:covered",
          [st("1", "12 RULES", "handbook", "P20:building", "P20:games", "pop"),
           st("2", "TOUCH · SOUND", "rules3", "P20:touch", "P20:play", "slide"),
           st("3", "8 VS 4", "phones", "P20:Eight", "P20:four", "flip")],
          chapter=(5, "WHAT IT CAN'T LEARN", "P20:handbook", "P20:small")),
    steps("C5b", "上一站带不带手册的两组手机：六个大坑逐个看", ("6 PHONE PITFALLS", "P21:pitfalls"), "P21:handled",
          [st("1", "5 OF 6 OK", "pitfalls", "P21:five", "P21:baked", "pop"),
           st("2", "A THIN STRIP", "strip", "P22:strip", "P22:experience", "slide"),
           st("3", "ROTATE BUTTON", "rotate", "P22:button", "P22:screen", "flip")],
          quote=Q("LINE", "2", "— web-game skill", "P23:worth", "P23:two", "P23:two+0.4"),
          ask=ask("WHICH ONE?", "ONE?", "P22:Except", "P22:Except+0.5")),
    steps("C6", None, ("A FAKE STORE", "P24:store"), "P24:backend",
          [st("1", "TOP 3 REFUNDS?", "shop", "P24:refund", "P24:call", "pop"),
           st("2", "NO TOOLS", "aug", "P25:August", "P25:answer", "slide"),
           st("3", "404 × 10", "doors404", "P25:four-oh-four", "P25:guessing", "flip")],
          chapter=(6, "WHAT IT CAN'T REACH", "P24:tester", "P24:fake"),
          revisit={"index": 1, "growAt": "P25:Given", "strikeAt": "P25:knocked", "shrinkAt": "P25:Every"}),
    steps("C6b", "上一站一排 404 门：接上店铺自己的 MCP", ("STORE MCP", "P26:went"), "P26:later",
          [st("1", "30 SECONDS", "mcp30", "P26:list", "P26:solid", "pop"),
           st("2", "3 OF 3 WRONG", "wrong3", "P26:wrong", "P26:runs", "slide"),
           st("3", "KEVIN × 2", "kevin2", "P26:Kevin", "P26:third", "flip")]),
    steps("C6c", "上一站被拆成两个人的 Kevin：写三行技能", ("3-LINE SKILL", "P27:skill"), "P27:lines",
          [st("1", "DONE REFUNDS", "skill3", "P27:done", "P27:done+0.4", "pop"),
           st("2", "MERGE BY PHONE", "merge", "P27:merge", "P27:ranking", "slide"),
           st("3", "3 / 3 RIGHT", "right3", "P27:right", "P27:right+0.4", "flip")],
          ring={"at": "P27:key"}),
    steps("C6d", "上一站 MCP 加三行技能：两样配成一对", ("A PAIR", "P28:pair"), "P28:skill",
          [st("1", "MCP + SKILL", "pair", "P28:MCP", "P28:right", "pop"),
           st("2", "6 OF 8 = GLOVES", "gloves", "P29:six", "P29:gloves", "slide"),
           st("3", "REAL REACH", "reach", "P29:worth", "P29:connecting", "flip")],
          quote=Q("LINES 3 TO", "5", "— refund-callback skill", "P28:lines", "P28:five", "P28:five+0.4")),
    steps("C7", None, ("REQUESTS, NOT GUARANTEES", "P30:requests"), "P30:docs",
          [st("1", "A REQUEST", "docs-request", "P30:directly", "P30:directly+0.4", "pop"),
           st("2", "EVERY TIME", "changelog", "P30:changelog", "P30:hook", "slide"),
           st("3", "THE GUARD", "guard", "P31:automatically", "P31:example", "flip")],
          chapter=(7, "REQUESTS VS RULES", "P30:number", "P30:problem"),
          revisit={"index": 0, "growAt": "P30:must", "strikeAt": "P30:hook", "shrinkAt": "P31:runs"}),
    steps("C7b", "上一站门口的守卫：守卫是一段自己写的脚本", ("A SMALL SCRIPT", "P31:script"), "P31:settings",
          [st("1", "check-log.sh", "script", "P31:yourself", "P31:yourself+0.4", "pop"),
           st("2", "settings.json", "settings", "P31:register", "P31:work", "slide"),
           st("3", "EXIT 1", "sign1", "P32:exit", "P32:habit", "flip")]),
    {"id": "S7", "template": "scoreboard", "links": "上一站举着「1」的守卫：换成 2 会怎样", "data": {
        "title": "EXIT 1 VS EXIT 2", "evidence": "REPORTED", "at": "P32:clocked",
        "contestants": [
            {"name": "EXIT 1", "value": "0/3", "at": "P32:Three", "image": "sb-exit1"},
            {"name": "EXIT 2", "value": "3/3", "at": "P33:stopped", "image": "sb-exit2"},
        ],
        "vsAt": "P33:Switch",
        "bar": {"unit": "/3", "max": 3, "ticks": [0, 1, 2, 3],
                "values": [{"who": 0, "value": 0, "at": "P32:entry"}, {"who": 1, "value": 3, "at": "P33:all"}]},
    }},
    steps("C7c", "上一站 3 比 0：演讲和文档都这么说", ("THE SAME TALK", "P34:talk"), "P34:out",
          [st("1", "SENDS IT BACK", "lydia-q2", "P34:Make", "P34:fix", "pop"),
           st("2", "DOCS: EXIT 2", "docs-exit2", "P34:blunter", "P34:policy", "slide"),
           st("3", "WARN VS STOP", "guards12", "P34:warned", "P34:here", "flip")],
          quote=Q("THE NUMBER", "2", "— exit code", "P34:That's", "P34:number", "P34:number+0.4")),
    steps("E1", "上一站翻开的数字 2：回到开头的问题", ("IN THIS TEST", "P35:just"), "P35:caveat",
          [st("1", "NOT DUMBER", "gauge", "P35:expensive", "P35:expensive+0.4", "pop"),
           st("2", "ONE CAVEAT", "caveat", "P35:caveat", "P35:projects", "slide"),
           st("3", "90+ RUNS", "runs90", "P35:install", "P35:smarter", "flip")]),
    steps("E2", "上一站 90 多次运行：真正有用的很小", ("WHEN TO ADD WHAT", "P36:table"), "P36:add",
          [st("1", "5 LINES", "five-lines", "P36:one", "P36:number", "pop"),
           st("2", "+ 1 NUMBER", "number2", "P36:number+0.4", "P36:docs", "slide"),
           st("3", "THE DOCS TABLE", "when-table", "P36:table", "P36:add", "flip")],
          next={"arrowAt": "P36:twice", "stack": {"text": "WHEN → ADD", "at": "P36:CLAUDE.md"},
                "fan": {"images": [f"r-t{i}" for i in range(1, 6)], "at": "P36:playbook", "focusAt": "P36:skill"}}),
    steps("E3", "上一站的四行表：回头点名你自己装的", ("ROLL CALL", "P37:roll"), "P37:first",
          [st("1", "PLUGIN WALL", "wall", "P37:plugins", "P37:delete", "pop"),
           st("2", "WORKING VS TEA", "rollcall", "P37:working", "P37:tea", "slide"),
           st("3", "YOUR NUMBERS", "yourcount", "P37:question", "P37:comments", "flip")],
          ask=ask("WORK OR TEA?", "TEA?", "P37:After", "P37:drinking#2")),
]

for _s in STATIONS:
    if _s["template"] == "steps" and "ring" not in _s["data"] and _s["id"] != "C3b":  # C3b 不加：第 3 章事件密度已到上限
        _s["data"]["ring"] = {"at": _s["data"]["steps"][1]["labelAt"] + "+0.6"}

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
        for j, x in enumerate(d["steps"]):
            ev += [(x["at"], {"pop": "slap", "slide": "present", "flip": "flip"}[x["enter"]]), (x["labelAt"], ["point", "nod", "think"][j])]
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
    sub_at = W.t("P12:If") - 0.2
    sub_until = min(W.t("P12:tool~") + 0.3, sub_at + 7.9)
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
            if "next" in d:
                heavy_keys.add(d["next"]["fan"]["at"])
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
        if y - x > 20 and k == 0:  # 超过 20 秒的空档至少补一个轻音（收尾段每分钟不到 3 个）
            k = 1
        for j in range(1, k + 1):
            want = x + (y - x) * j / (k + 1)
            cands = [t for t in light_ev if x + 1.6 <= t <= y - 1.6]
            if cands:
                t = min(cands, key=lambda t: abs(t - want))
                if all(abs(t - c[0]) >= 1.6 for c in chosen):
                    chosen.append((t, "L"))
    # 片尾：窗口一直到结束语，最后一个出场再补一个轻音，免得结尾空档超过 25 秒
    last_t = st_ev[-1][-1][0]
    if all(abs(last_t - c[0]) >= 1.6 for c in chosen):
        chosen.append((last_t, "L"))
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
        "name": "ep04-tools-unused",
        "script": "../英文配音稿.txt",
        "words": "../逐词时间表.json",
        "window": {"from": 0, "to": round(W.raw_end + 1.0, 3)},
        "audio": {"src": "episodes/04-tools-unused/narration/full.wav"},
        "props": "fasttrack/ep04",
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
