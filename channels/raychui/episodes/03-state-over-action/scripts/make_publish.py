"""第三期发布包：材料的唯一来源。写出 publish/preview.html，打印各项字符数和核对结果。

    python3 -I scripts/make_publish.py [--film <成片文件名>]

预览页的样式和脚本沿用第一期预览页（channels/raychui/episodes/01-page-three/publish/preview.html），
本脚本只换数据和几处文字；频道头像取第一期页面里已内嵌的 96×96 正式头像。
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

EP = Path(__file__).resolve().parents[1]
CH = EP.parents[1]
MEDIA = Path("/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media")
TEMPLATE = CH / "episodes/01-page-three/publish/preview.html"
MAIN_KW = "agent native"

TITLES = [
    {"id": 1, "set": "A", "pattern": "H2 结果句（第三人称，输赢 + 数字）",
     "text": "Agent-Native App Lost to Claude Code Over 1 Feature",
     "zh": "Agent-Native 应用输给了 Claude Code，就差 1 个功能",
     "idea": "把最硬的结果放出来：输了，而且只输在一个功能上。和缩略图 A「LOST OVER [1] TOOL」互补：标题点名双方，图给出“缺的那一格”。",
     "thumb": "a"},
    {"id": 2, "set": "B", "pattern": "L1 讲清楚句（A vs B 点名 + 数字）",
     "text": "Agent-Native vs Claude Code: 1 Gap, Clearly Explained",
     "zh": "Agent-Native 对 Claude Code：差的那 1 处，讲清楚",
     "idea": "点名两个工具和架构，带上“差 1 处”，承诺讲清楚。0:00–0:13 对决、0:12.8 屏显 1 MISSING。缩略图 B「CODE OR [STATE]?」给出讲清楚的那个关键区分（代码还是状态），标题不重复。",
     "thumb": "b"},
    {"id": 3, "set": "C", "pattern": "C 反差（花了几个月 vs 什么都没加）",
     "text": "Agent-Native Took Months. Plain Claude Code Still Won",
     "zh": "Agent-Native 花了几个月，什么都没加的 Claude Code 还是赢了",
     "idea": "几个月的工程对一个原样的 Claude Code，结果反着来。0:00–0:05 首句就是这个反差。缩略图 C「MENU vs [CODE]」补上为什么：一个等菜单、一个自己写代码。",
     "thumb": "c"},
]

THUMBS = {
    "a": {"copy": ["LOST OVER", "[1] TOOL", "输在 1 个工具上"], "layout": "K1 举牌"},
    "b": {"copy": ["CODE OR", "[STATE]?", "代码还是状态？"], "layout": "K2 大物件"},
    "c": {"copy": ["MENU vs [CODE]", "标签 NO TOOL / OWN TOOL", "菜单对代码；没有工具 / 自己的工具"], "layout": "K3 对比"},
}

HEAD = ("Agent native apps can still lose to plain Claude Code. One team plugged the same new model into its own "
        "video-editing agent, ran the same task, and still lost, all because of one missing feature.\n"
        "Here's the AI agent architecture lesson behind it, explained step by step.")
BULLETS = [
    ("• Code vs state: why Claude Code agents can edit your source code but can't see what your running app is holding right now.",
     "代码和状态：为什么 Claude Code 这类 Agent 能改源代码，却看不到运行中的软件此刻的状态", "claude code agents（次）"),
    ("• Agent native architecture: Dan Shipper's parity principle and Builder.io's \"define each action once\" idea, with one moveClip function behind both the UI and MCP.",
     "Agent native 架构：Dan Shipper 的 parity 原则和 Builder.io 的「每个动作只定义一次」，界面和 MCP 背后是同一个 moveClip 函数", "agent native architecture（次）"),
    ("• The missing color-grade action: when a custom AI agent can only use predefined tools, the action layer becomes the ceiling on the model.",
     "缺的调色动作：自研 Agent 只能用预先定义的工具时，动作层就成了模型能力的上限", "custom ai agent（长尾）"),
    ("• State over action: let the agent write the function, New state = f(current state), while permissions, validation, and undo stay in normal code.",
     "状态优先于动作：让 Agent 自己写函数，新状态 = f(当前状态)，权限、校验、撤销仍在普通代码里", "state over action（长尾）"),
    ("• Two loops for agent native software: every model upgrade makes it stronger, and repeated work gets locked in as faster actions.",
     "Agent native 软件的两个循环：每次模型升级都变强，反复出现的写法固定成更快的动作", "agent native software（长尾）"),
]
WATCH = ("Watch next\n"
         "• How one builder merged 2,500 AI PRs in a month: https://youtu.be/VF3tXDc4A1s\n"
         "• Why your Codex briefs shouldn't look like ChatGPT prompts: https://youtu.be/thaRy7NHyN8\n"
         "• More breakdowns like this in the \"AI Coding Workflows from Top Builders\" playlist: https://www.youtube.com/playlist?list=PLTNDxc7H9mEk\n\n"
         "New here? Subscribe for one AI coding tool explained in plain English every week: "
         "https://www.youtube.com/channel/UCcOq1sHODAc4UTiGGc8_5hw?sub_confirmation=1")
SOURCES = ("Sources\n"
           "• Dan Shipper, \"Agent-native Architectures,\" Every: https://every.to/guides/agent-native\n"
           "• Vishwas Gopinath, \"Agent-Native: The Next Architecture for Software,\" Builder.io (May 8, 2026)")
NOTES = ("Notes\n"
         "The video-editing team's story is retold from the team's own account; no scores, task details, or side-by-side outputs were published. "
         "The 60% to 70% to 90% example is the kind of story builders tell, not a named benchmark. "
         "The editor screens, the moveClip function, the 1440 position, and the color-grade script are illustrations made for this video, "
         "not recordings of real software. Models and tools change over time.")
SUBSCRIBE = ("If you enjoyed this video, please like, share, save, and subscribe. "
             "If there's something you'd like me to cover, leave it in the comments.")
HASHTAGS = ["#AgentNative", "#ClaudeCode", "#AIAgents", "#AIAgentArchitecture"]
HASHTAGS_ZH = ["主关键词 agent native", "本期工具 Claude Code", "大类话题「AI Agent」", "次关键词「AI Agent 架构」"]

# 章节：第一个短段的句首时间（成片 data-final/words.json），见 发布包.md 第 5.2 节
CHAPTERS = [
    ("P01", "Same Model, Still Lost to Claude Code", "同一个模型，还是输给了 Claude Code"),
    ("P03", "60% to 90%: Why Custom Agents Get Erased", "60% 到 90%：自研 Agent 为什么被一次升级抹平"),
    ("P08", "Code vs State: Why Agents Can't Get In", "代码和状态：Agent 为什么进不去你的软件"),
    ("P13", "Build a Bridge: MCP, CLI, SDK, RPC", "搭一座桥：MCP、命令行、SDK、RPC"),
    ("P17", "Agent Native Architecture and Parity", "Agent native 架构和 parity 原则"),
    ("P22", "The Missing Color-Grade Action", "缺掉的调色动作"),
    ("P27", "Let the Agent Write the Function", "让 Agent 自己写函数"),
    ("P33", "State Over Action: Two Loops", "状态优先于动作：两个循环"),
    ("P37", "Build Software That Catches Upgrades", "做能接住每次升级的软件"),
]

TAGS = ["agent native", "agent-native", "agent native architecture", "agent native apps", "agent native software",
        "agent native design", "claude code", "claude code agents", "claude code agent", "ai agent architecture",
        "ai agent architecture explained", "custom ai agent", "custom ai agent harness", "build ai agent mcp",
        "state over action", "agentic apps", "ai agents", "agent nativ", "claud code"]

PINNED = ("One more action, or let the agent write it? Tell me below.\n"
          "Next: How one builder merged 2,500 AI PRs in a month → https://youtu.be/VF3tXDc4A1s")

KW = [
    ("agent native", "Agent 原生（为 Agent 设计的软件架构）", "主", "是（种子 “agent native” 第 1 条；还有 apps、software、design、development、framework）",
     "跑过 search：10 条；播放 715–73K；最新 7d ago、最老 7mo ago；频道：Steve (Builder.io) 6 条（2.0K–14K）、Hitesh Choudhary 73K、Piyush Garg 21K、Vinny 800、Alex Hitt 715、Builder 843",
     "本期主题就是它；前排多是 Builder.io 自家的框架介绍短片，没有一条讲“为什么要 agent native、输在哪”的解说；有 715、800 播放的小频道，排得进。选为主关键词"),
    ("claude code agents", "Claude Code 的 Agent", "次", "是（种子 “claude code” 联想第 8 条；“claude code agent” 联想 12 条）",
     "跑过 search：10 条；播放 14K–1.7M；最新 6d ago、最老 1y ago；频道：AI Master、Duncan Rogoff、RoboNuggets、Tech With Tim、The Coding Sloth、Nate Herk 等",
     "前排强（多条 25 万以上），不当主关键词；本期的对手就是 Claude Code，放进描述要点和标签"),
    ("ai agent architecture", "AI Agent 架构", "次", "是（种子 “ai agent architecture” 第 1 条；还有 design、explained、patterns）",
     "跑过 search（用 “ai agent architecture explained”）：10 条；播放 29K–5.9M；最新 13d ago、最老 1y ago；频道：IBM Technology、KodeKloud、Jeff Su、Tech With Tim、Stanford Online、Google Cloud Tech 等",
     "前排很强，只作次关键词：描述第二行和话题标签"),
    ("agent native architecture", "Agent native 架构", "次", "部分（联想有 agent native design / software / framework；Dan Shipper 指南标题即 Agent-native Architectures）",
     "未跑", "本期第 4 章就讲这份指南；放描述要点第 2 条、章节名和标签"),
    ("agent native apps", "Agent native 应用", "长尾", "是（种子 “agent native”）", "未跑", "标题 1 用 “Agent-Native App” 的说法；标签"),
    ("agent native software", "Agent native 软件", "长尾", "是（种子 “agent native”）", "未跑", "描述要点第 5 条；标签"),
    ("agent native design", "Agent native 设计", "长尾", "是（种子 “agent native”）", "未跑", "标签"),
    ("ai agent architecture explained", "AI Agent 架构讲解", "长尾", "是（种子 “ai agent architecture”）", "见上（跑过 search）", "描述第二行 “AI agent architecture … explained”；标签"),
    ("custom ai agent", "自研 AI Agent", "长尾", "是（种子 “custom ai agent” 第 2 条；还有 custom ai agent harness）", "未跑", "本期的“自研 Agent”；描述要点第 3 条；标签"),
    ("custom ai agent harness", "自研 Agent 的 harness", "长尾", "是（种子 “custom ai agent”）", "未跑", "P06 讲 harness；只进标签"),
    ("build ai agent mcp", "用 MCP 搭 Agent", "长尾", "是（种子 “build ai agent”）", "未跑", "第 3 章讲 MCP 搭桥；只进标签"),
    ("state over action", "状态优先于动作", "长尾", "否（本期内容里的术语）", "未跑", "本期核心说法，没人搜但值得占住；描述要点第 4 条、章节名、标签"),
    ("claude code vs codex", "Claude Code 对 Codex", "不选", "是（种子 “claude code vs” 第 1 条）", "未跑", "本期不比较这两个工具，选了会文不对题"),
]

UPLOAD = [
    ("标题", "第 1 套：Agent-Native App Lost to Claude Code Over 1 Feature（《发布包.md》第 4 节标题 1）", "本期第 4 节；频道档案「交付形态」", False),
    ("缩略图", "第 1 套：大文件库 episodes/03-state-over-action/publish/thumb-a.png（LOST OVER / [1] TOOL）", "本期第 7 节；publish/media.sha256", False),
    ("测试和比较（Test & compare）", "另外两套：缩略图 B 配标题 2，缩略图 C 配标题 3。第 13 步第 7 节在 Studio 里设置；结果出来由主编看", "频道档案「交付形态」", False),
    ("描述", "《发布包.md》第 5.1 节全文（含转化部分、章节、出处、说明、订阅引导、话题标签）", "本期第 5.1 节；频道档案「描述」", False),
    ("播放列表", "AI Coding Workflows from Top Builders（PLTNDxc7H9mEk）：讲一个团队的做法和两位第三方的架构思路", "频道档案「上传设置」播放列表归属规则", False),
    ("受众", "不是专为儿童打造", "频道档案「上传设置」", False),
    ("年龄限制", "无", "频道档案「上传设置」", False),
    ("付费宣传", "无", "频道档案「上传设置」", False),
    ("AI 合成内容披露", "否（旁白是频道主本人授权的克隆声音，画面是手绘动画；本期没有逼真的合成人像或他人声音）", "频道档案「上传设置」", False),
    ("标签", "《发布包.md》第 5.3 节", "本期第 5.3 节", False),
    ("视频语言、标题和描述的语言", "英语", "频道档案「上传设置」", False),
    ("字幕", "publish/03-state-over-action.en.srt，英语（en），默认不显示", "本期第 5.4 节", False),
    ("许可与嵌入", "标准 YouTube 许可，允许嵌入", "频道档案「上传设置」", False),
    ("分类", "科学和技术（28）", "频道档案「上传设置」", False),
    ("评论", "开启", "频道档案「上传设置」", False),
    ("置顶评论", PINNED.replace("\n", " ／ "), "频道档案「上传设置」置顶评论模板", False),
    ("片尾画面元素", "推荐视频 VF3tXDc4A1s（pstack: How Lauren Tan Merged 2,500 AI PRs in a Month，频道里播放最高的相关视频之一）左上 (40, 24)，倒数 8.0 秒到结束；订阅头像右下，倒数 8.5 秒到结束（方案 B1）", "频道档案「上传设置」片尾画面元素", False),
    ("可见性", "私享 + 定时公开，北京时间 03:00；哪天公开照本周公开时间表（确认点 1）", "频道档案「上传设置」可见性", False),
]


def description(chapter_lines: list[str]) -> str:
    return "\n\n".join([
        HEAD,
        "\n".join(b[0] for b in BULLETS),
        WATCH,
        "Chapters\n" + "\n".join(chapter_lines),
        SOURCES,
        NOTES,
        SUBSCRIBE,
        " ".join(HASHTAGS),
    ])


def para_starts() -> dict[str, float]:
    w = json.loads((EP / "data-final/words.json").read_text())
    S = w["sentences"]
    words = [(si, x) for si, s in enumerate(S) for l in s["lines"] for x in l]
    paras = [p.split() for p in (EP / "英文配音稿.txt").read_text().split("\n\n") if p.strip()]
    out, idx = {}, 0
    for i, p in enumerate(paras, 1):
        si, x = words[idx]
        assert x["text"] == p[0], (i, x["text"], p[0])
        out[f"P{i:02d}"] = S[si]["lines"][0][0]["start"]
        idx += len(p)
    return out


def yt_tag_len(tags: list[str]) -> int:
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + len(tags) - 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", default="ep03-v3.mp4")
    args = ap.parse_args()
    route = json.loads((EP / "data-final/route.json").read_text())
    duration = route["duration"]
    starts = para_starts()
    chapters, lines = [], []
    for i, (p, name, zh) in enumerate(CHAPTERS):
        st = 0.0 if i == 0 else starts[p]
        s = int(st)
        stamp = f"{s // 60}:{s % 60:02d}"
        chapters.append({"id": chr(65 + i), "para": p, "start": round(st, 2), "stamp": stamp, "name": name, "zh": zh})
        lines.append(f"{stamp} {name}")
    for i, c in enumerate(chapters):
        end = chapters[i + 1]["start"] if i + 1 < len(chapters) else duration
        c["len_rounded"] = int(end) - int(c["start"]) if i + 1 < len(chapters) else int(duration) - int(c["start"])
    desc = description(lines)
    srt = (EP / "publish/03-state-over-action.en.srt").read_text()

    # 核对
    report = []
    for t in TITLES:
        t["len"] = len(t["text"])
        t["kw_end"] = t["text"].lower().replace("-", " ").find(MAIN_KW) + len(MAIN_KW)
        report.append(f"标题 {t['id']}：{t['len']} 字符，主关键词结束于第 {t['kw_end']} 个字符")
    report.append(f"描述 {len(desc)} 字符；含 < 或 >：{'<' in desc or '>' in desc}")
    report.append(f"章节：{len(chapters)} 章，最短 {min(c['len_rounded'] for c in chapters)} 秒，平均 {duration / len(chapters):.1f} 秒")
    for c in chapters:
        report.append(f"  {c['stamp']} {c['name']}（{len(c['name'])} 字符，{c['len_rounded']} 秒）")
    report.append(f"标签 {len(TAGS)} 个：逗号分隔原文 {len(', '.join(TAGS))} 字符，按 YouTube 计 {yt_tag_len(TAGS)} / 500")
    banned = ["数字黑魔法", "VKuGuVwU3s8", "一拳打趴"]
    blob = desc + json.dumps(TITLES) + " ".join(TAGS) + srt + PINNED
    report.append(f"禁用名单命中：{[b for b in banned if b in blob]}")

    tpl = TEMPLATE.read_text()
    old = json.loads(re.search(r"const D = (\{.*?\});\n", tpl, re.S).group(1))
    thumbs = {}
    for k, v in THUMBS.items():
        thumbs[k] = {"src": f"file://{MEDIA}/episodes/03-state-over-action/publish/thumb-{k}.png", "copy": v["copy"]}
    D = {
        "titles": TITLES, "recommended": 1, "chapters": chapters, "description": desc,
        "desc_parts": {"head": HEAD, "bullets": [[b[0], b[1]] for b in BULLETS],
                       "sources_zh": "出处：Dan Shipper 在 Every 的指南《Agent-native Architectures》；Builder.io 上 Vishwas Gopinath 的文章《Agent-Native: The Next Architecture for Software》（来源记录没有完整链接，只写名字和标题）。",
                       "notes_zh": "说明：团队的经历是转述，没有公布评分和对比；60/70/90 是常见情境不是具名测试；编辑器画面、moveClip、1440、调色脚本都是本片做的示意。",
                       "subscribe_zh": "订阅引导：固定段落。"},
        "hashtags": HASHTAGS, "hashtags_zh": HASHTAGS_ZH, "tags": TAGS, "tags_yt": yt_tag_len(TAGS), "shorts": [],
        "kw": {"rows": [dict(zip(["kw", "zh", "role", "suggest", "top", "why"], r)) for r in KW], "meta": {"date": "2026-12-09"}},
        "main": MAIN_KW, "upload": [list(u) for u in UPLOAD], "thumbs": thumbs,
        "film": f"file://{MEDIA}/episodes/03-state-over-action/film/{args.film}", "srt": srt,
        "avatar": old["avatar"], "duration": duration, "pinned": PINNED,
    }
    html = tpl[: tpl.index("const D = ")] + "const D = " + json.dumps(D, ensure_ascii=False) + ";\n" + tpl[tpl.index("\nconst $ = ") + 1:]
    dur = f"{int(duration) // 60}:{int(duration) % 60:02d}"
    subs = [
        ("<title>第一期发布包预览</title>", "<title>第三期发布包预览</title>"),
        ("<h1>第一期《Page Three》发布包预览</h1>", "<h1>第三期《State over Action》发布包预览</h1>"),
        ('<div class="box"><b>主编 2026-12-06 已确认：三套全上 YouTube「测试和比较」（Test &amp; compare）</b>，第 1 套作默认。上传步骤见第 6 块「上传设置清单」。</div>',
         '<div class="box"><b>待主编确认（确认点 2，和成片一起看）：默认三套全上 YouTube「测试和比较」（Test &amp; compare）</b>，第 1 套作默认。确认方式见页面最后。</div>'),
        ("<h2>2. 文字材料</h2>",
         '<h2>2. 真实搜索结果对比</h2>\n<p>「agent native」真实搜索结果页，第 2 条换成本期。同一主题的三张截自同一次打开的结果页，前后竞品相同。</p>\n'
         '<h3>浅色</h3><div class="serp3">' + "".join(f'<img src="work/serp/{k}-light.png" alt="{k} 浅色">' for k in "abc") + '</div>\n'
         '<h3>深色</h3><div class="serp3">' + "".join(f'<img src="work/serp/{k}-dark.png" alt="{k} 深色">' for k in "abc") + '</div>\n\n<h2>3. 文字材料</h2>'),
        ("<h2>3. 播放器</h2>", "<h2>4. 播放器</h2>"),
        ("<h3>Shorts 候选（点一下只播这一段）</h3>\n<div class=\"chips\" id=\"shortChips\"></div>\n", ""),
        ("<h2>4. 关键词包</h2>", "<h2>5. 关键词包</h2>"),
        ("<h2>5. 上传设置清单</h2>", "<h2>6. 上传设置清单</h2>"),
        ('<p>按发布包第 9 节的顺序。<span class="pending" style="padding:0 4px">黄底标“已确认”</span>的 12 项原为“待主编确认”，主编 2026-12-06 照表确认。</p>',
         "<p>按发布包第 9 节的顺序。各项照频道档案「上传设置」（主编 2026-12-06 起逐项确认过），本期没有新的待确认项。</p>"),
        ("<h2>6. 主编的确认</h2>\n<div class=\"box\"><p>2026-12-06：三套缩略图和标题都留，全上 YouTube「测试和比较」；A 配标题 1、B 配标题 2、C 配标题 3，A + 标题 1 排第一作默认。上传设置原“待主编确认”的 12 项全部照表确认（主编原话说 13 项，表里实际是 12 行）。</p></div>",
         "<h2>7. 确认方式</h2>\n<div class=\"box\"><p>默认三套全上「测试和比较」：A 配标题 1（默认）、B 配标题 2、C 配标题 3。在审片工作台给成片结论时一起写，例如“三套都上”，或“去掉 C 套，B 套排第一，描述第二条要点改成……”。新建一条标注，开头写「发布包：」。</p></div>"),
        ('<span class="dur">10:37</span>', f'<span class="dur">{dur}</span>'),
        (".serp img{", ".serp3{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.serp3 img{width:100%;border:1px solid var(--line);border-radius:6px}\n@media (max-width:760px){.serp3{grid-template-columns:1fr}}\n.serp img{"),
        ("zh:'中文释义：开头两行说“怎样对 AI 更有野心，先从比‘填模板’更好的问题开始；本片讲解 Felix Rieseberg 的文章，给出把更大的活交给 AI 的四个角度”。要点：'",
         "zh:'中文释义：开头两行说“Agent native 应用也可能输给 Claude Code：同一个模型、同一个任务，输在一个缺了的功能上；这里讲清楚背后的 AI Agent 架构”。要点：'"),
        ("zh:'主关键词、次关键词、长尾词，加三个常见拼错（felix riesberg、felix reiseberg、how to be more ambitous with ai）。'",
         "zh:'主关键词、次关键词、长尾词，加两个常见拼错（agent nativ、claud code）。'"),
        ("D.shorts.forEach(s => blocks.push({h:`Shorts 候选 ${s.id} 建议标题`, text:s.title, zh:s.zh}));",
         "blocks.push({h:'置顶评论（公开后用频道账号发并置顶）', text:D.pinned, zh:'问题：再加一个动作，还是让 Agent 自己写？评论区告诉我。下一条：一位开发者怎样一个月合并 2,500 个 AI PR。'});"),
        ("$('#filmInfo').textContent = `成片 v8，", "$('#filmInfo').textContent = `成片 " + args.film + "，"),
        ("请用右上角“选择本机文件”选 01-page-three-full-p01-p42-v8.mp4。", f"请用右上角“选择本机文件”选 {args.film}。"),
        ("$('#shortChips').innerHTML", "if(0)$('#shortChips').innerHTML"),
        ("document.querySelectorAll('#shortChips button')", "if(0)document.querySelectorAll('#shortChips button')"),
        ("`页面数据：标题 ${D.titles.length} 个、缩略图 ${keys.length} 张、章节 ${D.chapters.length} 章、Shorts ${D.shorts.length} 段。`",
         "`页面数据：标题 ${D.titles.length} 个、缩略图 ${keys.length} 张、章节 ${D.chapters.length} 章。本条没有 Shorts（快轨第一阶段不做）。`"),
        ("return `<div class=\"box\"><b>第 ${i+1} 套${i===0?'<span class=\"rec\">默认</span>':'（测试和比较）'}</b>",
         "return `<div class=\"box\"><b>第 ${i+1} 套${i===0?'<span class=\"rec\">默认</span>':'（测试和比较）'}（待确认）</b>"),
    ]
    for a, b in subs:
        assert a in html, a[:80]
        html = html.replace(a, b)
    for left in ["Felix", "Page Three", "01-page-three"]:
        assert left not in html.replace(old["avatar"], ""), left
    (EP / "publish/preview.html").write_text(html)
    (EP / "publish/description.txt").write_text(desc + "\n")
    print("\n".join(report))
    print("写出 publish/preview.html、publish/description.txt")


if __name__ == "__main__":
    main()
