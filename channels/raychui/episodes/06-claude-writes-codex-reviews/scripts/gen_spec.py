"""第六期快轨模板数据：站点内容写在这里，换站时刻、小炸表演和音效按逐词时间表算好，写成 fasttrack/spec.json。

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
    return {"src": f"episodes/06-claude-writes-codex-reviews/cards/{n}.png", "crop": [0, 0, w, h]}

MOCKUPS = {
    "reviewloop": {
        "brand": "ReviewLoop",
        "kicker": "CROSS-MODEL PLAN REVIEW",
        "headline": ["Claude writes.", "Codex reviews."],
        "phone": {"time": "9:41", "line": "plan approved"},
        "features": ["Claude writes the plan", "Codex finds what's wrong", "A hook guards the stop"],
        "pricing": 3,
    }
}

STATIONS = [
    {"id": "H", "template": "hook", "data": {
        "title": "NO STAMP, NO STOP", "highlight": "NO STOP",
        "hero": {"mockup": "reviewloop", "revealAt": "P01:writes"},
        "slip": {"title": "2 AIS, 1 PLAN", "lines": ["Claude writes the plan", "Codex tears it apart", "No copy-paste, 2 chats"], "linesAt": ["P01:Codex", "P01:allowed"]},
        "key": {"text": "BEFORE CODE", "at": "P01:before"},
        "notes": [{"target": "headline", "at": "P01:habits"}, {"target": "cards", "at": "P01:Copying"}],
        "grow": "P02:know",
        "question": {"text": "WHEN CAN IT STOP?", "highlight": "STOP?", "at": "P02:allowed", "highlightAt": "P02:stop"},
        "twist": {"text": "NOT A CAP", "at": "P02:isn't", "shrinkAt": "P02:limit"},
    }},
    # 第 1 章 为什么要第二个模型
    steps("C1", None, ("VIBE CODING", "P03:vibe"), "P03:describe",
          [st("1", "ONE SENTENCE", "vibe", "P03:sentence", "P03:builds", "pop"),
           st("2", "A MISSED CASE", "missed", "P03:rare", "P03:boundary", "slide"),
           st("3", "FIX, NEW BUG", "bugloop", "P03:fixes", "P03:appears", "flip")],
          chapter=(1, "WHY A SECOND MODEL", "P03:Start", "P03:problem"),
          ring={"at": "P03:point"}),
    steps("C1b", "上一站修一个冒一个：让它自己查行不行", ("SELF-CHECK?", "P04:fix"), "P04:Read",
          [st("1", "READ IT 3 TIMES", "typo-self", "P04:three", "P04:typo", "pop"),
           st("2", "FRESH EYES", "typo-other", "P04:Hand", "P04:second", "slide"),
           st("3", "SAME BRAIN", "samebrain", "P04:model", "P04:assumptions", "flip")],
          revisit={"index": 0, "growAt": "P04:wrote", "strikeAt": "P04:Of", "shrinkAt": "P04:looks"}),
    steps("C1c", "上一站「同一个脑子」：换第二个模型来看", ("CROSS-MODEL REVIEW", "P05:cross-model"), "P05:used",
          [st("1", "CLAUDE FIRST", "stick-claude", "P05:stick", "P05:worse", "pop"),
           st("2", "THEN CODEX", "switch-codex", "P05:switched", "P05:own", "slide"),
           st("3", "USE BOTH", "both", "P05:why", "P05:both", "flip")]),
    {"id": "S1", "template": "scoreboard", "links": "上一站「两个都用」：谁当主力、谁挑错，比成一张成绩单", "data": {
        "title": "THE CLASSROOM", "evidence": "REPORTED", "at": "P06:classroom",
        "contestants": [
            {"name": "CLAUDE", "value": "2ND", "at": "P06:second", "image": "sb-claude"},
            {"name": "CODEX", "value": "1ST", "at": "P06:first", "image": "sb-codex"},
        ],
        "vsAt": "P06:boring",
    }},
    steps("C1d", "上一站考第一的 Codex：坐审稿席", ("THE REVIEWER SEAT", "P07:seat"), "P07:boring",
          [st("1", "BORING REVIEWS", "seat-codex", "P07:never", "P07:wrong", "pop"),
           st("2", "OR FLIP IT", "flip-roles", "P07:flip", "P07:cheaper", "slide"),
           st("3", "CHECKS DIFFERENTLY", "differently", "P07:Gemini", "P07:check", "flip")],
          ring={"at": "P07:Strengths"}),
    # 第 2 章 人肉复制粘贴
    steps("C2", None, ("BY HAND", "P08:copies"), "P08:whole",
          [st("1", "PLAN TO CODEX", "carry1", "P08:asks", "P08:review", "pop"),
           st("2", "NOTES TO CLAUDE", "carry2", "P08:list", "P08:fixes", "slide"),
           st("3", "AGAIN AND AGAIN", "carry3", "P08:fixed", "P08:look", "flip")],
          chapter=(2, "THE COPY-PASTE BRIDGE", "P08:Claude", "P08:writes"),
          ring={"at": "P08:Round"}),
    steps("C2b", "上一站来回搬了好几轮：到底有没有用", ("DID IT HELP?", "P09:never"), "P09:proper",
          [st("1", "NO REAL A/B TEST", "noab", "P09:side-by-side", "P09:test", "pop"),
           st("2", "CLEANER CODE", "organized", "P09:code", "P09:organized", "slide"),
           st("3", "FEWER BUG FIXES", "fewerbugs", "P09:felt", "P09:afterward", "flip")],
          ring={"at": "P09:clearly"}),
    steps("C2c", "上一站说有用：可中间那个人成了搬运工", ("HUMAN BRIDGE", "P10:bridge"), "P10:task",
          [st("1", "ONE TASK: FINE", "onetask", "P10:fine", "P10:Slow", "pop"),
           st("2", "WORKTREES", "worktrees", "P10:worktrees", "P10:once", "slide"),
           st("3", "4 PLANS WAITING", "pileup", "P10:three", "P10:paste", "flip")],
          revisit={"index": 0, "growAt": "P10:Now", "strikeAt": "P10:Everything", "shrinkAt": "P10:switching"}),
    {"id": "S2", "template": "scoreboard", "links": "上一站堆着的方案：偷懒跳过一次审查，算一笔账", "data": {
        "title": "SKIP THE REVIEW?", "evidence": "REPORTED", "at": "P11:lazy",
        "contestants": [
            {"name": "SKIP: SAVED", "value": "5 MIN", "at": "P11:saved", "image": "sb-skip"},
            {"name": "CLEANUP: COST", "value": "1-2 H", "at": "P11:Cleaning", "image": "sb-cleanup"},
        ],
        "vsAt": "P12:Human",
    }},
    # 第 3 章 出版社
    steps("C3", None, ("PICTURE A PUBLISHER", "P13:publishing"), "P13:First",
          [st("1", "THE AUTHOR", "role-author", "P13:author", "P13:manuscript", "pop"),
           st("2", "THE GATEKEEPER", "role-gate", "P13:gatekeeper", "P13:door", "slide"),
           st("3", "NO STAMP, NO EXIT", "nostamp", "P13:stamp", "P13:leave", "flip")],
          chapter=(3, "THE PUBLISHING HOUSE", "P13:What", "P13:like")),
    steps("C3b", "上一站门卫要的章：从第三个人那来", ("THE REVIEWER", "P14:reviewer#2"), "P14:raises",
          [st("1", "RAISES PROBLEMS", "raise", "P14:problems", "P14:author", "pop"),
           st("2", "FIX OR ARGUE", "argue", "P14:argues", "P14:again", "slide"),
           st("3", "AGREE: STAMP", "stamp", "P14:agree", "P14:stamp#2", "flip")],
          revisit={"index": 1, "growAt": "P14:gatekeeper", "strikeAt": "P14:opens", "shrinkAt": "P14:boss"}),
    steps("C3c", "上一站的作者、审稿人、门卫：换上真名", ("REAL NAMES", "P15:real"), "P15:names",
          [st("A", "AUTHOR: CLAUDE", "real-claude", "P15:author", "P15:Claude", "pop"),
           st("R", "REVIEWER: CODEX", "real-codex", "P15:reviewer", "P15:Codex", "slide"),
           st("G", "GATE: STOP HOOK", "real-hook", "P15:gatekeeper", "P15:Hook", "flip")],
          quote={"variant": "number", "source_kind": "doc", "title": "THE MARKER", "number": "1",
                 "attribution": "- line of text", "at": "P15:stamp", "attributionAt": "P15:file", "numberAt": "P15:line"}),
    # 第 4 章 门卫什么时候放行
    steps("C4", None, ("STOP HOOK", "P17:time"), "P17:tries",
          [st("1", "TRIES TO STOP", "trystop", "P17:finish", "P17:you", "pop"),
           st("2", "LET IT END", "letend", "P17:Let", "P17:normally", "slide"),
           st("3", "OR KEEP IT GOING", "keepgoing", "P17:keep", "P17:message", "flip")],
          chapter=(4, "WHEN THE GATE SAYS YES", "P17:Claude", "P17:runs"),
          revisit={"index": 1, "growAt": "P17:reads", "strikeAt": "P17:instruction", "shrinkAt": "P17:working"}),
    steps("C4b", "上一站「拦下再给指令」：门卫查三件事", ("3 CHECKS", "P18:three"), "P18:One",
          [st("1", "WROTE A PLAN?", "chk-plan", "P18:implementation", "P18:coding", "pop"),
           st("2", "MARKER AT END?", "chk-marker", "P18:Two", "P18:file", "slide"),
           st("3", "NO: RUN REVIEW", "chk-review", "P18:missing", "P18:skill", "flip")],
          ring={"at": "P18:keeps"}),
    steps("C4c", "上一站门卫的三件事：它自己不审", ("HOOK ONLY BLOCKS", "P19:blocks"), "P19:directly",
          [st("1", "HOOK BLOCKS", "hook-only", "P19:link", "P19:trusts", "pop"),
           st("2", "MARKER = LINK", "link", "P19:written", "P19:passes", "slide"),
           st("3", "FIX EACH PART", "split", "P20:own", "P20:blocking", "flip")],
          ask=ask("WHY SPLIT IT?", "SPLIT", "P20:Why", "P20:split")),
    # 第 5 章 审稿循环
    steps("C5", None, ("THE SKILL", "P21:skill's"), "P21:instructions",
          [st("1", "SEND TO CODEX", "cli-send", "P21:command", "P21:line", "pop"),
           st("2", "READ-ONLY", "readonly", "P21:read", "P21:change", "slide"),
           st("3", "THE PROMPT", "prompt", "P21:prompt", "P21:peer-reviewing", "flip")],
          chapter=(5, "THE REVIEW LOOP", "P21:Once", "P21:feedback"),
          ring={"at": "P21:method"}),
    steps("C5b", "上一站叫 Codex 审稿：完整循环五步", ("THE LOOP, 1-3", "P22:steps"), "P22:One",
          [st("1", "TRIES TO STOP", "l-stop", "P22:finishes", "P22:stop", "pop"),
           st("2", "NO MARKER: BLOCK", "l-block", "P22:Two", "P22:blocks", "slide"),
           st("3", "CALLS CODEX", "l-call", "P22:Three", "P22:following", "flip")],
          ring={"at": "P22:finds"}),
    steps("C5c", "上一站叫来了 Codex：两个模型来回", ("THE LOOP, 4-5", "P22:forth"), "P22:Claude#3",
          [st("4", "FIX OR EXPLAIN", "l-fix", "P22:fixes", "P22:stay", "pop"),
           st("4", "CODEX APPROVES", "l-approve", "P22:approves", "P22:Five#2", "slide"),
           st("5", "ADD MARKER", "l-marker", "P22:adds", "P22:lets", "flip")],
          ring={"at": "P22:agree"}),
    {"id": "S5", "template": "scoreboard", "links": "上一站 Codex 点头：什么才算通过", "data": {
        "title": "WHAT COUNTS AS A PASS?", "evidence": "REPORTED", "at": "P24:rule",
        "contestants": [
            {"name": "3 ROUNDS TALKED", "value": "NO", "at": "P24:three", "image": "sb-rounds"},
            {"name": "BOTH AGREE", "value": "PASS", "at": "P24:agree", "image": "sb-agree"},
        ],
        "vsAt": "P24:nod",
    }},
    steps("C5d", "上一站「真同意」：每个争议点都要表态", ("EVERY DISPUTED POINT", "P24:disputed"), "P24:position",
          [st("1", "CONVINCED", "convinced", "P24:convinced", "P24:so", "pop"),
           st("2", "HOLDS ITS GROUND", "holds", "P24:holds", "P24:explains", "slide"),
           st("3", "THE ONLY EXIT", "exit", "P24:holding", "P24:agreement", "flip")]),
    # 第 6 章 第二轮是验收
    steps("C6", None, ("THE CATCH", "P25:good"), "P25:still",
          [st("1", "ALWAYS FINDS ONE", "alwaysfind", "P25:find", "P25:two", "pop"),
           st("2", "NO CONTEXT", "nocontext", "P25:context", "P25:bug", "slide"),
           st("3", "OVER-ENGINEERING", "overeng", "P25:perfection", "P25:pushes", "flip")],
          chapter=(6, "ROUND TWO IS THE CHECK", "P25:Hand", "P25:plan")),
    steps("C6b", "上一站总能挑出毛病：原因叫讨好", ("SYCOPHANCY", "P26:Models"), "P26:please",
          [st("1", "WANTS TO PLEASE", "please", "P26:Whatever", "P26:deliver", "pop"),
           st("2", "ASKED TO REVIEW", "askfind", "P26:review", "P26:problems", "slide"),
           st("3", "ASK, GET FLAWS", "flaws", "P26:Ask", "P26:flaws#2", "flip")],
          ask=ask("WILL IT END?", "END?", "P26:how", "P26:loop")),
    {"id": "S6", "template": "scoreboard", "links": "上一站「怎么停得下来」：新开对话和同一个对话比", "data": {
        "title": "NEW CHAT VS SAME CHAT", "evidence": "REPORTED", "at": "P27:whole",
        "contestants": [
            {"name": "FRESH CHATS", "value": "NO END", "at": "P27:Start", "image": "sb-newchat"},
            {"name": "ONE CHAT", "value": "ENDS", "at": "P27:same", "image": "sb-samechat"},
        ],
        "vsAt": "P27:nitpicks",
    }},
    steps("C6c", "上一站「同一个对话」：两轮各干什么", ("TWO ROUNDS", "P27:all"), "P27:once",
          [st("1", "R1: FIND IT ALL", "r1", "P27:Claude", "P27:fixes", "pop"),
           st("2", "R2: CHECK FIXES", "r2", "P27:two", "P27:right", "slide"),
           st("3", "THEN AGREE", "agree", "P27:moves", "P27:agreement", "flip")]),
    steps("C6d", "上一站只抓一次：代价是什么", ("THE TRADE-OFF", "P28:real"), "P28:misses",
          [st("1", "A MISS SLIPS BY", "slip", "P28:key", "P28:through", "pop"),
           st("2", "ABOUT 80% CAUGHT", "eighty", "P28:eighty", "P28:problems", "slide"),
           st("3", "CATCH IT ONCE", "catchonce", "P28:matter", "P28:forever", "flip")],
          ring={"at": "P28:time"}),
    steps("C6e", "上一站要的是共识：轮数上限反而坏事", ("THE ROUND LIMIT", "P29:three"), "P29:maximum",
          [st("1", "MAX 3 ROUNDS", "max3", "P29:backfired", "P29:By", "pop"),
           st("2", "FAKE PASS", "fakepass", "P29:wave", "P29:finish", "slide"),
           st("3", "ONLY: AGREEMENT", "only-agree", "P29:There's", "P29:only", "flip")],
          revisit={"index": 0, "growAt": "P29:defeated", "strikeAt": "P29:came", "shrinkAt": "P29:There's"}),
    # 第 7 章 第二个模型能抓到什么
    steps("C7", None, ("HYPOTHETICAL: CHECKOUT", "P30:checkout"), "P30:feature",
          [st("1", "A POLISHED PLAN", "checkout-plan", "P30:polished", "P30:line", "pop"),
           st("2", "NEVER OVERSELL", "oversell", "P30:oversell", "P30:buyers", "slide"),
           st("3", "1 ITEM, 2 BUYERS", "twobuyers", "P31:item", "P31:instant", "flip")],
          chapter=(7, "WHAT A SECOND MODEL CATCHES", "P30:Say", "P30:ask"),
          ask=ask("WHO GETS IT?", "WHO", "P31:Who", "P31:stopped"),
          ring={"at": "P31:gap"},
          revisit={"index": 1, "growAt": "P31:never", "strikeAt": "P31:says", "shrinkAt": "P31:Maybe"}),
    steps("C7c", "上一站假设的缺口：真实审稿里也有", ("A REAL REVIEW: PLAN B", "P32:Plan"), "P32:memory",
          [st("1", "A RUSHED PLAN", "rushed", "P32:codebase", "P32:caught", "pop"),
           st("2", "10 ERRORS", "tenerrors", "P32:ten", "P32:polish", "slide"),
           st("3", "WRONG FIELDS", "fields", "P32:Segment", "P32:fields", "flip")],
          quote={"variant": "number", "source_kind": "doc", "title": "IN ROUND 1", "number": "10",
                 "attribution": "- Codex review", "at": "P32:Most", "attributionAt": "P32:polish", "numberAt": "P32:basic"},
          ring={"at": "P32:object"}),
    # 第 8 章 Harness
    steps("C8", None, ("A HARNESS", "P33:harness"), "P33:environment",
          [st("1", "LIMITS, TOOLS", "harness", "P33:limits", "P33:tools", "pop"),
           st("2", "A COMFY OFFICE", "office", "P33:boss", "P33:snack", "slide"),
           st("3", "FOR YOUR AGENT", "agentoffice", "P33:room", "P33:harness#3", "flip")],
          chapter=(8, "BUILD A HARNESS", "P33:This", "P33:bigger"),
          ring={"at": "P33:office"}),
    steps("C8b", "上一站的办公室：回看三个零件", ("3 PARTS", "P34:Stop"), "P34:Hook",
          [st("1", "HOOK: ENFORCES", "p-hook", "P34:enforcement", "P34:slack", "pop"),
           st("2", "SKILL: METHOD", "p-skill", "P34:method", "P34:run", "slide"),
           st("3", "THE HANDSHAKE", "p-marker", "P34:handshake", "P34:passed", "flip")],
          ring={"at": "P34:Cross-model"}),
    steps("C8c", "上一站的三个零件：不用花哨", ("QUIET AND SIMPLE", "P35:fancy"), "P35:simple",
          [st("1", "REMOVE ONE STEP", "annoying", "P35:removes", "P35:step", "pop"),
           st("2", "NO COPY-PASTE", "nocopy", "P35:copying", "P35:productive", "slide"),
           st("3", "WHY DID IT PASS?", "whypass", "P36:question", "P36:through", "flip")],
          ring={"at": "P35:alone"}),
    steps("C8d", "上一站「补上系统的缺口」：一个人干活更要", ("IF YOU BUILD ALONE", "P37:alone"), "P37:coworker",
          [st("1", "NO REVIEWER", "noreviewer", "P37:reviews", "P37:gate", "pop"),
           st("2", "SYSTEM COWORKER", "systemcw", "P37:system", "P37:tired", "slide"),
           st("3", "A TEAM'S CHECKS", "team", "P37:One", "P37:person", "flip")],
          revisit={"index": 0, "growAt": "P37:never", "strikeAt": "P37:stands", "shrinkAt": "P37:clock"}),
    steps("E1", "上一站「一个人一支队」：收成三个检查", ("3 CHECKS", "P38:three"), "P38:Does",
          [st("1", "MARKER CHECK", "e-hook", "P38:hook", "P38:stop", "pop"),
           st("2", "ONE CONVERSATION", "e-convo", "P38:reviewer", "P38:conversation", "slide"),
           st("3", "AGREEMENT = EXIT", "e-exit", "P38:agreement", "P38:out", "flip")],
          next={"arrowAt": "P38:pray", "stack": {"text": "A HARNESS", "at": "P38:environment"},
                "fan": {"images": ["r-typo", "r-bridge", "r-roles", "r-loop", "r-agree"], "at": "P38:catches", "focusAt": "P38:catches+0.7"}},
          ask=ask("WHO REVIEWS?", "REVIEWS?", "P38:Who", "P38:seat")),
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
    sub_at = W.t("P16:like") - 0.2
    sub_until = min(W.t("P16:subscribe~") + 0.4, sub_at + 7.9)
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

    # 片中订阅句（结构 5）：P16 "like" 起，小炸 point 朝上引出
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
        "name": "ep06-claude-writes-codex-reviews",
        "script": "../英文配音稿.txt",
        "words": "../逐词时间表.json",
        "window": {"from": 0, "to": round(W.raw_end + 1.0, 3)},
        "audio": {"src": "episodes/06-claude-writes-codex-reviews/narration/full.wav"},
        "props": "fasttrack/ep06",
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
