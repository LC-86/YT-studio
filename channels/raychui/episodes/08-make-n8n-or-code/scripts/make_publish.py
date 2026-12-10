"""第 08 期发布包：材料的唯一来源。写出 publish/preview.html，打印各项字符数和核对结果。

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
MAIN_KW = "n8n vs claude code"
EPNAME = "08-make-n8n-or-code"

TITLES = [
    {"id": 1, "set": "A", "pattern": "A 输赢或数字（结论句：搜索词打头 + 数字 0 + 判断）",
     "text": "n8n vs Claude Code: Starting at 0? Skip n8n and Make",
     "zh": "n8n 和 Claude Code：从 0 开始？跳过 n8n 和 Make",
     "idea": "把本期结论直接放出来：从零开始就跳过 Make 和 n8n。T7：P01 第一句「If you're starting automation from zero in 2026, you can skip tools like Make and n8n.」在 0:00–0:04。和缩略图 A「IT WORKS? / [KEEP] IT」互补：标题说新手跳过，图说已经跑得好的留着，合起来是本期的两半结论。",
     "thumb": "a"},
    {"id": 2, "set": "B", "pattern": "B 工具名（L1 讲清楚句：搜索词, Clearly Explained）",
     "text": "n8n vs Claude Code for Beginners, Clearly Explained",
     "zh": "n8n 和 Claude Code，给新手讲清楚",
     "idea": "搜索词原样打头，后面接给谁和讲清楚的承诺。缩略图 B「SAME / [5] STEPS」给出讲清楚的那个关键：方框和代码是同一张五步蓝图，标题不重复。T7：P01 一开头就点名 Make 和 n8n 并说维护者换成 AI coding agent。",
     "thumb": "b"},
    {"id": 3, "set": "C", "pattern": "C 反差（给人做的 vs 给 AI 用的）",
     "text": "n8n vs Claude Code: Make and n8n, 2 Tools for Humans",
     "zh": "n8n 和 Claude Code：Make 和 n8n，2 个给人用的工具",
     "idea": "两样东西对着放：拖拽工具是给人看的包装，AI 读的是代码。T7：P01「They're not bad tools. What changed is who keeps your automations running. It used to be you. Now it can be an AI coding agent.」。2 指 Make 和 n8n，标题里点名，不会误指 Claude Code（第 09 步审片意见）。缩略图 C「NODES vs [CODE]」把同一个故障在两边的样子画成左右对比。",
     "thumb": "c"},
]

THUMBS = {
    "a": {"copy": ["IT WORKS?", "[KEEP] IT", "跑得好？留着"], "layout": "K1 举牌"},
    "b": {"copy": ["SAME", "[5] STEPS", "同样 5 步"], "layout": "K2 大物件"},
    "c": {"copy": ["NODES vs [CODE]", "标签 HIDDEN BUG / ONE LINE", "节点对代码；藏起来的错 / 一行"], "layout": "K3 对比"},
}

HEAD = ("n8n vs Claude Code: if you're starting automation from zero in 2026, you can skip drag-and-drop tools like Make and n8n.\n"
        "Here's why, explained for beginners: what changed is who maintains your automations, and an AI coding agent reads code natively.")
BULLETS = [
    ("• Why Make vs n8n mattered: boxes and lines turned APIs, permissions and data formats into one afternoon of work, until flows turned into spiderwebs.",
     "Make 和 n8n 为什么当年重要：方框和连线把 API、权限、数据格式变成一个下午的事，直到流程长成蜘蛛网", "make vs n8n（次）"),
    ("• The 5 questions every automation answers (trigger, data, decisions, action, error handling), and why the same blueprint is easier for an agent as code.",
     "每个自动化都回答的 5 个问题（触发、数据、判断、动作、异常处理），以及为什么同一张蓝图写成代码对 Agent 更容易", "ai automation agent（长尾）"),
    ("• One broken email digest, two views: an exported settings file full of node codes in Make, versus one clear error line in plain code. That's why Claude Code automation is easier to fix and retest.",
     "同一个坏掉的邮件摘要，两种样子：Make 里满是节点代号的导出文件，对比纯代码里一行清楚的报错；所以用 Claude Code 做的自动化更好修、好重测", "claude code automation（次）"),
    ("• Is n8n worth learning if you already use it? Leave the flows that run fine, and move only the ones that break a lot or keep changing.",
     "已经在用 n8n 还值得吗？跑得好的流程留着，只搬常坏或常改的", "is n8n worth it（次）"),
    ("• What to type instead: the three-part note you give an AI agent (why and when, how you do it now, what done means), plus where to deploy it.",
     "改学什么：给 AI Agent 的三段话（为什么和何时、现在人工怎么做、怎样算完成），以及部署到哪里", "n8n alternative（长尾）"),
]
WATCH = ("Watch next\n"
         "• Every Claude Code term on one plain-English map: https://youtu.be/C_u0Q-n52lk\n"
         "• What your AI means by commit, branch and PR: https://youtu.be/ixc_QZZPF7U\n"
         "• More breakdowns like this in the \"AI Coding for Beginners (No Coding Background)\" playlist: https://www.youtube.com/playlist?list=PLei24p6zWM9o\n\n"
         "New here? Subscribe for one AI coding tool explained in plain English every week: "
         "https://www.youtube.com/channel/UCcOq1sHODAc4UTiGGc8_5hw?sub_confirmation=1")
SOURCES = ("Tools mentioned\n"
           "• Make, n8n, Claude Code, Codex, Git, GitHub Actions, Netlify, Vercel")
NOTES = ("Notes\n"
         "The YouTube email digest is a hypothetical flow made up for this video. The exported settings file, the digest.py error, "
         "the Git change, the plain-English reply about Gmail authorization, and the requirements note are illustrations made for this video, "
         "not recordings of real software. The new-model example is hypothetical. \"If it works, don't touch it\" is an old engineering rule of thumb, "
         "not a named study. Products and features change over time.")
SUBSCRIBE = ("If you enjoyed this video, please like, share, save, and subscribe. "
             "If there's something you'd like me to cover, leave it in the comments.")
HASHTAGS = ["#n8nVsClaudeCode", "#ClaudeCode", "#AIAutomation", "#n8n"]
HASHTAGS_ZH = ["主关键词 n8n vs claude code", "本期工具 Claude Code", "大类话题「AI 自动化」", "点名词 n8n"]

# 章节：每章第一段的句首时间（成片 data-final/words.json），对应改编提纲 A–J
CHAPTERS = [
    ("P01", "Should You Still Learn Make and n8n?", "还要不要学 Make 和 n8n？"),
    ("P03", "Why Make and n8n Got Popular", "Make 和 n8n 当年为什么红"),
    ("P08", "The Assumption AI Coding Agents Changed", "AI 编程 Agent 改掉的那个前提"),
    ("P12", "5 Questions Every Automation Answers", "每个自动化都回答的 5 个问题"),
    ("P19", "Same Bug: Make Canvas vs Code", "同一个错：Make 画布对代码"),
    ("P25", "Which Breaks Less: New Models, Tests, Git", "谁更不容易坏：新模型、测试、Git"),
    ("P32", "What n8n and Make Still Do Better", "n8n 和 Make 还更强的一件事"),
    ("P35", "Should You Move Old Flows to Code?", "旧流程要不要搬到代码"),
    ("P41", "What to Type to an AI Agent Instead", "改学什么：对 AI Agent 打什么字"),
    ("P46", "Skip, Leave Alone, or Go Agent-First", "跳过、留着，还是 Agent 优先"),
]

TAGS = ["n8n vs claude code", "n8n or claude code", "n8n claude code", "make vs n8n", "make vs n8n 2026",
        "is n8n worth it", "is n8n worth it in 2026", "is learning n8n worth it", "n8n alternative", "best n8n alternatives",
        "claude code automation", "claude code automation workflow", "claude code n8n automation", "ai automation agents",
        "ai agent automation tutorial", "claude code for beginners", "make.com", "n8n", "claude code", "n8n vs claud code"]

PINNED = ("The one that keeps breaking, or the one that keeps changing? Tell me below.\n"
          "Next: Every Claude Code term on one plain-English map → https://youtu.be/C_u0Q-n52lk")

KW = [
    ("n8n vs claude code", "n8n 对 Claude Code", "主", "是（种子 “n8n vs claude code” 第 1 条；“n8n claude code” 联想第 3 条）",
     "跑过 search（2026-12-09）：10 条；播放 1.0K–722K；最新 3w ago、最老 11mo ago；同名对比的三条都是小频道：Brendan Jowett 11K、Sunny Israni 1.6K、Alex Harte 1K；大号（NetworkChuck 722K、Nate Herk 541K/254K、Michele Torti 361K）标题不是这个词",
     "观众原样会敲的对比词，前排正面对比的视频弱、都在一年内，排得进。选为主关键词"),
    ("make vs n8n", "Make 对 n8n", "次", "是（种子 “make vs n8n” 第 1 条；还有 2026、vs zapier）",
     "未跑（搜索结果页被人机验证挡住，记下原因，没有绕过）", "本期开头的两个工具；描述要点第 1 条、标签"),
    ("is n8n worth it", "n8n 值不值得", "次", "是（种子 “is n8n worth learning” 第 1 条；还有 in 2026、still worth it）",
     "跑过 search：10 条；播放 2.2K–1.3M；最新 2mo ago、最老 1y ago；频道：Tom Crawshaw 328K/21K、Fireship 1.3M、Nate Herk 541K/64K、Michele Torti 361K、Nick Saraev 10K、ssktechy 7.1K",
     "前排强（多条 30 万以上），只作次关键词；对应第 7 章「旧流程搬不搬」，描述要点第 4 条"),
    ("claude code automation", "Claude Code 自动化", "次", "是（种子 “claude code automation” 第 1 条；还有 workflow、tutorial、example）",
     "未跑", "第 4–5 章用代码做的那条流程；描述要点第 3 条、标签"),
    ("n8n or claude code", "n8n 还是 Claude Code", "长尾", "是（种子 “n8n vs claude code” 第 2 条）", "未跑", "主关键词的变体；标签"),
    ("n8n claude code", "n8n 加 Claude Code", "长尾", "是（种子 “n8n claude code” 第 1 条）", "未跑", "标签"),
    ("make vs n8n 2026", "Make 对 n8n 2026", "长尾", "是（种子 “make vs n8n”）", "未跑", "标签"),
    ("is n8n worth it in 2026", "n8n 2026 还值得吗", "长尾", "是（种子 “is n8n worth learning”）", "见上（跑过 is n8n worth it）", "标签；不进标题（避开原片标题直译）"),
    ("n8n alternative", "n8n 替代品", "长尾", "是（种子 “n8n alternative”；还有 best n8n alternatives）", "未跑", "第 8 章「改学什么」；描述要点第 5 条、标签"),
    ("ai automation agents", "AI 自动化 Agent", "长尾", "是（种子 “ai automation agent” 第 1 条）", "未跑", "描述要点第 2 条、话题标签 #AIAutomation、标签"),
    ("claude code n8n automation", "Claude Code 做 n8n 那类自动化", "长尾", "是（种子 “n8n claude code”）", "未跑", "标签"),
    ("n8n ai agent claude code", "n8n 的 AI Agent 和 Claude Code", "不选", "是（种子 “n8n claude code”）", "未跑", "讲的是在 n8n 里接 Claude，和本期结论相反，选了会文不对题"),
    ("networkchuck n8n claude code", "某频道的 n8n 视频", "不选", "是（种子 “n8n claude code”）", "未跑", "是别的频道名，不蹭"),
]

UPLOAD = [
    ("标题", "第 1 套：n8n vs Claude Code: Starting at 0? Skip n8n and Make（《发布包.md》第 4 节标题 1）", "本期第 4 节；频道档案「交付形态」", False),
    ("缩略图", "第 1 套：大文件库 episodes/08-make-n8n-or-code/publish/thumb-a.png（IT WORKS? / [KEEP] IT）", "本期第 7 节；publish/media.sha256", False),
    ("测试和比较（Test & compare）", "另外两套：缩略图 B 配标题 2，缩略图 C 配标题 3。第 13 步在 Studio 里设置；结果出来由主编看", "频道档案「交付形态」", False),
    ("描述", "《发布包.md》第 5.1 节全文（含转化部分、章节、提到的工具、说明、订阅引导、话题标签）", "本期第 5.1 节；频道档案「描述」", False),
    ("播放列表", "AI Coding for Beginners (No Coding Background)（PLei24p6zWM9o）：给不写代码的人讲要不要学拖拽工具、该改学什么", "频道档案「上传设置」播放列表归属规则", False),
    ("受众", "不是专为儿童打造", "频道档案「上传设置」", False),
    ("年龄限制", "无", "频道档案「上传设置」", False),
    ("付费宣传", "无", "频道档案「上传设置」", False),
    ("AI 合成内容披露", "否（旁白是频道主本人授权的克隆声音，画面是手绘动画；本期没有逼真的合成人像或他人声音）", "频道档案「上传设置」", False),
    ("标签", "《发布包.md》第 5.3 节", "本期第 5.3 节", False),
    ("视频语言、标题和描述的语言", "英语", "频道档案「上传设置」", False),
    ("字幕", f"publish/{EPNAME}.en.srt，英语（en），默认不显示", "本期第 5.4 节", False),
    ("许可与嵌入", "标准 YouTube 许可，允许嵌入", "频道档案「上传设置」", False),
    ("分类", "科学和技术（28）", "频道档案「上传设置」", False),
    ("评论", "开启", "频道档案「上传设置」", False),
    ("置顶评论", PINNED.replace("\n", " ／ "), "频道档案「上传设置」置顶评论模板", False),
    ("片尾画面元素", "推荐视频 C_u0Q-n52lk（Claude Code Concepts: A Plain-English Map for Non-Coders，同在新手列表，本期第 8 章叫观众改学 Claude Code，这条正好接上）左上 (40, 24)，倒数 8.0 秒到结束；订阅头像右下，倒数 8.5 秒到结束（方案 B1）", "频道档案「上传设置」片尾画面元素", False),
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
    ap.add_argument("--film", default="ep08-v2.mp4")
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
    srt = (EP / f"publish/{EPNAME}.en.srt").read_text()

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
    banned = ["Gary", "Chen", "蓋瑞", "盖瑞", "還值得學嗎", "还值得学吗", "UQDSftGndms", "still worth learning", "Worth Learning in 2026"]
    blob = desc + json.dumps(TITLES) + " ".join(TAGS) + srt + PINNED
    report.append(f"禁用名单命中：{[b for b in banned if b in blob]}")

    tpl = TEMPLATE.read_text()
    old = json.loads(re.search(r"const D = (\{.*?\});\n", tpl, re.S).group(1))
    thumbs = {}
    for k, v in THUMBS.items():
        thumbs[k] = {"src": f"file://{MEDIA}/episodes/{EPNAME}/publish/thumb-{k}.png", "copy": v["copy"]}
    D = {
        "titles": TITLES, "recommended": 1, "chapters": chapters, "description": desc,
        "desc_parts": {"head": HEAD, "bullets": [[b[0], b[1]] for b in BULLETS],
                       "sources_zh": "提到的工具：Make、n8n、Claude Code、Codex、Git、GitHub Actions、Netlify、Vercel。本期没有引用第三方研究或文章，原片作者按署名规则不写。",
                       "notes_zh": "说明：YouTube 摘要邮件是为本片设想的流程；导出设定文件、digest.py 报错、Git 改动、关于 Gmail 授权的白话回复和需求小抄都是本片做的示意，不是真实软件录屏；新模型的例子是假设；「能跑就别动」是工程老经验，不是具名研究。",
                       "subscribe_zh": "订阅引导：固定段落。"},
        "hashtags": HASHTAGS, "hashtags_zh": HASHTAGS_ZH, "tags": TAGS, "tags_yt": yt_tag_len(TAGS), "shorts": [],
        "kw": {"rows": [dict(zip(["kw", "zh", "role", "suggest", "top", "why"], r)) for r in KW], "meta": {"date": "2026-12-09"}},
        "main": MAIN_KW, "upload": [list(u) for u in UPLOAD], "thumbs": thumbs,
        "film": f"file://{MEDIA}/episodes/{EPNAME}/film/{args.film}", "srt": srt,
        "avatar": old["avatar"], "duration": duration, "pinned": PINNED,
    }
    html = tpl[: tpl.index("const D = ")] + "const D = " + json.dumps(D, ensure_ascii=False) + ";\n" + tpl[tpl.index("\nconst $ = ") + 1:]
    dur = f"{int(duration) // 60}:{int(duration) % 60:02d}"
    subs = [
        ("<title>第一期发布包预览</title>", "<title>第 08 期发布包预览</title>"),
        ("<h1>第一期《Page Three》发布包预览</h1>", "<h1>第 08 期《Make or n8n, or Code?》发布包预览</h1>"),
        ('<div class="box"><b>主编 2026-12-06 已确认：三套全上 YouTube「测试和比较」（Test &amp; compare）</b>，第 1 套作默认。上传步骤见第 6 块「上传设置清单」。</div>',
         '<div class="box"><b>待主编确认（确认点 2，和成片一起看）：默认三套全上 YouTube「测试和比较」（Test &amp; compare）</b>，第 1 套作默认。确认方式见页面最后。</div>'),
        ("<h2>2. 文字材料</h2>",
         '<h2>2. 真实搜索结果对比</h2>\n<p><b>换图模拟这次没做成：</b>2026-12-09 两次用 <code>research.mjs mock</code> 打开「n8n vs claude code」结果页，都被 YouTube 人机验证挡住（工具报“没有出现视频列表”），按规则不绕过。下面是同一天早些时候抓到的真实结果页（前 10 条，没换图），和三张封面缩到 168 像素的小图（叠字工具自检输出）。</p>\n'
         '<div class="serp3">' + "".join(f'<img src="work/thumb-check/{k}-168.png" alt="{k} 168 像素">' for k in "abc") + '</div>\n'
         '<p><img src="work/research/serp-n8n-vs-claude-code.png" alt="真实搜索结果页" style="max-width:100%;border:1px solid var(--line)"></p>\n\n<h2>3. 文字材料</h2>'),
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
         "zh:'中文释义：开头两行说“n8n 对 Claude Code：2026 年从零开始做自动化，可以跳过 Make、n8n 这类拖拽工具；给新手讲清楚为什么：变的是谁来维护，AI 编程 Agent 读代码是母语”。要点：'"),
        ("zh:'主关键词、次关键词、长尾词，加三个常见拼错（felix riesberg、felix reiseberg、how to be more ambitous with ai）。'",
         "zh:'主关键词、次关键词、长尾词，加一个常见拼错（n8n vs claud code）。'"),
        ("D.shorts.forEach(s => blocks.push({h:`Shorts 候选 ${s.id} 建议标题`, text:s.title, zh:s.zh}));",
         "blocks.push({h:'置顶评论（公开后用频道账号发并置顶）', text:D.pinned, zh:'问题：先交给 Agent 的是老坏的那条，还是老改的那条？评论区告诉我。下一条：一张图看懂 Claude Code 的所有术语。'});"),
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
