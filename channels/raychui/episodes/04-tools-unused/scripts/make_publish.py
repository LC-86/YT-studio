"""第四期发布包：材料的唯一来源。写出 publish/preview.html、publish/description.txt，打印各项字符数和核对结果。

    python3 -I scripts/make_publish.py [--film <成片文件名>]

全部文字照抄 publish/发布包.md（标题第 4 节、描述第 5.1 节、章节第 5.2 节、标签第 5.3 节、
话题标签第 5.3b 节、关键词第 3 节、缩略图第 7 节、上传设置和置顶评论第 9 节）；生成的描述与第 5.1 节
代码块逐字比对，不一致就报错。

预览页的样式和脚本沿用第一期预览页（channels/raychui/episodes/01-page-three/publish/preview.html），
本脚本只换数据和几处文字；频道头像取第一期页面里已内嵌的 96×96 正式头像。移植自第三期同名脚本。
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
DOC = EP / "publish/发布包.md"
SLUG = "04-tools-unused"
MAIN_KW = "claude code skills"

TITLES = [
    {"id": 1, "set": "A", "pattern": "H2 结果句（数字收尾）",
     "text": "33 Claude Code Skills and 76 Tools, 0 Used in 28 Runs",
     "zh": "33 个 Claude Code 技能加 76 个工具，28 次运行里用了 0 次",
     "idea": "用最硬的数字（用了 0 次）。缩略图 a「33 SKILLS / USED [0]」：33 个技能没人动过；和标题的「0 Used in 28 Runs」互补，图给「落灰」的画面。",
     "thumb": "a"},
    {"id": 2, "set": "B", "pattern": "H1 反应句 <点名词> just <判断>",
     "text": "Claude Code Skills and MCP Servers Just Sat There",
     "zh": "Claude Code 的技能和 MCP 服务器就那么干坐着",
     "idea": "用工具名打头、下一个「干坐着」的判断，带次关键词 MCP。缩略图 b「PAID FOR / [TEA]」：闲着也要钱；标题说「干坐着」，图说「还在收钱」。",
     "thumb": "b"},
    {"id": 3, "set": "C", "pattern": "对决句（满配 vs 空白）",
     "text": "33 Claude Code Skills vs None, Same Score, 0 Calls",
     "zh": "33 个 Claude Code 技能对什么都不装：同样的成绩，0 次调用",
     "idea": "把满配和空白对着放，带出「成绩一样」。缩略图 c「LOADED vs [EMPTY]」：塞满和空着拿一样的对勾；标题说 Same Score，图让人一眼看见两个一样的勾。",
     "thumb": "c"},
]

THUMBS = {
    "a": {"copy": ["33 SKILLS", "USED [0]", "33 个技能 / 用了 0 次"], "layout": "K1 举牌"},
    "b": {"copy": ["PAID FOR", "[TEA]", "花钱请人喝茶"], "layout": "K2 大物件"},
    "c": {"copy": ["LOADED vs [EMPTY]", "标签 33 SKILLS / NOTHING", "满配 vs 空白；标签 33 个技能 / 什么都没装"], "layout": "K3 对比"},
}

HEAD = ("Do Claude Code skills and MCP servers make it dumber? In one public test, a fully loaded setup did the same "
        "everyday jobs as an empty one. It scored the same, cost more, and used none of its 33 skills and 76 tools in 28 runs.")
# （英文要点，中文释义，带的关键词）——第 5.1 节「中文释义」和「关键词落点」
BULLETS = [
    ("• Why Claude Code skills and MCP servers barely touch the context window: 25,300 vs 26,800 tokens out of one million, because Claude only loads a table of contents.",
     "为什么技能和 MCP 几乎不占上下文：100 万里 25,300 对 26,800，因为 Claude 只加载目录", "claude code skills and mcp（长尾）、mcp servers（次）"),
    ("• What happened when the Superpowers Claude Code plugin told Claude it \"absolutely must\" use its skills: skill calls zero, tool calls zero, while the median cost per job rose 40 to 83 percent.",
     "Superpowers 插件对 Claude 喊「absolutely must」用它的技能，结果技能调用 0、工具调用 0，按中位数每题贵 40%–83%", "superpowers claude code（次）、superpowers claude code plugin（长尾）"),
    ("• One line in CLAUDE.md fixed a spreadsheet job that all eight runs had failed. The CLAUDE.md file best practice behind it: write only what Claude can't see in the code.",
     "CLAUDE.md 里一行修好了 8 次全错的表格题；背后的写法：只写 Claude 从代码里看不到的东西", "claude md file best practices（长尾）"),
    ("• Claude Code skills vs MCP, used as a pair: a store's own MCP server plus a three-line skill got the top refund customers right in all three runs.",
     "技能和 MCP 配成一对：网店自己的 MCP 加三行技能，退款前三名三次全对", "claude code skills vs mcp（次）"),
    ("• Claude Code hooks explained: why exit code 2, not 1, actually sends Claude back to fix it.",
     "Hook 讲清楚：为什么退出码 2 而不是 1 才会把 Claude 叫回去修", "claude code hooks（次）、claude code exit code 2（长尾）"),
]
WATCH = ("Watch next\n"
         "• Ask AI to prepare decisions, not fill in templates: https://youtu.be/hSCRiJhorjE\n"
         "• WATCH_NEXT_2_PLACEHOLDER\n"
         "• More breakdowns like this in the \"Claude Code & Codex Tips\" playlist: https://www.youtube.com/playlist?list=PLAYLIST_ID_PLACEHOLDER\n\n"
         "New here? Subscribe for one AI coding tool explained in plain English every week: "
         "https://www.youtube.com/channel/UCcOq1sHODAc4UTiGGc8_5hw?sub_confirmation=1")
SOURCES = ("Sources\n"
           "• The test retold here: one public comparison of a fully loaded and an empty Claude Code setup (28 runs on the loaded side, more than ninety runs in total). All results are as reported by the tester.\n"
           "• Lydia Hallie (Anthropic), a recent talk on writing instructions for Claude (AI Engineer talk recording). Quotes as cited in the video.\n"
           "• Claude Code documentation: CLAUDE.md and skills as \"a request, not a guarantee\", hooks and exit code 2, and the table of when to add what.\n"
           "• obra/superpowers on GitHub: the SessionStart text quoted in the video.\n"
           "• anthropics/skills on GitHub: the official skill pack, including the canvas-design skill quoted in the video.")
NOTES = ("Notes\n"
         "The terminals, receipts, spreadsheet, phone shortcut, game screens, store backend and settings files shown are "
         "illustrations rebuilt from the reported results, not recordings. The portrait of Lydia Hallie is a drawing. "
         "The experiments were not rerun for this video; they are retold.")
SUBSCRIBE = ("If you enjoyed this video, please like, share, save, and subscribe. "
             "If there's something you'd like me to cover, leave it in the comments.")
HASHTAGS = ["#ClaudeCodeSkills", "#MCP", "#AICoding", "#ClaudeCodeHooks"]
HASHTAGS_ZH = ["主关键词 claude code skills", "本期工具名 MCP", "大类话题「AI 编程」", "次关键词 claude code hooks"]

# 章节：每章第一段第一个词的开始时刻（成片 data-final/words.json），见 发布包.md 第 5.2 节
CHAPTERS = [
    ("P01", "33 Skills, 76 Tools, 0 Used", "33 个技能、76 个工具、用了 0 次"),
    ("P03", "Do Claude Code Skills Make It Dumber?", "技能会让 Claude Code 变笨吗？"),
    ("P07", "Did It Use Any of Them?", "它用了吗？"),
    ("P11", "What Idle Skills and MCP Cost", "闲着的技能和 MCP 花多少钱"),
    ("P16", "One CLAUDE.md Line It Couldn't See", "它看不到的那一行 CLAUDE.md"),
    ("P20", "The One Skill Rule Worth Keeping", "唯一值得留的那条技能规则"),
    ("P24", "Claude Code Skills vs MCP, as a Pair", "技能和 MCP 配成一对"),
    ("P30", "Hooks: Why Exit Code 2, Not 1", "Hook：为什么是退出码 2 不是 1"),
    ("P35", "When to Add What, Then Roll Call", "什么时候加什么，然后点名"),
]
EXPECTED_STAMPS = ["0:00", "0:31", "1:56", "3:06", "4:13", "5:23", "6:23", "8:13", "9:35"]

TAGS = ["claude code skills", "claude code mcp", "claude code skills vs mcp", "claude code skills and mcp",
        "claude code skills explained", "mcp servers", "superpowers claude code", "superpowers claude code plugin",
        "claude code plugins vs skills", "claude code hooks", "claude code hooks tutorial", "claude code exit code 2",
        "claude md", "claude md file best practices", "claude code tips", "claude skills", "claud code skills",
        "claude code skils"]

PINNED = ("After your roll call, how many of your skills and MCP servers are actually working: most, some, or almost none? Tell me below.\n"
          "Next: ask AI to prepare decisions, not fill in templates → https://youtu.be/hSCRiJhorjE")
PINNED_ZH = "点完名之后，你装的技能和 MCP 服务器里真正在干活的有多少：大部分、一些，还是几乎没有？下面告诉我。下一条：让 AI 帮你准备决定，而不是填模板 → 第一期链接。"

# 第 3 节关键词包：关键词｜中文｜角色｜在联想里出现吗｜前 10 概况｜为什么选或不选
KW = [
    ("claude code skills", "Claude Code 技能", "主", "是（种子词本身，联想 12 条）",
     "2.1K–2M；最新 5 小时前、最老 11 个月；官方 Claude、Matt Pocock、Nate Herk 等大频道，也有 2.1K、3.9K 的新片",
     "本期主角，观众原样敲的词；前排多是「Top N skills」清单，本期「装了 0 次用」是反着讲，有空位"),
    ("claude code mcp", "Claude Code MCP", "次", "是", "24K–1.8M；最新 1 个月、最老 1 年多；官方和教程大号", "本期另一半主角，量大，作次关键词"),
    ("claude code skills vs mcp", "技能和 MCP 对比", "次", "是",
     "274–352K；最新 1 个月、最老 1 年；IBM、Postman、Confluent 之外有 274、438、1K 的小频道", "正对本期第 6 章（两者配对），前排有小频道，好排"),
    ("superpowers claude code", "Superpowers 插件", "次", "是（第 0 步）", "第 0 步：215–142K；10 条里 6 条小于 2 万", "本期点名的技能包，第 0 步证据"),
    ("claude code hooks", "Claude Code 钩子", "次", "是", "未跑", "第 7 章主角"),
    ("claude code skills and mcp", "技能加 MCP", "长尾", "是", "未跑", "和本期说法一致"),
    ("claude code skills explained", "技能讲清楚", "长尾", "是", "未跑", "第 1 章菜单比喻"),
    ("claude code plugins vs skills", "插件对技能", "长尾", "是（第 0 步）", "未跑", "收尾点名插件"),
    ("superpowers claude code plugin", "Superpowers 插件", "长尾", "是", "未跑", "点名词变体"),
    ("claude code hooks tutorial", "钩子教程", "长尾", "是", "未跑", "第 7 章"),
    ("claude code exit code 2", "退出码 2", "长尾", "是（联想 3 条，本词在首位）", "未跑", "本期「那个数字」，搜的人少但完全对题"),
    ("claude md file best practices", "CLAUDE.md 写法", "长尾", "是", "未跑", "第 4 章一行 CLAUDE.md"),
    ("claude code mcp skills", "MCP 和技能", "长尾", "是", "未跑", "同义变体，只进标签"),
    ("too many mcp servers", "MCP 装太多", "不选", "否（联想 0 条）", "未跑", "没人这么搜"),
]

# 第 9 节上传设置清单：设置项｜填什么｜依据｜是否待确认
UPLOAD = [
    ("标题", "第 1 套：33 Claude Code Skills and 76 Tools, 0 Used in 28 Runs", "第 4 节；档案「交付形态」", False),
    ("缩略图", f"第 1 套：大文件库 episodes/{SLUG}/publish/thumb-a.png（33 SKILLS / USED [0]）", "第 7 节；publish/media.sha256", False),
    ("测试和比较（Test & compare）", "另两套：缩略图 b 配标题 2、c 配标题 3；上传后由第 13 步在 Studio 设置；结果出来由主编看，是否换默认由主编定", "档案「交付形态」「上传到 YouTube」", False),
    ("描述", "第 5.1 节全文（三处占位补齐后）", "第 5.1 节", False),
    ("播放列表", "Claude Code & Codex Tips（1 个；讲具体工具的用法和设置）。列表 ID 仓库里没有记录，第 13 步在 Studio 读出后填进描述的 PLAYLIST_ID_PLACEHOLDER", "档案「上传设置」播放列表", False),
    ("受众", "不是专为儿童打造", "档案", False),
    ("年龄限制", "无（Studio 核对）", "档案", False),
    ("付费宣传", "无", "档案", False),
    ("AI 合成内容披露", "否（旁白是本人授权克隆的本人声音，画面是手绘动画；无逼真合成人像、他人声音或仿真实事件。Lydia Hallie 只是手绘示意头像）", "档案「上传设置」", False),
    ("标签", "第 5.3 节（YouTube 计 425 / 500）", "第 5.3 节", False),
    ("视频语言、标题和描述语言", "英语", "档案", False),
    ("字幕", f"publish/{SLUG}.en.srt，英语，默认不显示", "第 5.4 节", False),
    ("许可与嵌入", "标准 YouTube 许可，允许嵌入", "档案", False),
    ("分类", "科学和技术（28）", "档案", False),
    ("评论", "开启（Studio 核对）", "档案", False),
    ("置顶评论", PINNED.replace("\n", " ／ "), "档案「上传设置」置顶评论模板", False),
    ("片尾画面元素", "推荐视频：第一期 https://youtu.be/hSCRiJhorjE（与 Watch next 第 1 条、置顶评论 Next 同一条；若第二、三期先公开且更相关，三处一起换），左上（40, 24），倒数 8.0 秒到结束；订阅圆标右下小炸脚边，倒数 8.5 秒到结束。Studio 里加", "档案方案 B1", False),
    ("可见性", "私享 + 定时公开；北京时间 03:00，公开日期按确认点 1 时间表", "档案「上传设置」可见性", False),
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


def doc_description() -> str:
    doc = DOC.read_text()
    m = re.search(r"^### 5\.1 描述\n.*?```text\n(.*?)\n```", doc, re.S | re.M)
    assert m, "发布包.md 第 5.1 节找不到 ```text 代码块"
    return m.group(1)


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
    ap.add_argument("--film", default=f"{SLUG}-full-v3.mp4")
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
        c["len_rounded"] = (int(chapters[i + 1]["start"]) if i + 1 < len(chapters) else int(duration)) - int(c["start"])
    stamps = [c["stamp"] for c in chapters]
    assert stamps == EXPECTED_STAMPS, (stamps, EXPECTED_STAMPS)
    desc = description(lines)
    doc_desc = doc_description()
    assert desc == doc_desc, "描述和发布包.md 第 5.1 节不一致"
    srt = (EP / f"publish/{SLUG}.en.srt").read_text()

    # 核对
    report = []
    for t in TITLES:
        t["len"] = len(t["text"])
        t["kw_end"] = t["text"].lower().replace("-", " ").find(MAIN_KW) + len(MAIN_KW)
        report.append(f"标题 {t['id']}：{t['len']} 字符，主关键词结束于第 {t['kw_end']} 个字符")
    report.append(f"描述 {len(desc)} 字符；含 < 或 >：{'<' in desc or '>' in desc}；与发布包.md 第 5.1 节逐字一致：{desc == doc_desc}")
    report.append(f"时长 {duration} 秒；章节：{len(chapters)} 章，最短 {min(c['len_rounded'] for c in chapters)} 秒，平均 {duration / len(chapters):.1f} 秒")
    for c in chapters:
        report.append(f"  {c['stamp']} {c['name']}（{c['para']} {c['start']} 秒，{len(c['name'])} 字符，{c['len_rounded']} 秒）")
    report.append(f"标签 {len(TAGS)} 个：逗号分隔原文 {len(', '.join(TAGS))} 字符，按 YouTube 计 {yt_tag_len(TAGS)} / 500")
    blob = desc + json.dumps(TITLES, ensure_ascii=False) + " ".join(TAGS) + srt + PINNED
    banned = {"Mia": r"\bMia\b", "码上": "码上", "tteVsN8eFxY": "tteVsN8eFxY", "Claude Code 装满": "Claude Code 装满"}
    hits = [k for k, pat in banned.items() if re.search(pat, blob)]
    report.append(f"禁用名单命中（Mia 按整词 \\bMia\\b，其余按子串；查描述、标题、标签、SRT、置顶评论）：{hits}")

    tpl = TEMPLATE.read_text()
    old = json.loads(re.search(r"const D = (\{.*?\});\n", tpl, re.S).group(1))
    thumbs = {}
    for k, v in THUMBS.items():
        thumbs[k] = {"src": f"file://{MEDIA}/episodes/{SLUG}/publish/thumb-{k}.png", "copy": v["copy"]}
    D = {
        "titles": TITLES, "recommended": 1, "chapters": chapters, "description": desc,
        "desc_parts": {"head": HEAD, "bullets": [[b[0], b[1]] for b in BULLETS],
                       "sources_zh": "出处：本片转述的公开测试（不点名）；Lydia Hallie（Anthropic）的演讲（AI Engineer 演讲录像）；Claude Code 官方文档三处；GitHub 上的 obra/superpowers、anthropics/skills。来源记录没有链接，只写名字。",
                       "notes_zh": "说明：终端、收据、表格、手机快捷指令、游戏画面、网店后台、设置文件都是按报告结果重画的示意，不是录屏；Lydia Hallie 的头像是画的；实验没有重做，是转述。",
                       "subscribe_zh": "Watch next：第一期（让 AI 准备决定，而不是填模板）；第二条待补；本期播放列表（ID 待补）。订阅引导固定段落；最末一行话题标签。"},
        "hashtags": HASHTAGS, "hashtags_zh": HASHTAGS_ZH, "tags": TAGS, "tags_yt": yt_tag_len(TAGS), "shorts": [],
        "kw": {"rows": [dict(zip(["kw", "zh", "role", "suggest", "top", "why"], r)) for r in KW], "meta": {"date": "2026-12-09"}},
        "main": MAIN_KW, "upload": [list(u) for u in UPLOAD], "thumbs": thumbs,
        "film": f"file://{MEDIA}/episodes/{SLUG}/full-v3/{args.film}", "srt": srt,
        "avatar": old["avatar"], "duration": duration, "pinned": PINNED,
    }
    html = tpl[: tpl.index("const D = ")] + "const D = " + json.dumps(D, ensure_ascii=False) + ";\n" + tpl[tpl.index("\nconst $ = ") + 1:]
    dur = f"{int(duration) // 60}:{int(duration) % 60:02d}"
    subs = [
        ("<title>第一期发布包预览</title>", "<title>第四期发布包预览</title>"),
        ("<h1>第一期《Page Three》发布包预览</h1>", "<h1>第四期《Tools Unused》发布包预览</h1>"),
        ('<div class="box"><b>主编 2026-12-06 已确认：三套全上 YouTube「测试和比较」（Test &amp; compare）</b>，第 1 套作默认。上传步骤见第 6 块「上传设置清单」。</div>',
         '<div class="box"><b>待主编确认（确认点 2，和成片一起看）：默认三套全上 YouTube「测试和比较」（Test &amp; compare）</b>，第 1 套作默认。确认方式见页面最后。</div>'),
        ("<h2>2. 文字材料</h2>",
         '<h2>2. 真实搜索结果对比</h2>\n<p>「claude code skills」真实搜索结果页，第 2 条换成本期。同一主题的三张截自同一次打开的结果页，前后竞品相同；浅色和深色两组是分开打开的，前后竞品不同。</p>\n'
         '<h3>浅色</h3><div class="serp3">' + "".join(f'<img src="work/serp/{k}-light.png" alt="{k} 浅色">' for k in "abc") + '</div>\n'
         '<h3>深色</h3><div class="serp3">' + "".join(f'<img src="work/serp/{k}-dark.png" alt="{k} 深色">' for k in "abc") + '</div>\n\n<h2>3. 文字材料</h2>'),
        ("<h2>3. 播放器</h2>", "<h2>4. 播放器</h2>"),
        ("<h3>Shorts 候选（点一下只播这一段）</h3>\n<div class=\"chips\" id=\"shortChips\"></div>\n", ""),
        ("<h2>4. 关键词包</h2>", "<h2>5. 关键词包</h2>"),
        ("<h2>5. 上传设置清单</h2>", "<h2>6. 上传设置清单</h2>"),
        ('<p>按发布包第 9 节的顺序。<span class="pending" style="padding:0 4px">黄底标“已确认”</span>的 12 项原为“待主编确认”，主编 2026-12-06 照表确认。</p>',
         "<p>按发布包第 9 节的顺序。各项照频道档案「上传设置」（主编 2026-12-06 起逐项确认过），本期没有新的待确认项。播放列表「Claude Code &amp; Codex Tips」的 ID 仓库里没有记录，上传时在 Studio 读出后填。</p>"),
        ("<h2>6. 主编的确认</h2>\n<div class=\"box\"><p>2026-12-06：三套缩略图和标题都留，全上 YouTube「测试和比较」；A 配标题 1、B 配标题 2、C 配标题 3，A + 标题 1 排第一作默认。上传设置原“待主编确认”的 12 项全部照表确认（主编原话说 13 项，表里实际是 12 行）。</p></div>",
         "<h2>7. 确认方式</h2>\n<div class=\"box\"><p>默认三套全上「测试和比较」：A 配标题 1（默认）、B 配标题 2、C 配标题 3。在审片工作台给成片结论时一起写，例如“三套都上”，或“去掉 C 套，B 套排第一，描述第二条要点改成……”。新建一条标注，开头写「发布包：」。</p></div>"),
        ('<span class="dur">10:37</span>', f'<span class="dur">{dur}</span>'),
        (".serp img{", ".serp3{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.serp3 img{width:100%;border:1px solid var(--line);border-radius:6px}\n@media (max-width:760px){.serp3{grid-template-columns:1fr}}\n.serp img{"),
        ("zh:'中文释义：开头两行说“怎样对 AI 更有野心，先从比‘填模板’更好的问题开始；本片讲解 Felix Rieseberg 的文章，给出把更大的活交给 AI 的四个角度”。要点：'",
         "zh:'中文释义：开头两行说“Claude Code 的技能和 MCP 服务器会让它变笨吗？一次公开测试里，装满的配置和空白配置做同样的日常活：成绩一样、花费更高，28 次运行里 33 个技能、76 个工具一个没用”。要点：'"),
        ("zh:'主关键词、次关键词、长尾词，加三个常见拼错（felix riesberg、felix reiseberg、how to be more ambitous with ai）。'",
         "zh:'主关键词、次关键词、长尾词，加两个常见拼错（claud code skills、claude code skils）。'"),
        ("D.shorts.forEach(s => blocks.push({h:`Shorts 候选 ${s.id} 建议标题`, text:s.title, zh:s.zh}));",
         "blocks.push({h:'置顶评论（公开后用频道账号发并置顶）', text:D.pinned, zh:" + json.dumps(PINNED_ZH, ensure_ascii=False) + "});"),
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
    rest = html.replace(old["avatar"], "")
    left = [x for x in ["Felix", "Page Three", "01-page-three", "Agent-Native", "moveClip"] if x in rest]
    assert not left, left
    report.append(f"模板残留（头像以外）：{left}")
    (EP / "publish/preview.html").write_text(html)
    (EP / "publish/description.txt").write_text(desc + "\n")
    print("\n".join(report))
    print("写出 publish/preview.html、publish/description.txt")


if __name__ == "__main__":
    main()
