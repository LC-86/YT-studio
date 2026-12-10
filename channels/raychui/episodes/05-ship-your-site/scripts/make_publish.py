"""第五期发布包：材料的唯一来源。写出 publish/preview.html，打印各项字符数和核对结果。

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
MAIN_KW = "how to deploy a website"

TITLES = [
    {"id": 1, "set": "A", "pattern": "L1 讲清楚句（搜索词 + 分钟数）",
     "text": "How to Deploy a Website, Explained in 12 Minutes",
     "zh": "怎么把网站部署上线，12 分钟讲清楚",
     "idea": "搜索词原样打头，承诺 12 分钟讲清楚（成片 11:52）。缩略图 A「JUST [3] THINGS」给出讲清楚的骨架：租店面、搬厨房、挂招牌，标题不重复。",
     "thumb": "a"},
    {"id": 2, "set": "B", "pattern": "L1 变体（搜索词 + 点名工具）",
     "text": "How to Deploy a Website You Built With Claude Code",
     "zh": "用 Claude Code 做的网站，怎么部署上线",
     "idea": "接住联想词 “how to deploy a website from claude”，点名 Claude Code，对准用 AI 做出东西却发不出去的人。缩略图 B「LINK SENT / [BROKEN]」+ localhost:3000 画出卡住的那一刻。",
     "thumb": "b"},
    {"id": 3, "set": "C", "pattern": "C 反差（只在我电脑上能开 vs 人人能开）",
     "text": "How to Deploy a Website That Only Works on 1 Laptop",
     "zh": "只在一台笔记本上能开的网站，怎么部署给所有人",
     "idea": "“只在一台电脑上能开”对着“部署后人人能开”。缩略图 C「WORKS ON [MINE]」把笔记本能开、朋友手机打不开左右对比。",
     "thumb": "c"},
]

THUMBS = {
    "a": {"copy": ["JUST [3] THINGS", "标签 RENT / MOVE / HANG", "只要 3 件事；租 / 搬 / 挂"], "layout": "K4 三物件"},
    "b": {"copy": ["LINK SENT", "[BROKEN]", "标签 localhost:3000；链接发了，打不开"], "layout": "K2 大物件"},
    "c": {"copy": ["WORKS ON [MINE]", "标签 MY LAPTOP / MY FRIEND", "我这能开；我的笔记本 / 朋友的手机"], "layout": "K3 对比"},
}

HEAD = ("How to deploy a website when your app only works on localhost 3000? If you built something with Claude Code "
        "or another AI tool, this plain-English guide shows what deploying means and how to pick hosting, no coding background needed.")
BULLETS = [
    ("• Why localhost 3000 opens on your laptop but shows \"This site can't be reached\" on a friend's phone",
     "为什么 localhost 3000 在自己笔记本上能开，在朋友手机上显示“无法访问此网站”", "localhost 3000（次）"),
    ("• What deploying really means: rent a storefront that never closes, move the kitchen in, and hang a sign",
     "部署到底是什么：租一个不打烊的店面、把厨房搬进去、挂上招牌", "deploy a website（次）"),
    ("• Three ways to get an always-on computer: a machine at home, a VPS, or a managed hosting platform",
     "拿到一台常开电脑的三种办法：家里放一台、租一台 VPS、用托管平台", "website hosting for beginners（长尾）"),
    ("• Frontend vs backend explained for beginners, plus static vs dynamic websites and one project vs two",
     "给新手讲前端和后端，再讲静态网站和动态网站、一个项目还是两个", "frontend vs backend explained for beginners / static vs dynamic websites（长尾）"),
    ("• Serverless vs always-on servers, and the three hosting boxes: static, serverless full-stack, and always-on",
     "无服务器和常开服务器，以及三种托管：静态、无服务器全栈、常开", "serverless vs server（长尾）"),
]
WATCH = ("Watch next\n"
         "• What your AI means by commit, branch and PR, the GitHub basics every deploy starts from: https://youtu.be/ixc_QZZPF7U\n"
         "• What your AI checks before it merges and ships a change: https://youtu.be/-4HO6ZOc1dg\n"
         "• More breakdowns like this in the \"AI Coding for Beginners (No Coding Background)\" playlist: https://www.youtube.com/playlist?list=PLei24p6zWM9o\n\n"
         "New here? Subscribe for one AI coding tool explained in plain English every week: "
         "https://www.youtube.com/channel/UCcOq1sHODAc4UTiGGc8_5hw?sub_confirmation=1")
SOURCES = ""
NOTES = ("Notes\n"
         "Sam and the budgeting app are a made-up example. The app screens, terminal windows, browser pages and the "
         "\"can't be reached\" message in this video are hand-drawn illustrations, not screen recordings. Hosting features, "
         "free tiers and prices change; check each platform's current docs before you pick one. Getting a site online is not "
         "the same as making it secure; a real production app needs its own security work.")
SUBSCRIBE = ("If you enjoyed this video, please like, share, save, and subscribe. "
             "If there's something you'd like me to cover, leave it in the comments.")
HASHTAGS = ["#HowToDeployAWebsite", "#ClaudeCode", "#VibeCoding"]
HASHTAGS_ZH = ["主关键词 how to deploy a website", "本期工具 Claude Code", "大类话题「Vibe Coding」"]

# 章节：每段第一句的句首时间（成片 data-final/words.json）
CHAPTERS = [
    ("P01", "Works on My Laptop, Fails on a Phone", "我电脑上能开，朋友手机打不开"),
    ("P03", "What Localhost 3000 Really Means", "localhost 3000 到底指什么"),
    ("P08", "What Deploying a Website Means: 3 Things", "部署网站是什么意思：3 件事"),
    ("P13", "3 Ways to Get an Always-On Computer", "拿到常开电脑的 3 种办法"),
    ("P16", "How to Choose Hosting: Need a Back End?", "怎么选托管：要不要后端"),
    ("P18", "Static Websites and CDNs", "静态网站和 CDN"),
    ("P21", "One Project or Two? Full-Stack vs Split", "一个项目还是两个：全栈和前后端分离"),
    ("P24", "Serverless vs Always-On Servers", "无服务器和常开服务器"),
    ("P27", "3 Hosting Boxes, Then Deploy With MCP", "三种托管，再用 MCP 部署"),
    ("P31", "Online Doesn't Mean Safe. Which Box?", "上线不等于安全；你的项目在哪个盒子"),
]

TAGS = ["how to deploy a website", "deploy a website", "localhost 3000", "localhost to public url",
        "how to deploy a website with backend", "how to deploy a website from claude", "deploy claude code app",
        "frontend vs backend explained for beginners", "static vs dynamic websites", "serverless vs server",
        "website deployment", "website hosting for beginners", "vibe coding deploy", "claude code",
        "how to deploy a webiste"]

PINNED = ("Your last AI project: static, serverless, or always-on box? Tell me below.\n"
          "Next: what your AI means by commit, branch and PR → https://youtu.be/ixc_QZZPF7U")

KW = [
    ("how to deploy a website", "怎么部署网站", "主", "是（种子 “how to deploy a website” 第 1 条；后接 vercel、netlify、from claude、with backend 等）",
     "跑过 search（2026-12-09）：播放 625–2.8M；最新 3h ago、最老 6y ago；频道：Smoljames 117K（3y）、SuperSimpleDev 2.8M（4y）、Cybernews 18K、Cybernews Reviews 4.7K、The Adiga 652K、freeCodeCamp 2.5M（6y）、WPTuts 753、Fireship 622K（5y）、Deploy & Destroy 625、Mikey No Code 183K",
     "本期问题原样就是这句；前排一半是 3–6 年前的老片，也有 625、753 播放的小频道，排得进；没有一条从“localhost 为什么别人打不开”讲起、给不写代码的人选托管。**选为主关键词**"),
    ("localhost 3000", "localhost 3000", "次", "是（种子 “localhost” 第 2 条）", "未跑",
     "本期第 1 章的起点（P04–P06）；描述开头、要点第 1 条、缩略图 B 标签、标签"),
    ("localhost to public url", "把 localhost 变成公开网址", "次", "是（种子 “localhost” 第 3 条；还有 …free）",
     "跑过 search：播放 169–218K；最新 2mo ago、最老 5y ago；多是 ngrok、Cloudflare Tunnel 的操作教程",
     "前排讲隧道工具，本期讲的是为什么要部署、怎么选托管；只进标签"),
    ("deploy a website", "部署网站", "次", "是（种子 “deploy a website” 第 2 条）", "同主关键词的结果页（见上）", "描述要点第 2 条、标签"),
    ("how to deploy a website from claude", "Claude 做的网站怎么部署", "长尾", "是（种子 “how to deploy a website” 第 4 条）", "未跑（“…from claude” 的搜索被人机验证挡住，没有绕过）", "标题 2 的角度；标签"),
    ("how to deploy a website with backend", "带后端的网站怎么部署", "长尾", "是（同上，第 7 条）", "未跑", "第 4 章讲要不要后端；标签"),
    ("deploy claude code app", "部署 Claude Code 做的应用", "长尾", "是（种子本身）", "未跑", "标签"),
    ("frontend vs backend explained for beginners", "给新手讲前端和后端", "长尾", "是（种子 “frontend vs backend” 第 7 条）", "未跑", "P17 前端是大堂、后端是厨房；描述要点第 4 条、标签"),
    ("static vs dynamic websites", "静态网站和动态网站", "长尾", "是（种子第 1 条）", "未跑", "第 5 章；描述要点第 4 条、标签"),
    ("serverless vs server", "无服务器和服务器", "长尾", "部分（联想 “serverless vs server architecture”、“serverless vs serverful”）", "未跑", "第 7 章；描述要点第 5 条、标签"),
    ("website hosting for beginners", "新手的网站托管", "长尾", "部分（“website deployment and hosting”）", "未跑", "描述要点第 3 条、标签"),
    ("vibe coding deploy", "Vibe coding 部署", "长尾", "是（种子本身）", "未跑", "话题标签 #VibeCoding；标签"),
    ("how to deploy a website on vercel", "在 Vercel 上部署网站", "不选", "是（第 2 条）", "未跑", "本期不点名具体平台，选了文不对题"),
]

UPLOAD = [
    ("标题", "第 1 套：How to Deploy a Website, Explained in 12 Minutes（《发布包.md》第 4 节标题 1）", "本期第 4 节；频道档案「交付形态」", False),
    ("缩略图", "第 1 套：大文件库 episodes/05-ship-your-site/publish/thumb-a.png（JUST [3] THINGS）", "本期第 7 节；publish/media.sha256", False),
    ("测试和比较（Test & compare）", "另外两套：缩略图 B 配标题 2，缩略图 C 配标题 3。第 13 步在 Studio 里设置；结果出来由主编看", "频道档案「交付形态」", False),
    ("描述", "《发布包.md》第 5.1 节全文（含转化部分、章节、说明、订阅引导、话题标签）", "本期第 5.1 节；频道档案「描述」", False),
    ("播放列表", "AI Coding for Beginners (No Coding Background)（PLei24p6zWM9o）：给不写代码的人讲部署的概念和思路", "频道档案「上传设置」播放列表归属规则", False),
    ("受众", "不是专为儿童打造", "频道档案「上传设置」", False),
    ("年龄限制", "无", "频道档案「上传设置」", False),
    ("付费宣传", "无", "频道档案「上传设置」", False),
    ("AI 合成内容披露", "否（旁白是频道主本人授权的克隆声音，画面是手绘动画；本期没有逼真的合成人像或他人声音）", "频道档案「上传设置」", False),
    ("标签", "《发布包.md》第 5.3 节", "本期第 5.3 节", False),
    ("视频语言、标题和描述的语言", "英语", "频道档案「上传设置」", False),
    ("字幕", "publish/05-ship-your-site.en.srt，英语（en），默认不显示", "本期第 5.4 节", False),
    ("许可与嵌入", "标准 YouTube 许可，允许嵌入", "频道档案「上传设置」", False),
    ("分类", "科学和技术（28）", "频道档案「上传设置」", False),
    ("评论", "开启", "频道档案「上传设置」", False),
    ("置顶评论", PINNED.replace("\n", " ／ "), "频道档案「上传设置」置顶评论模板", False),
    ("片尾画面元素", "推荐视频 ixc_QZZPF7U（GitHub for Vibe Coding：commit、branch、PR 讲清楚，部署前一步）左上 (40, 24)，倒数 8.0 秒到结束；订阅头像右下，倒数 8.5 秒到结束（方案 B1）", "频道档案「上传设置」片尾画面元素", False),
    ("可见性", "私享 + 定时公开，北京时间 03:00；哪天公开照本周公开时间表", "频道档案「上传设置」可见性", False),
]


def banned_names() -> list[str]:
    """禁用名单：仓库外 sources/ 下每个选题目录名是「作者-原片标题-视频 ID」，三段都不许出现在发布材料里。
    名字只在运行时读，不写进仓库。"""
    out = []
    roots = [EP.parents[3] / "sources", Path("/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/sources")]
    for d in (x for r in roots if r.is_dir() for x in r.glob("*-*")):
        parts = d.name.split("-")
        out += [parts[0], parts[-1], "-".join(parts[1:-1])]
    return [x for x in out if len(x) >= 3]


BANNED = banned_names()


def description(chapter_lines: list[str]) -> str:
    return "\n\n".join([
        HEAD,
        "\n".join(b[0] for b in BULLETS),
        WATCH,
        "Chapters\n" + "\n".join(chapter_lines),
        *([SOURCES] if SOURCES else []),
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
    ap.add_argument("--film", default="ep05-v3.mp4")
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
    srt = (EP / "publish/05-ship-your-site.en.srt").read_text()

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
    banned = BANNED
    blob = desc + json.dumps(TITLES) + " ".join(TAGS) + srt + PINNED
    report.append(f"禁用名单命中：{[b for b in banned if b in blob]}")

    tpl = TEMPLATE.read_text()
    old = json.loads(re.search(r"const D = (\{.*?\});\n", tpl, re.S).group(1))
    thumbs = {}
    for k, v in THUMBS.items():
        thumbs[k] = {"src": f"file://{MEDIA}/episodes/05-ship-your-site/publish/thumb-{k}.png", "copy": v["copy"]}
    D = {
        "titles": TITLES, "recommended": 1, "chapters": chapters, "description": desc,
        "desc_parts": {"head": HEAD, "bullets": [[b[0], b[1]] for b in BULLETS],
                       "sources_zh": "出处：本期没有引用第三方资料，不写出处段。",
                       "notes_zh": "说明：Sam 和记账 App 是虚构示例；App 画面、终端、浏览器页面和“无法访问”提示都是手绘示意，不是录屏；托管功能、免费额度和价格会变，选之前看平台当前文档；上线不等于安全，正式产品要单独做安全。",
                       "subscribe_zh": "订阅引导：固定段落。"},
        "hashtags": HASHTAGS, "hashtags_zh": HASHTAGS_ZH, "tags": TAGS, "tags_yt": yt_tag_len(TAGS), "shorts": [],
        "kw": {"rows": [dict(zip(["kw", "zh", "role", "suggest", "top", "why"], r)) for r in KW], "meta": {"date": "2026-12-09"}},
        "main": MAIN_KW, "upload": [list(u) for u in UPLOAD], "thumbs": thumbs,
        "film": f"file://{MEDIA}/episodes/05-ship-your-site/film/{args.film}", "srt": srt,
        "avatar": old["avatar"], "duration": duration, "pinned": PINNED,
    }
    html = tpl[: tpl.index("const D = ")] + "const D = " + json.dumps(D, ensure_ascii=False) + ";\n" + tpl[tpl.index("\nconst $ = ") + 1:]
    dur = f"{int(duration) // 60}:{int(duration) % 60:02d}"
    subs = [
        ("<title>第一期发布包预览</title>", "<title>第五期发布包预览</title>"),
        ("<h1>第一期《Page Three》发布包预览</h1>", "<h1>第五期《Ship Your Site》发布包预览</h1>"),
        ('<div class="box"><b>主编 2026-12-06 已确认：三套全上 YouTube「测试和比较」（Test &amp; compare）</b>，第 1 套作默认。上传步骤见第 6 块「上传设置清单」。</div>',
         '<div class="box"><b>待主编确认（确认点 2，和成片一起看）：默认三套全上 YouTube「测试和比较」（Test &amp; compare）</b>，第 1 套作默认。确认方式见页面最后。</div>'),
        ("<h2>2. 文字材料</h2>",
         '<h2>2. 真实搜索结果对比</h2>\n<p>「how to deploy a website」真实搜索结果页，第 2 条换成本期。同一主题的三张截自同一次打开的结果页，前后竞品相同。</p>\n'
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
         "zh:'中文释义：开头两行说“你的应用只在 localhost 3000 上能开，怎么部署上线？用 Claude Code 或别的 AI 工具做出东西的人，这里用大白话讲清楚部署是什么、怎么选托管，不用会写代码”。要点：'"),
        ("zh:'主关键词、次关键词、长尾词，加三个常见拼错（felix riesberg、felix reiseberg、how to be more ambitous with ai）。'",
         "zh:'主关键词、次关键词、长尾词，加一个常见拼错（how to deploy a webiste）。'"),
        ("D.shorts.forEach(s => blocks.push({h:`Shorts 候选 ${s.id} 建议标题`, text:s.title, zh:s.zh}));",
         "blocks.push({h:'置顶评论（公开后用频道账号发并置顶）', text:D.pinned, zh:'问题：你上一个 AI 项目落在静态、无服务器还是常开的盒子？评论区告诉我。下一条：AI 说的 commit、branch、PR 是什么意思。'});"),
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
