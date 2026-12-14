"""生成第 12 期《私人智囊团会议桌》全片逐拍分镜（storyboard/storyboard.json）与全套 16:9 草图（storyboard/sketches/B01.svg..B74.svg）。
- B01–B10（P01–P03）直接继承主编已定调通过的 sample-v3 逐拍分镜与草图，作为 U1 开篇；
- B11–B74（P04–P44）补齐全片 7 大讲述单元，严格遵守：
  R1 不套模板（7 站 7 种独立物理隐喻）、R2 过程型出场 ≥60%、R3 同屏留旧比新与跨站道具复用、
  R14 六位名人真人圆形彩照贴纸 + 官方 Grok Bot 彩色图标体系、R15 写实软件窗红黄绿三点 + Illustration、
  U6 同图换变量双阶梯标尺、U7 原则档案盒与零辅助线马蹄桌全景收尾。
"""
import json
from pathlib import Path
from xml.sax.saxutils import escape

EP = Path(__file__).resolve().parents[1]
SB_DIR = EP / "storyboard"
SKETCH_DIR = SB_DIR / "sketches"
SKETCH_DIR.mkdir(parents=True, exist_ok=True)


# ---------- 16:9 构图草图 SVG 绘制器（含清晰视觉布局、配色、小炸位置与字幕安全带） ----------
def make_svg(
    bid: str,
    title: str,
    station: str,
    zig_x: int,
    zig_h: int,
    sub_note: str,
    body_svg: str,
    cam_tag: str = "停住",
) -> str:
    # 估算小炸简笔轮廓（按 610px 参考比例在 1920x1080 中绘制）
    scale = zig_h / 610.0
    head_r = int(60 * scale)
    body_w = int(88 * scale)
    body_h = int(160 * scale)
    foot_y = 805
    leg_top = foot_y - int(142 * scale)
    body_top = leg_top - body_h
    head_cy = body_top - head_r - 2
    zig_svg = (
        f'<circle cx="{zig_x}" cy="{head_cy}" r="{head_r}" fill="#FAF5E8" stroke="#26231F" stroke-width="5"/>'
        f'<rect x="{zig_x - body_w // 2}" y="{body_top}" width="{body_w}" height="{body_h}" rx="18" '
        f'fill="#D97757" stroke="#26231F" stroke-width="5"/>'
        f'<line x1="{zig_x - 20}" y1="{leg_top}" x2="{zig_x - 26}" y2="{foot_y}" stroke="#26231F" stroke-width="6"/>'
        f'<line x1="{zig_x + 20}" y1="{leg_top}" x2="{zig_x + 26}" y2="{foot_y}" stroke="#26231F" stroke-width="6"/>'
        f'<text x="{zig_x}" y="{foot_y + 38}" text-anchor="middle" font-family="monospace" font-size="24" '
        f'font-weight="bold" fill="#26231F">Zig ({zig_h}px)</text>'
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">\n'
        '<rect width="1920" height="1080" fill="#F7F2E7"/>\n'
        # 淡淡方格纸底纹
        '<g stroke="#E5DEC9" stroke-width="1.5">'
        + "".join(f'<line x1="{x}" y1="0" x2="{x}" y2="1080"/>' for x in range(120, 1920, 120))
        + "".join(f'<line x1="0" y1="{y}" x2="1920" y2="{y}"/>' for y in range(120, 1080, 120))
        + "</g>\n"
        '<rect x="36" y="36" width="1848" height="1008" fill="none" stroke="#C8BFA8" stroke-width="3" stroke-dasharray="14 8"/>\n'
        f'<text x="64" y="92" font-family="PingFang SC, Helvetica Neue, sans-serif" font-size="36" font-weight="bold" fill="#26231F">{escape(bid)} · {escape(title)}</text>\n'
        f'<text x="1856" y="92" text-anchor="end" font-family="PingFang SC, monospace" font-size="26" fill="#6B645C">{escape(station)} · {escape(cam_tag)}</text>\n'
        + body_svg
        + "\n"
        + zig_svg
        + "\n"
        '<rect x="110" y="882" width="1700" height="118" rx="12" fill="#EFE9D8" fill-opacity="0.92" stroke="#B8AC96" stroke-width="2.5" stroke-dasharray="10 6"/>\n'
        f'<text x="960" y="950" text-anchor="middle" font-family="PingFang SC, sans-serif" font-size="24" fill="#4A443C">{escape(sub_note)}</text>\n'
        "</svg>\n"
    )


def box(x, y, w, h, label, sub="", fill="#FAF5E8", stroke="#26231F", tag="", title_sz=30, dashed=False):
    dash = ' stroke-dasharray="12 8"' if dashed else ""
    out = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{fill}" stroke="{stroke}" stroke-width="4"{dash}/>'
    ]
    if tag:
        out.append(
            f'<rect x="{x + 18}" y="{y + 16}" width="{min(w - 36, len(tag) * 18 + 34)}" height="38" rx="8" fill="#EFE9D8" stroke="{stroke}" stroke-width="2"/>'
            f'<text x="{x + 34}" y="{y + 42}" font-family="monospace" font-size="22" font-weight="bold" fill="{stroke}">{escape(tag)}</text>'
        )
    cy = y + h // 2 + (10 if tag else 0)
    if sub:
        out.append(
            f'<text x="{x + w // 2}" y="{cy - 18}" text-anchor="middle" font-family="PingFang SC, sans-serif" font-size="{title_sz}" font-weight="bold" fill="#26231F">{escape(label)}</text>'
            f'<text x="{x + w // 2}" y="{cy + 26}" text-anchor="middle" font-family="PingFang SC, sans-serif" font-size="24" fill="#5A534A">{escape(sub)}</text>'
        )
    else:
        out.append(
            f'<text x="{x + w // 2}" y="{cy + 8}" text-anchor="middle" font-family="PingFang SC, sans-serif" font-size="{title_sz}" font-weight="bold" fill="#26231F">{escape(label)}</text>'
        )
    return "\n".join(out)


def mac_win(x, y, w, h, title, body_lines, fill="#FAFCFF"):
    parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="{fill}" stroke="#7B8A9B" stroke-width="4"/>',
        f'<rect x="{x}" y="{y}" width="{w}" height="56" rx="14" fill="#E6EBF1" stroke="#7B8A9B" stroke-width="3"/>',
        f'<circle cx="{x + 30}" cy="{y + 28}" r="10" fill="#FF5F57"/>',
        f'<circle cx="{x + 60}" cy="{y + 28}" r="10" fill="#FFBD2E"/>',
        f'<circle cx="{x + 90}" cy="{y + 28}" r="10" fill="#28C840"/>',
        f'<text x="{x + w // 2}" y="{y + 36}" text-anchor="middle" font-family="monospace" font-size="24" font-weight="bold" fill="#26231F">{escape(title)}</text>',
        f'<text x="{x + w - 22}" y="{y + 35}" text-anchor="end" font-family="monospace" font-size="20" fill="#607080">Illustration</text>',
    ]
    for i, line in enumerate(body_lines):
        ly = y + 98 + i * 64
        parts.append(
            f'<rect x="{x + 26}" y="{ly - 28}" width="{w - 52}" height="50" rx="10" fill="#F1F5F9" stroke="#CBD5E1" stroke-width="2"/>'
            f'<text x="{x + 48}" y="{ly + 5}" font-family="PingFang SC, sans-serif" font-size="24" fill="#26231F">{escape(line)}</text>'
        )
    return "\n".join(parts)


def avatar(cx, cy, r, name, role, bot_col="#F97316", ring="#1B6E68"):
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#FAF5E8" stroke="{ring}" stroke-width="7"/>'
        f'<circle cx="{cx}" cy="{cy - 10}" r="{int(r * 0.36)}" fill="#D3B68A"/>'
        f'<path d="M {cx - int(r * 0.55)} {cy + int(r * 0.52)} Q {cx} {cy + int(r * 0.1)} {cx + int(r * 0.55)} {cy + int(r * 0.52)}" fill="#8A7660"/>'
        f'<circle cx="{cx + int(r * 0.68)}" cy="{cy + int(r * 0.62)}" r="{int(r * 0.34)}" fill="{bot_col}" stroke="#FFFFFF" stroke-width="5"/>'
        f'<ellipse cx="{cx + int(r * 0.60)}" cy="{cy + int(r * 0.62)}" rx="4" ry="8" fill="#18181B"/>'
        f'<ellipse cx="{cx + int(r * 0.76)}" cy="{cy + int(r * 0.62)}" rx="4" ry="8" fill="#18181B"/>'
        f'<text x="{cx}" y="{cy + r + 38}" text-anchor="middle" font-family="PingFang SC, sans-serif" font-size="28" font-weight="bold" fill="#26231F">{escape(name)}</text>'
        f'<text x="{cx}" y="{cy + r + 70}" text-anchor="middle" font-family="PingFang SC, sans-serif" font-size="22" fill="{ring}">{escape(role)}</text>'
    )


def stamp(x, y, w, h, label, color="#B83A2D", rot=-6):
    cx, cy = x + w // 2, y + h // 2
    return (
        f'<g transform="rotate({rot} {cx} {cy})">'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#FAF5E8" stroke="{color}" stroke-width="7"/>'
        f'<text x="{cx}" y="{cy + 11}" text-anchor="middle" font-family="monospace" font-size="30" font-weight="bold" fill="{color}">{escape(label)}</text>'
        f'</g>'
    )


def arrow(x1, y1, x2, y2, color="#D97757", w=7):
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>'
        f'<circle cx="{x2}" cy="{y2}" r="10" fill="{color}"/>'
    )


def principle_card(x, y, w, h, num, text):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#F2C85B" stroke="#26231F" stroke-width="5"/>'
        f'<text x="{x + 28}" y="{y + 44}" font-family="monospace" font-size="24" font-weight="bold" fill="#8C4B16">PRINCIPLE CARD #{escape(num)}</text>'
        f'<text x="{x + w // 2}" y="{y + h // 2 + 24}" text-anchor="middle" font-family="PingFang SC, sans-serif" font-size="30" font-weight="bold" fill="#26231F">{escape(text)}</text>'
    )


def cross_out(x1, y1, x2, y2, color="#B83A2D"):
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="9" stroke-linecap="round"/>'
        f'<line x1="{x1}" y1="{y2}" x2="{x2}" y2="{y1}" stroke="{color}" stroke-width="9" stroke-linecap="round"/>'
    )


# ---------- 便捷构造函数 ----------
def vis(vid, what, change, how, at, dur, trigger, asset, note=""):
    return {
        "id": vid, "what": what, "change": change, "how": how,
        "at": at, "dur": dur, "trigger": trigger, "asset": asset,
        "note": note or what,
    }


def sfx_item(at, tier, kind, src, relDb):
    return {"at": at, "tier": tier, "kind": kind, "src": src, "relDb": relDb}


def z(zid, action, facing, at):
    return {"id": zid, "action": action, "facing": facing, "at": at}


# 音效库轮换（保证同文件不连用、两层电平合规、不超 2 次/分钟）
HEAVY = [
    ("木质印章拍落", "episodes/12-grok-bot-advisors/assets/stamp_hit.wav", -15.6),
    ("厚卡拍桌", "sfx/kenney/book-place-1.wav", -15.5),
    ("原则卡入槽", "sfx/kenney/card-place-4.wav", -15.8),
    ("档案落位", "sfx/kenney/book-place-2.wav", -15.5),
    ("低沉落定", "sfx/kenney/soft-thud-1.wav", -15.6),
    ("提示铃轻敲", "sfx/made/bell-ding.wav", -15.8),
]
LIGHT = [
    ("翻页纸滑", "episodes/12-grok-bot-advisors/assets/page_turn.wav", -21.5),
    ("纸卡滑入", "episodes/12-grok-bot-advisors/assets/card_slide.wav", -22.0),
    ("便签轻贴", "episodes/12-grok-bot-advisors/assets/card_place.wav", -21.8),
    ("黄铜轻咔", "episodes/12-grok-bot-advisors/assets/brass_click.wav", -22.0),
    ("红笔划过", "episodes/12-grok-bot-advisors/assets/pencil.wav", -22.5),
    ("翻书页", "sfx/kenney/book-flip-1.wav", -21.6),
    ("纸牌轻落", "sfx/kenney/card-place-2.wav", -22.0),
    ("推卡移位", "sfx/kenney/card-shove-1.wav", -21.8),
    ("按键微响", "sfx/kenney/ui-click-3.wav", -22.5),
    ("镜头滑风", "sfx/made/zoom-air.wav", -22.2),
]

_h_idx = 0
_l_idx = 1  # B06 已用 page_turn.wav，避免 B11 连续复用同文件


def pick_heavy(at):
    global _h_idx
    kind, src, db = HEAVY[_h_idx % len(HEAVY)]
    _h_idx += 1
    return sfx_item(at, "重音", kind, src, db)


def pick_light(at):
    global _l_idx
    kind, src, db = LIGHT[_l_idx % len(LIGHT)]
    _l_idx += 1
    return sfx_item(at, "轻声", kind, src, db)


def make_beat(
    bid, para, at, role, says, viewer, leaves,
    station, camera, zig_h, moved_by,
    zig_list, visuals, sfx_list,
    svg_title, zig_x, body_svg,
):
    sketch_rel = f"sketches/{bid}.svg"
    (SB_DIR / sketch_rel).write_text(
        make_svg(bid, svg_title, station, zig_x, zig_h, viewer, body_svg, camera),
        encoding="utf-8",
    )
    return {
        "id": bid, "para": para, "at": at, "role": role,
        "says": says, "viewer": viewer, "leaves": leaves,
        "sketch": sketch_rel,
        "frame": {"station": station, "camera": camera, "zigHeightPx": zig_h, "movedBy": moved_by},
        "zig": zig_list, "visuals": visuals, "sfx": sfx_list,
    }


def build():
    sample = json.loads((SB_DIR / "storyboard-sample.json").read_text(encoding="utf-8"))
    b01_10 = sample["units"][0]["beats"]

    # ==================== U1 · 席位入口与破题（P01–P04） ====================
    # B01–B10 沿用主编已定调通过的小样，追加 B11–B13 覆盖 P04 实习生 vs. 专家对比桌
    u1_extra = [
        make_beat(
            "B11", "P04", "P04:^", "提问",
            "为什么普通 AI 的建议总像和事佬？就像雇了一名客气的通才实习生。",
            "镜头顺桌沿右移到对比桌，左贴 Generalist Intern 点头便签与利弊清单",
            "实习生应声虫形象立住，右侧虚位留给真专家",
            "对比桌", "跟走", 610, "z1",
            [z("z1", "walk", "right", "P04:^"), z("z2", "shrug", "left", "P04:intern")],
            [
                vis("S3-internCard", "Generalist Intern 应声虫便利贴与微笑点头图示", "出场", "滑入", "P04:generalist", 0.55, "z2", "新做：internSticky.png"),
                vis("S3-prosCons", "Pros / Cons 两边和稀泥清单", "出场", "擦出", "P04:pros", 0.50, "z2", "新做：prosConsList.png"),
            ],
            [pick_light("P04:Why+0.80")],
            "实习生点头便签（顺桌沿滑入）", 1560,
            box(120, 180, 1220, 620, "", "", fill="#D3B68A", stroke="#8A6C46")
            + box(180, 230, 520, 510, "Generalist Intern", "Smile · Nod · Pros & Cons", fill="#FAF5E8", tag="ORDINARY AI")
            + box(760, 230, 520, 510, "Real Specialist", "（虚线待入座）", fill="#EFE9D8", dashed=True),
        ),
        make_beat(
            "B12", "P04", "P04:specialist-0.2", "对比",
            "真正的专家会带着白纸黑字的标准走进来，直指你的方案哪里会断。",
            "左侧实习生压暗退位，右侧滑入 Written Standards 原则卡，红笔圈出计划破绽",
            "对比桌左暗右亮，专家标准直指痛点",
            "对比桌", "推近", 625, "z1",
            [z("z1", "point", "left", "P04:specialist-0.2"), z("z2", "slap", "left", "P04:standards")],
            [
                vis("S3-internCard", "左侧实习生便签压暗退位", "变化", "缩小", "P04:specialist", 0.45, "z1", "现有：S3-internCard 压暗层"),
                vis("S3-stdCard", "Written Standards 白纸黑字原则标准卡", "出场", "滑入", "P04:written", 0.55, "z2", "新做：writtenStandards.png"),
                vis("S3-stdCard", "红笔直接圈出 plan breaks 破绽位", "变化", "圈出", "P04:straight", 0.55, "z2", "新做：珊瑚手绘红圈"),
            ],
            [],
            "专家标准卡入席 + 红笔直指破绽", 1560,
            box(120, 180, 1220, 620, "", "", fill="#D3B68A", stroke="#8A6C46")
            + box(180, 250, 480, 460, "Generalist Intern", "（压暗 35%）", fill="#D4D0C8", stroke="#78726A")
            + box(720, 210, 570, 550, "Written Standards", "Checklist · Clear Bar · Break Points", fill="#CFE3D5", stroke="#1B6E68", tag="REAL SPECIALIST")
            + '<ellipse cx="1010" cy="560" rx="210" ry="56" fill="none" stroke="#D97757" stroke-width="7"/>',
        ),
        make_beat(
            "B13", "P04", "P04:breaks-0.1", "过渡",
            "直指破绽后，小炸盖章收束开场并沿红线走向谈判改价沙盘。",
            "盖下红章 TELLS YOU STRAIGHT，小炸右行沿红线跨入 U2 谈判沙盘",
            "U1 破题完成，平滑交接至 U2 谈判沙盘",
            "跨站接缝 U1→U2", "跟走", 605, "z2",
            [z("z1", "nod", "left", "P04:breaks-0.1"), z("z2", "walk", "right", "P04:$")],
            [
                vis("S3-stamp", "TELLS YOU STRAIGHT 红章落定", "出场", "弹出", "P04:breaks", 0.40, "z1", "新做：stampStraight.png"),
                vis("S3-seam", "桌沿珊瑚红线延伸至谈判沙盘", "出场", "画出", "P04:$+0.05", 0.65, "z2", "新做：跨站红线 U1→U2"),
            ],
            [pick_heavy("P04:breaks+0.35")],
            "落章收口 → 跨入 U2 谈判沙盘", 1220,
            box(100, 240, 540, 460, "Written Standards", "（左移出画）", fill="#CFE3D5", stroke="#1B6E68")
            + stamp(300, 540, 360, 84, "TELLS YOU STRAIGHT")
            + arrow(660, 500, 1780, 500)
            + box(1380, 260, 440, 420, "U2 谈判改价沙盘", "商业影响 → Hormozi", fill="#EFE9D8", dashed=True),
        ),
    ]

    # ==================== U2 · Hormozi 分润谈判沙盘（P05–P16） ====================
    u2_beats = [
        make_beat(
            "B14", "P05", "P05:^", "铺垫",
            "落到真实商业场景，关键不是 AI 看起来多炫酷，而是实打实的商业影响。",
            "铺开商业影响三柱标尺：营收增长、商业模式、客户谈判",
            "三柱业务标尺立在沙盘左上",
            "商业影响台", "停住", 610, None,
            [z("z1", "present", "right", "P05:^"), z("z2", "point", "right", "P05:impact")],
            [
                vis("U2-title", "REAL BUSINESS IMPACT 新闻纸标题条", "出场", "擦出", "P05:real", 0.50, "z1", "新做：u2Header.png"),
                vis("U2-notCool", "划掉 Cool Tools 表象便签", "出场", "淡入", "P05:cool", 0.40, "z1", "新做：coolToolsSlip.png"),
                vis("U2-p1", "商业影响柱 1：Grow Revenue", "出场", "滑入", "P05:revenue", 0.50, "z2", "新做：impactPillar1.png"),
                vis("U2-p2", "商业影响柱 2：Shape Business Model", "出场", "擦出", "P05:model", 0.50, "z2", "新做：impactPillar2.png"),
                vis("U2-p3", "商业影响柱 3：Client Negotiation", "出场", "滑入", "P05:negotiation", 0.50, "z2", "新做：impactPillar3.png"),
            ],
            [pick_light("P05:company")],
            "商业影响三柱标尺", 300,
            box(540, 140, 820, 86, "REAL BUSINESS IMPACT", "", fill="#EFE9D8")
            + box(560, 270, 360, 440, "1. Revenue", "真实营收增长", fill="#CFE3D5", stroke="#1B6E68")
            + box(950, 270, 360, 440, "2. Business Model", "重塑赚钱结构", fill="#D7E6F2", stroke="#2A4D7A")
            + box(1340, 270, 360, 440, "3. Negotiation", "客户谈判筹码", fill="#F5DFD6", stroke="#B83A2D"),
        ),
        make_beat(
            "B15", "P05", "P05:Without", "对比",
            "脱离商业结果，再炫的 AI 工具也只是华而不实的小玩具。",
            "右侧弹出 Shiny Toys 玩具盒并被红笔狠狠划掉大叉",
            "排除玩具思路，引出实战商业大师",
            "商业影响台", "停住", 610, None,
            [z("z1", "oops", "right", "P05:Without")],
            [
                vis("U2-toys", "Shiny Toys 炫酷玩具盒贴纸", "出场", "弹出", "P05:shiny", 0.40, "z1", "新做：shinyToysBox.png"),
                vis("U2-toys", "红笔大叉划掉 Shiny Toys", "变化", "划掉", "P05:toys-0.1", 0.50, "z1", "新做：珊瑚红叉"),
            ],
            [pick_heavy("P05:toys")],
            "划掉「Shiny Toys」玩具思维", 300,
            box(560, 260, 560, 460, "Business Impact Pillars", "（保留在左）", fill="#EFE9D8", stroke="#8A8074")
            + box(1200, 260, 520, 460, "SHINY TOYS", "只看工具炫酷 ≠ 赚钱", fill="#F5DFD6", stroke="#B83A2D")
            + cross_out(1240, 300, 1680, 680),
        ),
        make_beat(
            "B16", "P06", "P06:^", "举例",
            "在报价与获客上，公开体系最锋利的大师之一就是 Alex Hormozi。",
            "小炸推近亮出 Alex Hormozi 真人高清圆形彩照 + 官方橙圆 Grok Bot 角标",
            "人物主角徽章立于中央，准备挂履历标签",
            "Hormozi 档案卡", "推近", 625, "z1",
            [z("z1", "flip", "right", "P06:^"), z("z2", "point", "right", "P06:gyms")],
            [
                vis("U2-hTag", "领域胶带签：Offers & Client Acquisition", "出场", "擦出", "P06:offers", 0.45, "z1", "新做：hormoziTopicTape.png"),
                vis("U2-hormozi", "Alex Hormozi 真人彩照 + 橙圆 Grok Bot 徽章", "出场", "滑入", "P06:Alex", 0.60, "z1", "现有：portrait-hormozi.jpg 合成大卡"),
                vis("U2-gyms", "起点贴签：Started Building Gyms", "出场", "滑入", "P06:gyms", 0.50, "z2", "新做：hormoziTag1.png"),
                vis("U2-sys", "方法论条：Repeatable Pricing & Acquisition System", "出场", "画出", "P06:repeatable", 0.55, "z2", "新做：hormoziSystemLine.png"),
            ],
            [],
            "Alex Hormozi 真人贴纸亮相", 320,
            box(580, 180, 1140, 610, "", "", fill="#FAF5E8", stroke="#D97757")
            + avatar(820, 420, 140, "ALEX HORMOZI", "Offers & Acquisition", "#F97316", "#D97757")
            + box(1060, 250, 580, 120, "Started Building Gyms", "打磨可复制报价获客系统", fill="#F6E4C6", stroke="#B95835"),
        ),
        make_beat(
            "B17", "P06", "P06:hundred", "拆开",
            "把公司做到年收破亿美金，并在 YouTube 上用四百万订阅教创业者规模化。",
            "两枚亮眼数字战绩条依次贴上：$100M+ / yr 与 4M+ YouTube",
            "专家硬核信用背书完成",
            "Hormozi 档案卡", "停住", 625, None,
            [z("z1", "slap", "right", "P06:hundred"), z("z2", "nod", "right", "P06:four")],
            [
                vis("U2-100m", "$100M+ / Year 暖金战绩徽章", "出场", "弹出", "P06:hundred+0.1", 0.45, "z1", "新做：stat100M.png"),
                vis("U2-4m", "4M+ Subscribers YouTube 战绩贴签", "出场", "擦出", "P06:four", 0.50, "z2", "新做：stat4M.png"),
                vis("U2-scaleTag", "副标贴条：Teaching Founders How to Scale", "出场", "滑入", "P06:founders", 0.45, "z2", "新做：foundersScaleTag.png"),
                vis("U2-hormozi", "红笔圈出 $100M+ & 4M+ 关键数据", "变化", "圈出", "P06:scale", 0.50, "z2", "新做：珊瑚手绘圈"),
            ],
            [pick_light("P06:million#2")],
            "Hormozi 硬核数据战绩条", 320,
            box(580, 180, 1140, 610, "", "", fill="#FAF5E8", stroke="#D97757")
            + avatar(820, 420, 140, "ALEX HORMOZI", "Offers & Acquisition", "#F97316", "#D97757")
            + box(1060, 230, 580, 115, "Started Building Gyms", "定价与获客系统", fill="#F6E4C6", stroke="#B95835")
            + box(1060, 375, 580, 130, "$100M+ / YEAR", "Companies Scaled", fill="#F2C85B", stroke="#26231F")
            + box(1060, 535, 580, 130, "4M+ YOUTUBE SUBS", "Teaching Founders to Scale", fill="#CFE3D5", stroke="#1B6E68"),
        ),
        make_beat(
            "B18", "P07", "P07:^", "提问",
            "如果能把这套完整打法装进 Grok Bot 随时待命呢？",
            "Hormozi 徽章移位缩小贴上官方黑底 Grok Bot 外壳，打出装机连线",
            "引出建 bot 实操步骤",
            "Hormozi 档案卡", "拉远", 605, "z1",
            [z("z1", "think", "right", "P07:^")],
            [
                vis("U2-hormozi", "Hormozi 卡片移位并装入 Grok Bot 随叫随到卡槽", "变化", "移位", "P07:playbook", 0.55, "z1", "新做：onCallSlot.png"),
                vis("U2-grokLink", "连接弧线指向 Grok Bot 建机台", "出场", "画出", "P07:Grok", 0.55, "z1", "新做：珊瑚引导弧线"),
            ],
            [],
            "把整套 Playbook 装进 Grok Bot？", 340,
            avatar(760, 440, 130, "Alex Hormozi", "Playbook", "#F97316", "#D97757")
            + arrow(940, 440, 1220, 440)
            + box(1260, 280, 460, 320, "GROK BOT", "On-Call 24/7 Advisor", fill="#26231F", stroke="#F97316")
            + '<text x="1490" y="440" text-anchor="middle" font-family="monospace" font-size="34" font-weight="bold" fill="#FAF5E8">ON CALL</text>',
        ),
        make_beat(
            "B19", "P08", "P08:^", "拆开",
            "先用 Lauren Tan 做的建机器人元工具 dr eggbot v2，发一句想要 Hormozi 商业顾问。",
            "小炸右行带出写实 macOS 窗 dr eggbot v2（红黄绿三点 + Illustration）",
            "MetaBot 聊天窗到位，准备弹出反问清单",
            "dr eggbot v2 建机台", "跟走", 605, "z1",
            [z("z1", "walk", "right", "P08:^"), z("z2", "point", "left", "P08:Doctor")],
            [
                vis("U2-eggWin", "写实 macOS 窗 dr eggbot v2（红黄绿三点 + Illustration）", "出场", "滑入", "P08:Doctor", 0.60, "z2", "新做：eggbotWin.png"),
                vis("U2-lauren", "作者署名标签：Created by Lauren Tan", "出场", "淡入", "P08:Lauren", 0.40, "z2", "新做：laurenCreditTag.png"),
                vis("U2-eggReq", "用户请求气泡：Build Alex Hormozi Business Advisor", "出场", "擦出", "P08:Tell", 0.50, "z2", "新做：eggbotPrompt.png"),
                vis("U2-noBlind", "划掉 Blind Prompt 警告标", "出场", "弹出", "P08:blindly", 0.40, "z2", "新做：noBlindBadge.png"),
            ],
            [pick_light("P08:Lauren")],
            "dr eggbot v2 写实窗（红黄绿三点）", 1560,
            mac_win(140, 180, 1180, 620, "dr eggbot v2 (MetaBot · Lauren Tan)", [
                "User: Build an Alex Hormozi business advisor bot",
                "dr eggbot v2: Not spitting out a blind prompt...",
            ]),
        ),
        make_beat(
            "B20", "P08", "P08:First,", "拆开",
            "它不会盲目吐提示词，而是先反问你的目标、边界以及要锁死哪几块思维框架。",
            "窗内依次勾选弹出三条反问卡：Goals / Boundaries / Hormozi Framework",
            "建机逻辑交代完毕，切入真实客户谈判案例",
            "dr eggbot v2 建机台", "停住", 605, None,
            [z("z1", "slap", "left", "P08:First,"), z("z2", "nod", "left", "P08:enforce")],
            [
                vis("U2-qHead", "反问引导条：Clarifying Questions First", "出场", "擦出", "P08:clarifying", 0.45, "z1", "新做：eggQHead.png"),
                vis("U2-q1", "反问卡 1：Goals（目标）", "出场", "滑入", "P08:goals", 0.45, "z1", "新做：eggQ1.png"),
                vis("U2-q2", "反问卡 2：Boundaries（边界）", "出场", "擦出", "P08:boundaries", 0.45, "z1", "新做：eggQ2.png"),
                vis("U2-q3", "反问卡 3：Framework（强制执行框架）", "出场", "画出", "P08:framework", 0.55, "z2", "新做：eggQ3.png"),
            ],
            [pick_heavy("P08:enforce")],
            "dr eggbot v2 三条反问勾选卡", 1560,
            mac_win(140, 180, 1180, 620, "dr eggbot v2 · Clarifying Questions", [
                "User: Build an Alex Hormozi business advisor bot",
                "[✓] 1. What are your business goals?",
                "[✓] 2. What boundaries must the bot respect?",
                "[✓] 3. Which Hormozi frameworks should it enforce?",
            ]),
        ),
        make_beat(
            "B21", "P09", "P09:^", "举例",
            "看它打一场真实谈判：一名顾问刚和客户谈完分润，双方僵持不下——要太狠吓跑客户，让太多自己白干。",
            "镜头滑入谈判改价沙盘，铺开撕边分润合同与失衡天平（吓跑客户 vs. 自己吃亏）",
            "分润僵局画面定格，待喂给 Hormozi bot",
            "谈判改价沙盘", "跟走", 610, "z1",
            [z("z1", "walk", "right", "P09:^"), z("z2", "panic", "right", "P09:Push")],
            [
                vis("U2-contract", "撕边牛皮纸分润合同底板", "出场", "滑入", "P09:meeting", 0.55, "z1", "新做：revShareContract.png"),
                vis("U2-deadlock", "僵局红签：Stalled Revenue-Share Split", "出场", "弹出", "P09:agree", 0.40, "z1", "新做：splitDeadlockTag.png"),
                vis("U2-seesawL", "天平左端：Push Too Hard → Scare Client Off", "出场", "擦出", "P09:Push", 0.50, "z2", "新做：seesawLeft.png"),
                vis("U2-seesawR", "天平右端：Give Too Much → Team Gets Burned", "出场", "画出", "P09:Give", 0.55, "z2", "新做：seesawRight.png"),
            ],
            [pick_light("P09:split")],
            "谈判改价沙盘：分润两难天平", 280,
            box(520, 170, 1260, 630, "", "", fill="#D3B68A", stroke="#8A6C46")
            + box(580, 220, 1140, 140, "CLIENT REVENUE-SHARE STALEMATE", "Neither side could agree on the split", fill="#FAF5E8", tag="CASE STUDY")
            + box(600, 420, 480, 290, "Push Too Hard", "Scare client off → $0", fill="#F5DFD6", stroke="#B83A2D")
            + box(1220, 420, 480, 290, "Give Too Much", "Team gets burned", fill="#F6E4C6", stroke="#B95835")
            + '<line x1="1080" y1="560" x2="1220" y2="560" stroke="#26231F" stroke-width="6"/>',
        ),
        make_beat(
            "B22", "P10", "P10:^", "拆开",
            "于是顾问把整份会议记录直接喂进 Hormozi bot，问下一轮反提案怎么写。",
            "会议记录便签滑入 Hormozi Bot 窗口，触发分析指示线",
            "会议记录输入完毕，bot 准备调书拆解",
            "谈判改价沙盘", "停住", 610, None,
            [z("z1", "present", "right", "P10:^")],
            [
                vis("U2-notes", "Meeting Notes 纸条滑进 Hormozi Bot 对话窗", "出场", "滑入", "P10:notes", 0.55, "z1", "新做：meetingNotesSlip.png"),
                vis("U2-botFeed", "箭头连线：Feed Into Hormozi Bot", "出场", "画出", "P10:Hormozi", 0.50, "z1", "新做：feedArrow.png"),
                vis("U2-contract", "合同卡左移让出右侧分析区", "变化", "移位", "P10:counteroffer", 0.50, "z1", "现有：U2-contract 左移"),
            ],
            [pick_light("P10:Hormozi+0.40")],
            "把会议记录喂进 Hormozi Bot", 280,
            box(540, 260, 480, 420, "Meeting Notes", "Stalled Rev-Share Deal", fill="#EFE9D8")
            + arrow(1040, 470, 1200, 470)
            + mac_win(1220, 210, 560, 520, "Hormozi Bot", [
                "Input: Meeting notes attached",
                "Q: How to structure counteroffer?",
            ]),
        ),
        make_beat(
            "B23", "P11", "P11:^", "拆开",
            "它没讲空洞鸡汤，直接调出《$100M Offers》核心铁律：卖标准化代码劳务，报价永远撞市场行情天花板。",
            "滑出《$100M Offers》手帐剪贴封面与 Market Rate Ceiling 压顶横线",
            "直指卖标准代码的天花板死结",
            "价值公式黑板", "推近", 620, "z1",
            [z("z1", "flip", "right", "P11:^"), z("z2", "slap", "right", "P11:ceiling")],
            [
                vis("U2-noPep", "划掉 Vague Pep-Talk Tips 鸡汤签", "出场", "淡入", "P11:vague", 0.40, "z1", "新做：noPepTalk.png"),
                vis("U2-book", "《$100M Offers》手帐剪贴书封", "出场", "滑入", "P11:Offers", 0.55, "z1", "新做：book100M.png"),
                vis("U2-laborRow", "标准化劳务卡：Writing Code / Basic Implementation", "出场", "擦出", "P11:standardized", 0.50, "z1", "新做：stdLaborCard.png"),
                vis("U2-ceiling", "Market Rate Ceiling 红色虚线压顶横杠", "出场", "画出", "P11:going", 0.60, "z2", "新做：marketCeiling.png"),
                vis("U2-ceiling", "红笔加粗天花板并标出 Replaceable 警告", "变化", "圈出", "P11:ceiling", 0.50, "z2", "新做：珊瑚红圈"),
            ],
            [pick_heavy("P11:ceiling")],
            "《$100M Offers》：卖标准劳务的天花板", 300,
            box(540, 210, 380, 520, "$100M OFFERS", "Alex Hormozi Playbook", fill="#F2C85B", stroke="#26231F", tag="BOOK")
            + box(980, 210, 800, 520, "", "", fill="#FAF5E8", stroke="#26231F")
            + '<line x1="1020" y1="360" x2="1740" y2="360" stroke="#B83A2D" stroke-width="8" stroke-dasharray="16 10"/>'
            + '<text x="1380" y="335" text-anchor="middle" font-family="monospace" font-size="28" font-weight="bold" fill="#B83A2D">GOING MARKET RATE CEILING</text>'
            + box(1060, 430, 640, 230, "Standardized Labor (Just Coding)", "Anyone can replace you → Cut capped", fill="#F5DFD6", stroke="#B83A2D"),
        ),
        make_beat(
            "B24", "P12", "P12:^", "拆开",
            "想突破行情上限，必须围绕两件事重新打包：第一，拿走客户的运营痛点与亏钱风险。",
            "压暗天花板卡，亮出破局拼图 01：拿走痛点 + 消除亏钱风险",
            "拼图 01 就位，留空接拼图 02",
            "价值公式黑板", "停住", 620, None,
            [z("z1", "point", "right", "P12:First,")],
            [
                vis("U2-ceiling", "旧天花板卡片缩小退居左角", "变化", "缩小", "P12:break", 0.45, "z1", "现有：U2-ceiling 缩小"),
                vis("U2-repackHead", "标题条：REPACKAGE THE DEAL AROUND TWO THINGS", "出场", "擦出", "P12:repackage", 0.45, "z1", "新做：repackHeader.png"),
                vis("U2-repack1", "破局拼图 01：Remove Operational Headaches", "出场", "滑入", "P12:First,", 0.55, "z1", "新做：repackCard1.png"),
                vis("U2-riskSub", "副标高亮：& Risk of Losing Money", "出场", "画出", "P12:risk", 0.45, "z1", "新做：riskUnderline.png"),
            ],
            [pick_light("P12:First,")],
            "重打包原则 1：拿走痛点与风险", 300,
            box(540, 190, 1220, 100, "HOW TO BREAK PAST MARKET RATES", "", fill="#EFE9D8")
            + box(540, 330, 580, 420, "01 · Remove Headaches", "Take away operational pain\n& risk of losing money", fill="#CFE3D5", stroke="#1B6E68", tag="FIRST")
            + box(1180, 330, 580, 420, "02 · ...", "（下一拍填入）", fill="#EFE9D8", dashed=True),
        ),
        make_beat(
            "B25", "P12", "P12:Second,", "拆开",
            "第二，让客户不用亲自盯每个零碎环节，直接拿到他真正要的商业结果。",
            "拼图 02 滑入扣合：Deliver Business Result without Micromanaging",
            "两块价值拼图扣合完毕，准备落到改写合同",
            "价值公式黑板", "停住", 620, None,
            [z("z1", "slap", "right", "P12:Second,")],
            [
                vis("U2-repack2", "破局拼图 02：Deliver Real Business Result", "出场", "擦出", "P12:Second,", 0.55, "z1", "新做：repackCard2.png"),
                vis("U2-noMicro", "划掉 Manage Every Moving Piece 碎活清单", "出场", "弹出", "P12:moving", 0.45, "z1", "新做：noMicromanageTag.png"),
            ],
            [],
            "重打包原则 2：省心交付商业结果", 300,
            box(540, 190, 1220, 100, "HOW TO BREAK PAST MARKET RATES", "", fill="#EFE9D8")
            + box(540, 330, 580, 420, "01 · Remove Headaches", "Take away operational pain & risk", fill="#CFE3D5", stroke="#1B6E68", tag="FIRST")
            + box(1180, 330, 580, 420, "02 · Deliver Result", "No managing every moving piece", fill="#D7E6F2", stroke="#2A4D7A", tag="SECOND"),
        ),
        make_beat(
            "B26", "P13", "P13:^", "举例",
            "看完会议记录，bot 一眼揪出瓶颈：按旧条款你看起来就是个随时能换掉的技术外包。",
            "镜头移回分润合同，红笔在旧条款上标出 Replaceable Tech Contractor 瓶颈",
            "旧合同定性清楚，马上亮出两步改案",
            "改价阶梯图", "跟走", 615, "z1",
            [z("z1", "walk", "right", "P13:^"), z("z2", "surprise", "left", "P13:replaceable")],
            [
                vis("U2-oldTerms", "旧合同条款纸条与瓶颈高亮", "出场", "滑入", "P13:bottleneck", 0.50, "z1", "新做：oldTermsSlip.png"),
                vis("U2-oldTerms", "红笔划掉 Replaceable Tech Contractor", "变化", "划掉", "P13:replaceable", 0.50, "z2", "新做：珊瑚划除线"),
                vis("U2-twoMoves", "预告条：REWRITE IN TWO MOVES", "出场", "擦出", "P13:rewrote", 0.45, "z2", "新做：twoMovesBanner.png"),
            ],
            [pick_light("P13:bottleneck")],
            "揪出瓶颈：旧条款=可替代技术外包", 1560,
            box(140, 200, 1180, 580, "", "", fill="#FAF5E8", stroke="#26231F")
            + box(200, 260, 1060, 170, "OLD TERMS: Replaceable Tech Contractor", "Flat split argument → Deadlock", fill="#F5DFD6", stroke="#B83A2D")
            + cross_out(240, 290, 1220, 400)
            + box(200, 480, 1060, 240, "TWO-MOVE REWRITE", "Move 1: Threshold Ladder  |  Move 2: Growth Ownership", fill="#EFE9D8", dashed=True),
        ),
        make_beat(
            "B27", "P13", "P13:Move", "拆开",
            "第一招：固定费不动，高比例分润严卡销售门槛——基线内 30%，超过门槛才拿 40%。",
            "画出 30% → 40% 分润门槛阶梯折线图，标出 Baseline 门槛线",
            "门槛折线清晰展开，准备高光零风险区",
            "改价阶梯图", "推近", 630, "z1",
            [z("z1", "point", "left", "P13:Move")],
            [
                vis("U2-fixedFee", "固定费锁定标签：Fixed Fee = Flat", "出场", "擦出", "P13:fixed", 0.45, "z1", "新做：fixedFeePill.png"),
                vis("U2-ladderChart", "30% → 40% 分润门槛阶梯折线图", "出场", "画出", "P13:threshold", 0.85, "z1", "新做：thresholdStepChart.png"),
                vis("U2-30", "左阶数字标签：30% up to Baseline", "出场", "弹出", "P13:thirty", 0.40, "z1", "新做：stepLabel30.png"),
                vis("U2-40", "右阶数字标签：40% Above Threshold", "出场", "弹出", "P13:forty", 0.40, "z1", "新做：stepLabel40.png"),
            ],
            [pick_heavy("P13:forty+0.40")],
            "Move 1：30% → 40% 分润门槛阶梯", 1560,
            box(140, 180, 1180, 620, "", "", fill="#FAF5E8", stroke="#1B6E68", tag="MOVE 01 · THRESHOLD SPLIT")
            + '<polyline points="240,660 660,660 660,440 1220,300" fill="none" stroke="#1B6E68" stroke-width="10"/>'
            + '<line x1="660" y1="260" x2="660" y2="740" stroke="#D97757" stroke-width="5" stroke-dasharray="12 8"/>'
            + '<text x="450" y="620" text-anchor="middle" font-family="monospace" font-size="34" font-weight="bold" fill="#26231F">30% Baseline</text>'
            + '<text x="980" y="340" text-anchor="middle" font-family="monospace" font-size="34" font-weight="bold" fill="#1B6E68">40% Above Threshold</text>',
        ),
        make_beat(
            "B28", "P13", "P13:Until", "结论",
            "客户真正赚到钱之前，一分额外费用都不用付——零新增下行风险。（段末留 1 秒读图）",
            "绿色高光铺满门槛左侧 $0 Extra Risk Zone，定格留白 1 秒供读图",
            "Move 1 零风险结构清晰定格",
            "改价阶梯图", "停住", 630, None,
            [z("z1", "nod", "left", "P13:Until")],
            [
                vis("U2-zeroRisk", "绿色高光带：$0 ADDED RISK UNTIL CLIENT MAKES MONEY", "出场", "擦出", "P13:nothing", 0.65, "z1", "新做：zeroRiskBand.png"),
                vis("U2-ladderChart", "红笔圈出 ZERO ADDED RISK 结论区", "变化", "圈出", "P13:zero", 0.50, "z1", "新做：珊瑚红圈"),
            ],
            [],
            "零新增下行风险（留 1s 读图停顿）", 1560,
            box(140, 180, 1180, 620, "", "", fill="#FAF5E8", stroke="#1B6E68", tag="MOVE 01 · ZERO RISK")
            + '<rect x="240" y="450" width="420" height="250" fill="#CFE3D5" fill-opacity="0.75"/>'
            + '<text x="450" y="570" text-anchor="middle" font-family="monospace" font-size="32" font-weight="bold" fill="#1B6E68">$0 EXTRA RISK</text>'
            + '<text x="450" y="615" text-anchor="middle" font-family="PingFang SC, sans-serif" font-size="24" fill="#26231F">客户赚钱前不加收一分钱</text>'
            + '<polyline points="240,660 660,660 660,440 1220,300" fill="none" stroke="#1B6E68" stroke-width="10"/>'
            + '<text x="980" y="340" text-anchor="middle" font-family="monospace" font-size="34" font-weight="bold" fill="#1B6E68">40% Above</text>',
        ),
        make_beat(
            "B29", "P14", "P14:^", "拆开",
            "第二招：接下客户最头疼的增长脏活——跑营销测试、召回沉睡老名单、盯月度营收。",
            "三枚彩色增长胶带拍上合同：Marketing Tests / Dormant Leads / Monthly Revenue",
            "三块增长筹码贴齐，准备翻转角色印章",
            "改价阶梯图", "拉远", 610, "z1",
            [z("z1", "slap", "left", "P14:^"), z("z2", "present", "left", "P14:reactivating")],
            [
                vis("U2-m2Head", "MOVE 02 标题胶带：Own the Painful Growth Work", "出场", "擦出", "P14:painful", 0.45, "z1", "新做：move2Header.png"),
                vis("U2-grow1", "增长标签 1：Run Marketing Tests", "出场", "滑入", "P14:marketing", 0.45, "z1", "新做：growTape1.png"),
                vis("U2-grow2", "增长标签 2：Reactivate Dormant Leads", "出场", "擦出", "P14:reactivating", 0.45, "z2", "新做：growTape2.png"),
                vis("U2-grow3", "增长标签 3：Track Monthly Revenue", "出场", "弹出", "P14:monthly", 0.40, "z2", "新做：growTape3.png"),
            ],
            [pick_light("P14:marketing+0.50")],
            "Move 2：三枚增长执行胶带拍落", 1560,
            box(140, 180, 1180, 610, "", "", fill="#FAF5E8", stroke="#26231F", tag="MOVE 02 · OWN THE GROWTH WORK")
            + box(200, 270, 320, 260, "Marketing Tests", "跑投放与转化测试", fill="#F6E4C6", stroke="#B95835")
            + box(570, 270, 320, 260, "Dormant Leads", "召回沉睡老名单", fill="#CFE3D5", stroke="#1B6E68")
            + box(940, 270, 320, 260, "Monthly Revenue", "月度营收追踪", fill="#D7E6F2", stroke="#2A4D7A")
            + box(260, 590, 940, 140, "Role Flip Incoming...", "Coder → Revenue Builder", fill="#EFE9D8", dashed=True),
        ),
        make_beat(
            "B30", "P14", "P14:flips", "对比",
            "这两招一改，你的身份就从写代码的翻成造营收的，再补一条 BATNA 冷静提醒：别为 10% 谈崩好合作。",
            "旧章 CODER 被红章 REVENUE BUILDER 霸气翻盖，右下角贴出黄色 BATNA 冷静便签",
            "角色翻转 + BATNA 理性底线同时定格",
            "改价阶梯图", "停住", 610, None,
            [z("z1", "cover", "left", "P14:flips"), z("z2", "think", "left", "P14:backup")],
            [
                vis("U2-oldCoder", "划掉旧身份章：Person Who Writes Your Code", "变化", "划掉", "P14:writes", 0.45, "z1", "新做：coderCrossOut.png"),
                vis("U2-roleStamp", "旧章 CODER 换图为红章 REVENUE BUILDER", "变化", "换图", "P14:brings", 0.50, "z1", "新做：stampRevBuilder.png"),
                vis("U2-bargain", "评价贴纸：Higher Split Looks Like a Bargain", "出场", "擦出", "P14:bargain", 0.45, "z1", "新做：bargainNote.png"),
                vis("U2-batna", "黄色冷静便签：Know Your BATNA · Don't Blow Up Over 10%", "出场", "滑入", "P14:backup", 0.55, "z2", "新做：batnaSticky.png"),
                vis("U2-batna", "红笔圈出 10% 理性提醒", "变化", "圈出", "P14:ten", 0.45, "z2", "新做：珊瑚红圈"),
            ],
            [pick_heavy("P14:brings"), pick_light("P14:ten+0.45")],
            "CODER → REVENUE BUILDER + BATNA", 1560,
            box(160, 200, 480, 260, "CODER", "（旧章被划盖）", fill="#D4D0C8", stroke="#78726A")
            + cross_out(190, 230, 610, 430)
            + stamp(680, 220, 560, 180, "REVENUE BUILDER")
            + box(300, 520, 940, 230, "SANITY CHECK · BATNA", "Know your backup option — don't blow up a great partnership over 10%", fill="#F2C85B", stroke="#26231F"),
        ),
        make_beat(
            "B31", "P15", "P15:^", "结论",
            "这就是专家 bot 和普通 AI 的根本区别：锚定真实原则所以有立场、不奉承，给你硬核第二意见。",
            "收束前半场，黄铜原则卡 #01「Stance > Flattery」滑入底座卡槽",
            "第一张黄铜原则卡归档，完成 U2 核心闭环",
            "原则槽归档 #01", "推近", 620, "z1",
            [z("z1", "cheer", "left", "P15:stance"), z("z2", "nod", "left", "P15:confidence")],
            [
                vis("U2-anchor", "对比头：Anchored to Real Operating Principles", "出场", "滑入", "P15:anchored", 0.50, "z1", "新做：anchoredBar.png"),
                vis("U2-summary", "亮点 1：Has an Actual Stance · Does Not Flatter", "出场", "擦出", "P15:stance", 0.55, "z1", "新做：u2Takeaway1.png"),
                vis("U2-blind", "亮点 2：Flags Blind Spots Against a Strict Bar", "出场", "画出", "P15:blind", 0.55, "z1", "新做：u2Takeaway2.png"),
                vis("U2-pCard1", "黄铜原则卡 #01：Stance > Flattery 插入原则底座", "出场", "滑入", "P15:second", 0.65, "z2", "新做：principleCard01.png"),
                vis("U2-pCard1", "自信加分星标：Changes Your Confidence", "变化", "长大", "P15:confidence", 0.45, "z2", "新做：confidenceStar.png"),
            ],
            [pick_heavy("P15:second+0.40")],
            "原则卡 #01 归槽：有立场胜过奉承", 1560,
            box(160, 190, 1140, 230, "EXPERT BOT vs. EVERYDAY CHAT", "Actual Stance · No Flattery · Sharp Second Opinion", fill="#CFE3D5", stroke="#1B6E68")
            + principle_card(240, 480, 980, 240, "01", "STANCE > FLATTERY  (Real Operating Principles)"),
        ),
        make_beat(
            "B32", "P16", "P16:^", "过渡",
            "片中自然订阅提示，随后小炸迈步沿马蹄桌右翼滑向排程教练席。",
            "右下角弹出轻巧 S2 订阅便签，小炸向右实走跨入 U3 晨间打卡席",
            "S2 订阅自然过场，镜头滑进 U3",
            "跨站接缝 U2→U3", "跟走", 605, "z2",
            [z("z1", "wave", "left", "P16:^"), z("z2", "walk", "right", "P16:click")],
            [
                vis("U2-subPill", "轻巧手帐订阅贴纸（One Click · 不喊口号）", "出场", "弹出", "P16:subscribed", 0.45, "z1", "新做：midSubscribeSticker.png"),
                vis("U2-seam3", "马蹄桌右翼红线延伸至 08:00 排程席", "出场", "画出", "P16:click", 0.60, "z2", "新做：跨站红线 U2→U3"),
            ],
            [pick_light("P16:subscribed+0.45")],
            "片中轻巧订阅 → 跨入 U3 排程席", 1120,
            box(140, 260, 480, 360, "Principle #01", "（左移留位）", fill="#F2C85B")
            + box(720, 560, 420, 140, "SUBSCRIBE · ONE CLICK", "轻巧手帐贴纸", fill="#FAF5E8", stroke="#B83A2D")
            + arrow(640, 440, 1780, 440)
            + box(1400, 240, 420, 400, "U3 晨间 08:00 席", "James Clear Routine", fill="#CFE3D5", dashed=True),
        ),
    ]

    # ==================== U3 · James Clear 排程教练席（P17–P19） ====================
    u3_beats = [
        make_beat(
            "B33", "P17", "P17:^", "铺垫",
            "单聊一位专家只是第一步，配合 Grok Bot 两项内置能力立刻解锁更强玩法。",
            "亮出两枚 Grok Bot 原生功能开关：01 Scheduled Routine 点亮，02 Group Chat 预告",
            "双功能总开关就位，聚焦第一项排程",
            "晨间打卡席", "停住", 610, None,
            [z("z1", "present", "right", "P17:^")],
            [
                vis("U3-step1", "步骤条：Step 1 = Chatting With One Expert", "出场", "擦出", "P17:one", 0.45, "z1", "新做：step1Pill.png"),
                vis("U3-feat1", "原生功能开关 01：Scheduled Routine（高亮）", "出场", "滑入", "P17:two", 0.55, "z1", "新做：featRoutine.png"),
                vis("U3-feat2", "原生功能开关 02：Group Chat（预告）", "出场", "淡入", "P17:stronger", 0.45, "z1", "新做：featGroup.png"),
                vis("U3-unlock", "解锁弧线箭头指亮功能 01", "出场", "画出", "P17:unlock", 0.50, "z1", "新做：unlockArrow.png"),
            ],
            [pick_light("P17:features+0.40")],
            "解锁 Grok Bot 两项原生功能", 300,
            box(560, 160, 1140, 90, "2 BUILT-IN GROK BOT FEATURES", "", fill="#EFE9D8")
            + box(560, 300, 540, 400, "01 · SCHEDULED ROUTINE", "主动定时发消息盯进度", fill="#CFE3D5", stroke="#1B6E68", tag="ACTIVE")
            + box(1160, 300, 540, 400, "02 · GROUP CHAT", "双专家同屋互怼（下一站）", fill="#EFE9D8", stroke="#8A8074", dashed=True),
        ),
        make_beat(
            "B34", "P18", "P18:^", "举例",
            "第一个延伸是把专家做成定时打卡教练，比如围绕《原子习惯》作者 James Clear 建 bot。",
            "James Clear 真人彩照 + 官方青心 Grok Bot 角标与《Atomic Habits》手帐卡滑入",
            "James Clear 教练卡落位，准备和普通 AI 对比",
            "晨间打卡席", "推近", 620, "z1",
            [z("z1", "flip", "right", "P18:scheduled"), z("z2", "nod", "right", "P18:Clear")],
            [
                vis("U3-extTag", "角标：Extension 01 · Accountability Coach", "出场", "擦出", "P18:scheduled", 0.45, "z1", "新做：ext1Tag.png"),
                vis("U3-habitTag", "目标便签：Build a New Daily Habit", "出场", "滑入", "P18:habit", 0.45, "z1", "新做：dailyHabitSticky.png"),
                vis("U3-clear", "James Clear 真人彩照 + 青心 Grok Bot 徽章", "出场", "滑入", "P18:James", 0.60, "z2", "现有：portrait-clear.jpg 合成大卡"),
                vis("U3-habits", "《Atomic Habits》书封与习惯打卡签", "出场", "擦出", "P18:Atomic", 0.50, "z2", "新做：bookAtomicHabits.png"),
            ],
            [pick_light("P18:James+0.45")],
            "James Clear 真人贴纸 + 《Atomic Habits》", 300,
            box(580, 190, 1140, 580, "", "", fill="#FAF5E8", stroke="#1B6E68")
            + avatar(840, 430, 140, "JAMES CLEAR", "Atomic Habits Coach", "#14B8A6", "#1B6E68")
            + box(1100, 260, 540, 420, "ATOMIC HABITS", "Scheduled Accountability Coach", fill="#CFE3D5", stroke="#1B6E68", tag="ROUTINE"),
        ),
        make_beat(
            "B35", "P19", "P19:^", "对比",
            "普通 AI 给你五条漂亮建议，关掉标签页两天后就忘得一干二净。",
            "左栏普通 AI 列出 5 条建议，翻页 Day 1 → Day 2 覆尘压暗变灰",
            "左栏遗忘痛点定格，为右侧 08:00 主动弹窗蓄力",
            "晨间打卡席", "拉远", 605, "z1",
            [z("z1", "shrug", "right", "P19:ordinary"), z("z2", "oops", "right", "P19:forget")],
            [
                vis("U3-ordAI", "左栏普通 AI 5 条习惯清单卡片", "出场", "擦出", "P19:five", 0.50, "z1", "新做：fiveBulletsCard.png"),
                vis("U3-closeTab", "关闭标签页图标 Close Tab ×", "出场", "弹出", "P19:close", 0.40, "z1", "新做：closeTabIcon.png"),
                vis("U3-ordAI", "翻页到 Day 2 整卡覆尘缩小压暗", "变化", "缩小", "P19:two", 0.55, "z2", "新做：day2DustyOverlay.png"),
                vis("U3-ordAI", "红笔划掉 Forgotten in 2 Days", "变化", "划掉", "P19:forget", 0.45, "z2", "新做：珊瑚划除线"),
            ],
            [],
            "对比：普通 AI 两天就忘", 280,
            box(520, 220, 560, 540, "ORDINARY AI", "5 neat bullets → Close tab\nDay 2: Forgotten", fill="#D4D0C8", stroke="#78726A", tag="PASSIVE")
            + cross_out(560, 320, 1040, 680)
            + box(1140, 220, 620, 540, "GROK BOT ROUTINE", "（右侧待闹钟点亮）", fill="#EFE9D8", dashed=True),
        ),
        make_beat(
            "B36", "P19", "P19:Inside", "拆开",
            "在 Grok Bot 里设好每日排程，每天早上八点它主动发消息问你今天读书了没，再帮你调环境、缩下一步。",
            "右侧撕页日历 + 写实 James Clear Bot 窗点亮 08:00 闹钟，弹出早安打卡气泡与环境微调勾",
            "主动教练机制完整演示",
            "晨间打卡席", "停住", 605, None,
            [z("z1", "surprise", "right", "P19:eight"), z("z2", "slap", "right", "P19:tweak")],
            [
                vis("U3-alarm", "手帐日历 + 08:00 Daily Routine 闹钟徽章", "出场", "弹出", "P19:routine", 0.45, "z1", "新做：alarm0800.png"),
                vis("U3-ping", "主动推送提示角标：Messages You First", "出场", "滑入", "P19:messages", 0.45, "z1", "新做：activePingBadge.png"),
                vis("U3-chat", "写实 James Clear Bot 窗：Morning — did you read today?", "出场", "滑入", "P19:Morning", 0.55, "z1", "新做：clearMorningWin.png"),
                vis("U3-envRow", "打卡步 1：Tweak Your Environment", "出场", "擦出", "P19:environment", 0.45, "z2", "新做：tweakEnvRow.png"),
                vis("U3-shrinkRow", "打卡步 2：Shrink the Next Step", "出场", "画出", "P19:shrink", 0.50, "z2", "新做：shrinkStepRow.png"),
                vis("U3-chat", "青绿笔圈出两项主动微调动作", "变化", "圈出", "P19:step", 0.45, "z2", "新做：青绿手绘圈"),
            ],
            [pick_heavy("P19:Morning-0.35")],
            "08:00 Daily Routine 主动弹窗打卡", 280,
            box(520, 240, 480, 500, "Ordinary AI", "（左栏压暗）", fill="#D4D0C8", stroke="#78726A")
            + mac_win(1050, 180, 740, 590, "James Clear Bot · 08:00 Daily", [
                "⏰ Routine · 08:00 AM Active Ping",
                "Bot: Morning — did you read today?",
                "✓ Tweak your environment",
                "✓ Shrink the next step to 2 mins",
            ]),
        ),
        make_beat(
            "B37", "P19", "P19:passive", "结论",
            "它不再是被动的搜索框，而是盯你练动作的教练；收进原则卡 #02 并走向圆桌辩论席。",
            "划掉 Passive Search Box，黄铜原则卡 #02 归槽，小炸沿红线跨入 U4 辩论圆桌",
            "U3 收束完成，无缝跨进 U4 圆桌辩论席",
            "跨站接缝 U3→U4", "跟走", 605, "z2",
            [z("z1", "cheer", "right", "P19:coach"), z("z2", "walk", "right", "P19:reps")],
            [
                vis("U3-noSearch", "划掉 Passive Search Box 标签", "变化", "划掉", "P19:search", 0.45, "z1", "新做：noSearchBox.png"),
                vis("U3-pCard2", "黄铜原则卡 #02：Active Coach > Search Box", "出场", "滑入", "P19:coach", 0.55, "z1", "新做：principleCard02.png"),
                vis("U3-seam4", "闹钟指针化作珊瑚红线引向双专家圆桌", "出场", "画出", "P19:reps", 0.55, "z2", "新做：跨站红线 U3→U4"),
            ],
            [pick_heavy("P19:coach+0.40")],
            "原则卡 #02 归槽 → 跨入 U4 辩论圆桌", 1040,
            principle_card(120, 270, 780, 250, "02", "ACTIVE COACH > PASSIVE SEARCH BOX")
            + arrow(920, 410, 1780, 410)
            + box(1360, 220, 460, 430, "U4 双专家辩论圆桌", "Hormozi vs. Naval", fill="#D7E6F2", dashed=True),
        ),
    ]

    # ==================== U4 · Hormozi vs. Naval 圆桌辩论席（P20–P27） ====================
    u4_beats = [
        make_beat(
            "B38", "P20", "P20:^", "铺垫",
            "第二个延伸玩法用 Grok Bot 群聊：把两位世界观截然相反的专家关进同一个房间，把难题丢在正中间。",
            "铺开马蹄桌顶部弧区对坐辩论圆桌，中央贴出 Group Chat Debate Room 标题",
            "双席圆桌骨架就位，待放中央两难选题",
            "圆桌辩论席", "停住", 610, None,
            [z("z1", "present", "left", "P20:^"), z("z2", "slap", "left", "P20:middle")],
            [
                vis("U4-table", "圆桌辩论席牛皮纸底板 + Group Chat 标题条", "出场", "滑入", "P20:group", 0.60, "z1", "新做：debateTableMat.png"),
                vis("U4-ext2Tag", "角标：Extension 02 · Group Chat Feature", "出场", "弹出", "P20:second", 0.40, "z1", "新做：ext2Tag.png"),
                vis("U4-twoChairs", "圆桌左右对坐双席位图标（Opposite Worldviews）", "出场", "擦出", "P20:different", 0.50, "z1", "新做：oppositeSeats.png"),
                vis("U4-dilemmaBox", "中央红色虚线难题区：Drop Your Toughest Dilemma", "出场", "画出", "P20:dilemma", 0.55, "z2", "新做：dilemmaZone.png"),
            ],
            [pick_light("P20:group+0.40")],
            "开启 U4：双专家群聊辩论圆桌", 1560,
            box(140, 150, 1180, 88, "EXTENSION 02 · TWO-EXPERT DEBATE ROOM", "", fill="#EFE9D8")
            + '<ellipse cx="730" cy="530" rx="540" ry="260" fill="#D3B68A" stroke="#8A6C46" stroke-width="5"/>'
            + box(510, 420, 440, 220, "YOUR DILEMMA", "（丢在圆桌正中）", fill="#FAF5E8", stroke="#B83A2D", dashed=True),
        ),
        make_beat(
            "B39", "P21", "P21:^", "提问",
            "拿一个创业者最常撞上的岔路口：方案 A 接客户定制外包，头期现金流很香但吃光日程。",
            "圆桌中央摊开左分支卡片 Option A：Custom Client Project（现金流 vs. 吃光日程）",
            "Option A 摆在圆桌左半，等待 Option B 对立",
            "圆桌辩论席", "停住", 610, None,
            [z("z1", "flip", "left", "P21:Option")],
            [
                vis("U4-forkSign", "岔路口手绘路牌：Classic Fork in the Road", "出场", "画出", "P21:fork", 0.50, "z1", "新做：forkSign.png"),
                vis("U4-optA", "Option A 卡片：Custom Software Project", "出场", "擦出", "P21:Option", 0.60, "z1", "新做：optionACard.png"),
                vis("U4-optACash", "绿标签：+ Upfront Deposit & Quick Cash Flow", "出场", "滑入", "P21:deposit", 0.45, "z1", "新做：optACashTag.png"),
                vis("U4-optA", "红笔标出 Eats Up Calendar 痛点", "变化", "圈出", "P21:calendar", 0.50, "z1", "新做：珊瑚手绘圈"),
            ],
            [pick_light("P21:deposit+0.45")],
            "经典岔路口 · Option A 外包现金流", 1560,
            box(140, 170, 1180, 620, "", "", fill="#D3B68A", stroke="#8A6C46")
            + box(200, 240, 500, 480, "OPTION A · Custom Client", "+ Solid Upfront Deposit\n+ Quick Cash Flow\n- Eats Up Calendar", fill="#F6E4C6", stroke="#B95835", tag="FORK A")
            + box(760, 240, 500, 480, "OPTION B · ...", "（下一拍摊开）", fill="#EFE9D8", dashed=True),
        ),
        make_beat(
            "B40", "P21", "P21:Option#2", "对比",
            "方案 B 拒掉外包，把全部时间砸进自己的独立 AI 产品：没即期现金，但做起来上限高得多。",
            "圆桌右半滑入 Option B 卡片：Independent AI Product（$0 即期现金 vs. 高上限）",
            "A/B 二选一僵局在桌面正中形成对峙",
            "圆桌辩论席", "停住", 610, None,
            [z("z1", "slap", "left", "P21:Option#2")],
            [
                vis("U4-optB", "Option B 卡片：Independent AI Product", "出场", "滑入", "P21:Option#2", 0.55, "z1", "新做：optionBCard.png"),
                vis("U4-optBZero", "灰标签：- $0 Instant Money", "出场", "淡入", "P21:instant", 0.40, "z1", "新做：optBZeroTag.png"),
                vis("U4-optBUp", "蓝绿上升箭头：+ Way More Upside", "出场", "画出", "P21:upside", 0.50, "z1", "新做：optBUpsideArrow.png"),
                vis("U4-vs", "中央弹出 A vs. B 闪电对峙徽章", "出场", "弹出", "P21:takes", 0.40, "z1", "新做：vsBadge.png"),
            ],
            [pick_heavy("P21:takes+0.35")],
            "经典岔路口 · Option A vs. Option B", 1560,
            box(140, 170, 1180, 620, "", "", fill="#D3B68A", stroke="#8A6C46")
            + box(200, 240, 480, 480, "OPTION A · Custom", "+ Cash Now\n- Eats Calendar", fill="#F6E4C6", stroke="#B95835", tag="FORK A")
            + box(780, 240, 480, 480, "OPTION B · Product", "- $0 Instant Money\n+ High Upside", fill="#D7E6F2", stroke="#2A4D7A", tag="FORK B")
            + '<circle cx="730" cy="480" r="46" fill="#B83A2D"/><text x="730" y="492" text-anchor="middle" font-family="monospace" font-size="30" font-weight="bold" fill="#FAF5E8">VS</text>',
        ),
        make_beat(
            "B41", "P22", "P22:^", "举例",
            "把这道难题丢进双专家群聊：一边坐着 Alex Hormozi bot，另一边是告诫别只出租时间的 Naval Ravikant bot。",
            "A/B 卡缩小居中，左右两席滑入 Hormozi（回访橙圆标）与 Naval（真人彩照 + 白四瓣云标）与写实群聊窗",
            "两位立场相反的大师正式落座对峙",
            "圆桌辩论席", "推近", 625, "z1",
            [z("z1", "point", "left", "P22:two"), z("z2", "present", "left", "P22:Naval")],
            [
                vis("U4-optA", "A/B 卡片缩小移至群聊窗顶部作为议题条", "变化", "缩小", "P22:choice", 0.45, "z1", "现有：A/B 缩顶条"),
                vis("U4-gcWin", "写实 Grok Bot Group Chat 窗体（红黄绿三点 + Illustration）", "出场", "擦出", "P22:group", 0.55, "z1", "新做：groupChatWin.png"),
                vis("U4-hormoziSeat", "左席：Alex Hormozi 真人贴纸（回访橙圆标）", "出场", "滑入", "P22:Hormozi", 0.55, "z1", "现有：portrait-hormozi.jpg"),
                vis("U4-navalSeat", "右席：Naval Ravikant 真人贴纸（白四瓣云标）", "出场", "滑入", "P22:Naval", 0.55, "z2", "现有：portrait-naval.jpg"),
                vis("U4-navalSub", "Naval 铭言签：Don't Just Rent Out Your Time", "出场", "擦出", "P22:rent", 0.50, "z2", "新做：navalTagline.png"),
            ],
            [],
            "Hormozi vs. Naval 双席入座群聊", 1560,
            mac_win(140, 160, 1180, 640, "Grok Bot Group Chat · Option A vs. B", [])
            + avatar(340, 440, 120, "Alex Hormozi", "Cash & Validation", "#F97316", "#D97757")
            + avatar(1120, 440, 120, "Naval Ravikant", "Code & Leverage", "#FFFFFF", "#1B6E68")
            + box(510, 320, 440, 220, "A vs. B Dilemma", "Topic Pinned", fill="#EFE9D8"),
        ),
        make_beat(
            "B42", "P23", "P23:^", "拆开",
            "火药味立刻起来了：Hormozi bot 站队 Option A 但要加护栏——有人掏钱就是最便宜最干净的市场验证。",
            "左侧 Hormozi 亮起橙色发言泡：Back Option A with Guardrails + Market Validation",
            "Hormozi 核心论点铺开，准备亮三条护栏",
            "圆桌辩论席", "停住", 625, None,
            [z("z1", "slap", "left", "P23:Hormozi")],
            [
                vis("U4-sparks", "桌面火花手绘线条：Sparks Immediately", "出场", "画出", "P23:sparks", 0.45, "z1", "新做：sparksLines.png"),
                vis("U4-hArg1", "Hormozi 发言气泡：Option A — With Guardrails", "出场", "擦出", "P23:guardrails", 0.55, "z1", "新做：hormoziBubble1.png"),
                vis("U4-hPay", "付费客户徽章：Paying Client Right Now", "出场", "滑入", "P23:pay", 0.45, "z1", "新做：payingClientPill.png"),
                vis("U4-hVal", "高亮标签：Cheapest, Cleanest Market Validation", "出场", "画出", "P23:validation", 0.55, "z1", "新做：validationTag.png"),
            ],
            [pick_heavy("P23:guardrails+0.40")],
            "Round 1 · Hormozi：带护栏拿现金验证", 1560,
            mac_win(140, 160, 1180, 640, "Group Chat · Round 1 (Hormozi)", [])
            + avatar(310, 410, 105, "Hormozi", "SPEAKING", "#F97316", "#D97757")
            + box(470, 250, 790, 220, "Back Option A — WITH GUARDRAILS", "Paying client = cleanest, cheapest market validation", fill="#F6E4C6", stroke="#D97757")
            + box(470, 510, 790, 220, "3 Guardrails Loading...", "Fund product · Cap hours · Reuse pieces", fill="#EFE9D8", dashed=True),
        ),
        make_beat(
            "B43", "P23", "P23:fund", "拆开",
            "拿客户现金养产品、锁死每周工时上限、确保定制组件以后能复用；关门空造没人要的东西成本高得多。",
            "三条护栏勾选依次点亮，红笔划掉 Building in a Vacuum",
            "Hormozi 第一轮立论收完，轮到 Naval 反击",
            "圆桌辩论席", "停住", 625, None,
            [z("z1", "point", "left", "P23:capped"), z("z2", "shrug", "left", "P23:vacuum")],
            [
                vis("U4-hRail1", "护栏 1：Take Cash to Fund Your Own Product", "出场", "滑入", "P23:fund", 0.45, "z1", "新做：guardrail1.png"),
                vis("U4-hRail2", "护栏 2：Keep Weekly Hours Capped", "出场", "擦出", "P23:capped", 0.45, "z1", "新做：guardrail2.png"),
                vis("U4-hRail3", "护栏 3：Custom Pieces Reused Later", "出场", "滑入", "P23:reused", 0.45, "z1", "新做：guardrail3.png"),
                vis("U4-vacuum", "红笔划掉 Building Alone in a Vacuum", "变化", "划掉", "P23:vacuum", 0.50, "z2", "新做：珊瑚划除线"),
            ],
            [pick_light("P23:reused+0.45")],
            "Hormozi 三护栏 + 划掉闭门空造", 1560,
            mac_win(140, 160, 1180, 640, "Group Chat · Hormozi Guardrails", [])
            + avatar(310, 410, 105, "Hormozi", "ROUND 1", "#F97316", "#D97757")
            + box(470, 250, 790, 240, "3 GUARDRAILS", "1. Fund own product  2. Cap weekly hours  3. Reusable pieces", fill="#CFE3D5", stroke="#1B6E68")
            + box(470, 530, 790, 170, "Building Alone in a Vacuum = Higher Cost", "", fill="#F5DFD6", stroke="#B83A2D")
            + cross_out(510, 560, 1210, 670),
        ),
        make_beat(
            "B44", "P24", "P24:^", "对比",
            "Naval bot 立刻顶回去：给单一客户做定制本质上还是出租时间，连分润也只是看起来像所有权。",
            "左席 Hormozi 压暗，右席 Naval 亮起冷蓝气泡 + 时钟锁链图标「Renting Your Hours」",
            "Naval 反驳视角接管桌面",
            "圆桌辩论席", "停住", 625, None,
            [z("z1", "flip", "left", "P24:pushed"), z("z2", "oops", "left", "P24:renting")],
            [
                vis("U4-hArg1", "左席 Hormozi 气泡压暗", "变化", "缩小", "P24:Naval", 0.45, "z1", "现有：Hormozi 气泡压暗"),
                vis("U4-nArg1", "Naval 反击气泡：Trading Your Own Labor", "出场", "滑入", "P24:labor", 0.55, "z1", "新做：navalBubble1.png"),
                vis("U4-clockChain", "时钟锁链图示：Renting Out Your Hours", "出场", "弹出", "P24:renting", 0.45, "z2", "新做：clockChain.png"),
                vis("U4-revTrap", "划掉虚线签：Rev-Share Only Looks Like Ownership", "出场", "擦出", "P24:ownership", 0.50, "z2", "新做：revShareTrap.png"),
            ],
            [pick_heavy("P24:renting+0.40")],
            "Round 2 · Naval：定制外包仍是出租时间", 1560,
            mac_win(140, 160, 1180, 640, "Group Chat · Round 2 (Naval Pushback)", [])
            + avatar(1140, 410, 105, "Naval", "SPEAKING", "#FFFFFF", "#1B6E68")
            + box(200, 250, 780, 230, "STILL RENTING YOUR HOURS", "Custom work = trading labor; rev-share ≠ true ownership", fill="#D7E6F2", stroke="#2A4D7A")
            + box(200, 520, 780, 190, "Project Ends → Income Stops", "Doesn't pay you while you sleep", fill="#EFE9D8", stroke="#78726A"),
        ),
        make_beat(
            "B45", "P24", "P24:sleep", "拆开",
            "项目一停收入就停；除非真正拥有代码并能卖给所有人，否则就该拒绝，去做无须许可就能规模化的代码与媒体。",
            "画出蓝绿上升杠杆弧线：Code & Media That Scales While You Sleep",
            "Naval 杠杆法则完整呈现",
            "圆桌辩论席", "停住", 625, None,
            [z("z1", "point", "left", "P24:sleep"), z("z2", "present", "left", "P24:scales")],
            [
                vis("U4-sleepStop", "断电图标：Stops Paying You While You Sleep", "出场", "淡入", "P24:sleep", 0.45, "z1", "新做：sleepStopIcon.png"),
                vis("U4-ownResell", "前提条：Own the Code & Resell to Everyone", "出场", "滑入", "P24:resell", 0.50, "z1", "新做：ownResellCard.png"),
                vis("U4-sayNo", "红笔便签：Naval's Simple Rule → Say No", "出场", "弹出", "P24:simple", 0.40, "z1", "新做：navalSayNoTag.png"),
                vis("U4-nCurve", "无许可杠杆曲线：Code or Media That Scales", "出场", "画出", "P24:code#2", 0.65, "z2", "新做：leverageCurve.png"),
                vis("U4-nCurve", "青绿高亮圈出 Scales Without Permission", "变化", "圈出", "P24:permission", 0.50, "z2", "新做：青绿手绘圈"),
            ],
            [pick_light("P24:code#2+0.45")],
            "Naval 原则：做无须许可的代码与媒体杠杆", 1560,
            mac_win(140, 160, 1180, 640, "Group Chat · Naval Leverage Rule", [])
            + avatar(1140, 410, 105, "Naval", "ROUND 2", "#FFFFFF", "#1B6E68")
            + box(200, 240, 780, 480, "PERMISSIONLESS LEVERAGE", "Own the Code & Media → Resell to Everyone\nPays You While You Sleep", fill="#CFE3D5", stroke="#1B6E68")
            + '<polyline points="260,660 440,630 640,510 910,300" fill="none" stroke="#1B6E68" stroke-width="9"/>',
        ),
        make_beat(
            "B46", "P25", "P25:^", "对比",
            "Hormozi bot 马上回怼 Naval：连流量和渠道都没有就拒掉付费客户，太理想化了。",
            "一道红色交锋弧线从左射向右席，弹出气泡 Too Idealistic Without Distribution",
            "双大师针锋相对推到最高潮，准备破出第三问",
            "圆桌辩论席", "停住", 625, None,
            [z("z1", "surprise", "left", "P25:fired")],
            [
                vis("U4-clashArrow", "红色闪电交锋弧线（Hormozi → Naval）", "出场", "画出", "P25:fired", 0.50, "z1", "新做：clashArrow.png"),
                vis("U4-noDist", "标签：No Traffic or Distribution Yet", "出场", "擦出", "P25:traffic", 0.45, "z1", "新做：noDistTag.png"),
                vis("U4-clash", "Hormozi 回怼气泡：Way Too Idealistic!", "出场", "弹出", "P25:idealistic", 0.45, "z1", "新做：clashBubble.png"),
            ],
            [pick_heavy("P25:idealistic+0.35")],
            "Hormozi 回怼：没流量就拒客太理想化", 1560,
            mac_win(140, 160, 1180, 640, "Group Chat · Direct Clash", [])
            + avatar(310, 440, 100, "Hormozi", "FIRE BACK", "#F97316", "#D97757")
            + avatar(1140, 440, 100, "Naval", "CHALLENGED", "#FFFFFF", "#1B6E68")
            + arrow(440, 420, 1000, 420, "#B83A2D", 9)
            + box(480, 240, 500, 150, "\"Way Too Idealistic!\"", "No traffic or distribution yet", fill="#F5DFD6", stroke="#B83A2D"),
        ),
        make_beat(
            "B47", "P26", "P26:^", "结论",
            "看着两只 bot 互相拆穿盲点，真正的突破根本不是选 A 还是选 B，而是第三个问题。",
            "红笔横划掉顶部的 Option A or Option B?，镜头拉回露出桌面下方抽出的新卡位",
            "二选一伪命题被破除，引出第三问",
            "圆桌辩论席", "拉远", 605, "z1",
            [z("z1", "cover", "left", "P26:breakthrough")],
            [
                vis("U4-blindSpots", "标出两方互撕出的 Blind Spots 高亮圈", "出场", "画出", "P26:blind", 0.50, "z1", "新做：blindSpotsRing.png"),
                vis("U4-optA", "红笔大力横划掉 A or B? 二选一标题", "变化", "划掉", "P26:choosing", 0.55, "z1", "新做：大红划除线"),
                vis("U4-q3Banner", "抽出第三问标题卡：THE THIRD QUESTION", "出场", "滑入", "P26:third", 0.55, "z1", "新做：thirdQuestionBanner.png"),
            ],
            [pick_light("P26:third+0.40")],
            "破局：划掉 A or B，拉出第三问", 1560,
            box(220, 190, 1020, 160, "CHOOSE OPTION A OR OPTION B?", "", fill="#D4D0C8", stroke="#78726A")
            + cross_out(250, 210, 1210, 330)
            + box(220, 420, 1020, 310, "THE REAL BREAKTHROUGH: QUESTION #3", "If you take the deal, what stays yours?", fill="#F2C85B", stroke="#26231F"),
        ),
        make_beat(
            "B48", "P26", "P26:stays", "结论",
            "如果接了这单，项目做完后什么能留下来归你？名声或可复用模块，才能沉淀成自己的资产。（段末留 1 秒读图）",
            "黄铜原则卡 #03「What Reusable Asset Stays Yours?」完全展开并标出 Reputation + Building Blocks，定格 1 秒",
            "辩论第三问与原则卡 #03 清晰定格",
            "圆桌辩论席", "停住", 605, None,
            [z("z1", "cheer", "left", "P26:asset")],
            [
                vis("U4-pCard3", "黄铜原则卡 #03：What Stays Yours When Work Is Done?", "出场", "擦出", "P26:stays", 0.55, "z1", "新做：principleCard03.png"),
                vis("U4-repBlock", "资产块 1：Real Reputation（真实口碑背书）", "出场", "滑入", "P26:reputation", 0.45, "z1", "新做：reputationBlock.png"),
                vis("U4-reuseBlock", "资产块 2：Reusable Building Blocks（可复用产品模块）", "出场", "滑入", "P26:building", 0.45, "z1", "新做：reusableBlock.png"),
                vis("U4-pCard3", "红笔圈出 Turn Into Your Own Asset", "变化", "圈出", "P26:asset", 0.50, "z1", "新做：珊瑚红圈"),
            ],
            [pick_heavy("P26:asset+0.40")],
            "原则卡 #03：留下名声与复用资产（留 1s）", 1560,
            principle_card(180, 210, 1100, 260, "03", "WHAT REUSABLE ASSET STAYS YOURS?")
            + box(220, 520, 480, 220, "Real Reputation", "案例背书与口碑沉淀", fill="#CFE3D5", stroke="#1B6E68")
            + box(760, 520, 480, 220, "Reusable Blocks", "拆解成自己的产品资产", fill="#D7E6F2", stroke="#2A4D7A"),
        ),
        make_beat(
            "B49", "P27", "P27:^", "对比",
            "卡在脑子里打转时拉两位对立大师最管用，但有个真实坑：群聊里每只 bot 发言都会重读全对话，额度烧得飞快。",
            "桌角弹出写实 Token Burn Gauge 红色掉格油表与堆叠重读纸栈",
            "额度消耗警报醒目立住",
            "额度警示角", "推近", 620, "z1",
            [z("z1", "panic", "left", "P27:catch")],
            [
                vis("U4-circles", "手绘打转虚线圈：Stuck Going in Circles", "出场", "画出", "P27:circles", 0.50, "z1", "新做：circlesDoodle.png"),
                vis("U4-twoRoom", "复盘标：Two Opposing Thinkers Expose Blind Spots Fast", "出场", "擦出", "P27:opposing", 0.45, "z1", "新做：opposingRoomTag.png"),
                vis("U4-catchTag", "黄红警示签：WATCH ONE REAL CATCH", "出场", "弹出", "P27:catch", 0.40, "z1", "新做：realCatchTag.png"),
                vis("U4-gauge", "Token Burn Gauge 红色掉格油表（每轮全量重读）", "出场", "滑入", "P27:re-reads", 0.60, "z1", "新做：tokenGauge.png"),
                vis("U4-gauge", "油表指针快速滑落红区", "变化", "长大", "P27:burn", 0.55, "z1", "新做：红区警示条"),
            ],
            [],
            "泼冷水警报：群聊 Token 额度烧得快", 1560,
            box(160, 190, 1140, 580, "", "", fill="#FAF5E8", stroke="#B83A2D", tag="REAL CATCH · USAGE LIMITS")
            + box(220, 280, 460, 420, "Re-reads Full Thread", "Every Bot × Every Reply\n= Exponential Token Burn", fill="#F5DFD6", stroke="#B83A2D")
            + box(740, 280, 500, 420, "TOKEN GAUGE", "████░░░░░░  LOW!", fill="#26231F", stroke="#B83A2D")
            + '<rect x="790" y="540" width="400" height="44" rx="8" fill="#444"/><rect x="790" y="540" width="95" height="44" rx="8" fill="#FF5F57"/>',
        ),
        make_beat(
            "B50", "P27", "P27:Keep", "过渡",
            "省额度法则：把辩论压在两轮犀利交锋加一份总结，随后小炸携资产卡沿桌弧左移进入选人三关。（段末留 1 秒读图）",
            "盖下红章 CAP: 2 ROUNDS + SUMMARY，留白 1 秒后沿红线左移至 U5 检票闸门",
            "U4 完美收束，无缝交接至 U5 选人三关",
            "跨站接缝 U4→U5", "跟走", 605, "z2",
            [z("z1", "slap", "left", "P27:Keep"), z("z2", "walk", "left", "P27:budget")],
            [
                vis("U4-tight", "行动条：Keep Debates Tight", "出场", "擦出", "P27:Keep", 0.45, "z1", "新做：keepTightBar.png"),
                vis("U4-capStamp", "红章 CAP: 2 ROUNDS + SUMMARY 拍落", "出场", "弹出", "P27:two", 0.45, "z1", "新做：stampCap2Rounds.png"),
                vis("U4-budgetNote", "省预算提示标：Save Your Usage Budget", "出场", "滑入", "P27:budget", 0.45, "z2", "新做：saveBudgetTag.png"),
                vis("U4-seam5", "桌弧红线向左延伸至三道检票闸门", "出场", "画出", "P27:budget+0.2", 0.65, "z2", "新做：跨站红线 U4→U5"),
            ],
            [pick_heavy("P27:summary+0.35")],
            "省额度红章（留 1s）→ 跨入 U5 选人三关", 860,
            box(100, 240, 460, 420, "U5 挑人三道闸门", "3 Pick Rules + 大师展台", fill="#EFE9D8", dashed=True)
            + arrow(1180, 470, 580, 470)
            + stamp(1160, 270, 560, 160, "CAP: 2 ROUNDS + SUMMARY"),
        ),
    ]

    # ==================== U5 · 挑人三关、大师阵容与红章边界（P28–P35） ====================
    u5_beats = [
        make_beat(
            "B51", "P28", "P28:^", "提问",
            "怎么挑对专家，才不会做出一只吵闹的卡通玩偶？三条硬标准筛掉几乎所有烂选项。",
            "划掉滑稽的 Noisy Cartoon 涂鸦，立起三道手绘检票闸门总框",
            "三道选人检票门就位，逐一开闸",
            "选人三闸门", "停住", 610, None,
            [z("z1", "shrug", "right", "P28:noisy"), z("z2", "present", "right", "P28:Three")],
            [
                vis("U5-cartoon", "Noisy Cartoon 滑稽涂鸦贴纸", "出场", "弹出", "P28:noisy", 0.40, "z1", "新做：noisyCartoon.png"),
                vis("U5-cartoon", "红叉划掉 Noisy Cartoon", "变化", "划掉", "P28:cartoon", 0.45, "z1", "新做：珊瑚红叉"),
                vis("U5-gatesFrame", "三道手绘检票闸门骨架（Rule 1 / 2 / 3）", "出场", "滑入", "P28:Three", 0.55, "z2", "新做：threeGatesFrame.png"),
                vis("U5-filterBar", "过滤漏斗条：Filter Out Every Bad Pick", "出场", "擦出", "P28:filter", 0.45, "z2", "新做：filterFunnelBar.png"),
            ],
            [pick_light("P28:Three+0.45")],
            "拒绝吵闹卡通：竖起挑人三道闸门", 300,
            box(540, 170, 1200, 100, "3 RULES TO PICK THE RIGHT EXPERTS", "", fill="#EFE9D8")
            + box(560, 320, 340, 420, "GATE 01", "（待开闸）", fill="#FAF5E8", dashed=True)
            + box(960, 320, 340, 420, "GATE 02", "（待开闸）", fill="#FAF5E8", dashed=True)
            + box(1360, 320, 340, 420, "GATE 03", "（待开闸）", fill="#FAF5E8", dashed=True),
        ),
        make_beat(
            "B52", "P29", "P29:^", "拆开",
            "第一关：AI 真认识他（书、长访谈、视频公开资料够深）；第二关：必须有清晰可教的方法论，不要空洞鸡汤。",
            "Gate 1 公开资料栈与 Gate 2 清晰框架蓝图依次亮绿灯落锁放行",
            "前两道硬件筛选闸门点亮",
            "选人三闸门", "停住", 610, None,
            [z("z1", "slap", "right", "P29:Rule"), z("z2", "point", "right", "P29:Rule#2")],
            [
                vis("U5-gate1", "Gate 1：Deep Public Footprint（AI 真正学过其推理）", "出场", "擦出", "P29:footprint", 0.55, "z1", "新做：gate1Footprint.png"),
                vis("U5-g1Stack", "资料栈贴纸：Books · Long Interviews · Videos", "出场", "滑入", "P29:books", 0.50, "z1", "新做：footprintStack.png"),
                vis("U5-g1Train", "模型吸收标记：Absorbed How They Reason in Training", "出场", "画出", "P29:absorbed", 0.50, "z1", "新做：trainingAbsorbLine.png"),
                vis("U5-noQuotes", "划掉 Viral Quotes 零碎金句", "出场", "淡入", "P29:viral", 0.40, "z1", "新做：noViralQuotes.png"),
                vis("U5-gate2", "Gate 2：Explicit Teachable System（清晰可教体系）", "出场", "滑入", "P29:teachable", 0.55, "z2", "新做：gate2System.png"),
                vis("U5-gate2", "划掉 Vague Inspiration 空洞鸡汤", "变化", "划掉", "P29:Vague", 0.45, "z2", "新做：珊瑚划除线"),
                vis("U5-clearAdv", "绿底亮签：Clear Frameworks → Clear Advice", "出场", "画出", "P29:clear", 0.50, "z2", "新做：clearAdviceBar.png"),
            ],
            [pick_heavy("P29:footprint+0.40")],
            "闸门 1（深公开资料）+ 闸门 2（可教体系）", 300,
            box(540, 170, 1200, 100, "3 RULES TO PICK THE RIGHT EXPERTS", "", fill="#EFE9D8")
            + box(560, 320, 350, 420, "GATE 01 · PASS ✓", "Deep Public Footprint\nBooks · Interviews · Videos", fill="#CFE3D5", stroke="#1B6E68")
            + box(960, 320, 350, 420, "GATE 02 · PASS ✓", "Explicit Teachable System\nNo vague inspiration", fill="#D7E6F2", stroke="#2A4D7A")
            + box(1360, 320, 350, 420, "GATE 03", "（最常被跳过的一关）", fill="#EFE9D8", dashed=True),
        ),
        make_beat(
            "B53", "P30", "P30:^", "拆开",
            "第三关最容易被跳过：先和 bot 聊几轮，确认你打心底认同对方的世界观，否则他的建议只会被你当成噪音。",
            "Gate 3 点亮「Genuinely Respect Worldview」三轮试聊勾选，划掉 Static Noise",
            "三道检票闸门全部绿灯通过，引出三位现成大师",
            "选人三闸门", "停住", 610, None,
            [z("z1", "think", "right", "P30:skip"), z("z2", "nod", "right", "P30:respect")],
            [
                vis("U5-g3Skip", "橙标提示：Rule 3 — The One People Skip", "出场", "弹出", "P30:skip", 0.40, "z1", "新做：rule3SkipTag.png"),
                vis("U5-g3Chat", "试聊图标：Chat a Few Rounds First", "出场", "擦出", "P30:chat", 0.45, "z1", "新做：chatTestIcon.png"),
                vis("U5-g3Study", "副标：Study the Expert's Worldview", "出场", "滑入", "P30:worldview", 0.45, "z1", "新做：studyWorldviewTag.png"),
                vis("U5-gate3", "Gate 3：Genuinely Respect Their Worldview", "出场", "画出", "P30:respect", 0.60, "z2", "新做：gate3Worldview.png"),
                vis("U5-gate3", "划掉 Static Noise 干扰杂音", "变化", "划掉", "P30:static", 0.50, "z2", "新做：staticCrossOut.png"),
            ],
            [pick_light("P30:worldview+0.40")],
            "闸门 3：先试聊，确认真心认同世界观", 300,
            box(540, 170, 1200, 100, "ALL 3 GATES PASSED ✓", "", fill="#CFE3D5", stroke="#1B6E68")
            + box(560, 320, 350, 420, "GATE 01 ✓", "Deep Footprint", fill="#CFE3D5", stroke="#1B6E68")
            + box(960, 320, 350, 420, "GATE 02 ✓", "Clear System", fill="#D7E6F2", stroke="#2A4D7A")
            + box(1360, 320, 350, 420, "GATE 03 ✓", "Respect Worldview\nChat first · No static", fill="#F2C85B", stroke="#26231F"),
        ),
        make_beat(
            "B54", "P31", "P31:^", "举例",
            "想直接抄一套开箱即用首发阵容：硬骨头谈判找前 FBI 谈判专家 Chris Voss，先听并点出顾虑再用校准式提问。",
            "镜头滑入大师名片展台，亮出 Chris Voss 真人彩照贴纸 + 蓝色 Grok Bot 徽章与倾听标签卡片",
            "大师名片 1（Chris Voss）挂板就位",
            "大师名片展台", "跟走", 615, "z1",
            [z("z1", "walk", "right", "P31:^"), z("z2", "flip", "left", "P31:Chris")],
            [
                vis("U5-benchHead", "首发阵容标题条：QUICK STARTING BENCH (3/3 PASS)", "出场", "擦出", "P31:bench", 0.50, "z1", "新做：benchHeader.png"),
                vis("U5-voss", "Chris Voss 真人彩照 + 蓝标 Grok Bot + 《Never Split the Difference》名片", "出场", "滑入", "P31:Chris", 0.60, "z2", "现有：portrait-voss.jpg 合成名片"),
                vis("U5-vossNoFight", "划掉 Fighting Head-On 硬刚箭头", "出场", "弹出", "P31:head-on", 0.40, "z2", "新做：vossNoFight.png"),
                vis("U5-vossMech", "机制 1：Name the Hidden Fear Out Loud", "出场", "擦出", "P31:hidden", 0.50, "z2", "新做：vossFearTag.png"),
                vis("U5-vossQ", "机制 2：Calm Calibrated Questions → Deal", "出场", "画出", "P31:calm", 0.55, "z2", "新做：vossCalmQuestions.png"),
            ],
            [pick_heavy("P31:Chris+0.40")],
            "首发大师 1：Chris Voss（谈判与倾听）", 1560,
            box(140, 160, 1180, 90, "READY-TO-USE STARTING BENCH (3/3 PASS)", "", fill="#EFE9D8")
            + box(140, 290, 370, 490, "", "", fill="#D7E6F2", stroke="#2A4D7A")
            + avatar(325, 420, 95, "CHRIS VOSS", "Negotiation", "#3B82F6", "#2A4D7A")
            + '<text x="325" y="640" text-anchor="middle" font-family="PingFang SC, sans-serif" font-size="22" fill="#26231F">Name Fear + Calm Qs</text>'
            + box(545, 290, 370, 490, "02 · ...", "（下一拍）", fill="#EFE9D8", dashed=True)
            + box(950, 290, 370, 490, "03 · ...", "（再下一拍）", fill="#EFE9D8", dashed=True),
        ),
        make_beat(
            "B55", "P32", "P32:^", "举例",
            "高风险决策找 Charlie Munger：用反向思考（Inversion）在下注前列清所有致命失败点。",
            "名片展台中位滑入 Charlie Munger 真人彩照贴纸 + 暖棕/绿 Grok Bot 徽章与反向排雷清单",
            "大师名片 2（Charlie Munger）落位",
            "大师名片展台", "停住", 615, None,
            [z("z1", "slap", "left", "P32:Munger")],
            [
                vis("U5-mungerRole", "领域胶带：High-Stakes Decisions", "出场", "擦出", "P32:high-stakes", 0.45, "z1", "新做：mungerRoleTag.png"),
                vis("U5-munger", "Charlie Munger 真人彩照 + Grok Bot 徽章 + Inversion 卡片", "出场", "滑入", "P32:Munger", 0.55, "z1", "现有：portrait-munger.jpg 合成名片"),
                vis("U5-mungerInv", "反向排雷清单：List Every Realistic Way to Fail", "出场", "擦出", "P32:fail", 0.50, "z1", "新做：inversionChecklist.png"),
                vis("U5-munger", "红笔圈出 Dodge Avoidable Disasters Early", "变化", "圈出", "P32:disasters", 0.50, "z1", "新做：珊瑚红圈"),
            ],
            [pick_light("P32:inversion+0.40")],
            "首发大师 2：Charlie Munger（反向排雷）", 1560,
            box(140, 160, 1180, 90, "READY-TO-USE STARTING BENCH", "", fill="#EFE9D8")
            + box(140, 290, 370, 490, "", "", fill="#D7E6F2", stroke="#2A4D7A")
            + avatar(325, 420, 90, "CHRIS VOSS", "Negotiation", "#3B82F6", "#2A4D7A")
            + box(545, 290, 370, 490, "", "", fill="#F6E4C6", stroke="#B95835")
            + avatar(730, 420, 90, "CHARLIE MUNGER", "Inversion", "#F59E0B", "#B95835")
            + '<text x="730" y="640" text-anchor="middle" font-family="PingFang SC, sans-serif" font-size="22" fill="#26231F">List Failure Modes First</text>'
            + box(950, 290, 370, 490, "03 · ...", "（下一拍）", fill="#EFE9D8", dashed=True),
        ),
        make_beat(
            "B56", "P33", "P33:^", "举例",
            "项目复盘或打磨自己的操作手册，找《原则》作者 Ray Dalio，把混乱教训沉淀成下次真执行的规则。",
            "名片展台右位滑入 Ray Dalio 真人彩照贴纸 + 青色 Grok Bot 徽章与 Principles 闭环图",
            "三位现成高能大师名片同框齐全",
            "大师名片展台", "停住", 615, None,
            [z("z1", "present", "left", "P33:Ray")],
            [
                vis("U5-dalioRole", "领域胶带：Post-Mortems & Playbook", "出场", "滑入", "P33:post-mortems", 0.45, "z1", "新做：dalioRoleTag.png"),
                vis("U5-dalio", "Ray Dalio 真人彩照 + Grok Bot 徽章 + 《Principles》复盘卡", "出场", "擦出", "P33:Ray", 0.55, "z1", "现有：portrait-dalio.jpg 合成名片"),
                vis("U5-dalioBook", "《Principles》手帐书封便签", "出场", "滑入", "P33:Principles", 0.45, "z1", "新做：dalioPrinciplesTag.png"),
                vis("U5-dalioLoop", "复盘闭环箭头：Messy Lessons → Clear Operating Rules", "出场", "画出", "P33:operating", 0.55, "z1", "新做：dalioLoop.png"),
                vis("U5-dalioCheck", "勾选印记：Actually Follow Next Time", "出场", "弹出", "P33:next", 0.40, "z1", "新做：dalioFollowCheck.png"),
            ],
            [pick_light("P33:Principles+0.40")],
            "首发大师 3：Ray Dalio（原则复盘）", 1560,
            box(140, 160, 1180, 90, "READY-TO-USE STARTING BENCH (ALL 3)", "", fill="#CFE3D5", stroke="#1B6E68")
            + box(140, 290, 370, 490, "", "", fill="#D7E6F2", stroke="#2A4D7A")
            + avatar(325, 420, 88, "CHRIS VOSS", "Negotiation", "#3B82F6", "#2A4D7A")
            + box(545, 290, 370, 490, "", "", fill="#F6E4C6", stroke="#B95835")
            + avatar(730, 420, 88, "CHARLIE MUNGER", "Inversion", "#F59E0B", "#B95835")
            + box(950, 290, 370, 490, "", "", fill="#CFE3D5", stroke="#1B6E68")
            + avatar(1135, 420, 88, "RAY DALIO", "Principles Loop", "#14B8A6", "#1B6E68"),
        ),
        make_beat(
            "B57", "P34", "P34:^", "对比",
            "最重要的边界先说透：专家 bot 只是基于公开资料的模拟近似，绝不是本人，也不能替代专业法律医疗财务意见。",
            "展台缩小压暗，展开红框清醒边界卡「Approximation ≠ Real Person」，定位 High-Grade Second Opinion",
            "名人 bot 的安全边界与真实定位立稳",
            "红章边界墙", "推近", 620, "z1",
            [z("z1", "think", "left", "P34:boundary"), z("z2", "nod", "left", "P34:second")],
            [
                vis("U5-benchDim", "三大师展台缩小退位", "变化", "缩小", "P34:boundary", 0.45, "z1", "现有：展台缩角"),
                vis("U5-approx", "清醒边界卡：Approximation Built From Public Material", "出场", "滑入", "P34:approximation", 0.55, "z1", "新做：approxBoundary.png"),
                vis("U5-notReal", "划掉 Real Person 警告线", "变化", "划掉", "P34:never", 0.45, "z1", "新做：notRealLine.png"),
                vis("U5-noPro", "三枚免责小章：Not Legal / Medical / Financial Advice", "出场", "擦出", "P34:licensed", 0.50, "z1", "新做：noLicensedStrip.png"),
                vis("U5-secondOp", "蓝章落位：REAL JOB = HIGH-GRADE SECOND OPINION", "出场", "弹出", "P34:second", 0.45, "z2", "新做：stampSecondOpinion.png"),
                vis("U5-comfort", "场景标：Outside Your Comfort Zone", "出场", "滑入", "P34:comfort", 0.45, "z2", "新做：comfortZoneTag.png"),
                vis("U5-bias", "辅助标：Challenge Your Own Bias", "出场", "画出", "P34:bias", 0.45, "z2", "新做：biasUnderline.png"),
            ],
            [pick_heavy("P34:approximation+0.40"), pick_light("P34:comfort")],
            "名人 Bot 边界：模拟近似 = 高级第二意见", 1560,
            box(140, 180, 1180, 270, "APPROXIMATION ≠ REAL PERSON", "Not licensed legal, medical, or financial advice", fill="#F5DFD6", stroke="#B83A2D", tag="BOUNDARY")
            + stamp(240, 520, 960, 150, "REAL JOB: HIGH-GRADE SECOND OPINION", "#2A4D7A", -2),
        ),
        make_beat(
            "B58", "P35", "P35:^", "结论",
            "反过来，如果任务需要 AI 严守你自己的规则和标准，绝不要硬套名人——强势人设会抢方向盘带偏节奏。",
            "撕纸警戒分界墙展开：左栏蓝章 Second Opinion → Expert Bot；右栏把名人牌移开方向盘，盖大红章 Strict Rules → Custom Bot",
            "名人 bot 与自建规则 bot 边界彻底划清",
            "红章边界墙", "停住", 620, None,
            [z("z1", "push", "left", "P35:steering"), z("z2", "slap", "left", "P35:custom")],
            [
                vis("U5-wall", "双栏撕纸警戒墙：Expert Bot vs. Custom Bot", "出场", "擦出", "P35:Flip", 0.55, "z1", "新做：boundaryWall.png"),
                vis("U5-toLetter", "规则条：Follow Your Own Rules to the Letter", "出场", "滑入", "P35:letter", 0.45, "z1", "新做：toLetterPill.png"),
                vis("U5-noCeleb", "警示牌：DO NOT FORCE A CELEBRITY PERSONA", "出场", "滑入", "P35:force", 0.50, "z1", "新做：noCelebritySign.png"),
                vis("U5-personaOff", "小炸推开名人徽章防抢方向盘（移位退让）", "变化", "移位", "P35:steering", 0.55, "z1", "新做：steeringWheelProp.png"),
                vis("U5-drift", "红笔标出 Drift Off Your Rules 偏航线", "出场", "画出", "P35:drift", 0.45, "z1", "新做：driftLine.png"),
                vis("U5-customStamp", "右栏大红章：STRICT RULES → CUSTOM BOT", "出场", "弹出", "P35:custom", 0.45, "z2", "新做：stampCustomBot.png"),
            ],
            [pick_heavy("P35:steering+0.40")],
            "红章警戒墙：严守自订规则绝不硬套名人", 1560,
            box(140, 180, 560, 580, "SECOND OPINION", "→ Use Expert Bot\nChallenge bias", fill="#D7E6F2", stroke="#2A4D7A", tag="LEFT LANE")
            + box(740, 180, 580, 580, "STRICT OWN RULES", "Don't let a persona grab\nthe steering wheel!", fill="#F5DFD6", stroke="#B83A2D", tag="RIGHT LANE")
            + stamp(790, 560, 480, 120, "CUSTOM BOT ONLY"),
        ),
        make_beat(
            "B59", "P35", "P35:line", "过渡",
            "逐条写下自己的原则；收进原则卡 #04，小炸推开右栏 Custom Bot 门扉滑向 U6 品味选礼区。",
            "黄铜原则卡 #04「Rules First, Persona Second」归槽，小炸左行跨入 U6 Evian 标尺页",
            "U5 完美闭环，自然衔接工作流二 Custom Bot",
            "跨站接缝 U5→U6", "跟走", 605, "z2",
            [z("z1", "nod", "left", "P35:line"), z("z2", "walk", "left", "P35:$")],
            [
                vis("U5-pCard4", "黄铜原则卡 #04：Strict Rules → Custom Bot", "出场", "滑入", "P35:line", 0.50, "z1", "新做：principleCard04.png"),
                vis("U5-seam6", "红线从 Custom Bot 门扉延展到 Evian 标尺区", "出场", "画出", "P35:$+0.05", 0.55, "z2", "新做：跨站红线 U5→U6"),
            ],
            [pick_light("P35:principles")],
            "原则卡 #04 归槽 → 推门进 U6 品味标尺", 940,
            box(100, 230, 460, 440, "U6 Evian 双阶梯标尺", "Workflow 02 · Gift Bot", fill="#F5DFD6", dashed=True)
            + arrow(1180, 460, 580, 460)
            + principle_card(1160, 290, 620, 240, "04", "STRICT RULES → CUSTOM BOT"),
        ),
    ]

    # ==================== U6 · Evian 哲学双阶梯品类标尺（P36–P41） ====================
    u6_beats = [
        make_beat(
            "B60", "P36", "P36:^", "铺垫",
            "这就带出工作流二：把个人品味做成专属 bot，先拿人人头疼的挑礼物难题开刀。",
            "粉色四瓣礼物 Grok Bot 亮相，滑出三个送礼痛点标签：Birthday / Holiday / Client",
            "工作流二生活化痛点铺开，准备讲 Evian 故事",
            "品味选礼台", "停住", 610, None,
            [z("z1", "present", "right", "P36:^"), z("z2", "shrug", "right", "P36:dreads")],
            [
                vis("U6-wf2Head", "WORKFLOW 02 · PERSONAL TASTE BOT 标题条 + 粉色礼物 Bot", "出场", "滑入", "P36:workflow", 0.55, "z1", "现有：wf2Card 粉色礼物 Bot 放大"),
                vis("U6-tag1", "送礼痛点签 1：Birthday Gift", "出场", "擦出", "P36:birthday", 0.45, "z2", "新做：giftTag1.png"),
                vis("U6-tag2", "送礼痛点签 2：Holiday Gift", "出场", "滑入", "P36:holiday", 0.45, "z2", "新做：giftTag2.png"),
                vis("U6-tag3", "送礼痛点签 3：Client Gift", "出场", "弹出", "P36:client", 0.40, "z2", "新做：giftTag3.png"),
            ],
            [pick_light("P36:thoughtful")],
            "工作流 02：粉色选礼 Bot 解决送礼痛点", 300,
            box(560, 150, 1180, 90, "WORKFLOW 02 · PERSONAL TASTE BOT", "", fill="#F5DFD6", stroke="#EC4899")
            + avatar(800, 470, 125, "GIFT CURATOR BOT", "Custom Taste Rules", "#EC4899", "#EC4899")
            + box(1060, 290, 620, 110, "🎂 Birthday Gift", "", fill="#FAF5E8")
            + box(1060, 430, 620, 110, "🎄 Holiday Gift", "", fill="#FAF5E8")
            + box(1060, 570, 620, 110, "🤝 Client Gift", "", fill="#FAF5E8"),
        ),
        make_beat(
            "B61", "P37", "P37:^", "举例",
            "先讲个小故事叫 Evian 哲学：招待重要客户预算只有两美元，买超商咖啡五分钟就被忘掉。",
            "左侧滑出 $2 Convenience-Store Coffee 纸杯，贴上 5 Mins Later: Forgotten 灰签压暗",
            "左侧两美元咖啡平平无奇，留右侧反转",
            "Evian 故事卡", "停住", 610, None,
            [z("z1", "flip", "right", "P37:Evian"), z("z2", "oops", "right", "P37:forget")],
            [
                vis("U6-storyTag", "故事标：THE EVIAN PHILOSOPHY", "出场", "擦出", "P37:Evian", 0.45, "z1", "新做：evianStoryBanner.png"),
                vis("U6-office", "场景小贴：Hosting an Important Client", "出场", "淡入", "P37:hosting", 0.40, "z1", "新做：officeClientTag.png"),
                vis("U6-budget2", "硬币贴纸：Budget = $2", "出场", "弹出", "P37:couple", 0.40, "z1", "新做：coin2Dollar.png"),
                vis("U6-coffeeCup", "左卡：$2 Convenience-Store Coffee 纸杯", "出场", "滑入", "P37:coffee", 0.55, "z1", "新做：coffeeCard.png"),
                vis("U6-coffeeCup", "贴上 5 Mins Forgotten 灰签并压暗", "变化", "缩小", "P37:forget", 0.45, "z2", "新做：forgottenTag.png"),
            ],
            [],
            "Evian 故事（左）：$2 超商咖啡五分钟就忘", 300,
            box(540, 210, 560, 540, "$2 CONVENIENCE COFFEE", "Polite thanks → Forgotten in 5 mins", fill="#D4D0C8", stroke="#78726A", tag="SAME $2")
            + box(1160, 210, 580, 540, "SAME $2 ON ...", "（右侧即将反转）", fill="#EFE9D8", dashed=True),
        ),
        make_beat(
            "B62", "P37", "P37:Spend#2", "对比",
            "同样花两美元买一瓶冰镇 Evian 矿泉水，整个印象瞬间翻转——显得极其讲究周到。",
            "右侧滑入冰霜水滴 $2 Chilled Evian 矿泉水卡，亮起 Attentive & Thoughtful 金星印",
            "同样 $2 的两极观感反差定格",
            "Evian 故事卡", "推近", 620, "z1",
            [z("z1", "cheer", "right", "P37:Evian#2")],
            [
                vis("U6-sameTwo", "对比箭头：Exact Same $2", "出场", "画出", "P37:same", 0.45, "z1", "新做：same2Arrow.png"),
                vis("U6-evianBtl", "右卡：$2 Chilled Evian 矿泉水（带冰霜水滴）", "出场", "滑入", "P37:Evian#2", 0.55, "z1", "新做：chilledEvianCard.png"),
                vis("U6-flipArrow", "翻转箭头：Whole Impression Flips", "出场", "擦出", "P37:flips", 0.45, "z1", "新做：impressionFlipArrow.png"),
                vis("U6-flipTag", "金星徽章：ATTENTIVE & THOUGHTFUL", "出场", "弹出", "P37:thoughtful", 0.45, "z1", "新做：thoughtfulGold.png"),
            ],
            [pick_heavy("P37:flips")],
            "Evian 故事（右）：$2 冰镇 Evian 瞬间加分", 300,
            box(540, 230, 500, 500, "$2 Coffee", "（左卡压暗）", fill="#D4D0C8", stroke="#78726A")
            + box(1100, 190, 640, 580, "$2 CHILLED EVIAN", "Attentive · Remarkably Thoughtful ★", fill="#D7E6F2", stroke="#1B6E68", tag="IMPRESSION FLIPS"),
        ),
        make_beat(
            "B63", "P38", "P38:^", "拆开",
            "为什么同样的预算效果差这么远？把两把品类阶梯并排看：两美元在咖啡梯踩最底格，滑到瓶装水梯却直顶天花板。",
            "全片核心物理标尺展开：左梯 COFFEE（底格）、右梯 BOTTLED WATER（顶格 Evian），同一条亮橙色 $2 水平虚线横贯两梯",
            "双阶梯物理标尺与水平预算线建立，准备落规则",
            "双阶梯标尺页", "跟走", 615, "z1",
            [z("z1", "walk", "right", "P38:^"), z("z2", "point", "left", "P38:Slide")],
            [
                vis("U6-ladders", "核心物理标尺底图：左梯 Coffee / 右梯 Bottled Water", "出场", "滑入", "P38:ladders", 0.65, "z1", "现有：evianPreviewCard 分层重做"),
                vis("U6-coffeeBot", "左梯底格标红：Rock Bottom of Coffee", "出场", "擦出", "P38:rock", 0.50, "z1", "新做：coffeeBottomMark.png"),
                vis("U6-entryTag", "标签：Generic Entry-Level Stuff", "出场", "淡入", "P38:entry-level", 0.40, "z1", "新做：entryLevelTag.png"),
                vis("U6-budgetLine", "亮橙色水平预算虚线 $2 横穿两梯", "出场", "画出", "P38:Slide", 0.70, "z2", "新做：budgetLine2.png"),
                vis("U6-waterTop", "右梯顶格闪亮：Absolute Ceiling (Evian)", "出场", "弹出", "P38:ceiling", 0.45, "z2", "新做：waterCeilingMark.png"),
            ],
            [pick_light("P38:Slide+0.40")],
            "核心物理标尺：$2 预算线横贯双阶梯", 1560,
            box(140, 160, 1180, 630, "", "", fill="#FAF5E8", stroke="#26231F", tag="THE EVIAN LADDER · $2")
            + box(220, 260, 360, 130, "Specialty Craft", "", fill="#EFE9D8", stroke="#999")
            + box(220, 415, 360, 130, "Cafe Chain", "", fill="#EFE9D8", stroke="#999")
            + box(220, 570, 360, 130, "Convenience Coffee", "底格 ENTRY", fill="#F5DFD6", stroke="#B83A2D")
            + box(840, 260, 380, 130, "Evian · TOP CEILING", "顶格天花板 ★", fill="#CFE3D5", stroke="#1B6E68")
            + box(840, 415, 380, 130, "Imported Water", "", fill="#EDF4F8", stroke="#999")
            + box(840, 570, 380, 130, "Standard Water", "", fill="#EFE9D8", stroke="#999")
            + '<line x1="180" y1="635" x2="620" y2="635" stroke="#D97757" stroke-width="7"/>'
            + '<line x1="620" y1="635" x2="800" y2="325" stroke="#D97757" stroke-width="7"/>'
            + '<line x1="800" y1="325" x2="1260" y2="325" stroke="#D97757" stroke-width="7"/>'
            + '<rect x="610" y="440" width="200" height="70" rx="10" fill="#F2C85B" stroke="#26231F" stroke-width="4"/><text x="710" y="485" text-anchor="middle" font-family="monospace" font-size="30" font-weight="bold" fill="#26231F">SAME $2</text>',
        ),
        make_beat(
            "B64", "P38", "P38:rule:", "结论",
            "核心铁律：预算有限时，宁可下沉到细分小品类买公认天花板，绝不买大品类的入门款。（段末留 1 秒读图）",
            "红笔圈出 Evian · TOP CEILING，标尺顶部贴出金句条，定格留白 1 秒",
            "Evian 双阶梯法则彻底吃透，准备同图换变量实战",
            "双阶梯标尺页", "停住", 615, None,
            [z("z1", "slap", "left", "P38:rule:")],
            [
                vis("U6-limitTag", "前提标：On a Limited Budget", "出场", "滑入", "P38:limited", 0.45, "z1", "新做：limitedBudgetTag.png"),
                vis("U6-noAvg", "划掉 Average Version of a Big Category", "变化", "划掉", "P38:average", 0.45, "z1", "新做：noAvgLine.png"),
                vis("U6-evianRule", "底部原则金句条：Drop Into a Tiny Sub-Category", "出场", "擦出", "P38:Drop", 0.55, "z1", "新做：evianRuleStrip.png"),
                vis("U6-ladders", "红笔圈出 Undisputed Best 顶格天花板", "变化", "圈出", "P38:best", 0.55, "z1", "新做：珊瑚红圈"),
            ],
            [pick_heavy("P38:best+0.40")],
            "法则揭晓：小品类天花板（留 1s 读图）", 1560,
            box(140, 160, 1180, 480, "DUAL-LADDER RULER", "Left: Coffee Bottom  →  Right: Evian Ceiling ★", fill="#FAF5E8", stroke="#1B6E68")
            + '<ellipse cx="1030" cy="360" rx="220" ry="70" fill="none" stroke="#D97757" stroke-width="8"/>'
            + box(180, 670, 1100, 110, "TOP OF A TINY SUB-CATEGORY  >  AVERAGE OF A BIG ONE", "", fill="#F2C85B", stroke="#26231F"),
        ),
        make_beat(
            "B65", "P39", "P39:^", "举例",
            "把这条规则写进选礼 bot，实测一个真实场景：离职同事、低调、爱打匹克球、预算 15 到 30 美元。",
            "标尺上方贴出 4 枚场景约束便利贴：Departing Coworker / Low Profile / Pickleball / $15–$30",
            "4 项送礼约束齐备，准备在原标尺上直接换变量",
            "双阶梯标尺页", "停住", 615, None,
            [z("z1", "present", "left", "P39:real"), z("z2", "point", "left", "P39:fifteen")],
            [
                vis("U6-encode", "规则写入箭头：Encode Evian Rule → Gift Curator Bot", "出场", "画出", "P39:encode", 0.50, "z1", "新做：encodeArrow.png"),
                vis("U6-brief1", "约束 1：Departing Coworker · Low Profile", "出场", "滑入", "P39:coworker", 0.50, "z1", "新做：briefTag1.png"),
                vis("U6-brief2", "约束 2：Loves Playing Pickleball", "出场", "擦出", "P39:pickleball", 0.45, "z1", "新做：briefTag2.png"),
                vis("U6-budgetLine", "预算线数字原地换图为 $15–$30（同图换变量！）", "变化", "换图", "P39:fifteen", 0.50, "z2", "新做：budgetLine1530.png"),
            ],
            [pick_light("P39:pickleball+0.40")],
            "实战场景：离职同事 / 匹克球 / $15–$30", 1560,
            box(140, 160, 1180, 210, "REAL GIFT BRIEF · ENCODED INTO BOT", "Departing Coworker  ·  Low Profile  ·  Pickleball  ·  $15–$30", fill="#F5DFD6", stroke="#EC4899")
            + box(140, 410, 1180, 380, "SAME DUAL-LADDER CANVAS", "Budget Line Upgraded: $2 → $15–$30（同图换变量）", fill="#FAF5E8", stroke="#D97757"),
        ),
        make_beat(
            "B66", "P40", "P40:^", "对比",
            "大多数人直觉就买球拍、球鞋或运动毛巾——但在这个预算下全是廉价入门货，而且资深玩家对主装备极其挑剔。",
            "同图左梯换上 Paddles / Court Shoes / Gym Towel，逐一划红叉并盖红章 NO MAIN GEAR",
            "左梯大品类主装备全部枪毙，右梯等待惊喜揭晓",
            "双阶梯标尺页", "停住", 615, None,
            [z("z1", "oops", "left", "P40:obvious"), z("z2", "slap", "left", "P40:picky")],
            [
                vis("U6-obviousHead", "直觉清单头：Most People Reach Straight For...", "出场", "擦出", "P40:obvious", 0.45, "z1", "新做：obviousHeader.png"),
                vis("U6-mainGear", "左梯换图：Paddles / Court Shoes / Gym Towel", "变化", "换图", "P40:paddle", 0.50, "z1", "新做：leftLadderPickleball.png"),
                vis("U6-towelItem", "第三项标签：Court Shoes & Gym Towel", "出场", "滑入", "P40:towel", 0.45, "z1", "新做：towelItemTag.png"),
                vis("U6-mainGear", "红笔连划三叉：Cheap Entry-Level Gear", "变化", "划掉", "P40:cheap", 0.55, "z2", "新做：tripleCrossOut.png"),
                vis("U6-noMainStamp", "拍下红章：NO MAIN GEAR（资深玩家挑主装备）", "出场", "弹出", "P40:picky", 0.45, "z2", "新做：stampNoMainGear.png"),
            ],
            [pick_heavy("P40:picky+0.40")],
            "同图左梯：划掉球拍/球鞋/毛巾（NO MAIN GEAR）", 1560,
            box(140, 170, 1180, 620, "", "", fill="#FAF5E8", stroke="#26231F", tag="SAME CANVAS · $15–$30")
            + box(200, 260, 440, 460, "OBVIOUS MAIN GEAR", "× Paddle ($25 cheap)\n× Court Shoes\n× Gym Towel", fill="#F5DFD6", stroke="#B83A2D")
            + cross_out(230, 310, 610, 680)
            + stamp(240, 560, 360, 96, "NO MAIN GEAR")
            + box(780, 260, 460, 460, "TINY SUB-CATEGORY", "（下一拍揭晓顶格答案）", fill="#EFE9D8", dashed=True),
        ),
        make_beat(
            "B67", "P41", "P41:^", "结论",
            "选礼 bot 顺着 Evian 阶梯往下深切一层，挑出多数人根本想不到的细分小品类：顶级碳纤维匹克球拍面清洁擦！",
            "同图右梯顶格亮起金牌 Carbon Fiber Pickleball Paddle Eraser + 选礼大师写实窗输出推荐",
            "同预算反差惊喜落地，完成全片高光实操",
            "双阶梯标尺页", "推近", 630, "z1",
            [z("z1", "cheer", "left", "P41:carbon")],
            [
                vis("U6-sliceArrow", "下切小品类箭头：Slice One Level Deeper", "出场", "画出", "P41:sliced", 0.50, "z1", "新做：sliceDeeperArrow.png"),
                vis("U6-eraser", "右梯顶格金牌：Carbon Fiber Pickleball Paddle Eraser", "出场", "滑入", "P41:carbon", 0.60, "z1", "新做：paddleEraserGold.png"),
                vis("U6-giftWin", "写实 Gift Curator Bot 窗（Illustration）输出旗舰款推荐", "出场", "擦出", "P41:flagship", 0.55, "z1", "新做：giftBotResultWin.png"),
                vis("U6-eraser", "红笔圈出 Flagship Top-Tier Brand", "变化", "圈出", "P41:micro-category", 0.45, "z1", "新做：珊瑚红圈"),
            ],
            [pick_heavy("P41:carbon+0.40")],
            "同图右梯顶格：旗舰碳纤维拍面清洁擦！", 1560,
            box(140, 170, 1180, 620, "", "", fill="#FAF5E8", stroke="#1B6E68", tag="SAME $15–$30 · TOP CEILING")
            + box(190, 270, 380, 440, "Main Gear", "（左梯压暗打叉）", fill="#D4D0C8", stroke="#78726A")
            + box(630, 240, 640, 240, "★ CARBON FIBER PADDLE ERASER", "Flagship Top-Tier Brand in Micro-Category", fill="#F2C85B", stroke="#26231F")
            + mac_win(630, 510, 640, 240, "Gift Curator Bot", [
                "Pick: Flagship Carbon Fiber Paddle Eraser ($22)",
                "Unexpected · Useful · Thoughtful",
            ]),
        ),
        make_beat(
            "B68", "P41", "P41:unexpected", "过渡",
            "同样克制的预算却意想不到又真好用；抽下原则卡 #05，小炸折返马蹄桌中央档案盒。",
            "黄铜原则卡 #05「Top of a Tiny Category」入槽，小炸携卡折返桌面中央 U7",
            "U6 高光圆满收官，折返马蹄桌中央",
            "跨站接缝 U6→U7", "跟走", 605, "z2",
            [z("z1", "nod", "left", "P41:unexpected"), z("z2", "walk", "right", "P41:thoughtful")],
            [
                vis("U6-modest", "对比标：Same Modest Budget ($22)", "出场", "擦出", "P41:modest", 0.45, "z1", "新做：sameModestTag.png"),
                vis("U6-pCard5", "黄铜原则卡 #05：Top of a Tiny Category", "出场", "弹出", "P41:unexpected", 0.45, "z1", "新做：principleCard05.png"),
                vis("U6-useful", "好评双勾：Genuinely Useful & Unmistakably Thoughtful", "出场", "滑入", "P41:useful", 0.45, "z1", "新做：usefulCheckTag.png"),
                vis("U6-seam7", "红线从左下翼折返马蹄桌正中档案盒", "出场", "画出", "P41:thoughtful", 0.60, "z2", "新做：折返红线 U6→U7"),
            ],
            [pick_light("P41:thoughtful+0.35")],
            "原则卡 #05 归槽 → 折返中央档案盒", 880,
            principle_card(120, 290, 680, 240, "05", "TOP OF A TINY CATEGORY (Evian Rule)")
            + arrow(820, 420, 1280, 420)
            + box(1300, 230, 480, 440, "U7 中央原则档案盒", "回扣开场 → 全景收束", fill="#F2C85B", dashed=True),
        ),
    ]

    # ==================== U7 · 原则档案盒与全景收束（P42–P44） ====================
    u7_beats = [
        make_beat(
            "B69", "P42", "P42:^", "铺垫",
            "整支影片都跑在 Grok Bot 上，但工具本身不是护城河——真正拉开差距的是你装进去的思考原则。",
            "回访开场 Same AI Models 灰槽压暗，桌面正中滑出黄铜原则档案盒 Principle Dossier",
            "呼应开场首句，引出原则长期值守",
            "中央原则档案盒", "停住", 610, None,
            [z("z1", "present", "right", "P42:^"), z("z2", "point", "right", "P42:principles")],
            [
                vis("U7-toolStrip", "顶部标条：Tool Itself ≠ The Real Edge", "出场", "擦出", "P42:tool", 0.45, "z1", "新做：toolNotEdge.png"),
                vis("U7-sameMod", "回访开场：Same AI Models & Features（灰色压暗）", "出场", "淡入", "P42:same", 0.45, "z1", "现有：开场标题微缩回访"),
                vis("U7-separate", "分隔箭头：What Actually Separates Your Setup", "出场", "画出", "P42:separates", 0.45, "z2", "新做：separateArrow.png"),
                vis("U7-box", "中央黄铜原则档案盒：THINKING PRINCIPLES INSIDE", "出场", "滑入", "P42:principles", 0.60, "z2", "新做：principleArchiveBox.png"),
            ],
            [pick_light("P42:real")],
            "回扣开场：工具一样，差距在思考原则", 300,
            box(540, 170, 1180, 120, "SAME AI MODELS & FEATURES（压暗回访）", "", fill="#D4D0C8", stroke="#78726A")
            + box(640, 350, 980, 420, "YOUR THINKING PRINCIPLES", "Central Brass Dossier Box", fill="#F2C85B", stroke="#26231F", tag="THE REAL EDGE"),
        ),
        make_beat(
            "B70", "P43", "P43:^", "对比",
            "想想你读过多少好书与思维模型，周末热血沸腾，两周后遇到真实压力又打回原形。",
            "左侧撕出泛黄书签 Weekend Inspiration → Forgotten in 2 Weeks 并划红线",
            "好书遗忘痛点立住，右侧待归档原则卡",
            "中央原则档案盒", "停住", 610, None,
            [z("z1", "oops", "right", "P43:inspired"), z("z2", "shrug", "right", "P43:habits")],
            [
                vis("U7-books", "书本堆叠贴纸：Great Books & Sharp Mental Models", "出场", "滑入", "P43:books", 0.50, "z1", "新做：booksStack.png"),
                vis("U7-bookForget", "泛黄书签：Inspired for a Weekend → 2 Weeks Later", "出场", "擦出", "P43:weekend", 0.55, "z1", "新做：weekendBookmark.png"),
                vis("U7-pressure", "压力警示签：Under Real Pressure", "出场", "弹出", "P43:pressure", 0.40, "z2", "新做：pressureTag.png"),
                vis("U7-bookForget", "红笔划掉 Fall Back into Old Habits", "变化", "划掉", "P43:old", 0.50, "z2", "新做：珊瑚划除线"),
            ],
            [pick_light("P43:weekend+0.40")],
            "痛点：好书两周就忘，高压下打回原形", 300,
            box(540, 210, 560, 540, "GREAT BOOKS & MODELS", "Weekend Inspiration\n↓ 2 Weeks Later ↓\nBack to Old Habits", fill="#F5DFD6", stroke="#B83A2D")
            + cross_out(580, 480, 1060, 700)
            + box(1160, 210, 580, 540, "PRINCIPLE ARCHIVE BOX", "（等待 5 张原则卡归位）", fill="#F2C85B", dashed=True),
        ),
        make_beat(
            "B71", "P43", "P43:Now,", "拆开",
            "现在你能把专家框架和个人标准锁进会干活的 bot，每次做决策都在桌上全天候值守。",
            "全片收集的 #01–#05 五张彩色原则卡依次滑入档案盒，点亮 Stay On Duty 24/7",
            "全片原则卡在档案盒全部归位",
            "中央原则档案盒", "推近", 620, "z1",
            [z("z1", "slap", "right", "P43:lock")],
            [
                vis("U7-cardsIn", "全片 #01–#05 五张原则卡依次滑入档案盒归位", "变化", "移位", "P43:lock", 0.70, "z1", "现有：5 张原则卡归位入盒"),
                vis("U7-ownStd", "补入个人标准签：+ Your Own Personal Standards", "出场", "滑入", "P43:personal", 0.45, "z1", "新做：personalStdTag.png"),
                vis("U7-onDuty", "绿底值守印记：STAY ON DUTY EVERY DECISION", "出场", "弹出", "P43:duty", 0.45, "z1", "新做：stayOnDutyBadge.png"),
                vis("U7-deskMark", "画出桌案锚点：Every Time a Decision Lands", "出场", "画出", "P43:desk", 0.45, "z1", "新做：deskAnchorLine.png"),
            ],
            [pick_heavy("P43:duty+0.40")],
            "5 张原则卡全部归位：全天候值守", 300,
            box(540, 180, 1180, 580, "", "", fill="#FAF5E8", stroke="#1B6E68", tag="LOCKED INTO WORKING BOTS")
            + box(600, 270, 200, 180, "#01", "Stance", fill="#F6E4C6")
            + box(820, 270, 200, 180, "#02", "08:00", fill="#CFE3D5")
            + box(1040, 270, 200, 180, "#03", "Asset", fill="#D7E6F2")
            + box(1260, 270, 200, 180, "#04", "Rules", fill="#F5DFD6")
            + box(1480, 270, 200, 180, "#05", "Evian", fill="#F2C85B")
            + stamp(780, 520, 700, 130, "STAY ON DUTY · EVERY DECISION", "#1B6E68", -2),
        ),
        make_beat(
            "B72", "P44", "P44:^", "对比",
            "花哨的提示词技巧几个月就过时，清晰的思考原则会复利成你的私人 AI 团队。",
            "左侧划掉泛黄的 Clever Prompt Tricks，右侧画出复利上升曲线长出 Your Private AI Team",
            "核心金句视觉升华定格",
            "中央原则档案盒", "停住", 620, None,
            [z("z1", "flip", "right", "P44:Clever"), z("z2", "cheer", "right", "P44:compound")],
            [
                vis("U7-tricks", "左侧泛黄便签：Clever Prompt Tricks", "出场", "擦出", "P44:tricks", 0.50, "z1", "新做：promptTricksNote.png"),
                vis("U7-tricks", "红笔划掉 Prompt Tricks（Go Stale in Months）", "变化", "划掉", "P44:stale", 0.45, "z1", "新做：珊瑚划除线"),
                vis("U7-compound", "右侧复利折线：Clear Principles Compound", "出场", "画出", "P44:compound", 0.65, "z2", "新做：compoundCurve.png"),
                vis("U7-teamTag", "顶格金标：YOUR OWN PRIVATE AI TEAM", "出场", "弹出", "P44:team", 0.45, "z2", "新做：privateAITeamTag.png"),
            ],
            [],
            "提示词过时 vs. 原则复利成私人 AI 团队", 300,
            box(540, 220, 500, 520, "CLEVER PROMPT TRICKS", "Go stale in months", fill="#D4D0C8", stroke="#78726A")
            + cross_out(580, 280, 1000, 680)
            + box(1100, 220, 660, 520, "CLEAR PRINCIPLES", "Compound into\nYOUR PRIVATE AI TEAM", fill="#CFE3D5", stroke="#1B6E68")
            + '<polyline points="1160,680 1320,620 1500,480 1700,290" fill="none" stroke="#1B6E68" stroke-width="9"/>',
        ),
        make_beat(
            "B73", "P44", "P44:five", "结论",
            "今天哪怕只有五分钟，别贪多做十只：挑一条你老忘的书本框架或个人原则，塞进一只 bot，本周拿一个真实决策试跑。",
            "拍下黄铜行动便利贴：5-Min First Step（1 Rule → 1 Bot → 1 Real Decision This Week）",
            "最小行动第一步清楚落地",
            "中央原则档案盒", "停住", 620, None,
            [z("z1", "slap", "right", "P44:Pick")],
            [
                vis("U7-noTen", "划掉 Don't Build 10 Bots", "出场", "擦出", "P44:ten", 0.45, "z1", "新做：noTenBots.png"),
                vis("U7-fiveMin", "黄铜行动便签：5-MIN FIRST STEP · 1 Rule → 1 Bot", "出场", "滑入", "P44:Pick", 0.55, "z1", "新做：fiveMinStepCard.png"),
                vis("U7-singleBot", "步骤箭头：Put Into a Single Bot", "出场", "画出", "P44:single", 0.45, "z1", "新做：singleBotArrow.png"),
                vis("U7-fiveMin", "红笔圈出 One Real Decision This Week", "变化", "圈出", "P44:decision", 0.50, "z1", "新做：珊瑚红圈"),
            ],
            [pick_heavy("P44:single+0.40")],
            "最小第一步：5 分钟，1 条原则 → 1 只 Bot", 300,
            box(540, 190, 1180, 580, "", "", fill="#F2C85B", stroke="#26231F", tag="5-MINUTE FIRST STEP")
            + box(600, 310, 310, 320, "1 RULE", "Book framework or\npersonal principle", fill="#FAF5E8")
            + arrow(920, 470, 980, 470)
            + box(990, 310, 300, 320, "1 BOT", "Not 10 bots —\njust one today", fill="#FAF5E8")
            + arrow(1300, 470, 1360, 470)
            + box(1370, 310, 300, 320, "1 DECISION", "Test it for real\nthis week!", fill="#CFE3D5", stroke="#1B6E68"),
        ),
        make_beat(
            "B74", "P44", "P44:week-0.2", "回扣",
            "小炸退后一步，镜头平滑拉远至整张 U 形私人智囊团马蹄会议桌全景（零辅助线），准备无缝衔接频道固定结束语。",
            "镜头平滑拉远至马蹄会议桌七站全景（无任何辅助虚线，守 R7/V02），收尾接 outro",
            "整片马蹄会议桌全景干净呈现，接频道固定结束语",
            "马蹄桌全景", "拉远", 580, "z1",
            [z("z1", "walk", "left", "P44:week-0.2"), z("z2", "wave", "right", "P44:$")],
            [
                vis("U7-panorama", "U 形私人智囊团马蹄会议桌七站全景（零辅助线，接片尾 outro）", "变化", "移位", "P44:week", 0.80, "z1", "现有：全片 7 站画布拉远全景"),
                vis("U7-panTitle", "全景顶部收尾签：YOUR PRIVATE ADVISORY BOARD", "出场", "淡入", "P44:$", 0.45, "z2", "新做：panoramaTitleTag.png"),
            ],
            [],
            "片尾马蹄会议桌七站全景（零辅助线）", 545,
            box(110, 140, 1700, 700, "", "", fill="#EFE9D8", stroke="#C8BFA8")
            + box(160, 540, 340, 230, "U1 席位入口", "Generic vs. Board", fill="#FAF5E8")
            + box(160, 200, 340, 260, "U2 谈判沙盘", "Hormozi 30%→40%", fill="#F6E4C6")
            + box(560, 180, 360, 230, "U3 08:00 排程", "James Clear", fill="#CFE3D5")
            + box(980, 180, 360, 230, "U4 圆桌辩论", "Hormozi vs. Naval", fill="#D7E6F2")
            + box(1400, 200, 360, 260, "U5 挑人三关", "Voss/Munger/Dalio", fill="#F5DFD6")
            + box(1400, 540, 360, 230, "U6 Evian 标尺", "$2 → $15–30 清洁擦", fill="#D7E6F2")
            + box(660, 490, 600, 260, "U7 中央原则档案盒", "5 Principles → Private AI Team（零辅助线）", fill="#F2C85B", stroke="#26231F"),
        ),
    ]

    full_board = {
        "version": 1,
        "episode": "12-grok-bot-advisors",
        "window": {
            "from": 0.0,
            "to": 736.76,
            "paras": [f"P{i:02d}" for i in range(1, 45)],
        },
        "canvas": {
            "note": (
                "第 12 期《私人智囊团会议桌》全片 7 站马蹄形大画布（0:00–12:16.76，44 段、74 拍）："
                "从左下 U1 席位入口与对比桌起笔，顺马蹄桌左翼进入 U2 谈判改价沙盘，经右翼 U3 晨间 08:00 打卡席，"
                "跨入顶部弧区 U4 双专家辩论圆桌，向左穿过 U5 挑人三闸门与大师名片展台，滑入左下翼 U6 Evian 双阶梯物理标尺，"
                "最终折返桌面正中央 U7 原则档案盒并拉远至零辅助线七站全景，衔接频道固定结束语。"
            )
        },
        "units": [
            {
                "id": "U1-entrance",
                "title": "U1 · 席位入口与破题（模型相同，原则定胜负）",
                "paras": ["P01", "P02", "P03", "P04"],
                "takeaway": "AI 模型人人一样，普通用法像客气点头的通才实习生，装进白纸黑字的思考原则才会像真专家直指破绽。",
                "logic": "反差钩子 → 敷衍回复实证 → 压暗旧卡亮出专家智囊团 → 一镜到底滑入双工作流路线图 → 实习生 vs. 专家对比桌收口。",
                "beats": b01_10 + u1_extra,
            },
            {
                "id": "U2-hormozi",
                "title": "U2 · Hormozi 分润谈判沙盘（把外包改成营收合伙）",
                "paras": [f"P{i:02d}" for i in range(5, 17)],
                "takeaway": "卖标准代码只能拿行情天花板；用《$100M Offers》重打包风险与增长结果（过门槛高分润 + 扛营销执行），才能翻身谈高分润。",
                "logic": "商业影响三柱划掉玩具 → Hormozi 真人战绩与 dr eggbot v2 反问建机 → 分润僵局喂入会议记录 → 《$100M Offers》两步改案（门槛阶梯 + 增长接管 + BATNA）→ 原则卡 #01 归槽与片中订阅。",
                "beats": u2_beats,
            },
            {
                "id": "U3-routine",
                "title": "U3 · James Clear 晨间 08:00 排程教练席",
                "paras": ["P17", "P18", "P19"],
                "takeaway": "把《原子习惯》专家接上 Grok Bot 每日 08:00 排程，AI 才会从两天就忘的问答框变成主动盯进度的教练。",
                "logic": "解锁两项原生功能 → James Clear 真人名片入场 → 对比普通 AI 两天覆尘遗忘 vs. 每日 08:00 主动弹窗打卡与微调环境 → 原则卡 #02 归槽。",
                "beats": u3_beats,
            },
            {
                "id": "U4-debate",
                "title": "U4 · Hormozi vs. Naval 圆桌辩论席与额度警报",
                "paras": [f"P{i:02d}" for i in range(20, 28)],
                "takeaway": "把世界观相反的两位专家拉进群聊互撕，能逼出跳出 A/B 二选一的第三问（留下什么可复用资产），但须限两轮控额度。",
                "logic": "摊开外包 A vs. 独立产品 B 岔路口 → Hormozi 与 Naval 对坐群聊两轮交锋 → 划掉二选一抽出原则卡 #03（名声与复用模块）→ 红色额度油表警报与两轮上限红章。",
                "beats": u4_beats,
            },
            {
                "id": "U5-selection",
                "title": "U5 · 挑人三闸门、三大师名片与红章警戒墙",
                "paras": [f"P{i:02d}" for i in range(28, 36)],
                "takeaway": "挑专家要过深资料、清晰体系、认同世界观三关；要第二意见用名人，严守自订规则绝不硬套名人。",
                "logic": "划掉吵闹卡通竖三道检票闸门 → 亮出 Chris Voss / Charlie Munger / Ray Dalio 三张真人名片 → 明确模拟近似边界 → 红蓝警戒墙划清 Expert Bot 与 Custom Bot。",
                "beats": u5_beats,
            },
            {
                "id": "U6-evian",
                "title": "U6 · Evian 哲学双阶梯品类标尺（同图换变量）",
                "paras": [f"P{i:02d}" for i in range(36, 42)],
                "takeaway": "预算有限时，宁可下沉到小品类买公认天花板，绝不买大品类的入门款——这就是能写进 bot 的个人品味。",
                "logic": "粉色选礼 Bot 切入痛点 → $2 咖啡 vs. 冰镇 Evian 印象翻转 → 双阶梯物理标尺揭秘 → 原标尺同图换变量（$15–$30 划掉主装备，右梯直选碳纤维匹克球拍面清洁擦）→ 原则卡 #05。",
                "beats": u6_beats,
            },
            {
                "id": "U7-archive",
                "title": "U7 · 中央原则档案盒与马蹄桌全景收束",
                "paras": ["P42", "P43", "P44"],
                "takeaway": "提示词技巧很快过时，沉淀进 bot 的思考原则会复利成私人 AI 团队；今天花 5 分钟把一条原则放进一只 bot。",
                "logic": "回扣开场同模型 → 好书两周遗忘 vs. 五张原则卡归档全天候值守 → 划掉提示词技巧画出原则复利曲线 → 5 分钟第一步 → 零辅助线马蹄桌七站全景接片尾。",
                "beats": u7_beats,
            },
        ],
    }

    out_path = SB_DIR / "storyboard.json"
    out_path.write_text(json.dumps(full_board, ensure_ascii=False, indent=1), encoding="utf-8")
    total_beats = sum(len(u["beats"]) for u in full_board["units"])
    print(f"Wrote {out_path} ({len(full_board['units'])} units, {total_beats} beats) and sketches B11..B74.")


if __name__ == "__main__":
    build()
