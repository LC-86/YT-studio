"""第七期发布包：材料的唯一来源。写出 publish/preview.html，打印各项字符数和核对结果。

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
MAIN_KW = "claude code hooks"
EPN = "07-hooks"

TITLES = [
    {"id": 1, "set": "A", "pattern": "L2 教程承诺句的变体（搜索词打头 + 数字承诺）",
     "text": "Claude Code Hooks Built by Telling Claude 2 Things",
     "zh": "Claude Code 的 hook，只要告诉 Claude 两件事就能建好",
     "idea": "把最具体的承诺放出来：不用写 JSON，说清「何时」和「做什么」两件事（0:14 口播 “telling Claude two things”）。缩略图 A「SAY [2] THINGS」把两件事画成闹钟卡 + 终端卡，拼出第三张红卡上的铁钩：标题说办法，图把办法画成算式。",
     "thumb": "a"},
    {"id": 2, "set": "B", "pattern": "L1 讲清楚句（A vs B 点名）",
     "text": "Claude Code Hooks vs CLAUDE.md, Clearly Explained",
     "zh": "Claude Code 的 hook 和 CLAUDE.md，讲清楚",
     "idea": "点名两样东西，承诺讲清楚，接住「claude md」一类搜索。缩略图 B「AI GETS / [NO] VOTE」给出讲清楚的那句结论（P06 “The model doesn't get a vote”）：铁钩把终端提起来，执行的是软件，不是模型。",
     "thumb": "b"},
    {"id": 3, "set": "C", "pattern": "C 反差（只要两件事 vs 被忽略）",
     "text": "Claude Code Hooks Need 2 Things. CLAUDE.md Gets Ignored",
     "zh": "Claude Code 的 hook 只要两件事；CLAUDE.md 会被忽略",
     "idea": "两样东西对着放：写进 CLAUDE.md 的便签会被忽略（0:06 “notes get ignored”），hook 说清两件事就每次执行（0:14）。缩略图 C「MAYBE vs [ALWAYS]」把反差画成被红叉划掉的黄便签对铁钩：标题讲道理，图给结论。",
     "thumb": "c"},
]

THUMBS = {
    "a": {"copy": ["SAY [2] THINGS", "卡下标签 WHEN / WHAT / HOOK", "说两件事（何时 / 做什么 / 得到钩子）"], "layout": "K4 一排"},
    "b": {"copy": ["AI GETS", "[NO] VOTE", "AI 没有投票权（执行的是软件）"], "layout": "K2 大物件"},
    "c": {"copy": ["MAYBE vs [ALWAYS]", "标签 CLAUDE.MD / HOOK", "可能 vs 每次；便签 / 钩子"], "layout": "K3 对比"},
}

HEAD = ("Claude Code hooks are how you make a rule actually happen every time, instead of hoping Claude remembers a line in CLAUDE.md.\n"
        "This Claude Code hooks tutorial shows how to build one just by telling Claude two things: when it should fire and what it should do.")
BULLETS = [
    ("• CLAUDE.md vs hooks: why a rule in CLAUDE.md is a sticky note the model may skip, while a hook works like an automatic door that opens every time.",
     "CLAUDE.md 和 hook：为什么写进 CLAUDE.md 的规则像便签、模型可能跳过，而 hook 像自动门，每次都开", "claude md vs hooks（次）"),
    ("• How Claude Code hooks work: every hook answers three questions, with an event for when, a matcher for which actions, and a handler for what runs.",
     "hook 怎么运作：每个 hook 回答三个问题，事件管何时、匹配器管哪些动作、处理器管执行什么", "how claude code hooks work（长尾）"),
    ("• A PreToolUse hook that stops a secrets file: one plain-English request builds a guard that blocks a commit with a .env file or an API key.",
     "一个拦密钥文件的 PreToolUse hook：一段白话请求就建出门卫，拦下带 .env 文件或 API key 的提交", "pretooluse hook（长尾）"),
    ("• A Claude stop hook that checks writing style, where the script only takes attendance and an agent does the judging.",
     "一个检查文风的 Stop hook：脚本只负责点名，评判交给另一个 Agent", "claude stop hooks（长尾）"),
    ("• Codex hooks: what carries over from Claude Code, what doesn't (as of August 2026), and why you should ask Codex to rebuild the hook instead of copying the config.",
     "Codex 的 hook：从 Claude Code 搬过去哪些能用、哪些不能用（2026 年 8 月时），为什么要让 Codex 自己重建而不是复制配置", "codex hooks（次）"),
]
WATCH = ("Watch next\n"
         "• Every Claude Code term on one plain-English map: https://youtu.be/C_u0Q-n52lk\n"
         "• Why your /init CLAUDE.md draft is too complete: https://youtu.be/kyUZAskMdPA\n"
         "• More breakdowns like this in the \"Claude Code & Codex Tips\" playlist: https://www.youtube.com/playlist?list=PLWlAJQfJHHRQ\n\n"
         "New here? Subscribe for one AI coding tool explained in plain English every week: "
         "https://www.youtube.com/channel/UCcOq1sHODAc4UTiGGc8_5hw?sub_confirmation=1")
SOURCES = ("Sources\n"
           "• The counts of hook events and handler types for Claude Code and Codex are as of August 2026. Both tools change often, so check the current docs.")
NOTES = ("Notes\n"
         "The secret-guard and writing-style hooks are retold from one walkthrough; the requests, the blocked commit, and the two review rounds are described, not re-run for this video. "
         "The terminal screens, settings files, request windows, blog page, and checklists are illustrations made for this video (marked Illustration on screen), not recordings of real software.")
SUBSCRIBE = ("If you enjoyed this video, please like, share, save, and subscribe. "
             "If there's something you'd like me to cover, leave it in the comments.")
HASHTAGS = ["#ClaudeCodeHooks", "#ClaudeCode", "#AICoding", "#CodexHooks"]
HASHTAGS_ZH = ["主关键词 claude code hooks", "本期工具 Claude Code", "大类话题「AI 写代码」", "次关键词 codex hooks"]

CHAPTERS = [
    ("P01", "Why Claude Code Skips a CLAUDE.md Rule", "为什么 Claude Code 会跳过 CLAUDE.md 里的规则"),
    ("P03", "CLAUDE.md vs Hooks: A Note vs a Door", "CLAUDE.md 和 hook：便签和自动门"),
    ("P08", "When to Use a Hook Instead", "什么时候该用 hook"),
    ("P10", "How Hooks Work: Event, Matcher, Handler", "hook 怎么运作：事件、匹配器、处理器"),
    ("P15", "4 Hook Events on One Timeline", "一条时间线上的 4 个事件"),
    ("P20", "Build a Secret-Guard Hook by Asking", "用一段请求建一个拦密钥的 hook"),
    ("P27", "A Stop Hook That Checks Writing Style", "一个检查文风的 Stop hook"),
    ("P34", "Keep Hooks Narrow and Know When to Stop", "范围要窄，还要知道何时停"),
    ("P38", "Codex Hooks: What Carries Over", "Codex 的 hook：哪些能搬过去"),
    ("P42", "Your First Claude Code Hook", "你的第一个 Claude Code hook"),
]

TAGS = ["claude code hooks", "claude hooks", "claude code hooks tutorial", "how to use claude code hooks", "how claude hooks work",
        "claude code hooks explained", "claude stop hooks", "pretooluse hook", "claude md", "claude md vs hooks",
        "claude md file explained", "claude code", "claude code tips", "codex hooks", "codex hooks explained", "codex cli hooks",
        "claude hooks and skills", "ai coding", "claude code hoks", "claud code hooks"]

PINNED = ("Tests, keys, risky git, or AI tone: which reminder would you hand to a hook first? Tell me below.\n"
          "Next: Every Claude Code term on one plain-English map → https://youtu.be/C_u0Q-n52lk")

KW = [
    ("claude code hooks", "Claude Code 的 hook", "主", "是（种子 “claude code hooks” 第 2 条；还有 tutorial、notification、and subagents、skills）",
     "跑过 search：10 条；播放 55–425K；最新 1mo ago、最老 1y ago；频道：Claude 官方 425K、IndyDevDan 125K、Better Stack 47K、Burke Holland 40K、Agentic Lab 38K、TechWhistle 16K、Greg Baugues 16K、Web Dev Cody 11K、Adam Goodyer 5.6K、AgentCodeAcademy 111",
     "本期主题；前排一半是一年前的老视频，第 10 条只有 111 播放的小频道也排得进，“tutorial” 结果里还有 55 播放的。没有一条用“便签和自动门”讲为什么要用 hook。选为主关键词"),
    ("claude code hooks tutorial", "Claude Code hook 教程", "次", "是（种子 “claude code hooks” 第 3 条）",
     "跑过 search：10 条；和主关键词前 10 基本相同，另有 Atlas Academy 55 播放（1mo ago）",
     "描述第 2 行原样写进；标签"),
    ("claude md vs hooks", "CLAUDE.md 和 hook 的区别", "次", "部分（“claude md” 联想有 file explained、tutorial、vs agents md）",
     "相关词 “claude md file explained” 跑过 search：播放 122–3.8M，Claude 官方 645K、AI School 101 587K 等，前排强",
     "标题 2、3 点名 CLAUDE.md 接这一类搜索；描述要点 1；标签"),
    ("codex hooks", "Codex 的 hook", "次", "是（种子 “codex hooks” 第 1 条；还有 explained、cli hooks）", "未跑",
     "第 8 章讲 Codex；描述要点 5、话题标签；标签"),
    ("how to use claude code hooks", "怎么用 Claude Code 的 hook", "长尾", "是（种子 “claude code hooks”）", "未跑", "标签"),
    ("how claude hooks work", "Claude hook 怎么运作", "长尾", "是（种子 “claude hooks”）", "未跑", "描述要点 2（How Claude Code hooks work）；标签"),
    ("claude stop hooks", "Claude 的 Stop hook", "长尾", "是（种子 “claude hooks”）", "未跑", "第 6 章；描述要点 4；标签"),
    ("pretooluse hook", "PreToolUse hook", "长尾", "是（种子本身，只 1 条）", "未跑", "第 5 章的拦密钥 hook；描述要点 3；标签"),
    ("claude md file explained", "CLAUDE.md 文件讲解", "长尾", "是（种子 “claude md”）", "跑过 search（见上）", "前排强，只进标签"),
    ("codex hooks explained", "Codex hook 讲解", "长尾", "是（种子 “codex hooks”）", "未跑", "标签"),
    ("claude hooks and skills", "Claude 的 hook 和 skill", "长尾", "是（种子 “claude hooks”）", "未跑", "第 6 章 hook 调用 humanizer skill；只进标签"),
    ("claude code hooks notification", "Claude Code 通知 hook", "不选", "是（种子第 1 条）", "未跑", "本期不讲通知类 hook，选了文不对题"),
]

UPLOAD = [
    ("标题", "第 1 套：Claude Code Hooks Built by Telling Claude 2 Things（《发布包.md》第 4 节标题 1）", "本期第 4 节；频道档案「交付形态」", False),
    ("缩略图", "第 1 套：大文件库 episodes/07-hooks/publish/thumb-a.png（TEST RULE / [SKIPPED]）", "本期第 7 节；publish/media.sha256", False),
    ("测试和比较（Test & compare）", "另外两套：缩略图 B 配标题 2，缩略图 C 配标题 3。第 13 步第 7 节在 Studio 里设置；结果出来由主编看", "频道档案「交付形态」", False),
    ("描述", "《发布包.md》第 5.1 节全文（含转化部分、章节、出处、说明、订阅引导、话题标签）", "本期第 5.1 节；频道档案「描述」", False),
    ("播放列表", "Claude Code & Codex Tips（PLWlAJQfJHHRQ）：讲具体工具（Claude Code、Codex）的用法和设置", "频道档案「上传设置」播放列表归属规则；主编派活时指定", False),
    ("受众", "不是专为儿童打造", "频道档案「上传设置」", False),
    ("年龄限制", "无", "频道档案「上传设置」", False),
    ("付费宣传", "无", "频道档案「上传设置」", False),
    ("AI 合成内容披露", "否（旁白是频道主本人授权的克隆声音，画面是手绘动画；本期没有逼真的合成人像或他人声音）", "频道档案「上传设置」", False),
    ("标签", "《发布包.md》第 5.3 节", "本期第 5.3 节", False),
    ("视频语言、标题和描述的语言", "英语", "频道档案「上传设置」", False),
    ("字幕", "publish/07-hooks.en.srt，英语（en），默认不显示", "本期第 5.4 节", False),
    ("许可与嵌入", "标准 YouTube 许可，允许嵌入", "频道档案「上传设置」", False),
    ("分类", "科学和技术（28）", "频道档案「上传设置」", False),
    ("评论", "开启", "频道档案「上传设置」", False),
    ("置顶评论", PINNED.replace("\n", " ／ "), "频道档案「上传设置」置顶评论模板；问题取自 P43", False),
    ("片尾画面元素", "推荐视频 C_u0Q-n52lk（Claude Code Concepts: A Plain-English Map for Non-Coders，就是 P07 提到的术语地图）左上 (40, 24)，倒数 8.0 秒到结束；订阅头像右下，倒数 8.5 秒到结束（方案 B1）", "频道档案「上传设置」片尾画面元素", False),
    ("可见性", "私享 + 定时公开。建议北京时间 2026-12-12（周六）03:00，即 UTC 2026-12-11T19:00:00Z：最早一个当天没有长视频的 03:00 空档（2026-12-11 15:44 北京时间用 YouTube Data API 只读查 Ray Chui 频道 @raychuiai 全部上传：没有已排期的私享视频；最近一条长视频 12-08 03:00；12-11 03:00 是一条 Short；12-12 当天没有任何视频）。主编确认晚于 12-12 02:15 就顺延到 12-13 03:00（上传工具要求定时至少晚 45 分钟）", "频道档案「上传设置」可见性；publish/schedule-check.json", True),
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
    w = json.loads((EP / "data-v4/words.json").read_text())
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
    ap.add_argument("--film", default="07-hooks-full-v5.mp4")
    args = ap.parse_args()
    route = json.loads((EP / "data-v4/route.json").read_text())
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
    srt = (EP / f"publish/{EPN}.en.srt").read_text()

    # 核对
    report = []
    for t in TITLES:
        t["len"] = len(t["text"])
        t["kw_end"] = t["text"].lower().find(MAIN_KW) + len(MAIN_KW)
        report.append(f"标题 {t['id']}：{t['len']} 字符，主关键词结束于第 {t['kw_end']} 个字符")
    report.append(f"描述 {len(desc)} 字符；含 < 或 >：{'<' in desc or '>' in desc}")
    report.append(f"章节：{len(chapters)} 章，最短 {min(c['len_rounded'] for c in chapters)} 秒，平均 {duration / len(chapters):.1f} 秒")
    for c in chapters:
        report.append(f"  {c['stamp']} {c['name']}（{len(c['name'])} 字符，{c['len_rounded']} 秒）")
    report.append(f"标签 {len(TAGS)} 个：逗号分隔原文 {len(', '.join(TAGS))} 字符，按 YouTube 计 {yt_tag_len(TAGS)} / 500")
    banned = ["Gary", "gary", "rLNGSDYkK-w", "GaryChen", "Patreon", "patreon"]
    blob = desc + json.dumps(TITLES) + " ".join(TAGS) + srt + PINNED
    report.append(f"禁用名单命中：{[b for b in banned if b in blob]}")

    tpl = TEMPLATE.read_text()
    old = json.loads(re.search(r"const D = (\{.*?\});\n", tpl, re.S).group(1))
    thumbs = {}
    for k, v in THUMBS.items():
        thumbs[k] = {"src": f"file://{MEDIA}/episodes/{EPN}/publish/thumb-{k}.png", "copy": v["copy"]}
    D = {
        "titles": TITLES, "recommended": 1, "chapters": chapters, "description": desc,
        "desc_parts": {"head": HEAD, "bullets": [[b[0], b[1]] for b in BULLETS],
                       "sources_zh": "出处：事件和处理器的数量是 2026 年 8 月时的说法；两个工具变化快，以当前文档为准。本期没有要署名的第三方作者或文章，不放链接；按主编要求不写原片作者和原片出处。",
                       "notes_zh": "说明：拦密钥和查文风两个 hook 是转述一份讲解，请求、被拦的提交、两轮审查都是转述，本片没有重做；终端画面、设置文件、请求窗口、博客页、清单都是本片做的示意（屏上标 Illustration），不是真实软件录屏。",
                       "subscribe_zh": "订阅引导：固定段落。"},
        "hashtags": HASHTAGS, "hashtags_zh": HASHTAGS_ZH, "tags": TAGS, "tags_yt": yt_tag_len(TAGS), "shorts": [],
        "kw": {"rows": [dict(zip(["kw", "zh", "role", "suggest", "top", "why"], r)) for r in KW], "meta": {"date": "2026-12-09"}},
        "main": MAIN_KW, "upload": [list(u) for u in UPLOAD], "thumbs": thumbs,
        "film": f"file://{MEDIA}/episodes/{EPN}/film/{args.film}", "srt": srt,
        "avatar": old["avatar"], "duration": duration, "pinned": PINNED,
    }
    html = tpl[: tpl.index("const D = ")] + "const D = " + json.dumps(D, ensure_ascii=False) + ";\n" + tpl[tpl.index("\nconst $ = ") + 1:]
    dur = f"{int(duration) // 60}:{int(duration) % 60:02d}"
    subs = [
        ("<title>第一期发布包预览</title>", "<title>第七期发布包预览</title>"),
        ("<h1>第一期《Page Three》发布包预览</h1>", "<h1>第七期《Hooks》发布包预览</h1>"),
        ('<div class="box"><b>主编 2026-12-06 已确认：三套全上 YouTube「测试和比较」（Test &amp; compare）</b>，第 1 套作默认。上传步骤见第 6 块「上传设置清单」。</div>',
         '<div class="box"><b>成片 v5（reg-138-6a63c8223776，10:56）主编已通过。本页待主编确认：默认三套全上 YouTube「测试和比较」（Test &amp; compare）</b>，第 1 套作默认；建议北京时间 <b>2026-12-12（周六）03:00</b> 定时公开（依据见第 6 块「可见性」）。确认前不上传。确认方式见页面最后。</div>'),
        ("<h2>2. 文字材料</h2>",
         '<h2>2. 真实搜索结果对比</h2>\n<p>「claude code hooks」真实搜索结果页，第 2 条换成本期。同一主题的三张截自同一次打开的结果页，前后竞品相同。</p>\n'
         '<h3>浅色</h3><div class="serp3">' + "".join(f'<img src="work/serp/{k}-light.png" alt="{k} 浅色">' for k in "abc") + '</div>\n'
         '<h3>深色</h3><div class="serp3">' + "".join(f'<img src="work/serp/{k}-dark.png" alt="{k} 深色">' for k in "abc") + '</div>\n\n<h2>3. 文字材料</h2>'),
        ("<h2>3. 播放器</h2>", "<h2>4. 播放器</h2>"),
        ("<h3>Shorts 候选（点一下只播这一段）</h3>\n<div class=\"chips\" id=\"shortChips\"></div>\n", ""),
        ("<h2>4. 关键词包</h2>", "<h2>5. 关键词包</h2>"),
        ("<h2>5. 上传设置清单</h2>", "<h2>6. 上传设置清单</h2>"),
        ('<p>按发布包第 9 节的顺序。<span class="pending" style="padding:0 4px">黄底标“已确认”</span>的 12 项原为“待主编确认”，主编 2026-12-06 照表确认。</p>',
         "<p>按发布包第 9 节的顺序。各项照频道档案「上传设置」（主编 2026-12-06 起逐项确认过），本期没有新的待确认项。</p>"),
        ("<h2>6. 主编的确认</h2>\n<div class=\"box\"><p>2026-12-06：三套缩略图和标题都留，全上 YouTube「测试和比较」；A 配标题 1、B 配标题 2、C 配标题 3，A + 标题 1 排第一作默认。上传设置原“待主编确认”的 12 项全部照表确认（主编原话说 13 项，表里实际是 12 行）。</p></div>",
         "<h2>7. 确认方式</h2>\n<div class=\"box\"><p>默认三套全上「测试和比较」：A 配标题 1（默认）、B 配标题 2、C 配标题 3。审片工作台只登记成片，发布包不在那里确认：直接回一句话，例如“三套都上，12-12 03:00 公开”，或“去掉 C 套，B 套排第一，描述第二条要点改成……”。确认后才进第 13 步上传。</p></div>"),
        ('<span class="dur">10:37</span>', f'<span class="dur">{dur}</span>'),
        (".serp img{", ".serp3{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.serp3 img{width:100%;border:1px solid var(--line);border-radius:6px}\n@media (max-width:760px){.serp3{grid-template-columns:1fr}}\n.serp img{"),
        ("zh:'中文释义：开头两行说“怎样对 AI 更有野心，先从比‘填模板’更好的问题开始；本片讲解 Felix Rieseberg 的文章，给出把更大的活交给 AI 的四个角度”。要点：'",
         "zh:'中文释义：开头两行说“Claude Code 的 hook 让规则每次都真的发生，不用指望 Claude 记得 CLAUDE.md 里的一行；这个教程讲怎样只告诉 Claude 两件事（何时触发、做什么）就建出一个”。要点：'"),
        ("zh:'主关键词、次关键词、长尾词，加三个常见拼错（felix riesberg、felix reiseberg、how to be more ambitous with ai）。'",
         "zh:'主关键词、次关键词、长尾词，加两个常见拼错（claude code hoks、claud code hooks）。'"),
        ("D.shorts.forEach(s => blocks.push({h:`Shorts 候选 ${s.id} 建议标题`, text:s.title, zh:s.zh}));",
         "blocks.push({h:'置顶评论（公开后用频道账号发并置顶）', text:D.pinned, zh:'问题：跑测试、拦密钥、危险 git、AI 腔，你先把哪条提醒交给 hook？评论区告诉我。下一条：一张图看懂 Claude Code 的所有术语。'});"),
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
