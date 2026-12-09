"""第六期发布包：材料的唯一来源。写出 publish/preview.html、publish/description.txt，打印各项字符数和核对结果。

    SRC_DIR=<本机选题来源目录> python3 -I scripts/make_publish.py [--film <成片文件名>]

预览页的样式和脚本沿用第一期预览页（channels/raychui/episodes/01-page-three/publish/preview.html），
本脚本只换数据和几处文字；频道头像取第一期页面里已内嵌的 96×96 正式头像。
禁用名单（原片作者信息）只在本机来源目录的《禁用词.txt》里，不进仓库：用 SRC_DIR 指过去。
"""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

EP = Path(__file__).resolve().parents[1]
CH = EP.parents[1]
NAME = "06-claude-writes-codex-reviews"
MEDIA = Path("/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media")
TEMPLATE = CH / "episodes/01-page-three/publish/preview.html"
MAIN_KW = "claude code codex review"

TITLES = [
    {"id": 1, "set": "A", "pattern": "A 数字（结果句：两个 AI 达成一致才算完）",
     "text": "Claude Code + Codex Review Where 2 AIs Must Agree",
     "zh": "Claude Code 加 Codex 审稿：两个 AI 必须达成一致",
     "idea": "把最硬的规则放出来：两个模型要真的同意才算过。和缩略图 A「NO STAMP, NO [EXIT]」互补：标题说两个 AI 要一致，图说没盖章就出不去。",
     "thumb": "a"},
    {"id": 2, "set": "B", "pattern": "B 工具名（L1 讲清楚句）",
     "text": "Claude Code + Codex Review With a Stop Hook, Explained",
     "zh": "用 Stop Hook 让 Claude Code 和 Codex 互审，讲清楚",
     "idea": "点名三个工具（Claude Code、Codex、Stop Hook），承诺讲清楚。缩略图 B「WHO SAYS [DONE]?」问出 Stop Hook 回答的那个问题，标题不重复。",
     "thumb": "b"},
    {"id": 3, "set": "C", "pattern": "C 反差（自动循环 vs 人肉复制两个聊天窗）",
     "text": "Claude Code + Codex Review Beats Copy-Pasting 2 Chats",
     "zh": "Claude Code 和 Codex 自动互审，胜过在两个聊天窗之间复制粘贴",
     "idea": "旧做法和新做法对着放：人在两个窗口之间搬意见 vs 两个模型自己来回。缩略图 C「COPY-PASTE [ZERO]」把这个反差画成左右对比。",
     "thumb": "c"},
]

THUMBS = {
    "a": {"copy": ["NO STAMP,", "NO [EXIT]", "没盖章，就出不去"], "layout": "K1 举牌"},
    "b": {"copy": ["WHO SAYS", "[DONE]?", "谁说了算“做完了”？"], "layout": "K2 大物件"},
    "c": {"copy": ["COPY-PASTE [ZERO]", "标签 BY HAND / AUTO LOOP", "复制粘贴归零；手动 / 自动循环"], "layout": "K3 对比"},
}

HEAD = ("Here's a Claude Code + Codex review setup where Claude writes the plan, Codex tears it apart, and Claude isn't allowed "
        "to stop until Codex signs off.\nIt's a cross-model code review loop that runs before any code gets written, explained step by step.")
BULLETS = [
    ("• Why a second model: a model checking its own plan uses the same assumptions that wrote it, so cross-model review catches what self-review misses.",
     "为什么要第二个模型：模型查自己的方案，用的是写方案时的同一套假设；跨模型审查能抓到自查漏掉的", "cross-model review（长尾）"),
    ("• The Claude Code Stop Hook as a gatekeeper: it blocks Claude from ending its turn until the approved marker sits at the end of the plan file.",
     "把 Claude Code 的 Stop Hook 当门卫：方案文件末尾没有通过标记，就不让 Claude 结束这一轮", "claude code stop hook（长尾）；claude code hooks（次）"),
    ("• The Codex code review skill: Claude sends the plan to Codex from the command line, read-only, and the two go back and forth until they agree.",
     "Codex 审稿技能：Claude 从命令行把方案发给 Codex（只读），两边来回直到达成一致", "codex code review（次）"),
    ("• Why one Codex conversation matters: round one finds the main problems, round two checks the fixes, and a 3-round cap made things worse.",
     "为什么要同一个 Codex 对话：第一轮抓主要问题，第二轮验收修改；3 轮上限反而坏事", "ai code review workflow（长尾）"),
    ("• From review trick to harness: an AI code review workflow that replaces copy-pasting feedback between two chat windows.",
     "从审稿技巧到 harness：一套替代在两个聊天窗之间复制粘贴意见的 AI 代码审查流程", "claude code code review（次）"),
]
WATCH = ("Watch next\n"
         "• How one builder merged 2,500 AI PRs in a month: https://youtu.be/VF3tXDc4A1s\n"
         "• Why your Codex briefs shouldn't look like ChatGPT prompts: https://youtu.be/thaRy7NHyN8\n"
         "• More breakdowns like this in the \"Claude Code & Codex Tips\" playlist: https://www.youtube.com/playlist?list=PLWlAJQfJHHRQ\n\n"
         "New here? Subscribe for one AI coding tool explained in plain English every week: "
         "https://www.youtube.com/channel/UCcOq1sHODAc4UTiGGc8_5hw?sub_confirmation=1")
SOURCES = ("Sources\n"
           "• The setup is retold from one developer's own account of their Claude Code + Codex workflow.")
NOTES = ("Notes\n"
         "The review setup, the five-step loop, the two-round pattern, the removed 3-round cap, the roughly 80% estimate, and the Plan B review with ten errors "
         "are retold from that developer's account; no side-by-side test was run. The checkout overselling plan is a hypothetical. "
         "The chat windows, plan files, marker line, and review lists on screen are illustrations made for this video, not recordings of real sessions. "
         "Models and tools change over time.")
SUBSCRIBE = ("If you enjoyed this video, please like, share, save, and subscribe. "
             "If there's something you'd like me to cover, leave it in the comments.")
HASHTAGS = ["#ClaudeCodeCodexReview", "#ClaudeCode", "#AICodeReview", "#Codex"]
HASHTAGS_ZH = ["主关键词 claude code codex review", "本期工具 Claude Code", "大类话题「AI 代码审查」", "本期工具 Codex"]

# 章节：第一个短段的句首时间（成片 data-final/words.json），见 发布包.md 第 5.2 节
CHAPTERS = [
    ("P01", "Claude Writes, Codex Reviews", "Claude 写方案，Codex 审"),
    ("P03", "Why a Second Model Catches More", "为什么第二个模型能抓到更多"),
    ("P08", "The Human Copy-Paste Bridge", "人肉复制粘贴的桥"),
    ("P13", "Author, Reviewer, Gatekeeper", "作者、审稿人、门卫"),
    ("P17", "How the Claude Code Stop Hook Decides", "Claude Code 的 Stop Hook 怎么判断"),
    ("P21", "The Codex Code Review Loop in 5 Steps", "五步讲完 Codex 审稿循环"),
    ("P25", "Round Two Is the Check, Not a Round Cap", "第二轮是验收，不是轮数上限"),
    ("P30", "What a Second Model Actually Catches", "第二个模型实际能抓到什么"),
    ("P33", "Build a Harness, Not Just a Review", "搭一个 harness，不只是一次审查"),
]

TAGS = ["claude code codex review", "claude code code review", "codex code review", "claude code codex",
        "claude code hooks", "claude code stop hook", "claude code codex workflow", "claude code codex together",
        "cross model code review", "ai code review workflow", "ai code review", "codex code review skills",
        "claude code code review skill", "claude code hooks tutorial", "claude code", "codex", "claud code", "claude code codx"]

PINNED = ("Claude or Codex in your reviewer seat? Tell me below.\n"
          "Next: How one builder merged 2,500 AI PRs in a month → https://youtu.be/VF3tXDc4A1s")

KW = [
    ("claude code codex review", "Claude Code 加 Codex 的审查", "主", "是（种子 “claude code codex” 第 6 条、“codex code review” 第 5 条）",
     "跑过 search：10 条；播放 96–1.4M；最新 11h ago、最老 8mo ago；多是 Claude Code 和 Codex 的对比片（Tech With Tim 211K、Coding Sloth 1.4M），讲互审的只有 AI Coding Daily 5.5K、Mark Kashef 15K、The Hype Kevin 7.6K",
     "就是本期讲的事；前排讲“让两个模型互审”的都是小频道、几千到一万多播放，排得进。选为主关键词"),
    ("claude code code review", "Claude Code 做代码审查", "次", "是（种子 “claude code code review” 第 3 条；第 0 步选题时的主词）",
     "跑过 search：10 条；播放 4K–19M；最新 3d ago、最老 1y ago；官方 Introducing Code Review 435K、REVIEW.md 151K",
     "量大但前排有官方和 15 万以上的片，作次关键词：描述要点第 5 条、标签"),
    ("claude code hooks", "Claude Code 的钩子", "次", "是（种子 “claude code hooks” 第 2 条；还有 tutorial、notification）",
     "跑过 search：10 条；播放 4.7K–425K；最新 5h ago、最老 1y ago；官方 Hooks in Claude Code 425K、IndyDevDan 125K",
     "本期第 4 章讲 Stop Hook；前排强，作次关键词：描述要点第 2 条、标签"),
    ("codex code review", "Codex 代码审查", "次", "是（种子 “codex code review” 第 1 条）", "未跑", "本期的审稿人是 Codex；描述要点第 3 条、标签"),
    ("claude code stop hook", "Claude Code 的 Stop Hook", "长尾", "否（联想只给出 “claude code stop hooking”）", "未跑", "本期核心机制，没人专门搜但值得占住；标题 2、描述要点第 2 条、章节名、标签"),
    ("claude code codex workflow", "Claude Code 加 Codex 的工作流", "长尾", "是（种子 “claude code codex”）", "未跑", "标签"),
    ("claude code codex together", "Claude Code 和 Codex 一起用", "长尾", "是（种子 “claude code codex”）", "未跑", "标签"),
    ("codex code review skills", "Codex 审查技能", "长尾", "是（种子 “codex code review”）", "未跑", "本期的审稿 skill；标签"),
    ("claude code code review skill", "Claude Code 审查技能", "长尾", "是（种子 “claude code code review”）", "未跑", "标签"),
    ("ai code review workflow", "AI 代码审查流程", "长尾", "是（种子 “ai code review”）", "未跑", "描述要点第 4、5 条；标签"),
    ("cross model code review", "跨模型代码审查", "长尾", "否（本期内容里的说法）", "未跑", "本期核心说法；描述要点第 1 条（cross-model review）、标签"),
    ("claude code hooks tutorial", "Claude Code 钩子教程", "长尾", "是（种子 “claude code hooks”）", "未跑", "只进标签"),
    ("claude code vs codex", "Claude Code 对 Codex", "不选", "是（主关键词搜索前排多是这类对比）", "未跑", "本期不比两个工具谁强，选了会文不对题"),
]

UPLOAD = [
    ("标题", "第 1 套：Claude Code + Codex Review Where 2 AIs Must Agree（《发布包.md》第 4 节标题 1）", "本期第 4 节；频道档案「交付形态」", False),
    ("缩略图", "第 1 套：大文件库 episodes/06-claude-writes-codex-reviews/publish/thumb-a.png（NO STAMP, / NO [EXIT]）", "本期第 7 节；publish/media.sha256", False),
    ("测试和比较（Test & compare）", "另外两套：缩略图 B 配标题 2，缩略图 C 配标题 3。第 13 步第 7 节在 Studio 里设置；结果出来由主编看", "频道档案「交付形态」", False),
    ("描述", "《发布包.md》第 5.1 节全文（含转化部分、章节、出处、说明、订阅引导、话题标签）", "本期第 5.1 节；频道档案「描述」", False),
    ("播放列表", "Claude Code & Codex Tips（PLWlAJQfJHHRQ）：讲 Claude Code 和 Codex 的具体用法和设置", "频道档案「上传设置」播放列表归属规则；主编派单指定", False),
    ("受众", "不是专为儿童打造", "频道档案「上传设置」", False),
    ("年龄限制", "无", "频道档案「上传设置」", False),
    ("付费宣传", "无", "频道档案「上传设置」", False),
    ("AI 合成内容披露", "否（旁白是频道主本人授权的克隆声音，画面是手绘动画；本期没有逼真的合成人像或他人声音）", "频道档案「上传设置」", False),
    ("标签", "《发布包.md》第 5.3 节", "本期第 5.3 节", False),
    ("视频语言、标题和描述的语言", "英语", "频道档案「上传设置」", False),
    ("字幕", "publish/06-claude-writes-codex-reviews.en.srt，英语（en），默认不显示", "本期第 5.4 节", False),
    ("许可与嵌入", "标准 YouTube 许可，允许嵌入", "频道档案「上传设置」", False),
    ("分类", "科学和技术（28）", "频道档案「上传设置」", False),
    ("评论", "开启", "频道档案「上传设置」", False),
    ("置顶评论", PINNED.replace("\n", " ／ "), "频道档案「上传设置」置顶评论模板；问题取自 P38", False),
    ("片尾画面元素", "推荐视频 VF3tXDc4A1s（pstack: How Lauren Tan Merged 2,500 AI PRs in a Month，讲让 AI 自证再合并，和本期的审查主题最近，频道里表现最好的相关视频之一）左上 (40, 24)，倒数 8.0 秒到结束；订阅头像右下，倒数 8.5 秒到结束（方案 B1）", "频道档案「上传设置」片尾画面元素", False),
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
    ap.add_argument("--film", default="ep06-v1.mp4")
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
    srt = (EP / f"publish/{NAME}.en.srt").read_text()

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
    src = os.environ.get("SRC_DIR")
    banned = [l.strip() for l in (Path(src) / "禁用词.txt").read_text().replace("|", "\n").splitlines() if l.strip()] if src else []
    report.append(f"禁用名单：{len(banned)} 条（{'读自 SRC_DIR' if src else '没设 SRC_DIR，未查'}）")
    blob = desc + json.dumps(TITLES) + " ".join(TAGS) + srt + PINNED
    report.append(f"禁用名单命中：{len([b for b in banned if b.lower() in blob.lower()])} 条")

    tpl = TEMPLATE.read_text()
    old = json.loads(re.search(r"const D = (\{.*?\});\n", tpl, re.S).group(1))
    thumbs = {}
    for k, v in THUMBS.items():
        thumbs[k] = {"src": f"file://{MEDIA}/episodes/{NAME}/publish/thumb-{k}.png", "copy": v["copy"]}
    D = {
        "titles": TITLES, "recommended": 1, "chapters": chapters, "description": desc,
        "desc_parts": {"head": HEAD, "bullets": [[b[0], b[1]] for b in BULLETS],
                       "sources_zh": "出处：转述一位开发者自己讲的 Claude Code 加 Codex 工作流（按署名规则不写原片作者、标题和链接）。",
                       "notes_zh": "说明：审查做法、五步循环、两轮收敛、去掉 3 轮上限、约 80%、Plan B 的 10 处错误都是转述，没做对比测试；结账超卖是假设；屏上的聊天窗、方案文件、标记行、审查清单都是示意。",
                       "subscribe_zh": "订阅引导：固定段落。"},
        "hashtags": HASHTAGS, "hashtags_zh": HASHTAGS_ZH, "tags": TAGS, "tags_yt": yt_tag_len(TAGS), "shorts": [],
        "kw": {"rows": [dict(zip(["kw", "zh", "role", "suggest", "top", "why"], r)) for r in KW], "meta": {"date": "2026-12-09"}},
        "main": MAIN_KW, "upload": [list(u) for u in UPLOAD], "thumbs": thumbs,
        "film": f"file://{MEDIA}/episodes/{NAME}/film/{args.film}", "srt": srt,
        "avatar": old["avatar"], "duration": duration, "pinned": PINNED,
    }
    html = tpl[: tpl.index("const D = ")] + "const D = " + json.dumps(D, ensure_ascii=False) + ";\n" + tpl[tpl.index("\nconst $ = ") + 1:]
    dur = f"{int(duration) // 60}:{int(duration) % 60:02d}"
    subs = [
        ("<title>第一期发布包预览</title>", "<title>第六期发布包预览</title>"),
        ("<h1>第一期《Page Three》发布包预览</h1>", "<h1>第六期《Claude Writes, Codex Reviews》发布包预览</h1>"),
        ('<div class="box"><b>主编 2026-12-06 已确认：三套全上 YouTube「测试和比较」（Test &amp; compare）</b>，第 1 套作默认。上传步骤见第 6 块「上传设置清单」。</div>',
         '<div class="box"><b>待主编确认（确认点 2，和成片一起看）：默认三套全上 YouTube「测试和比较」（Test &amp; compare）</b>，第 1 套作默认。确认方式见页面最后。</div>'),
        ("<h2>2. 文字材料</h2>",
         '<h2>2. 真实搜索结果对比</h2>\n<p>「claude code codex review」真实搜索结果页，第 2 条换成本期。同一主题的三张截自同一次打开的结果页，前后竞品相同。</p>\n'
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
         "zh:'中文释义：开头两行说“一套 Claude Code 加 Codex 的审查做法：Claude 写方案、Codex 挑错，Codex 不点头 Claude 就不许停；这是写代码之前跑的跨模型审查循环，一步步讲清楚”。要点：'"),
        ("zh:'主关键词、次关键词、长尾词，加三个常见拼错（felix riesberg、felix reiseberg、how to be more ambitous with ai）。'",
         "zh:'主关键词、次关键词、长尾词，加两个常见拼错（claud code、claude code codx）。'"),
        ("D.shorts.forEach(s => blocks.push({h:`Shorts 候选 ${s.id} 建议标题`, text:s.title, zh:s.zh}));",
         "blocks.push({h:'置顶评论（公开后用频道账号发并置顶）', text:D.pinned, zh:'问题：你的审稿席给 Claude 还是 Codex？评论区告诉我。下一条：一位开发者怎样一个月合并 2,500 个 AI PR。'});"),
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
