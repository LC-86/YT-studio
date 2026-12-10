"""第五期快轨模板数据：站点内容写在这里，换站时刻、小炸表演和音效按逐词时间表算好，写成 fasttrack/spec.json。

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
    return {"src": f"episodes/05-ship-your-site/cards/{n}.png", "crop": [0, 0, w, h]}

MOCKUPS = {
    "budget": {
        "brand": "Pocketwise",
        "kicker": "A SMALL BUDGETING TOOL",
        "headline": ["Where did this", "month's money go?"],
        "url": "localhost:3000",  # Y6 第 1 轮：Sam 发出去的就是这个地址，主图地址栏要一致
        "phone": {"time": "9:41", "label": "CAN'T OPEN PAGE", "line": "can't connect to server", "buttons": False},
        "features": ["Log in", "Track spending", "Ask AI to explain"],
        "pricing": 3,
    }
}

STATIONS = [
    {"id": "H", "template": "hook", "data": {
        "title": "WORKS ON MINE", "highlight": "MINE",
        "hero": {"mockup": "budget", "revealAt": "P01:built"},
        "slip": {"title": "THE LINK", "lines": ["localhost:3000", "Sent to a friend", "Can't be reached"], "linesAt": ["P01:sent", "P01:friend's"]},
        "key": {"text": "WON'T OPEN", "at": "P01:load"},
        "notes": [{"target": "phone", "at": "P01:phone"}, {"target": "cards", "at": "P02:link"}],
        "grow": "P02:anyone",
        "twist": {"text": "12 MINUTES", "at": "P02:deploy", "shrinkAt": "P02:No"},  # T7：标题 A 的 12 前 15 秒要出现
        "question": {"text": "OFF MOST OF THE TIME?", "highlight": "OFF", "at": "P02:setup", "highlightAt": "P02:computer"},
    }},
    steps("C1", None, ("SAM'S APP", "P03:beginners"), "P03:all",
          [st("1", "MADE-UP EXAMPLE", "sam", "P03:time", "P03:It's", "pop"),
           st("2", "A BUDGETING TOOL", "app", "P03:budgeting", "P03:log", "slide"),
           st("3", "ONE AI BUTTON", "ai-btn", "P03:button", "P03:asks", "flip")],
          chapter=(1, "ASK YOURSELF", "P03:but", "P03:happens"),
          ring={"at": "P03:asks+0.5"}),
    steps("C1b", "上一站的记账 App：Sam 把它的链接发出去", ("SHARE THE LINK", "P04:starts"), "P04:laptop",
          [st("1", "LOCALHOST 3000", "term-run", "P04:browser", "P04:localhost", "pop"),
           st("2", "SENT TO A FRIEND", "sent", "P04:copies", "P04:compliments", "slide"),
           st("3", "CAN'T BE REACHED", "unreach", "P04:taps", "P04:reached", "flip")],
          ring={"at": "P05:common"},
          ask=ask("= GOOGLE.COM?", "GOOGLE.COM?", "P05:localhost", "P05:like"),
          revisit={"index": 1, "growAt": "P05:used", "strikeAt": "P05:copying", "shrinkAt": "P05:sharing"}),
    steps("C1c", "上一站打不开的提示：localhost 到底指哪台设备", ("LOCALHOST", "P06:when"), "P06:type",
          [st("1", "ASKS ITSELF", "ask-self", "P06:doesn't", "P06:asks", "pop"),
           st("2", "DOOR 3000: OPEN", "door3000", "P06:door", "P06:yes", "slide"),
           st("3", "CLOSE IT: GONE", "term-close", "P06:terminal", "P06:Close", "flip")]),
    {"id": "S1", "template": "scoreboard", "links": "上一站的 3000 号门：换到朋友手机上再问一次", "data": {
        "title": "SAME LINK", "evidence": "ILLUSTRATION", "at": "P07:makes",
        "contestants": [
            {"name": "SAM'S LAPTOP", "value": "OPEN", "at": "P07:move", "image": "sb-laptop"},
            {"name": "FRIEND'S PHONE", "value": "EMPTY", "at": "P07:phone#2", "image": "sb-phone"},
        ],
        "vsAt": "P07:nothing",
    }},
    steps("C2", None, ("SEND THE FOLDER?", "P08:sends"), "P08:instead",
          [st("1", "A DEV RUNS IT", "dev-friend", "P08:developer", "P08:themselves", "pop"),
           st("2", "ENGINEER'S WAY", "install-list", "P08:engineer's", "P08:keys", "slide"),
           st("3", "KEY = PASSWORD", "api-key", "P08:basically", "P08:model", "flip")],
          chapter=(2, "OPEN A RESTAURANT", "P08:folder", "P08:and"),
          ask=ask("TAP A LINK?", "TAP", "P08:taps", "P08:installs"),
          ring={"at": "P08:zero"},
          revisit={"index": 0, "growAt": "P08:actually", "strikeAt": "P08:different", "shrinkAt": "P08:Someone"}),
    {"id": "S2", "template": "scoreboard", "links": "上一站「点开就能用」：中间差的那一步叫部署", "data": {
        "title": "WHO GETS A BITE?", "evidence": "ILLUSTRATION", "at": "P09:deploying",
        "contestants": [
            {"name": "HOME KITCHEN", "value": "YOU", "at": "P09:kitchen", "image": "sb-kitchen"},
            {"name": "RESTAURANT", "value": "ANYONE", "at": "P09:deploying#2", "image": "sb-restaurant"},
        ],
        "vsAt": "P09:walking",
    }},
    steps("C2b", "上一站的餐厅：开起来要三件事，先说第一件", ("THREE THINGS", "P10:three"), "P10:things",
          [st("1", "OPEN 24/7", "store247", "P10:Rent", "P10:closes", "pop"),
           st("1", "A SERVER", "server", "P10:server", "P10:people", "slide"),
           st("1", "STAYS AWAKE", "awake", "P10:closed", "P10:midnight", "flip")],
          ring={"at": "P10:midnight+0.5"}),
    steps("C2c", "上一站租下的店面：再搬厨房、挂招牌", ("MOVE · HANG", "P11:pots"), "P11:sauces",
          [st("2", "MOVE THE KITCHEN", "move-kitchen", "P11:ingredients", "P11:keys", "pop"),
           st("3", "HANG A SIGN", "hang-sign", "P11:Hang", "P11:app", "slide"),
           st("=", "DEPLOYING", "deploy3", "P11:Rent", "P11:deploying", "flip")],
          ring={"at": "P11:deploying+0.5"},
          ask=ask("SAME TASTE?", "SAME", "P11:dish", "P11:same")),
    steps("C3", None, ("WAY ONE", "P13:machine"), "P13:home",
          [st("1", "MACHINE AT HOME", "home-pc", "P13:laptop", "P13:works", "pop"),
           st("1", "POWER CUT = DOWN", "power-cut", "P13:power", "P13:down", "slide"),
           st("1", "NETWORK EXPOSED", "exposed", "P13:strangers", "P13:network", "flip")],
          chapter=(3, "THREE WAYS", "P13:one#2", "P13:run"),
          revisit={"index": 0, "growAt": "P13:nontechnical", "strikeAt": "P13:hassle", "shrinkAt": "P13:risk"},
          ring={"at": "P13:network+0.5"}),
    steps("C3b", "上一站的家里机器：第二种办法，去云上租", ("WAY TWO · VPS", "P14:virtual"), "P14:slice",
          [st("2", "A RENTED SLICE", "vps-slice", "P14:huge", "P14:computer", "pop"),
           st("2", "A BARE SHELL", "shell", "P14:bare", "P14:desktop", "slide"),
           st("2", "EVERY COMMAND", "commands", "P14:operating", "P14:yourself", "flip")],
          ring={"at": "P14:yourself+0.5"},
          revisit={"index": 2, "growAt": "P14:AI", "strikeAt": "P14:handle", "shrinkAt": "P14:understanding"}),
    steps("C3c", "上一站的空壳：第三种办法，平台替你打包好", ("WAY THREE · MANAGED", "P15:ready-made"), "P15:service",
          [st("3", "A SERVER INSIDE", "managed", "P15:hood", "P15:commands", "pop"),
           st("3", "GITHUB, ONCE", "gh-once", "P15:connect", "P15:once", "slide"),
           st("3", "AUTO ONLINE", "auto-online", "P15:update", "P15:online", "flip")]),
    steps("C4", None, ("HOW TO CHOOSE?", "P16:Many"), "P16:people",
          [st("1", "SPECS PILE UP", "specs", "P16:comparing", "P16:confusing", "pop"),
           st("2", "ONLY A TOOL", "tool", "P16:tool", "P16:first", "slide"),
           st("3", "THREE QUESTIONS", "three-q", "P16:figure", "P16:actually", "flip")],
          chapter=(4, "DOES IT NEED A KITCHEN?", "P16:so", "P16:choose"),
          ring={"at": "P16:actually+0.15"}),
    steps("C4b", "上一站的三个问题：第一个，要不要后端", ("Q1 · A BACK END?", "P17:website"), "P17:roles",
          [st("1", "DINING ROOM", "front", "P17:front", "P17:animation", "pop"),
           st("2", "KITCHEN", "back", "P17:back#2", "P17:sensitive", "slide"),
           st("3", "TO THE KITCHEN", "orders", "P17:math", "P17:spending", "flip")],
          ring={"at": "P17:spending+0.15"},
          ask=ask("THEY SEE IT?", "SEE", "P17:never", "P17:see#4")),
    steps("C5", None, ("A DISPLAY COUNTER", "P18:that's"), "P18:purely",
          [st("1", "STATIC SITES", "static4", "P18:static", "P18:game", "pop"),
           st("2", "SET WHEN BUILT", "counter", "P18:content", "P18:look", "slide"),
           st("3", "NO SERVER MATH", "no-math", "P18:server", "P18:them", "flip")],
          chapter=(5, "NO KITCHEN NEEDED", "P18:nice", "P18:counter"),
          ring={"at": "P18:them+0.8"}),
    steps("C5b", "上一站的静态网站：怎么让全世界都打开得快", ("CDN", "P19:That's"), "P19:comes",
          [st("1", "COPIES WORLDWIDE", "cdn", "P19:CDN", "P19:world", "pop"),
           st("2", "TAIWAN", "taiwan", "P19:Taiwan", "P19:Taiwan#2", "slide"),
           st("3", "THE US", "us", "P19:US", "P19:US#2", "flip")],
          ring={"at": "P19:US#2+0.3"}),
    steps("C5c", "上一站的 CDN 只管静态：你的项目算不算", ("STATIC OR NOT?", "P20:simplest"), "P20:move",
          [st("1", "ASK YOUR AI", "ask-ai", "P20:ask", "P20:processing", "pop"),
           st("2", "ALL EMPTY", "checklist", "P20:login", "P20:static#3", "slide"),
           st("3", "NEEDS A BACK END", "needs-kitchen", "P20:Users", "P20:saved", "flip")],
          ring={"at": "P20:saved+0.3"}),
    steps("C6", None, ("FULL-STACK", "P21:full-stack"), "P21:full-stack+0.6",
          [st("1", "ONE ROOM", "diner", "P21:dining", "P21:room#2", "pop"),
           st("2", "NEXT.JS", "nextjs", "P21:Next.js", "P21:database", "slide"),
           st("3", "EASIEST", "easy-deploy", "P21:easiest", "P21:hand", "flip")],
          chapter=(6, "ONE PROJECT OR TWO?", "P21:first", "P21:called"),
          ring={"at": "P21:hand+0.12"}),
    steps("C6b", "上一站的「一间屋」：另一种是分成两栋楼", ("SEPARATE", "P22:screens"), "P22:works",
          [st("1", "A REQUEST", "request", "P22:behind", "P22:kitchen", "pop"),
           st("2", "TWO PROJECTS", "two-bldg", "P22:two", "P22:Python", "slide"),
           st("3", "TWO PLACES", "two-places", "P22:independent", "P22:systems", "flip")],
          ring={"at": "P22:deploy"},
          ask=ask("YOUR LAPTOP?", "LAPTOP?", "P22:On", "P22:computer")),
    {"id": "S6", "template": "scoreboard", "links": "上一站的两种结构：数终端窗口就知道是哪种", "data": {
        "title": "COUNT WINDOWS", "evidence": "ILLUSTRATION", "at": "P23:Look",
        "contestants": [
            {"name": "FULL-STACK", "value": "1", "at": "P23:one#2", "image": "sb-one"},
            {"name": "SEPARATE", "value": "2", "at": "P23:second", "image": "sb-two"},
        ],
        "vsAt": "P23:Count",
        "bar": {"unit": "OPEN", "max": 2, "ticks": [0, 1, 2],
                "values": [{"who": 0, "value": 1, "at": "P23:full-stack"}, {"who": 1, "value": 2, "at": "P23:separate"}]},
    }},
    steps("C7", None, ("ALWAYS-ON", "P24:first"), "P24:always-on",
          [st("1", "NEVER OFF", "always-on", "P24:server", "P24:off", "pop"),
           st("2", "LONG JOBS", "long-jobs", "P24:video", "P24:chat", "slide"),
           st("3", "MONTHLY FEE", "midnight", "P24:waiting", "P24:midnight", "flip")],
          chapter=(7, "STAY AWAKE OR NOT?", "P24:not", "P24:the"),
          ring={"at": "P24:midnight+0.5"}),
    steps("C7b", "上一站一直开着的机器：另一种平时是关着的", ("SERVERLESS", "P25:serverless"), "P25:and",
          [st("1", "MOSTLY OFF", "sleep", "P25:computer", "P25:time", "pop"),
           st("2", "WAKES ON A TAP", "wake-tap", "P25:taps", "P25:seconds", "slide"),
           st("3", "PAY PER USE", "pay-use", "P25:pay", "P25:nothing", "flip")],
          ring={"at": "P25:nothing+0.5"}),
    steps("C7c", "上一站的三个问题：拿 Sam 的 App 走一遍", ("SAM'S APP", "P26:questions"), "P26:one",
          [st("1", "BACK END: YES", "sam-q1", "P26:logins", "P26:end", "pop"),
           st("2", "ONE WINDOW", "sam-q2", "P26:terminal", "P26:Next.js", "slide"),
           st("3", "3-5 SECONDS", "sam-q3", "P26:presses", "P26:fit", "flip")],
          ring={"at": "P26:answer"}),
    steps("C8", None, ("PICK A BOX", "P27:give"), "P27:boxes#2",
          [st("1", "STATIC", "box-static", "P27:questions", "P27:everywhere", "pop"),
           st("2", "SERVERLESS", "box-serverless", "P28:serverless", "P28:lands", "slide"),
           st("3", "ALWAYS-ON", "box-always", "P29:always-on", "P29:minimum", "flip")],
          chapter=(8, "THREE BOXES", "P27:Those", "P27:questions"),
          revisit={"index": 0, "growAt": "P28:apps", "strikeAt": "P28:kitchen", "shrinkAt": "P28:fires"},
          ring={"at": "P29:What"},
          ask=ask("SAM'S BOX?", "SAM'S", "P28:where", "P28:Sam's#2")),
    steps("C8b", "上一站选好的盒子：剩下的怎么上线", ("THEN DEPLOY", "P30:picked"), "P30:box",
          [st("1", "SIGN UP YOURSELF", "signup", "P30:sign", "P30:yourself", "pop"),
           st("2", "SKIP DASHBOARD", "skip-dash", "P30:skip", "P30:settings", "slide"),
           st("3", "MCP DEPLOYS IT", "mcp", "P30:connector", "P30:lets", "flip")],
          ring={"at": "P30:agent+0.3"},
          ask=ask("WHAT IS MCP?", "MCP?", "P30:Look", "P30:MCP")),
    steps("E1", "上一站 AI 帮你部署：回头看部署到底是什么", ("THAT'S DEPLOYING", "P31:really"), "P31:only",
          [st("1", "MOVE IT OUT", "rent-move-hang", "P31:computer", "P31:link", "pop"),
           st("2", "NO EXPERT NEEDED", "link-opens", "P31:expert", "P31:friends", "slide"),
           st("3", "AI DOES CHORES", "decide", "P31:decisions", "P31:yourself", "flip")],
          ring={"at": "P31:yourself+0.35"}),
    steps("E2", "上一站「交给 AI」：最后一句提醒", ("ONE WARNING", "P32:mean"), "P32:being#2",
          [st("1", "NOT SAFE YET", "online-safe", "P32:safe", "P32:begin", "pop"),
           st("2", "A WHOLE FIELD", "simple-path", "P32:production", "P32:own", "slide"),
           st("3", "WHICH BOX?", "which-box", "P33:kitchen", "P33:awake", "flip")],
          ring={"at": "P33:awake+0.3"},
          ask=ask("WHICH BOX?", "BOX?", "P33:Tell", "P33:box")),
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
        for j, x in enumerate(d["steps"]):
            lab = "nod" if (s["id"], j) in CALM_LABEL else "point"
            ev += [(x["at"], {"pop": "slap", "slide": "present", "flip": "flip"}[x["enter"]]), (x["labelAt"], lab)]
        if "ring" in d:
            ev.append((d["ring"]["at"], RING_ACT.get(s["id"], "point")))
        if "revisit" in d:
            r = d["revisit"]
            ev += [(r["growAt"], "point"), (r["strikeAt"], "shrug"), (r["shrinkAt"], "nod")]
        if "quote" in d:
            q = d["quote"]
            ev += [(q["at"], "present"), (q["numberAt"], "point"), (q["attributionAt"], "nod")]
        if "next" in d:
            n = d["next"]
            ev += [(n["arrowAt"], "point"), (n["stack"]["at"], "present"), (n["fan"]["at"], "flip")]
        if "ask" in d:
            ev += [(d["ask"]["at"], "present"), (d["ask"]["highlightAt"], "think")]
    return ev


# 第 4、5 章各站的圈出不用 point：指与展示原来占 70%（分镜自查 ≤ 65%）
RING_ACT = {"C5": "nod", "C5b": "surprise", "C5c": "think", "C4": "nod", "C4b": "think"}
# 第 4 章两站第 2 张卡的标签改点头：入场挪近后这一单元指与展示又到 70%
CALM_LABEL = {("C4", 1), ("C4b", 1)}
# 这些站的问题卡／记分板 VS 不配重音：C4b 所在单元重音会超过每分钟 2.5 个；S6 的 VS 离第 7 章页签不到 8 秒，会把章节重音挤掉
QUIET_ASK = {"C4b", "S6", "S1"}  # S1：第 1 单元合计音效超过每分钟 5 个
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

    # 换站：在上一站最后一个出场之后、本站第一个出场之前走完；尽量晚走，到站就有东西出场（留够时间看完上一站最后一下 0.5 秒）
    # 片中订阅句（结构 5）的贴纸时段：贴纸要在镜头停住时出现，换站不许碰上
    sub_at = W.t("P12:Most") - 0.1
    sub_until = min(W.t("P12:click~") + 0.3, sub_at + 7.9)
    moves, walks, bad = [], [], []
    for i in range(1, n):
        a, b = pos[STATIONS[i - 1]["id"]], pos[STATIONS[i]["id"]]
        dur = math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) * 1.5 * HOLD / PEAK) / FPS
        lo, hi = st_ev[i - 1][-1][0] + 0.5, st_ev[i][0][0] - 0.15 - dur
        if hi < lo:
            bad.append(f"换站到 {STATIONS[i]['id']} 差 {lo - hi:.2f} 秒：上一站最后出场 {st_ev[i - 1][-1]}，本站第一个 {st_ev[i][0]}，走一次 {dur:.2f} 秒")
            continue
        start = round(max(lo, hi - 0.3), 3)  # 晚走早到：到站后 0.45 秒内就有出场（Y6 第 1 轮 V13：到站空等）
        if start < sub_until + 0.05 and start + dur > sub_at - 0.05:  # 碰上订阅贴纸：等贴纸收了再走
            start = round(sub_until + 0.05, 3)
            if start > hi:
                raise SystemExit(f"换站到 {STATIONS[i]['id']} 躲不开订阅贴纸：最晚 {hi:.2f} 秒要出发")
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
    # 开场入画的走路（约 1.6–2.7 秒，生成器排）里不放动作：挪到走完，和后一个挤在一起就丢掉
    INTRO = (1.6, 2.7)
    moved = []
    for t, a in zig:
        if INTRO[0] <= t < INTRO[1]:
            t = INTRO[1]
        if moved and t - moved[-1][0] < 0.9:
            continue
        moved.append((t, a))
    zig = moved
    zig = [{"action": a, "facing": "left", "at": f"={t}"} for t, a in zig]
    zig.insert(0, {"action": "think", "facing": "left", "at": "=0"})

    # 片中订阅句（结构 5）：P12 "Most" 起，小炸 point 朝上引出
    pt = sub_at - 0.4
    for ws, we in walks:  # 「指」落在换站走路里时，提到走路开始前 0.5 秒
        if ws - 0.05 <= pt <= we + 0.05:
            pt = ws - 0.5
    zig = [z for z in zig if not (pt - 0.9 <= float(z["at"][1:]) <= max(sub_at, pt) + 0.6)]
    zig.append({"action": "point", "facing": "left", "at": f"={round(pt, 3)}"})
    zig.sort(key=lambda z: float(z["at"][1:]))

    # 音效：重音给章节页签、记分板决胜、问题卡、数字卡；轻音给其余出场。间隔 ≥ 1.6 秒、每分钟约 4 个
    heavy_ev, light_ev = [], []
    for s, ev in zip(STATIONS, st_ev):
        d = s["data"]
        heavy_keys = set()
        if s["template"] == "hook":
            heavy_keys = {d["hero"]["revealAt"]}  # 反转改轻音：钩子只有 24 秒，两个重音超过每分钟 2.5 个
        elif s["template"] == "scoreboard":
            heavy_keys = set() if s["id"] in QUIET_ASK else {d["vsAt"]}
        else:
            if "chapter" in d:
                heavy_keys.add(d["chapter"]["at"])
            if "quote" in d:
                heavy_keys.add(d["quote"]["numberAt"])
            if "ask" in d and "chapter" not in d and s["id"] not in QUIET_ASK:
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
        k = max(0, round((y - x) / 14.0) - 1)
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
        "name": "ep05-ship-your-site",
        "script": "../英文配音稿.txt",
        "words": "../逐词时间表.json",
        "window": {"from": 0, "to": round(W.raw_end + 1.0, 3)},
        "audio": {"src": "episodes/05-ship-your-site/narration/full.wav"},
        "props": "fasttrack/ep05",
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
