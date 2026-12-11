"""第二期发布包：材料的唯一来源。写出 publish/preview.html、publish/description.txt，打印各项字符数和核对结果。

    python3 -I scripts/make_publish.py [--film <成片文件名>]

照第七期 scripts/make_publish.py 改：预览页样式和脚本沿用第一期预览页
（channels/raychui/episodes/01-page-three/publish/preview.html），本脚本只换数据和几处文字；
频道头像取第一期页面里已内嵌的 96×96 正式头像。章节时间从成片 v9 的 data/words.json 取。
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
EPN = "02-impeccable"
DATA = "data"  # 与大文件库 full-v9/data/ 逐字节相同（route.json、words.json 校验值一致）

TITLES = [
    {"id": 1, "set": "A", "pattern": "C 反差 + 数字（H2 变体：工具当主语，两边用时对比）",
     "text": "Impeccable Skill Took an Hour. Plain AI Took 2 Minutes",
     "zh": "Impeccable skill 花了一个小时，普通 AI 只花两分钟",
     "idea": "把片子最硬的对比放出来：同一份需求，普通 AI 两分钟（0:11 “came back in under two minutes”），Impeccable 一个多小时（0:44、12:51）。观众自然想问「多花 30 倍值不值」，第 12:30 章正面回答。缩略图 A「FAST vs [GOOD]」把两页并排：图问选哪个，标题用时间作答。",
     "thumb": "a"},
    {"id": 2, "set": "B", "pattern": "H1 判断句（工具名当主语 + 数字）",
     "text": "Impeccable Skill Makes AI Ask 4 Questions First",
     "zh": "Impeccable skill 让 AI 先问 4 个问题",
     "idea": "讲工具本身怎么用：装上之后 AI 不是马上写代码，而是先访谈 4 个问题（7:43 “Four questions.”）。接住「impeccable skill tutorial / how to use」一类搜索。缩略图 B「COLOR [LAST]」补标题没说的反差：4 个问题里偏偏没有颜色（8:12）。",
     "thumb": "b"},
    {"id": 3, "set": "C", "pattern": "C 反差（设计靠掷骰子）",
     "text": "Impeccable Skill Rolls a Die Before It Designs",
     "zh": "Impeccable skill 动手设计前先掷一次骰子",
     "idea": "推翻「设计全靠 AI 审美」的常识：它故意掷骰子把方案推离钟形曲线顶点（9:19 “It rolls a die”），因为放任 AI 自己选就会回到平均值。缩略图 C「DESIGN BY [DICE]?」画小炸把巨骰抛出去、蹦出灯塔：图抛问题，标题给事实。",
     "thumb": "c"},
]

THUMBS = {
    "a": {"copy": ["FAST vs [GOOD]", "页下标签 2 MIN / 1 HOUR", "快的 vs 好的"], "layout": "K3 对比"},
    "b": {"copy": ["COLOR [LAST]", "卡下标签 WHO / BUTTON / ALERTS / COLOR", "颜色最后才定"], "layout": "K4 一排"},
    "c": {"copy": ["DESIGN BY", "[DICE]?", "设计靠掷骰子？"], "layout": "K5 动作戏"},
}

HEAD = ("The Impeccable skill makes an AI coding agent like Claude Code or Codex design like a designer, so your landing page stops looking AI-made.\n"
        "Same brief, two results: a plain AI page in about 2 minutes, and an Impeccable page that took more than an hour. Here's what that hour buys.")
BULLETS = [
    ("• The name test: swap the product name on an AI-generated website, and if the page still works for any company, it has the generic AI look people call AI slop.",
     "换名测试：把 AI 生成网站上的产品名换掉，如果换成哪家公司都成立，它就是大家说的 AI 味（AI slop）", "ai generated website design / ai slop（长尾）"),
    ("• 4 design checks for AI website design, borrowed from Don Norman, Robin Williams, Dieter Rams and Massimo Vignelli: does what it looks like, one clear hero, nothing without a job, made for these people.",
     "给 AI 做网站用的 4 条设计检查，借自 Don Norman、Robin Williams、Dieter Rams、Massimo Vignelli：长什么样就能做什么、一个明确的主角、没有无用之物、为这群人而做", "ai website design（次）"),
    ("• How the Impeccable design skill works once installed in Claude Code or Codex: an interview before any code (4 questions, none about color), a PRODUCT.md file, and a direction borrowed from real life.",
     "Impeccable 这个设计 skill 装进 Claude Code 或 Codex 后怎么工作：写代码前先访谈（4 个问题，没有一个问颜色）、一份 PRODUCT.md、从现实生活借来的方向", "claude code design skill（次）"),
    ("• Why the skill rolls a die and reads a ban list (no card soup, no gradient text, no eyebrow labels) to avoid AI slop design, then runs two reviews with impeccable detect.",
     "为什么这个 skill 要掷骰子、读禁令清单（不乱套卡片、不用渐层字、不放装饰小标签）来避开 AI 味设计，最后用 impeccable detect 做两层审查", "avoid ai slop design（长尾）"),
    ("• Is the Impeccable skill worth an hour? When the extra time pays off, and when a 2-minute page is fine.",
     "Impeccable skill 值不值一个小时：什么时候值得，什么时候两分钟的页面就够了", "impeccable skill（主）"),
]
WATCH = ("Watch next\n"
         "• Another skill that makes your AI ask questions before it builds: https://youtu.be/yrp9mIYF1zM\n"
         "• Make a Claude Code rule actually run every time with hooks: https://youtu.be/iRQZBdEWTuk\n"
         "• More breakdowns like this in the \"Claude Code & Codex Tips\" playlist: https://www.youtube.com/playlist?list=PLWlAJQfJHHRQ\n\n"
         "New here? Subscribe for one AI coding tool explained in plain English every week: "
         "https://www.youtube.com/channel/UCcOq1sHODAc4UTiGGc8_5hw?sub_confirmation=1")
SOURCES = ("Sources\n"
           "• Impeccable, the open-source front-end design skill: https://github.com/pbakaus/impeccable and https://impeccable.style\n"
           "• Don Norman on affordance (The Design of Everyday Things), Robin Williams on contrast (The Non-Designer's Design Book), Dieter Rams (\"Less, but better\"), Massimo Vignelli (what is it, who is it for, where is it used). Their ideas are paraphrased.\n"
           "• The count of 67 AI design tells was the number on the Impeccable site at the time of capture; the list keeps changing.")
NOTES = ("Notes\n"
         "The two landing pages, the interview, the dice roll, the decision page and the timings are retold from one public test of the skill; they were described, not re-run for this video. "
         "Every web page, chat window and file on screen is an illustration recreated for this video (marked Illustration on screen), not a screenshot or recording. "
         "The 2-minute and more-than-an-hour timings are as reported by the tester.")
SUBSCRIBE = ("If you enjoyed this video, please like, share, save, and subscribe. "
             "If there's something you'd like me to cover, leave it in the comments.")
HASHTAGS = ["#ImpeccableSkill", "#ClaudeCode", "#AICoding", "#AISlop"]
HASHTAGS_ZH = ["主关键词 impeccable skill", "本期工具 Claude Code", "大类话题「AI 写代码」", "长尾话题 AI slop"]

CHAPTERS = [
    ("P01", "The Name Test for an AI-Made Page", "AI 做的页面：换名测试"),
    ("P05", "AI Design Tells Change Every Year", "AI 味的长相每年都在变"),
    ("P10", "Good Design in One Sentence, 4 Checks", "一句话讲好设计，4 条检查"),
    ("P13", "Check 1: Does What It Looks Like", "检查 1：长什么样就能做什么"),
    ("P18", "Check 2: One Clear Hero", "检查 2：一个明确的主角"),
    ("P23", "Check 3: Nothing Without a Job", "检查 3：没有无用之物"),
    ("P28", "Check 4: Made for These People", "检查 4：为这群人而做"),
    ("P33", "Why AI Gives You the Average Page", "为什么 AI 交出平均值"),
    ("P35", "Impeccable Skill: Interview Before Code", "Impeccable skill：先访谈再写代码"),
    ("P41", "A Lighthouse, a Die Roll, a Decision", "一座灯塔、一次掷骰、一页决策"),
    ("P49", "A Ban List and 2 Reviews", "一份禁令清单和两层审查"),
    ("P54", "Same Brief, Different Result?", "同一份需求，结果真的不同吗"),
    ("P58", "Is an Hour Worth It vs 2 Minutes?", "一个小时对两分钟，值不值"),
    ("P62", "Turn Your Know-How Into a Skill", "把你这一行的门道写成 skill"),
]

TAGS = ["impeccable skill", "impeccable", "impeccable claude skill", "impeccable design skill", "impeccable skill tutorial",
        "impeccable skill codex", "claude code design skill", "claude code frontend design", "frontend design skill",
        "ai website design", "ai generated website design", "avoid ai slop design", "ai slop", "claude skills design",
        "vibe coding website design", "claude code", "ai coding", "impeccable skillz", "impecable skill"]

PINNED = ("Cover the name on your last AI-made page. Could it belong to anyone? Tell me below.\n"
          "Next: Another skill that makes your AI ask questions first → https://youtu.be/yrp9mIYF1zM")

KW = [
    ("impeccable skill", "Impeccable 这个 skill", "主", "是（种子 “impeccable skill” 14 条：skills claude code、skill in claude、claude design、how to use、for codex、tutorial、install…）",
     "跑过 search：10 条；播放 1.6K–134K；最新 2w ago、最老 7mo ago；频道：Chase AI 134K / 78K、Better Stack 53K、lustoykov 35K、Nuno Tavares 32K、AI Engineer 31K、Net Ninja 31K、Alex so yes 8.1K、Release Radar AI 2.1K、Lite AI Lab 1.6K",
     "本期主角，联想最丰富；前排一半是 1.6K–35K 的小频道，第 2、4、9 条只有 2.1K、1.6K、8.1K。前 10 全是「最强设计 skill / 告别 AI slop」的同质说法，没有人讲「它值不值一个小时」和「为什么掷骰子」。选为主关键词"),
    ("claude code design skill", "Claude Code 设计 skill", "次", "是（种子 “claude code design” 第 2 条）",
     "跑过 search：播放 40K–486K，AI LABS 486K、Nate Herk 441K、Griffin Wooldridge 362K，前排强",
     "前排强，只放描述要点 3 和标签"),
    ("ai website design", "AI 网站设计", "次", "是（种子本身；还有 skills、claude、workflow）", "未跑", "描述要点 2；标签"),
    ("avoid ai slop design", "避开 AI 味设计", "长尾", "是（种子 “ai design slop”：avoid / anti / fix ai slop design）",
     "跑过 search：播放 1.4K–725K，和主题直接相关的 8.7K–83K，多数 1–3 个月",
     "描述要点 4；标签；话题标签 #AISlop"),
    ("impeccable claude skill", "Impeccable Claude skill", "长尾", "是（种子 “impeccable”）", "同主关键词", "标签"),
    ("impeccable design skill", "Impeccable 设计 skill", "长尾", "是（种子 “impeccable design”）", "未跑", "标签"),
    ("impeccable skill tutorial", "Impeccable skill 教程", "长尾", "是（种子 “impeccable skill”）", "未跑", "标签"),
    ("impeccable skill codex", "Impeccable skill 用在 Codex", "长尾", "是（种子 “impeccable skill”：for codex、in codex）", "未跑", "描述第 1 行提到 Codex；标签"),
    ("claude code frontend design", "Claude Code 前端设计", "长尾", "是（种子本身；还有 skill、plugin）",
     "跑过 search：播放 23K–1.4M，前排强", "只进标签"),
    ("ai generated website design", "AI 生成网站的设计", "长尾", "是（种子 “ai generated website”）", "未跑", "描述要点 1；标签"),
    ("vibe coding website design", "Vibe coding 做网站的设计", "长尾", "是（种子 “vibe coding design”）", "未跑", "只进标签（口播没说 vibe coding）"),
    ("ai slop", "AI 垃圾内容 / AI 味", "不进标题", "是（但联想多是视频、音乐、梗图）", "未跑", "泛词，联想偏娱乐；只在描述里用一次加话题标签"),
]

UPLOAD = [
    ("标题", "第 1 套：Impeccable Skill Took an Hour. Plain AI Took 2 Minutes（《发布包.md》第 4 节标题 1）", "本期第 4 节；publish.md「交付形态」", False),
    ("缩略图", "第 1 套：大文件库 episodes/02-impeccable/publish/thumb-a.png（FAST vs [GOOD]）", "本期第 7 节；期目录 media.sha256", False),
    ("测试和比较（Test & compare）", "另外两套：缩略图 B 配标题 2，缩略图 C 配标题 3，上传后在 Studio 里设置", "publish.md「交付形态」", False),
    ("描述", "publish/description.txt 全文（含转化部分、章节、出处、说明、订阅引导、话题标签）", "本期第 5.1 节；publish.md「描述」", False),
    ("播放列表", "Claude Code & Codex Tips（PLWlAJQfJHHRQ）：标题主角是工具（Impeccable skill）→ Tips", "publish.md「上传设置」播放列表规则", False),
    ("受众", "不是专为儿童打造", "publish.md「上传设置」", False),
    ("年龄限制", "无", "publish.md「上传设置」", False),
    ("付费宣传", "无", "publish.md「上传设置」", False),
    ("AI 合成内容披露", "否（旁白是频道主本人授权的克隆声音，画面是手绘动画和示意网页；没有逼真的合成人像或他人声音）", "publish.md「上传设置」", False),
    ("标签", "《发布包.md》第 5.3 节", "本期第 5.3 节", False),
    ("视频语言、标题和描述的语言", "英语", "publish.md「上传设置」", False),
    ("字幕", "publish/02-impeccable.en.srt，英语（en），默认不显示", "本期第 5.4 节", False),
    ("许可与嵌入", "标准 YouTube 许可，允许嵌入", "publish.md「上传设置」", False),
    ("分类", "科学和技术（28）", "publish.md「上传设置」", False),
    ("评论", "开启", "publish.md「上传设置」", False),
    ("置顶评论", PINNED.replace("\n", " ／ "), "publish.md 置顶评论模板；问题取自 P65 “cover the name”", False),
    ("片尾画面元素", "推荐视频 yrp9mIYF1zM（How to Use Matt Pocock Skills v1.3: What's New After /grill-me，同样是让 AI 先问问题的 skill）左上 (40, 24)，倒数 8.0 秒到结束；订阅头像右下，倒数 8.5 秒到结束", "publish.md「上传设置」片尾画面元素", False),
    ("可见性", "私享 + 定时公开，北京时间 03:00，同日只一条长视频。具体日期待主编在确认点 2 定：第七期已排 2026-12-12 03:00，最早建议 2026-12-13（周日）03:00（UTC 2026-12-12T19:00:00Z），上传前再用只读 API 核一次当天没有别的长视频", "publish.md「上传设置」可见性", True),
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
    w = json.loads((EP / DATA / "words.json").read_text())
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
    ap.add_argument("--film", default="02-impeccable-full-p01-p65-v9.mp4")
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
    banned = sc["names"] + sc["channels"] + sc["titles"] + sc["links"] + ["陳", "沒有AI味", "深度解析"]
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
                       "sources_zh": "出处：Impeccable 开源项目的 GitHub 和官网；Don Norman（可供性）、Robin Williams（对比）、Dieter Rams（少而精）、Massimo Vignelli（三问）的观点为转述；67 条是取材时官网的数字。按主编要求不写原片作者和原片出处。",
                       "notes_zh": "说明：两版落地页、访谈、掷骰、决策页和用时都转述自一次公开测试，本片没有重做；画面里所有网页、对话窗口和文件都是本片重建的示意（屏上标 Illustration），不是截图或录屏；两分钟和一个多小时是测试者报告的数字。",
                       "subscribe_zh": "订阅引导：固定段落。"},
        "hashtags": HASHTAGS, "hashtags_zh": HASHTAGS_ZH, "tags": TAGS, "tags_yt": yt_tag_len(TAGS), "shorts": [],
        "kw": {"rows": [dict(zip(["kw", "zh", "role", "suggest", "top", "why"], r)) for r in KW], "meta": {"date": "2026-12-09"}},
        "main": MAIN_KW, "upload": [list(u) for u in UPLOAD], "thumbs": thumbs,
        "film": f"file://{MEDIA}/episodes/{EPN}/full-v9/{args.film}", "srt": srt,
        "avatar": old["avatar"], "duration": duration, "pinned": PINNED,
    }
    html = tpl[: tpl.index("const D = ")] + "const D = " + json.dumps(D, ensure_ascii=False) + ";\n" + tpl[tpl.index("\nconst $ = ") + 1:]
    dur = f"{int(duration) // 60}:{int(duration) % 60:02d}"
    subs = [
        ("<title>第一期发布包预览</title>", "<title>第二期发布包预览</title>"),
        ("<h1>第一期《Page Three》发布包预览</h1>", "<h1>第二期《Impeccable》发布包预览</h1>"),
        ('<div class="box"><b>主编 2026-12-06 已确认：三套全上 YouTube「测试和比较」（Test &amp; compare）</b>，第 1 套作默认。上传步骤见第 6 块「上传设置清单」。</div>',
         '<div class="box"><b>成片 v9（reg-18-674ca15cb047，14:38）主编已通过。本页待主编拍板：选标题和缩略图（默认三套全上 YouTube「测试和比较」（Test &amp; compare），推荐 A 套作默认）</b>；公开日期待定，最早建议北京时间 <b>2026-12-13（周日）03:00</b>（第 6 块「可见性」）。确认前不上传。</div>'),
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
         "<h2>7. 确认方式</h2>\n<div class=\"box\"><p>默认三套全上「测试和比较」：A 配标题 1（默认）、B 配标题 2、C 配标题 3。审片工作台只登记成片，发布包不在那里确认：直接回一句话，例如“选 A 套，三套都上，12-13 03:00 公开”，或“去掉 C 套，B 套排第一，描述第二条要点改成……”。确认后才上传。</p></div>"),
        ('<span class="dur">10:37</span>', f'<span class="dur">{dur}</span>'),
        (".serp img{", ".serp3{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.serp3 img{width:100%;border:1px solid var(--line);border-radius:6px}\n@media (max-width:760px){.serp3{grid-template-columns:1fr}}\n.serp img{"),
        ("zh:'中文释义：开头两行说“怎样对 AI 更有野心，先从比‘填模板’更好的问题开始；本片讲解 Felix Rieseberg 的文章，给出把更大的活交给 AI 的四个角度”。要点：'",
         "zh:'中文释义：开头两行说“Impeccable skill 让 Claude Code 或 Codex 这类 AI 编程助手像设计师一样做设计，落地页不再一看就是 AI 做的；同一份需求，普通 AI 两分钟，Impeccable 一个多小时，本片讲这一小时换来了什么”。要点：'"),
        ("zh:'主关键词、次关键词、长尾词，加三个常见拼错（felix riesberg、felix reiseberg、how to be more ambitous with ai）。'",
         "zh:'主关键词、次关键词、长尾词，加两个常见拼错（impeccable skillz 是搜索联想里的常见写法，impecable skill 是拼错）。'"),
        ("D.shorts.forEach(s => blocks.push({h:`Shorts 候选 ${s.id} 建议标题`, text:s.title, zh:s.zh}));",
         "blocks.push({h:'置顶评论（公开后用频道账号发并置顶）', text:D.pinned, zh:'问题：把你上一个 AI 做的页面名字遮住，它能属于任何一家公司吗？评论区告诉我。下一条：另一个让 AI 先问问题的 skill。'});"),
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
