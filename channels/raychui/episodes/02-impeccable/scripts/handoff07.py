"""第二期第 07 步：从写法片段和 info.json 生成《素材交接.md》里的交接表（112 行）。

    RAYCHUI_MEDIA_ROOT=… python3 -I scripts/handoff07.py > <临时文件>

屏显英文的来源标注：
- 不加标注：和《中英对照审稿》该段「画面」行逐字一致；
- （口播 Pxx）：该段画面行没写英文或没有画面行，取口播原句里的词，逐字不改；
- （审稿无英文原文：…）：审稿只有中文意思，屏显英文是我们按这个意思写的，后附审稿的中文。
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

EP = Path(__file__).resolve().parents[1]
MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
INFO = json.loads((MEDIA / "episodes/02-impeccable/assets/info.json").read_text())["files"]
SNIP = json.loads((EP / "素材写法片段.json").read_text())["elements"]

ILL = "示意（画面标 Illustration），按审稿自做"
NEW = "本期新做、未入库"
STICKY = "部件 sticky-note（库） + 本期便签纸；字在写法片段里"
LOOP = "珊瑚色手画圈（底座 path，写法片段）"
TAG = "「Illustration · recreated from a public test」"

SCREEN = {
    "A-brief": ("「the brief」（审稿无英文原文：需求卡）；「Uptime monitor for solo engineers: 2 failed checks in a row → it calls your phone」", STICKY),
    "A-generic": (
        f"「UPTIME MONITORING FOR ONE-PERSON TEAMS」「Your site goes down at 3am. Your phone rings.」{TAG}；名字按口播换：Nightwatch → PingPal → Nightowl（P03），UpAlert → WakeCall（P56）；三卡「A phone call, not a notification / Checks every 30 seconds / Two strikes before it calls」（P22 画面）；手机样机「3:12」「INCOMING CALL」「app.yourproject.com is down」（审稿无英文原文：来电画面，取自《改稿选材清单》对原片的描述）；价格栏只画「$」；P65「Cover the name.」起换遮名态（页眉和手机来电上的名字换成实心色块，来电图标、时间、来电提示和报警网址不变）",
        f"{ILL}；按公开测试重建（深色，P55 口播「both dark」）",
    ),
    "A-2min": ("「under 2 minutes (as reported)」", STICKY),
    "A-parts": ("「A big headline」「a phone mockup with an incoming call」「three feature cards」「a pricing table」（口播 P02）；缩略图里「Your site goes down at 3am.」「3:12」「INCOMING」", ILL),
    "A-names": ("无字：换名时圈出名字（名字在 A-generic 的贴图里换）", LOOP),
    "A-checks4": ("「So what gives it away?」「four checks that catch it」（口播 P04，该段审稿无画面行）", STICKY),
    "A-teaser": ("「the same brief through a skill」「about two minutes for the plain page,」「more than an hour with the skill」（口播 P04）；「(as reported)」（P01、P60 画面用语）", STICKY),
    "A-r17": ("无字：圈出一般版顶部胶囊小标", LOOP),
    "A-r22": ("无字：圈出一般版三张等大卡片", LOOP),
    "A-r55": ("「both dark, with similar headlines」（口播 P55）", STICKY + "（浅珊瑚纸）"),
    "A-impec": (
        f"「Nightwatch」「Your site goes down. Your phone rings.」（审稿无英文原文：标题相近）；「Every mark is one check, thirty seconds apart. All thirty marks are fifteen minutes.」「28 checks up / 2 failed」「One failure is not enough to call.」；「SAMPLE DATA」（审稿无英文原文：示意资料标明，P38 回答）；{TAG}；P56 胶带贴稳起到胶带淡出、P65 起到片尾换遮名态（页眉名字换成实心色块）",
        f"{ILL}；按公开测试重建",
    ),
    "A-marks": ("同上三句（放大插图），30 格按口播逐格点亮（叠加层 + wipe）", ILL),
    "A-r56": ("「same brief — generic version fits any name, this one doesn't」；P56「name covered」时一条胶带盖住 Impeccable 版的名字", STICKY + "（浅珊瑚纸）+ 部件 tape（库）"),
    "A-small": ("「smallest text 9.5px (as measured in that test)」", ILL),
    "A-r65": ("「Cover the name.」（贴在一般版的名字上）", STICKY + "（浅珊瑚纸）"),
    "B1-years": ("「impeccable.style」「2022」「2025」「2026」「Illustration」", f"{ILL}；第三方页面按审稿重画"),
    "B1-2022": ("「2022」「purple gradient + neon glow」；样页标题「Build faster with intelligent workflows」（审稿无英文原文：示例标题，取自《改稿选材清单》01）", ILL),
    "B1-2025": ("「2025」「cream paper + italics」；样页「VOL. III · ESSAYS」（审稿无英文原文：文艺杂志风）+ 同一示例标题", ILL),
    "B1-2026": ("「2026」「thick borders, hard shadows, stickers」；同一示例标题", ILL),
    "B1-67": ("「impeccable.style」「67」「AI design tells」「count at time of capture」「Illustration」；格子里只画样式，不写字", f"{ILL}；条数见下「数据出处」"),
    "B1-cyan": ("「2022」「purple gradient + bright cyan」「Illustration」", ILL),
    "B1-skill": ("「your field's know-how → your SKILL.md」", STICKY),
    "B1-r64": ("无字：圈出「67 AI design tells」，旁边一个循环箭头（清单年年变）", LOOP),
    "B2-ex1": ("「Journeys worth remembering」「Illustration」", f"{ILL}；官方范例的意思重画，不照抄原页"),
    "B2-ex2": ("「Make ideas tactile」「Illustration」", f"{ILL}；同上"),
    "B2-ex3": ("「MUSIC MADE CLEAR」（审稿写作 Music made clear，样页用全大写字体）「Illustration」", f"{ILL}；同上"),
    "B2-ex4": ("「See the patterns」「Illustration」", f"{ILL}；同上"),
    "B2-ex5": ("「Every brick has a place」「Illustration」", f"{ILL}；同上"),
    "B2-guess": ("「Who do you think made them?」（口播 P07）", STICKY),
    "B2-ai": ("「Also AI.」（口播 P08）「Impeccable official examples, AI-generated」", STICKY),
    "B2-q": ("「Which design principles do these pages break?」（口播 P09，该段审稿无画面行）", STICKY),
    "C-taste": ("「design is partly taste」「a busy, rich page / minimal」「older readers / teenagers」「these aren't the only rules」（取口播 P10 原词缩写，该段审稿无画面行）", STICKY),
    "C-def": ("「the idea in one sentence」+ 一句话定义原句「good design lets people understand … it's made for this product and these people.」（口播 P11；画面行：一句话定义的屏显）", STICKY),
    "C-l1": ("「1」「Does what it looks like」", STICKY),
    "C-l2": ("「2」「One clear hero」", STICKY),
    "C-l3": ("「3」「Nothing without a job」", STICKY),
    "C-l4": ("「4」「Made for these people」", STICKY),
    "C-r13": ("无字：圈出 1 号标签", LOOP),
    "C-norman": ("「Don Norman」「— often called the father of modern UX」；「“how a thing looks should tell you how to use it”」（口播 P13）；「paraphrase」", ILL + "（人像为通用图标，不画真人）"),
    "C-r19": ("无字：圈出 2 号标签", LOOP),
    "C-williams": ("书封「The Non-Designer's Design Book」「Robin Williams」；「Robin Williams」「the designer, not the actor」（口播 P19）；「Contrast」；「Illustration」", ILL + "（书封为示意，不照原书封面）"),
    "C-r24": ("无字：圈出 3 号标签", LOOP),
    "C-rams": ("「Less, but better.」「— Dieter Rams」；「Every border, every color, every gap should have a job」（口播 P24）", ILL),
    "C-r29": ("无字：圈出 4 号标签", LOOP),
    "C-vignelli": ("「Massimo Vignelli」「— designed the NYC subway map」；线路图为通用示意", ILL),
    "C-3q": ("「paraphrase」「What is it?」「Who is it for?」「Where is it used?」", STICKY),
    "C-prompt": ("「Build me a medical website.」「Make it professional.」（随口播打出）「Illustration」", ILL),
    "C-r34": ("「MISSING」印章（审稿无英文原文：这次标为缺失）；「these three = context」", "印章（`parts make stamp`，本期新做）+ 底座 text"),
    "C-curve": ("「most common」「Illustration」（曲线随口播画出）", ILL),
    "C-r39": ("「asked: features, non-features, user task, no-go zones」「not asked: colors, fonts」", STICKY + "（浅珊瑚纸）"),
    "C-r45": ("「left alone, AI picks the peak」；「tech blue, a few cards, a generic dashboard」（口播 P45）", STICKY + "（浅珊瑚纸）"),
    "C-f45": ("「official examples:」「out at the edges, where few pages go」（两句都取口播 P45 原词）；五个范例缩成色块", "引用小卡（珊瑚框），" + ILL),
    "C-r52": ("「The first asks:」（口播 P52）；「Is it quiet normally? Can you find the failure? Can you tell severity? Is the next step clear?」", STICKY + "（浅珊瑚纸）"),
    "C-p62": ("「No secret weapon」「Don Norman · Dieter Rams · Massimo Vignelli」", STICKY),
    "C-r62": ("「the interview」（口播 P62）；「Product interview → facts first」", STICKY + "（浅珊瑚纸）"),
    "C-f63": ("「Lighthouse, fire panel → borrow from real life」；「the template AI serves up by default」（口播 P63）", "引用小卡（珊瑚框），" + ILL),
    "C-r63": ("「Rules + two reviews → fight the average」；「two lines of defense」（口播 P63）", STICKY + "（浅珊瑚纸）"),
    "D-door": ("门牌「PUSH」（审稿无英文原文：拉手却要推）；「pull」「push」「Everyone pulls first, then pushes」（口播 P14）；「Illustration」", ILL),
    "D-afford": ("「affordance」「what an object's shape tells you to do with it」", STICKY),
    "D-mug": ("「hold here」（口播 P14）", ILL),
    "D-chair": ("「sit」（口播 P14）", ILL),
    "D-rule1": ("「looks clickable → clicks」；按钮「Get started」（审稿无英文原文：示例按钮），口播「click」时按下；「Illustration」", ILL),
    "D-rule2": ("「looks live → is live」「Server OK · 119 ms」「Illustration」", ILL),
    "D-rule3": ("「looks typeable → types」；输入框里光标闪烁；「Illustration」", ILL),
    "D-pill": ("胶囊「NEW」（审稿无英文原文：胶囊小标）；口播「Nothing happens.」时点下，出现「Nothing happens.」（口播 P16）；「Illustration」", ILL),
    "D-dot": ("呼吸绿点（叠加层按 wave 一明一暗）；虚线指向空框「Nothing.」（口播 P16）；「Illustration」", ILL + "（没用 live-sticker，见下）"),
    "D-card": ("「Pulsing status dot」；「Source: Impeccable」（审稿无英文原文：标来源 Impeccable）；「Illustration」", f"{ILL}；官方范例卡的意思重画"),
    "D-r51": ("无字圈画：圈住并划掉 D-pill 的胶囊；日志贴片「agent log」（审稿无英文原文：agent 原话）「eyebrow/kicker is absolutely forbidden」「Illustration」", LOOP + " + 贴片 D-r51-log"),
    "E-news": ("报头「DAILY NEWS」（审稿无英文原文：原片自制报纸「每日新聞」）；「Typhoon makes landfall tomorrow」；「Illustration」（审稿：标示意）", ILL),
    "E-hero": ("「a page gets one hero」「everything else makes room for it」（口播 P20）", STICKY),
    "E-card1": ("「Lightning Fast」「Illustration」", ILL),
    "E-card2": ("「Enterprise Secure」「Illustration」", ILL),
    "E-card3": ("「Built to Scale」「Illustration」", ILL),
    "E-same": ("「They all look equally important」「so after reading all three, you still don't know what the product does best」（口播 P21）", STICKY),
    "F-rule": ("「Can't say what it's for? Delete it.」", STICKY),
    "F-head": ("「attention」「100%」→「40%」→「32%」；横幅「Limited-time offer」（审稿无英文原文：滚动横幅）、倒计时「02:58」（审稿无英文原文：倒计时）随口播出现；「Illustration」（审稿：标示意）", ILL),
    "F-lumina": ("「Lumina」；标题「Build the future of work with AI」、按钮「Get started」「Learn more」、胶囊「✦ NEW」（审稿无英文原文：AI 默认样板）；删前标 1–5 号（对应 F-tags），口播「Delete it」时换成删后；「Illustration」", ILL),
    "F-tags": ("「what do you think we'll lose?」（口播 P26）；「1 fake button」「2 random colors」「3 background gradient」「4 extra borders」「5 tiny gray text」（审稿五个标签，前面的数字是对应 F-lumina 删前标号）", STICKY),
    "F-del": ("「headline ✓」「subtitle ✓」「buttons ✓」「three features ✓」逐项随口播打勾，「— nothing lost」", ILL),
    "G-med": ("「3 times a day」「after meals」「1 tablet」", ILL),
    "G-chip": ("「NEW FLAVOR!」「Extra crunchy」", ILL),
    "G-both": ("「patient: must read it / shopper: must notice it」", STICKY),
    "G-factors": ("「positioning · audience · state of mind」", STICKY),
    "G-medai": ("「MediAI」「99% AI accuracy」「hypothetical」", ILL + "（假设示意）"),
    "G-need": ("「help, fast:」「the emergency number」「the nearest doctor」（口播 P32）；「Illustration」", ILL),
    "I-gh": ("「github.com/pbakaus/impeccable」；「front-end design skill」（口播 P35）；「Illustration」", f"{ILL}；不截 GitHub 页面"),
    "I-install": ("「agent」；「› github.com/pbakaus/impeccable」「install the skill」（口播 P35）；之后「✓ skill installed: impeccable」（审稿无英文原文：装好技能）；「Illustration」", ILL),
    "I-regular": ("「A regular AI」「glances at the brief and starts building」（口播 P36）", STICKY),
    "I-track": ("「1 Confirm product facts → 2 Choose a visual direction → 3 Build」，当前一步填深色：P36 随口播走 1→2→3；P37 访谈回到 1；P47 第 2 步；P50 第 3 步", ILL),
    "I-dialog": ("「agent」「› /impeccable」+ 需求卡原句；之后「Four questions.」（口播 P37）；「Illustration」", ILL),
    "I-qs": ("「agent · interview」（审稿无英文原文：访谈）；四问（口播 P38 原句）随口播逐条出现，各配回答「Sample data is fine if labeled」「Collect email + URL on the page」「Just this one thing」「No enterprise-SaaS look, but not bare either」；「Illustration」", ILL),
    "I-product": ("「PRODUCT.md」「Users: Solo engineers maintaining side projects」「Confirmed: 30-second checks, two failures, phone call」「Explicitly NOT built: quiet hours, SMS, status pages」「Illustration」", ILL),
    "I-agents": ("「AGENTS.md」；加的一行「Before changing the front end, read PRODUCT.md. Use the impeccable skill for design.」（叠加层 wipe 写出）「Illustration」", ILL),
    "I-decision": ("「127.0.0.1」（审稿无英文原文：本地决策页）；「Keep it, take an alternate, or re-roll.」；主方案卡「MAIN PROPOSAL」「lighthouse log」，对手卡「RIVAL」（口播 P47「rivals」）；每张卡「First viewport」「The case」「Risk」；「Illustration」", ILL),
    "I-r47": ("无字：圈出进度标第 2 步", LOOP),
    "I-choice": ("「Keep it」「take an alternate」「re-roll」；「A person makes the call.」（口播 P47）", ILL),
    "I-console": ("「Dark-First Developer Console」「graphite base」「1px hairline dividers」「syntax colors only for status」「Illustration」", ILL),
    "I-r50": ("无字：圈出进度标第 3 步", LOOP),
    "I-craft": ("「craft-floor.md」；「no card soup」「no gradient text」「no decorative eyebrow labels」随口播逐条出现；「Illustration」", ILL),
    "I-f50": ("「= card soup」（指三张等大卡片）", "引用小卡（珊瑚框），" + ILL),
    "I-detect": ("「terminal」（审稿无英文原文：终端窗口名）；「$ impeccable detect index.html」（叠加层打出，$ 是提示符）；之后「against the ban list:」「◦ nested cards …」「◦ decorative labels …」「◦ gradients …」「it never showed an actual report」（都取口播 P53 原词），只列检查项、不写结论；「Illustration」", ILL),
    "I-r59": ("「PRODUCT.md + DESIGN.md → every page follows」", STICKY + "（浅珊瑚纸）"),
    "J-feel": ("「Core feeling: night watch —」「quiet normally, loud when it breaks」", STICKY),
    "J-seven": ("「agent · real-world systems」（审稿无英文原文：去现实世界找同类系统）；七项「hospital night-shift chart」「telephone switchboard」「fire alarm panel」「lighthouse keeper's log」「seismograph drum」「broadcast tally light」「hotel wake-up note」（前面加序号 1–7），口播「fire」时火警一行标亮；「Illustration」", ILL),
    "J-fire": ("「silent 99.99% of the time, deafening once」；口播「deafening」时灯亮、铃响；「Illustration」", ILL),
    "J-dice": ("「agent」「Ran concept-seed direction roll」，骰子先后转出 2、5，口播「landed」时停在 4：「→ #4 lighthouse log / light characteristic」「(seed c6f35674)」；「Illustration」", ILL),
    "J-light": ("「MAIN PROPOSAL」「lighthouse log / light characteristic」；灯塔光束一明一暗（叠加层）；「Illustration」", ILL),
    "J-not": ("「main proposal: lighthouse ≠ a lighthouse website」", STICKY),
    "M-cost": ("「Generic」「Impeccable」「2 min」「60+ min」「(as reported)」（审稿：Generic: 2 min / Impeccable: 60+ min (as reported)，拆成条形图标签）；条形随口播长出；「Illustration」", ILL + "（不给 token 数字）"),
    "M-tokens": ("「far more tokens」；「The tester didn't say whether that hour includes the time spent answering questions and choosing.」（口播 P60）", STICKY),
    "M-worth": ("「Our take」（口播 P61）；「worth an hour: homepage, landing page, first impression」「two minutes is fine: internal tools」", STICKY),
    "M-simple": ("「a short, simple prompt →」（口播 P61）；示意页标题「Fresh bread, every morning.」（审稿无英文原文：简单 prompt 的示意页）；「Illustration」", ILL),
}


def files_of(el):
    out = []

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("src", "v") and isinstance(v, str) and v.startswith("episodes/02-impeccable/assets/"):
                    out.append(v.rsplit("/", 1)[1])
                else:
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(el)
    return list(dict.fromkeys(out))


def size_of(el, files):
    if not files:
        return "—"
    rec = INFO[Path(files[0]).stem]
    return f"{rec['display_width']:.0f}×{rec['display_height']:.0f}"


def main():
    missing = sorted(set(SNIP) - set(SCREEN))
    assert not missing, missing
    print("| 占位块 | 短段 | 屏显英文 | 文件或写法片段 | 成图尺寸 | 性质与来源 | 原件位置 |")
    print("|---|---|---|---|---|---|---|")
    for pid, el in SNIP.items():
        para = re.match(r"(P\d\d)", el.get("at", "")).group(1)
        screen, nature = SCREEN[pid]
        files = files_of(el)
        part = el.get("part") or el["type"]
        fl = "、".join(f"`{f}`" for f in files) if files else "—"
        snippet = f"片段 `{pid}`（{part}）"
        where = "大文件库 `episodes/02-impeccable/assets/`；片段在期目录《素材写法片段.json》" if files else "期目录《素材写法片段.json》"
        print(f"| {pid} | {para} | {screen} | {fl}；{snippet} | {size_of(el, files)} | {nature}；{NEW} | {where} |")


if __name__ == "__main__":
    main()
