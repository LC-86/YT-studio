"""第九期发布包：材料的唯一来源。写出 publish/preview.html、publish/description.txt，打印各项字符数和核对结果。

    python3 -I scripts/make_publish.py [--film <成片文件名>]

照第二期 scripts/make_publish.py 改：预览页样式和脚本沿用第一期预览页
（channels/raychui/episodes/01-page-three/publish/preview.html），本脚本只换数据和几处文字；
频道头像取第一期页面里已内嵌的 96×96 正式头像。章节时间从成片 v1 的 data/words.json 取。
words.json 用的是显示词（P0–P3、DESIGN.md、FAQ），配音稿是 TTS 读法，按 build_film.py 的 MAP 换成显示词再对齐；
words.json 里排版用的零宽占位词（U+200B）不算词。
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
MAIN_KW = "impeccable skill"
EPN = "09-impeccable-workflow"
DATA = "data"  # 渲染成片 v1 用的数据（route.json duration 617.95）
MAP = [("P zero", "P0"), ("P one", "P1"), ("P two", "P2"), ("P three", "P3"), ("design dot M D", "DESIGN.md"), ("F A Q", "FAQ")]

TITLES = [
    {"id": 1, "set": "A", "pattern": "H2（工具当主语，做成了什么 + 数字）",
     "text": "Impeccable Skill Fixes AI Websites in 3 Stages",
     "zh": "Impeccable skill 分 3 个阶段修好 AI 做的网站",
     "idea": "最直接的搜索意图：AI 做出第一版网站之后，怎么用 Impeccable 修。3 个阶段是全片骨架（0:19 “Fixing an AI-made page takes three stages”），章节一眼对得上。缩略图 A「FEELS OFF? / FIX IN [3]」画 Nightwatch 网页窗口被放大镜查、外圈一个三站闭环：图给处境，标题给方法。",
     "thumb": "a"},
    {"id": 2, "set": "B", "pattern": "H1 判断句（工具名 + 命令名当主语）",
     "text": "Impeccable Skill Critique Ranks Every Flaw P0 to P3",
     "zh": "Impeccable skill 的 critique 把每个毛病按 P0 到 P3 排好",
     "idea": "讲最常用的那个命令：critique 派两个审查员，交回一张按 P0–P3 排好、每条都写了修法命令的清单（2:34）。接住「impeccable skill tutorial / guide」和想知道 critique 干什么的人。缩略图 B「TRIAGE IT / [P0] FIRST」小炸举急诊病历板，四色 P0–P3 标签。",
     "thumb": "b"},
    {"id": 3, "set": "C", "pattern": "C 反差（推翻「再改改 prompt」的常识）",
     "text": "Impeccable Skill Shows Your Prompt Isn't the Problem",
     "zh": "Impeccable skill 告诉你：问题不在 prompt",
     "idea": "推翻最常见的做法：页面不对劲就去改 prompt，越改越糟（0:08–0:14 “That's not a prompt problem. It's a process problem.”）。缩略图 C「STOP [PROMPTING]」小炸把写满 prompt 的纸团扔进废纸篓、怀抱 DESIGN.md 活页夹，四块专科牌围成闭环：图给反差，标题给答案。",
     "thumb": "c"},
]

THUMBS = {
    "a": {"copy": ["FEELS OFF?", "FIX IN [3]", "感觉不对？分 3 步修"], "layout": "K2 大物件"},
    "b": {"copy": ["TRIAGE IT", "[P0] FIRST", "分诊：P0 先修；病历签 P0 / P1 / P2 / P3"], "layout": "K1 举牌"},
    "c": {"copy": ["STOP [PROMPTING]", "活页夹 DESIGN.md；专科牌 DISTILL / TYPESET / LAYOUT / HARDEN", "别再改 prompt 了"], "layout": "K6 围绕"},
}

HEAD = ("Your AI built the first version of your website with the Impeccable skill, and it still feels off. Here's the Impeccable workflow for Claude Code and Codex that fixes it.\n"
        "Rewriting the prompt makes it worse. Three stages fix it: critique, specialist commands, then DESIGN.md. If you're new to the skill, start with our first Impeccable video: https://youtu.be/ncXqhAv5azk")
BULLETS = [
    ("• Stage 1, find what's wrong: run /impeccable critique. Two reviewers check the page at once, a design director using Jakob Nielsen's usability heuristics and a rule scanner, and you get one list ranked P0 to P3 with the fix command under every problem.",
     "第 1 阶段，找出哪里不对：运行 /impeccable critique。两个审查员同时看页面，一个是按 Jakob Nielsen 可用性原则看的设计总监，一个是规则扫描员；交回一张按 P0 到 P3 排好的清单，每条下面写着修它的命令", "impeccable critique（长尾）"),
    ("• Critique vs audit: critique checks the experience, audit checks the code (mobile layout, speed, contrast). Start with critique.",
     "critique 和 audit 的分工：critique 查体验，audit 查代码（手机排版、速度、对比度）；先跑 critique", "impeccable skill guide（长尾）"),
    ("• Stage 2, fix it with specialists instead of one \"fix everything\" prompt: distill, typeset, layout, quieter, bolder, clarify and harden, plus the live command when you can't picture the right design.",
     "第 2 阶段，交给专科命令修，不用一句「全部修好」：distill、typeset、layout、quieter、bolder、clarify、harden；想不出对的样子时用 live 命令出几版挑", "impeccable skillz live / claude code design ui（长尾）"),
    ("• Stage 3, lock the style in: run document so DESIGN.md matches the site as it is now, and your Claude Code design system stops bringing old bugs back on every new page.",
     "第 3 阶段，把风格锁住：运行 document，让 DESIGN.md 和现在的网站一致，Claude Code 的设计规范就不会在每个新页面上把老毛病带回来", "design.md claude code / claude code design system（次）"),
    ("• The full loop for AI website design: principles, critique, specialists, document.",
     "AI 网站设计的完整闭环：原则、critique、专科命令、document", "ai website design（长尾）"),
]
WATCH = ("Watch next\n"
         "• New to the skill? How Impeccable makes your AI design like a designer: https://youtu.be/ncXqhAv5azk\n"
         "• Make a Claude Code rule actually run every time with hooks: https://youtu.be/iRQZBdEWTuk\n"
         "• More breakdowns like this in the \"Claude Code & Codex Tips\" playlist: https://www.youtube.com/playlist?list=PLWlAJQfJHHRQ\n\n"
         "New here? Subscribe for one AI coding tool explained in plain English every week: "
         "https://www.youtube.com/channel/UCcOq1sHODAc4UTiGGc8_5hw?sub_confirmation=1")
SOURCES = ("Sources\n"
           "• Impeccable, the open-source front-end design skill: https://github.com/pbakaus/impeccable and https://impeccable.style\n"
           "• Jakob Nielsen's 10 usability heuristics (Nielsen Norman Group): https://www.nngroup.com/articles/ten-usability-heuristics/ Paraphrased.")
NOTES = ("Notes\n"
         "The workflow is retold from a public walkthrough of the skill and the skill's own docs; it was not re-run for this video. "
         "The Nightwatch page, the critique list, the live options and every file on screen are illustrations recreated for this video, not screenshots or recordings. "
         "Command names can change as the skill is updated.")
SUBSCRIBE = ("If you enjoyed this video, please like, share, save, and subscribe. "
             "If there's something you'd like me to cover, leave it in the comments.")
HASHTAGS = ["#ImpeccableSkill", "#ClaudeCode", "#AICoding", "#VibeCoding"]
HASHTAGS_ZH = ["主关键词 impeccable skill", "本期工具 Claude Code", "大类话题「AI 写代码」", "大类话题 Vibe Coding"]

CHAPTERS = [
    ("P01", "AI Page Feels Off? It's Not the Prompt", "AI 做的页面不对劲？问题不在 prompt"),
    ("P03", "Impeccable Skill: Fix It in 3 Stages", "Impeccable skill：分 3 个阶段修"),
    ("P04", "Stage 1: Find What's Wrong With Critique", "第 1 阶段：用 critique 找出哪里不对"),
    ("P07", "2 Reviewers: Design Director + Scanner", "两个审查员：设计总监 + 规则扫描员"),
    ("P12", "P0 to P3: One Ranked List of Fixes", "P0 到 P3：一张排好序的修改清单"),
    ("P14", "Critique vs Audit: Which Comes First?", "critique 对 audit：先跑哪个"),
    ("P17", "Stage 2: Don't Say Fix All of This", "第 2 阶段：别说「全部修好」"),
    ("P19", "Distill, Typeset and 5 More Specialists", "distill、typeset 和另外 5 个专科命令"),
    ("P23", "Tweak, Don't Rebuild", "微调，不推倒重来"),
    ("P24", "Not Sure What You Want? Try Live", "不知道要什么样？用 live"),
    ("P27", "Stage 3: Why Fixed Bugs Come Back", "第 3 阶段：修好的毛病为什么又回来"),
    ("P30", "Run Document to Update DESIGN.md", "运行 document 更新 DESIGN.md"),
    ("P34", "The Loop: Principles to DESIGN.md", "闭环：从原则到 DESIGN.md"),
    ("P38", "Next Time a Page Feels Off", "下次页面不对劲时"),
]

TAGS = ["impeccable skill", "impeccable", "impeccable skill claude", "impeccable claude code", "impeccable skill tutorial",
        "impeccable skill guide", "impeccable skillz live", "impeccable critique", "impeccable audit",
        "claude code design", "claude code design system", "claude code design ui", "design.md claude code",
        "fix ai website design", "ai website design", "vibe coding website design", "claude code", "codex",
        "ai coding", "impeccable skillz", "impecable skill"]

PINNED = ("Which stage do you skip most: critique, the specialist fixes, or updating DESIGN.md? Tell me below.\n"
          "Next: New to the skill? Start with our first Impeccable video → https://youtu.be/ncXqhAv5azk")

KW = [
    ("impeccable skill", "Impeccable 这个 skill", "主", "是（种子 “impeccable skill” 14 条：skillz、skill claude、skillz codex、skill tutorial、skills claude code、skillz live、skill guide…）",
     "跑过 search：10 条；播放 719–134K；最新 9d ago、最老 7mo ago；Chase AI 134K、Better Stack 53K、lustoykov 35K、Nuno Tavares 32K、Net Ninja 32K、AI Engineer 31K、Alex so yes 8.1K、Release Radar AI 2.2K、Lite AI Lab 1.7K、Md Al Mamun 719",
     "和第 2 期同一个主关键词，系列连贯；前 10 全是入门（安装、告别 AI slop、和别的 skill 比），没有一条讲「做完第一版之后怎么修」，本期正好补上这个空位"),
    ("impeccable claude code", "Impeccable 用在 Claude Code", "次", "是（种子 “impeccable claude”：claude code、claude code skill、claude code tutorial）", "同主关键词", "描述第 1 行；标签"),
    ("claude code design system", "Claude Code 设计规范", "次", "是（种子 “claude code design” 第 3 条）", "未跑", "描述要点 4（DESIGN.md 就是设计规范）；标签"),
    ("design.md claude code", "Claude Code 的 DESIGN.md", "次", "是（种子 “design.md claude”：claude code、claude design md file）", "未跑", "描述要点 4；标签"),
    ("impeccable skillz live", "Impeccable 的 live 命令", "长尾", "是（种子 “impeccable skill”）", "未跑", "描述要点 3；标签"),
    ("impeccable skill tutorial / guide", "Impeccable 教程 / 指南", "长尾", "是（种子 “impeccable skill”）", "同主关键词", "标签"),
    ("impeccable critique / audit", "Impeccable 的 critique、audit 命令", "长尾", "否（“impeccable critique” 联想只有 impeccable me / form / means，量小）", "未跑", "片中核心命令，只进描述要点 1、2 和标签"),
    ("claude code design ui", "Claude Code 设计界面", "长尾", "是（种子 “claude code design”）", "未跑", "标签"),
    ("ai website design / fix ai website design", "AI 网站设计 / 修 AI 网站设计", "长尾", "前者是（第 2 期调研）；后者联想只有本身", "未跑", "描述要点 5；标签"),
    ("vibe coding website design", "Vibe coding 做网站的设计", "长尾", "是（第 2 期调研，种子 “vibe coding design”）", "未跑", "标签和话题标签 #VibeCoding（目标观众）"),
]

UPLOAD = [
    ("标题", "第 1 套：Impeccable Skill Fixes AI Websites in 3 Stages（《发布包.md》第 3 节标题 1）", "本期第 3 节；publish.md「交付形态」", False),
    ("缩略图", "第 1 套：大文件库 episodes/09-impeccable-workflow/publish/thumb-a.png（FEELS OFF? / FIX IN [3]）", "本期第 6 节；期目录 media.sha256", False),
    ("测试和比较（Test & compare）", "另外两套：缩略图 B 配标题 2，缩略图 C 配标题 3，公开后在 Studio 里设置", "publish.md「交付形态」", False),
    ("描述", "publish/description.txt 全文（含转化部分、章节、出处、说明、订阅引导、话题标签）", "本期第 4.1 节；publish.md「描述」", False),
    ("播放列表", "Claude Code & Codex Tips（PLWlAJQfJHHRQ，和第 2 期相同，第 2 期《上传记录.md》playlistItems.list 回读核实）：标题主角是工具 → Tips", "publish.md「上传设置」播放列表规则", False),
    ("受众", "不是专为儿童打造", "publish.md「上传设置」", False),
    ("年龄限制", "无", "publish.md「上传设置」", False),
    ("付费宣传", "无", "publish.md「上传设置」", False),
    ("AI 合成内容披露", "否（旁白是频道主本人授权的克隆声音，画面是手绘动画和示意网页；没有逼真的合成人像或他人声音）", "publish.md「上传设置」", False),
    ("标签", "《发布包.md》第 4.3 节", "本期第 4.3 节", False),
    ("视频语言、标题和描述的语言", "英语", "publish.md「上传设置」", False),
    ("字幕", "publish/09-impeccable-workflow.en.srt，英语（en），默认不显示", "本期第 4.4 节", False),
    ("许可与嵌入", "标准 YouTube 许可，允许嵌入", "publish.md「上传设置」", False),
    ("分类", "科学和技术（28）", "publish.md「上传设置」", False),
    ("评论", "开启", "publish.md「上传设置」", False),
    ("置顶评论", PINNED.replace("\n", " ／ "), "publish.md 置顶评论模板；问题取自 P37–P38 三个阶段", False),
    ("片尾画面元素", "推荐视频 ncXqhAv5azk（第 2 期 Impeccable 入门，北京时间 12-13 03:00 公开）左上 (40, 24)，倒数 8.0 秒到结束；订阅头像右下，倒数 8.5 秒到结束", "publish.md「上传设置」片尾画面元素", False),
    ("可见性", "私享 + 定时公开，北京时间 03:00，同日只一条长视频。具体日期待主编在确认点 2 定：第 2 期 2026-12-13 03:00 公开，最早建议 2026-12-14（周一）03:00（UTC 2026-12-13T19:00:00Z），上传前用只读 API 核一次当天没有别的长视频", "publish.md「上传设置」可见性", True),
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


def display_script() -> str:
    text = (EP / "英文配音稿.txt").read_text()
    for a, b in MAP:
        text = text.replace(a, b)
    return text


def para_starts() -> dict[str, float]:
    w = json.loads((EP / DATA / "words.json").read_text())
    words = [x for s in w["sentences"] for l in s["lines"] for x in l if x["text"].strip("\u200b ")]
    paras = [p.split() for p in display_script().split("\n\n") if p.strip()]
    out, idx = {}, 0
    for i, p in enumerate(paras, 1):
        x = words[idx]
        assert x["text"] == p[0], (i, x["text"], p[0])
        out[f"P{i:02d}"] = x["start"]
        idx += len(p)
    return out


def yt_tag_len(tags: list[str]) -> int:
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + len(tags) - 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--film", default="09-impeccable-workflow-full-v1.mp4")
    args = ap.parse_args()
    route = json.loads((EP / DATA / "route.json").read_text())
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
    sc = json.loads((EP / "source-creator.json").read_text())
    banned = sc["names"] + sc["channels"] + sc["titles"] + sc["links"] + ["陳", "Skool", "会员", "會員", "付费", "付費", "members-only", "paid article"]
    blob = desc + json.dumps(TITLES) + " ".join(TAGS) + srt + PINNED
    report.append(f"禁用名单命中：{[b for b in banned if b.lower() in blob.lower()]}")

    tpl = TEMPLATE.read_text()
    old = json.loads(re.search(r"const D = (\{.*?\});\n", tpl, re.S).group(1))
    thumbs = {}
    for k, v in THUMBS.items():
        thumbs[k] = {"src": f"file://{MEDIA}/episodes/{EPN}/publish/thumb-{k}.png", "copy": v["copy"]}
    D = {
        "titles": TITLES, "recommended": 1, "chapters": chapters, "description": desc,
        "desc_parts": {"head": HEAD, "bullets": [[b[0], b[1]] for b in BULLETS],
                       "sources_zh": "出处：Impeccable 开源项目的 GitHub 和官网；Jakob Nielsen 的 10 条可用性原则（Nielsen Norman Group），为转述。按主编要求不写原片作者和原片出处。",
                       "notes_zh": "说明：这套流程转述自一次公开讲解和 skill 自己的文档，本片没有重跑；Nightwatch 页面、critique 清单、live 的几版方案和屏上所有文件都是本片重建的示意，不是截图或录屏；命令名可能随 skill 更新而变。",
                       "subscribe_zh": "订阅引导：固定段落。"},
        "hashtags": HASHTAGS, "hashtags_zh": HASHTAGS_ZH, "tags": TAGS, "tags_yt": yt_tag_len(TAGS), "shorts": [],
        "kw": {"rows": [dict(zip(["kw", "zh", "role", "suggest", "top", "why"], r)) for r in KW], "meta": {"date": "2026-12-12"}},
        "main": MAIN_KW, "upload": [list(u) for u in UPLOAD], "thumbs": thumbs,
        "film": f"file://{MEDIA}/episodes/{EPN}/film/{args.film}", "srt": srt,
        "avatar": old["avatar"], "duration": duration, "pinned": PINNED,
    }
    html = tpl[: tpl.index("const D = ")] + "const D = " + json.dumps(D, ensure_ascii=False) + ";\n" + tpl[tpl.index("\nconst $ = ") + 1:]
    dur = f"{int(duration) // 60}:{int(duration) % 60:02d}"
    subs = [
        ("<title>第一期发布包预览</title>", "<title>第九期发布包预览</title>"),
        ("<h1>第一期《Page Three》发布包预览</h1>", "<h1>第九期《Impeccable 后修闭环》发布包预览</h1>"),
        ('<div class="box"><b>主编 2026-12-06 已确认：三套全上 YouTube「测试和比较」（Test &amp; compare）</b>，第 1 套作默认。上传步骤见第 6 块「上传设置清单」。</div>',
         '<div class="box"><b>成片 v1（09-impeccable-workflow-full-v1.mp4，d2f52235…，10:18）主编 2026-12-12 21:36 终审通过（0 条）。本页待主编拍板：选标题和缩略图（默认三套全上 YouTube「测试和比较」（Test &amp; compare），推荐 A 套作默认）</b>；公开日期待定，最早建议北京时间 <b>2026-12-14（周一）03:00</b>（第 6 块「可见性」）。确认前不上传。</div>'),
        ("<h2>2. 文字材料</h2>",
         '<h2>2. 真实搜索结果对比</h2>\n<p>「impeccable skill」真实搜索结果页，第 2 条换成本期。同一主题的三张截自同一次打开的结果页，前后竞品相同。</p>\n'
         '<h3>浅色</h3><div class="serp3">' + "".join(f'<img src="work/serp/{k}-light.png" alt="{k} 浅色">' for k in "abc") + '</div>\n'
         '<h3>深色</h3><div class="serp3">' + "".join(f'<img src="work/serp/{k}-dark.png" alt="{k} 深色">' for k in "abc") + '</div>\n\n<h2>3. 文字材料</h2>'),
        ("<h2>3. 播放器</h2>", "<h2>4. 播放器</h2>"),
        ("<h3>Shorts 候选（点一下只播这一段）</h3>\n<div class=\"chips\" id=\"shortChips\"></div>\n", ""),
        ("<h2>4. 关键词包</h2>", "<h2>5. 关键词包</h2>"),
        ("<h2>5. 上传设置清单</h2>", "<h2>6. 上传设置清单</h2>"),
        ('<p>按发布包第 9 节的顺序。<span class="pending" style="padding:0 4px">黄底标“已确认”</span>的 12 项原为“待主编确认”，主编 2026-12-06 照表确认。</p>',
         "<p>按发布包第 9 节的顺序。各项照频道档案「上传设置」（主编 2026-12-06 起逐项确认过），本期没有新的待确认项。</p>"),
        ("<h2>6. 主编的确认</h2>\n<div class=\"box\"><p>2026-12-06：三套缩略图和标题都留，全上 YouTube「测试和比较」；A 配标题 1、B 配标题 2、C 配标题 3，A + 标题 1 排第一作默认。上传设置原“待主编确认”的 12 项全部照表确认（主编原话说 13 项，表里实际是 12 行）。</p></div>",
         "<h2>7. 确认方式</h2>\n<div class=\"box\"><p>默认三套全上「测试和比较」：A 配标题 1（默认）、B 配标题 2、C 配标题 3。审片工作台只登记成片，发布包不在那里确认：直接回一句话，例如“选 A 套，三套都上，12-14 03:00 公开”，或“去掉 C 套，B 套排第一，描述第二条要点改成……”。确认后才上传。</p></div>"),
        ('<span class="dur">10:37</span>', f'<span class="dur">{dur}</span>'),
        (".serp img{", ".serp3{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.serp3 img{width:100%;border:1px solid var(--line);border-radius:6px}\n@media (max-width:760px){.serp3{grid-template-columns:1fr}}\n.serp img{"),
        ("zh:'中文释义：开头两行说“怎样对 AI 更有野心，先从比‘填模板’更好的问题开始；本片讲解 Felix Rieseberg 的文章，给出把更大的活交给 AI 的四个角度”。要点：'",
         "zh:'中文释义：开头两行说“你用 Impeccable skill 让 AI 做出了第一版网站，还是觉得哪里不对；这是 Claude Code 和 Codex 里修好它的 Impeccable 工作流。改 prompt 只会越改越糟，三个阶段才能修好：critique、专科命令、DESIGN.md。没用过这个 skill 的，先看我们的第一期 Impeccable 视频”。要点：'"),
        ("zh:'主关键词、次关键词、长尾词，加三个常见拼错（felix riesberg、felix reiseberg、how to be more ambitous with ai）。'",
         "zh:'主关键词、次关键词、长尾词，加两个常见写法和拼错（impeccable skillz 是搜索联想里的常见写法，impecable skill 是拼错）。'"),
        ("D.shorts.forEach(s => blocks.push({h:`Shorts 候选 ${s.id} 建议标题`, text:s.title, zh:s.zh}));",
         "blocks.push({h:'置顶评论（公开后用频道账号发并置顶）', text:D.pinned, zh:'问题：三个阶段里你最常跳过哪一步：critique、专科修改，还是更新 DESIGN.md？评论区告诉我。下一条：没用过这个 skill？从第一期 Impeccable 视频看起。'});"),
        ("$('#filmInfo').textContent = `成片 v8，", "$('#filmInfo').textContent = `成片 " + args.film + "，"),
        ("请用右上角“选择本机文件”选 01-page-three-full-p01-p42-v8.mp4。", f"请用右上角“选择本机文件”选 {args.film}。"),
        ("$('#shortChips').innerHTML", "if(0)$('#shortChips').innerHTML"),
        ("document.querySelectorAll('#shortChips button')", "if(0)document.querySelectorAll('#shortChips button')"),
        ("`页面数据：标题 ${D.titles.length} 个、缩略图 ${keys.length} 张、章节 ${D.chapters.length} 章、Shorts ${D.shorts.length} 段。`",
         "`页面数据：标题 ${D.titles.length} 个、缩略图 ${keys.length} 张、章节 ${D.chapters.length} 章。本条没有 Shorts（第一阶段不做）。`"),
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
