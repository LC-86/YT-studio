"""第七期快轨模板数据：站点内容写在这里，换站时刻、小炸表演和音效按逐词时间表算好，写成 fasttrack/spec.json。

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
    return {"src": f"episodes/07-hooks/cards/{n}.png", "crop": [0, 0, w, h]}

MOCKUPS = {
    "tasklane": {
        "brand": "Tasklane",
        "kicker": "TEAM TASK BOARD",
        "headline": ["Plan the week,", "ship on Friday."],
        "phone": {"time": "9:41", "line": "3 tasks due"},
        "features": ["Shared boards", "Due-date alerts", "Weekly report"],
        "pricing": 3,
    }
}

STATIONS = [
    {"id": "H", "template": "hook", "data": {
        "title": "RULE SKIPPED", "highlight": "SKIPPED",
        "hero": {"mockup": "tasklane", "revealAt": "P01:wrote"},
        "slip": {"title": "CLAUDE.md", "lines": ["Always run the tests", "Stop before risky git", "Follow the lint rules"], "linesAt": ["P01:always", "P01:CLAUDE.md"]},
        "key": {"text": "TESTS: SKIPPED", "at": "P01:skipped"},
        "notes": [{"target": "headline", "at": "P01:sticky"}, {"target": "cards", "at": "P01:ignored"}],
        "grow": "P01:every",
        "twist": {"text": "2 THINGS", "at": "P01:two", "shrinkAt": "P02:By"},
        "question": {"text": "JUDGES NOTHING?", "highlight": "NOTHING?", "at": "P02:script", "highlightAt": "P02:second"},
    }},
    steps("C1", None, ("CLAUDE.md", "P03:reads"), "P03:session",
          [st("1", "FACTS + RULES", "note-claude", "P03:facts", "P03:rules", "pop"),
           st("2", "TRIES ITS BEST", "note-tries", "P03:forgets", "P03:note", "slide"),
           st("3", "NO GUARANTEE", "note-noguar", "P03:tries", "P03:best", "flip")],
          ring={"at": "P03:best+0.3"},
          chapter=(1, "A NOTE VS A DOOR", "P03:skipped", "P03:charge")),
    steps("C1b", "上一站没打勾的便签：换成便利店的自动门", ("AUTOMATIC DOOR", "P04:store"), "P04:Someone",
          [st("1", "THE SENSOR", "door-sensor", "P04:steps", "P04:sensor", "pop"),
           st("2", "IT OPENS", "door-open", "P04:opens", "P04:Every", "slide"),
           st("3", "NO NEGOTIATING", "door-tired", "P04:negotiating", "P04:negotiating+0.4", "flip")],
          ring={"at": "P04:negotiating+0.8"}),
    steps("C1c", "上一站的自动门：放进 Claude Code 里", ("ONE SENTENCE", "P05:sentence"), "P05:whenever",
          [st("1", "MOMENT = EVENT", "half-moment", "P05:first", "P05:moment", "pop"),
           st("2", "THE ACTION", "half-action", "P05:event", "P05:second", "slide"),
           st("3", "TIED TOGETHER", "half-tied", "P05:action", "P05:ties", "flip")],
          ring={"at": "P05:ties+0.4"}),
    {"id": "S1", "template": "scoreboard", "links": "上一站的两半句：谁来启动它", "data": {
        "title": "WHO STARTS IT?", "evidence": "REPORTED", "at": "P06:reads",
        "contestants": [
            {"name": "CLAUDE.md", "value": "MAYBE", "at": "P06:decides", "image": "sb-note"},
            {"name": "HOOK", "value": "ALWAYS", "at": "P06:always", "image": "sb-door"},
        ],
        "vsAt": "P06:vote",
    }},
    steps("C2", None, ("A 3-WAY SPLIT", "P08:three-way"), "P08:split",
          [st("1", "JUST SAY IT", "split-say", "P08:one-off", "P08:chat", "pop"),
           st("2", "CLAUDE.md", "split-write", "P08:general", "P08:reference", "slide"),
           st("3", "MAKE A HOOK", "split-hook", "P08:absolutely", "P08:moment", "flip")],
          ring={"at": "P08:moment+0.4"},
          chapter=(2, "NOTE OR HOOK?", "P08:So", "P08:instead"),
          ask=ask("HOOK OR NOTE?", "HOOK", "P08:There's", "P08:simple")),
    steps("C2b", "上一站「做成 hook」：它在文件里长什么样", ("SETTINGS FILE", "P09:setting"), "P09:JSON",
          [st("1", "A FEW LINES", "json-lines", "P09:few", "P09:file", "pop"),
           st("2", "IN .claude/", "json-path", "P09:Usually", "P09:folder", "slide"),
           st("3", "READ 3 LAYERS", "json-layers", "P09:memorize", "P09:hand", "flip")],
          ring={"at": "P09:hand+0.3"}),
    steps("C3", None, ("SYNTAX CHECK", "P10:fire"), "P10:here",
          [st("1", "EVENT: WHEN?", "l-event", "P10:PostToolUse", "P10:tool", "pop"),
           st("2", "MATCHER: WHICH?", "l-matcher", "P11:matcher", "P11:Edit", "slide"),
           st("3", "HANDLER: WHAT?", "l-handler", "P12:handler", "P12:lint", "flip")],
          chapter=(3, "WHEN, WHICH, WHAT", "P10:syntax", "P10:layer"),
          quote={"variant": "number", "source_kind": "doc", "title": "QUESTIONS", "number": "3",
                 "attribution": "— the 3 layers", "at": "P13:three", "attributionAt": "P13:Event", "numberAt": "P13:When"},
          ring={"at": "P13:engine"},
          revisit={"index": 1, "growAt": "P11:Everything", "strikeAt": "P11:walks", "shrinkAt": "P12:Layer"},
          ask=ask("WHAT HAPPENS?", "HAPPENS?", "P12:what", "P12:happens"),
          next={"arrowAt": "P13:Every#2", "stack": {"text": "SAME 3 CARDS", "at": "P13:cards"},
                "fan": {"images": ["r-note", "r-door", "r-three", "r-gate", "r-guard"], "at": "P13:different"}}),
    steps("C4", None, ("EVENTS · AUG 2026", "P15:August"), "P15:had",
          [st("1", "31 EVENTS", "ev-many", "P15:thirty-one", "P15:all", "pop"),
           st("2", "START WITH 4", "ev-four", "P15:Start", "P15:four", "slide"),
           st("3", "ONE TIMELINE", "ev-line", "P15:timeline", "P15:timeline+0.4", "flip")],
          ring={"at": "P15:timeline+0.8"},
          chapter=(4, "ONE TIMELINE", "P15:lot", "P15:events"),
          next={"arrowAt": "P16:SessionStart", "stack": {"text": "BEFORE · AFTER", "at": "P16:PreToolUse"},
                "fan": {"images": ["r-session", "r-pre", "r-tool", "r-post", "r-stop"], "at": "P16:gap", "focusAt": "P16:Stop"}}),
    steps("C4b", "上一站时间线上的 PostToolUse：语法检查放这里", ("AFTER THE TOOL", "P17:Our"), "P17:sits",
          [st("1", "LINT SITS HERE", "lint-post", "P17:here", "P17:tool", "pop"),
           st("2", "ONLY .ts FILES", "ts-filter", "P18:second", "P18:ending", "slide"),
           st("3", "5 HANDLER TYPES", "h-types", "P19:five", "P19:agent", "flip")],
          ring={"at": "P19:workhorse"},
          revisit={"index": 1, "growAt": "P18:Both", "strikeAt": "P18:pass", "shrinkAt": "P18:runs"}),
    steps("C5", None, ("TELL IT 2 THINGS", "P20:tell"), "P20:fire",
          [st("1", "WHEN + WHAT", "fill-blank", "P20:do#2", "P20:door", "pop"),
           st("2", "THE REQUEST", "req1", "P21:request", "P21:global", "slide"),
           st("3", "TEST BOTH", "test-both", "P21:test", "P22:matters", "flip")],
          ring={"at": "P22:matters+0.4"},
          chapter=(5, "BUILD ONE BY ASKING", "P20:So", "P20:build")),
    steps("C5b", "上一站的请求卡：拆回三层", ("THE SHAPE", "P23:shape"), "P23:moment",
          [st("1", "GLOBAL", "global", "P23:global", "P23:project", "pop"),
           st("2", "PRE + BASH", "pre-bash", "P23:PreToolUse", "P23:Bash", "slide"),
           st("3", "SECRET GUARD", "guard-gate", "P24:guard", "P24:exits", "flip")],
          ask=ask("GIT COMMIT?", "COMMIT?", "P24:asks", "P24:commit#2"),
          ring={"at": "P24:certificates"}),
    {"id": "S5", "template": "scoreboard", "links": "上一站的门卫脚本：真的拦一次", "data": {
        "title": "THE TEST", "evidence": "REPORTED", "at": "P25:test",
        "contestants": [
            {"name": "WITH .env", "value": "STOP", "at": "P25:never", "image": "sb-blocked"},
            {"name": "KEY REMOVED", "value": "PASS", "at": "P25:removed", "image": "sb-passed"},
        ],
        "vsAt": "P25:named",
    }},
    steps("C5c", "上一站拦住 .env：为什么一个脚本就够", ("CLEAR RULES", "P26:file"), "P26:API",
          [st("1", ".env + KEYS", "clear-rules", "P26:clear", "P26:rules", "pop"),
           st("2", "SCRIPT IS ENOUGH", "script-enough", "P26:write", "P26:start", "slide"),
           st("3", "NO RULE?", "no-rule", "P26:But", "P26:nobody", "flip")],
          ring={"at": "P26:But+0.4"}),
    steps("C6", None, ("A BLOG POST", "P27:reads"), "P27:wrote",
          [st("1", "READS LIKE AI", "article", "P27:Same", "P27:pattern", "pop"),
           st("2", "2ND REQUEST", "req2", "P28:second", "P28:humanizer", "slide"),
           st("3", "STOP + COMMAND", "stop-cmd", "P29:Stop", "P29:before", "flip")],
          ring={"at": "P29:Stop+0.4"},
          revisit={"index": 0, "growAt": "P28:AI-sounding", "strikeAt": "P28:flagged", "shrinkAt": "P28:passes"},
          chapter=(6, "THE GUARD ISN'T THE JUDGE", "P27:blog", "P27:facts")),
    steps("C6b", "上一站的 command：脚本其实不判断", ("THE SCRIPT", "P30:script"), "P30:running",
          [st("1", "TAKES ATTENDANCE", "guard-list", "P30:attendance", "P30:passed", "pop"),
           st("2", "CALLS A JUDGE", "judge", "P30:agent", "P30:review", "slide"),
           st("3", "RULE VS TASTE", "rule-taste", "P30:split", "P30:Taste", "flip")],
          ring={"at": "P30:guard"},
          ask=ask("JUDGES STYLE?", "STYLE?", "P30:Remember", "P30:style")),
    {"id": "S6", "template": "scoreboard", "links": "上一站规则归脚本、品味归评委：实际跑一次", "data": {
        "title": "THE RUN", "evidence": "REPORTED", "at": "P31:run",
        "contestants": [
            {"name": "ROUND 1", "value": "FAIL", "at": "P31:fail", "image": "sb-round1"},
            {"name": "ROUND 2", "value": "PASS", "at": "P32:passed", "image": "sb-round2"},
        ],
        "vsAt": "P32:revised",
    }},
    steps("C6c", "上一站盖了 PASS 章：评审还能交给另一个模型", ("GOING FURTHER", "P33:Using"), "P33:send",
          [st("1", "STOP HOOK", "stop-review", "P33:Stop", "P33:hook", "pop"),
           st("2", "SECOND MODEL", "second-model", "P33:second", "P33:model", "slide"),
           st("3", "ANOTHER VIDEO", "another-video", "P33:topic", "P33:own", "flip")],
          ring={"at": "P33:own+0.3"}),
    steps("C7", None, ("CHECK 2 THINGS", "P34:Check"), "P34:things",
          [st("1", "SCOPE TIGHT?", "scope-wide", "P34:scope", "P34:tight", "pop"),
           st("2", "THE DOORBELL", "doorbell", "P34:doorbell", "P34:leaf", "slide"),
           st("3", "MATCHER → SCRIPT", "narrow", "P35:narrow", "P35:handler", "flip")],
          ring={"at": "P35:handler+0.4"},
          chapter=(7, "WILL IT HOLD UP?", "P34:version", "P34:months")),
    steps("C7b", "上一站收窄了范围：第二件事，知不知道停", ("STOP HOOK", "P36:blocks"), "P36:keeps",
          [st("1", "STOP LOOP", "stop-loop", "P36:loop", "P36:forever", "pop"),
           st("2", "THE STAMP", "stamp", "P37:stamp", "P37:unchanged", "slide"),
           st("3", "3 ROUNDS → HUMAN", "human", "P37:three", "P37:rounds", "flip")],
          ring={"at": "P37:rounds+0.3"},
          ask=ask("WHEN TO QUIT?", "QUIT?", "P36:does", "P36:quit")),
    steps("C8", None, ("SAY WHEN + WHAT", "P38:thinking"), "P38:fires",
          [st("1", "SAME THINKING", "same-think", "P38:same", "P38:does", "pop"),
           st("2", "DON'T COPY", "no-copy", "P38:copy", "P38:across", "slide"),
           st("3", "BOTH EVENTS", "both-events", "P39:both", "P39:there", "flip")],
          ring={"at": "P39:there+0.3"},
          revisit={"index": 1, "growAt": "P39:need", "strikeAt": "P39:names", "shrinkAt": "P39:names+0.6"},
          chapter=(8, "SAME IDEA IN CODEX", "P38:Using", "P38:Codex"),
          quote={"variant": "number", "source_kind": "doc", "title": "CODEX EVENTS", "number": "11",
                 "attribution": "— vs 31 · Aug 2026", "at": "P39:events", "attributionAt": "P39:thirty-one", "numberAt": "P39:eleven"}),
    {"id": "S8", "template": "scoreboard", "links": "上一站比完事件：再比处理方式", "data": {
        "title": "HANDLERS · AUG 2026", "evidence": "REPORTED", "at": "P40:Back",
        "contestants": [
            {"name": "CLAUDE CODE", "value": "5", "at": "P40:five", "image": "sb-cc5"},
            {"name": "CODEX", "value": "1", "at": "P40:one", "image": "sb-cx1"},
        ],
        "vsAt": "P40:dealbreaker",
        "bar": {"unit": "types", "max": 5, "ticks": [0, 1, 5],
                "values": [{"who": 0, "value": 5, "at": "P40:types"}, {"who": 1, "value": 1, "at": "P40:command"}]},
    }},
    steps("C8b", "上一站只差一种处理方式：让 Codex 自己重搭", ("THE EASY MOVE", "P41:So"), "P41:easy",
          [st("1", "TELL THE PROBLEM", "tell-codex", "P41:tell", "P41:problem", "pop"),
           st("2", "REBUILD IT", "rebuild", "P41:rebuild", "P41:format", "slide"),
           st("3", "DON'T PASTE", "no-paste", "P41:supports", "P41:supports+0.3", "flip")],
          ring={"at": "P41:supports+0.6"}),
    steps("E1", "上一站的 Codex：回到开头被跳过的测试", ("BACK TO THE TESTS", "P42:skipped"), "P42:skipped+0.4",
          [st("1", "A NOTE ASKS", "recap-note", "P42:note", "P42:asks", "pop"),
           st("2", "A HOOK DOES IT", "recap-door", "P42:hook", "P42:moment", "slide"),
           st("3", "3 QUESTIONS", "recap-3", "P42:Event", "P42:handler", "flip")],
          ring={"at": "P42:handler+0.4"}),
    steps("E2", "上一站最后那张「先拦密钥」：你先交哪一个", ("YOUR FIRST HOOK", "P43:Which"), "P43:reminder",
          [st("1", "RUN TESTS", "q-tests", "P43:Running", "P43:tests", "pop"),
           st("2", "CATCH KEYS", "q-keys", "P43:catching", "P43:commit", "slide"),
           st("3", "GIT + AI TONE", "q-git", "P43:stopping", "P43:check", "flip")],
          ring={"at": "P43:check+0.4"},
          ask=ask("WHICH FIRST?", "FIRST?", "P43:Tell", "P43:comments")),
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
            ev += [(x["at"], {"pop": "slap", "slide": "present", "flip": "flip"}[x["enter"]]), (x["labelAt"], "nod" if x["enter"] == "slide" else "point")]
        if "ring" in d:
            ev.append((d["ring"]["at"], "nod"))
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
    sub_at = W.t("P14:saving") - 0.2
    sub_until = min(W.t("P14:subscribe~") + 0.4, sub_at + 7.9)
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
    zig = [z for z in zig if float(z["at"][1:]) >= 0.6]  # 开头 0.6 秒内的动作和开场 think 挤在一起，去掉
    zig.insert(0, {"action": "think", "facing": "left", "at": "=0"})

    # 片中订阅句（结构 5）：P14 "saving" 起，小炸 point 朝上引出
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
        if all(abs(t - c[0]) >= 5.0 for c in chosen):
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
        "name": "ep07-hooks",
        "script": "../英文配音稿.txt",
        "words": "../逐词时间表.json",
        "window": {"from": 0, "to": round(W.raw_end + 1.0, 3)},
        "audio": {"src": "episodes/07-hooks/narration/full.wav"},
        "props": "fasttrack/ep07",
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
