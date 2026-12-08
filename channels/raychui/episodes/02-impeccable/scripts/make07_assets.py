"""第二期第 07 步：按稿件画出本期的示意画面，烤成贴图，写进大文件库并列出清单行。

    cd channels/raychui/episodes/02-impeccable
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow python -I scripts/make07_assets.py [--only A-generic,B1-67]

输出到 $RAYCHUI_MEDIA_ROOT/episodes/02-impeccable/assets/：
- <占位块>.png、<占位块>-<状态>.png  贴片图（撕边或剪边 + 投影，`parts make edge --scale 2`），同一块的各状态撕口相同，可按时间换图；
- <占位块>-ov.png、<占位块>-ov-<名>.png  透明底的叠加层（打字、长出、点亮、闪烁），叠在贴片的内容窗上；
- stamp-<名>.png  印章（`parts make stamp`）；便签纸 paper-<占位块>.png 按字数定高，由 build07_snippets.py 做；
- info.json  每张图的成图像素、内容窗、显示宽度和叠加层位置（写法片段由 build07_snippets.py 据此生成）。

全部是示意：页面、对话、文件、插画都按《中英对照审稿》的文字画，不取原片画面。屏显英文的来历见期目录《素材交接.md》。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make07_lib import EDGE_PAD, MEDIA, OUT, OUT_REL, SCALE, edge, html_doc, parts, pmap, sha256, shoot, work_root  # noqa: E402

TAG_TEST = "Illustration · recreated from a public test"
TAG = "Illustration"

# ---------------------------------------------------------------- 小图标（内联 SVG）


def svg(w, h, inner, vb=None, style=""):
    vb = vb or f"0 0 {w} {h}"
    return f"<svg width='{w}' height='{h}' viewBox='{vb}' style='{style}' xmlns='http://www.w3.org/2000/svg'>{inner}</svg>"


def cursor(x, y, s=1.0):
    return (
        f"<div class='abs' style='left:{x}px;top:{y}px'>"
        + svg(
            round(22 * s),
            round(30 * s),
            "<path d='M2 2 L2 24 L8 18 L12 28 L16 26 L12 17 L20 17 Z' fill='#fff' stroke='#111' stroke-width='2' stroke-linejoin='round'/>",
            "0 0 22 30",
        )
        + "</div>"
    )


ICON = {
    "phone": "<path d='M7 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L18 13l5 2v4a2 2 0 0 1-2 2A18 18 0 0 1 5 5a2 2 0 0 1 2-2z' fill='none' stroke='currentColor' stroke-width='2' stroke-linejoin='round'/>",
    "bolt": "<path d='M14 2 L5 14 h6 l-2 8 9-12 h-6 z' fill='none' stroke='currentColor' stroke-width='2' stroke-linejoin='round'/>",
    "shield": "<path d='M12 2 L20 5 v6 c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5z' fill='none' stroke='currentColor' stroke-width='2' stroke-linejoin='round'/>",
    "layers": "<path d='M12 3 2 8l10 5 10-5z M2 13l10 5 10-5 M2 17l10 5 10-5' fill='none' stroke='currentColor' stroke-width='2' stroke-linejoin='round'/>",
    "clock": "<circle cx='12' cy='12' r='9' fill='none' stroke='currentColor' stroke-width='2'/><path d='M12 7v5l3 2' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round'/>",
    "strike": "<path d='M4 20 L10 4 M14 20 L20 4' fill='none' stroke='currentColor' stroke-width='2.4' stroke-linecap='round'/>",
    "check": "<path d='M5 12.5 L10 17.5 L19 7' fill='none' stroke='currentColor' stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'/>",
    "x": "<path d='M6 6 L18 18 M18 6 L6 18' fill='none' stroke='currentColor' stroke-width='2.6' stroke-linecap='round'/>",
    "ban": "<circle cx='12' cy='12' r='9' fill='none' stroke='currentColor' stroke-width='2.4'/><path d='M5.6 5.6 L18.4 18.4' stroke='currentColor' stroke-width='2.4'/>",
    "pin": "<path d='M12 22s7-7 7-12a7 7 0 0 0-14 0c0 5 7 12 7 12z' fill='none' stroke='currentColor' stroke-width='2'/><circle cx='12' cy='10' r='2.6' fill='currentColor'/>",
    "star": "<path d='M12 3l2.6 5.6 6 .7-4.5 4.1 1.2 6L12 16.4 6.7 19.4l1.2-6L3.4 9.3l6-.7z' fill='currentColor'/>",
    "search": "<circle cx='10' cy='10' r='6.5' fill='none' stroke='currentColor' stroke-width='2.2'/><path d='M15 15l6 6' stroke='currentColor' stroke-width='2.4' stroke-linecap='round'/>",
    "send": "<path d='M3 12 L21 4 L14 21 L11 13 Z' fill='currentColor'/>",
}


def icon(name, size=22, color="currentColor", style=""):
    return f"<span style='display:inline-flex;color:{color};{style}'>" + svg(size, size, ICON[name], "0 0 24 24") + "</span>"


def bars(widths, color="var(--bar)", h=8, gap=8):
    return "".join(f"<div class='bar' style='width:{w}px;height:{h}px;background:{color};margin-top:{gap}px'></div>" for w in widths)


def tag(text=TAG, pos="br", dark=False, extra=""):
    return f"<div class='tag {pos} {'dark' if dark else ''}' style='{extra}'>{text}</div>"


def chrome_bar(url, dark=False):
    cls = "chrome dark" if dark else "chrome"
    return (
        f"<div class='{cls}'><span class='d' style='background:#EC6A5E'></span><span class='d' style='background:#F4BF4F'></span>"
        f"<span class='d' style='background:#61C554'></span><div class='url'>{url}</div></div>"
    )


# ---------------------------------------------------------------- 资产登记

ASSETS: dict[str, dict] = {}


def asset(pid, w, h, states, *, edge_style="torn", seed=0, css="", overlays=None, base=None):
    """w、h：内容的显示像素；states：{状态名: body}（'' 为默认）；overlays：{名: (x, y, 宽, 高, body)}，坐标相对内容窗。"""
    ASSETS[pid] = {
        "w": w,
        "h": h,
        "states": states if isinstance(states, dict) else {"": states},
        "edge": edge_style,
        "seed": seed,
        "css": css,
        "overlays": overlays or {},
        "base": base,
    }


def box(ph_w, ph_h):
    """占位块大小 → 内容大小（撕边四周各多 36 显示像素，成图正好占满占位块）。"""
    return ph_w - 2 * EDGE_PAD, ph_h - 2 * EDGE_PAD


# ================================================================ A 站：一般版、Impeccable 版

GEN_CSS = """
.gen{background:radial-gradient(ellipse 70% 55% at 72% 0%,#3D2C86 0%,rgba(61,44,134,0) 70%),linear-gradient(180deg,#0B1022,#121838);color:#fff}
.gen .nav{position:absolute;left:26px;right:26px;top:18px;display:flex;align-items:center}
.gen .logo{width:24px;height:24px;border-radius:7px;background:linear-gradient(135deg,#8B5CF6,#22D3EE);margin-right:10px}
.gen .name{font:700 20px Inter;letter-spacing:-.01em}
.gen .pill{position:absolute;left:26px;top:104px;font:700 11px/1 Inter;letter-spacing:.08em;color:#C9BBFF;
 border:1px solid rgba(167,139,250,.55);background:rgba(139,92,246,.16);border-radius:999px;padding:7px 13px}
.gen h1{position:absolute;left:26px;top:134px;width:430px;margin:0;font:800 38px/1.08 Inter;letter-spacing:-.02em}
.gen h1 span{background:linear-gradient(90deg,#A78BFA,#22D3EE);-webkit-background-clip:text;color:transparent}
.gen .cta{position:absolute;left:26px;top:292px;display:flex;gap:12px}
.gen .btn{width:150px;height:42px;border-radius:10px;background:linear-gradient(90deg,#7C3AED,#6366F1);display:flex;align-items:center;justify-content:center;box-shadow:0 0 24px rgba(124,58,237,.55)}
.gen .ghost{width:120px;height:42px;border-radius:10px;border:1px solid rgba(255,255,255,.28)}
.gen .phone{position:absolute;left:486px;top:78px;width:212px;height:340px;border-radius:32px;background:#151A36;border:2px solid #3B4374;box-shadow:0 20px 60px rgba(0,0,0,.5),0 0 40px rgba(99,102,241,.25)}
.gen .scr{position:absolute;left:12px;top:12px;right:12px;bottom:12px;border-radius:22px;background:linear-gradient(180deg,#1B2148,#0E1230);text-align:center}
.gen .cards{position:absolute;left:26px;top:448px;display:flex;gap:14px}
.gen .card{width:220px;height:128px;border-radius:14px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.12);padding:16px}
.gen .ic{width:32px;height:32px;border-radius:9px;background:linear-gradient(135deg,#8B5CF6,#22D3EE);display:flex;align-items:center;justify-content:center;color:#fff}
.gen .ct{font:700 15.5px/1.25 Inter;margin-top:12px}
.gen .price{position:absolute;left:26px;top:598px;display:flex;gap:14px}
.gen .pc{width:220px;height:110px;border-radius:14px;background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.1);padding:16px}
.gen .pc.hi{border-color:#8B5CF6;box-shadow:0 0 24px rgba(139,92,246,.35)}
.gen .dollar{font:800 26px Inter;color:#fff}
"""


def generic_page(name, covered=False):
    """covered：P65「Cover the name.」那一态，页眉和手机来电上的名字都换成实心色块（去名），来电图标和监控信息不动。"""
    dark_bar = "rgba(255,255,255,.18)"
    nav_name = "<div style='width:132px;height:20px;border-radius:5px;background:#5B6390'></div>" if covered else f"<div class='name'>{name}</div>"
    phone_name = (
        "<div style='width:124px;height:16px;border-radius:4px;background:#5B6390;margin:26px auto 0'></div>"
        if covered
        else f"<div style='font:700 13px Inter;letter-spacing:.14em;margin-top:26px'>{name.upper()}</div>"
    )
    cards = [("phone", "A phone call, not a notification"), ("clock", "Checks every 30 seconds"), ("strike", "Two strikes before it calls")]
    card_html = "".join(
        f"<div class='card'><div class='ic'>{icon(i, 18, '#fff')}</div><div class='ct'>{t}</div>{bars([150, 110], dark_bar, 6, 9)}</div>" for i, t in cards
    )
    prices = "".join(
        f"<div class='pc {'hi' if k == 1 else ''}'><div class='dollar'>$<span style='display:inline-block;width:{w}px;height:16px;border-radius:4px;background:{dark_bar};margin-left:6px'></span></div>{bars([140, 100, 120], 'rgba(255,255,255,.12)', 6, 9)}</div>"
        for k, w in enumerate((34, 46, 58))
    )
    return f"""<div class='root gen' style='position:absolute;inset:0'>
<div class='nav'><div class='logo'></div>{nav_name}<div style='flex:1'></div>
 {''.join(f"<div class='bar' style='width:{w}px;height:7px;background:rgba(255,255,255,.22);margin-left:22px'></div>" for w in (46, 52, 40))}
 <div style='width:86px;height:30px;border-radius:8px;border:1px solid rgba(255,255,255,.3);margin-left:24px'></div></div>
<div class='pill'>UPTIME MONITORING FOR ONE-PERSON TEAMS</div>
<h1>Your site goes down at 3am. <span>Your phone rings.</span></h1>
<div class='abs' style='left:26px;top:232px'>{bars([360, 290], 'rgba(255,255,255,.2)', 8, 10)}</div>
<div class='cta'><div class='btn'><div class='bar' style='width:80px;height:8px;background:rgba(255,255,255,.9);margin:0'></div></div><div class='ghost'></div></div>
<div class='phone'><div class='scr'>
 <div style='font:300 44px Inter;margin-top:34px;letter-spacing:-.02em'>3:12</div>
 {phone_name}
 <div style='font:600 11px Inter;letter-spacing:.12em;color:#9AA3C7;margin-top:6px'>INCOMING CALL</div>
 <div style='font:600 11.5px Inter;color:#FCA5A5;margin-top:16px'>app.yourproject.com is down</div>
 <div style='position:absolute;left:0;right:0;bottom:30px;display:flex;justify-content:space-around'>
  <div style='width:46px;height:46px;border-radius:50%;background:#EF4444;display:flex;align-items:center;justify-content:center'>{icon('phone', 20, '#fff', 'transform:rotate(135deg)')}</div>
  <div style='width:46px;height:46px;border-radius:50%;background:#22C55E;display:flex;align-items:center;justify-content:center'>{icon('phone', 20, '#fff')}</div></div>
</div></div>
<div class='cards'>{card_html}</div>
<div class='price'>{prices}</div>
{tag(TAG_TEST, 'br', dark=True)}
</div>"""


GW, GH = box(813.4, 821.0)
asset(
    "A-generic",
    GW,
    GH,
    {
        "": generic_page("Nightwatch"),
        "pingpal": generic_page("PingPal"),
        "nightowl": generic_page("Nightowl"),
        "upalert": generic_page("UpAlert"),
        "wakecall": generic_page("WakeCall"),
        "covered": generic_page("Nightwatch", covered=True),
    },
    seed=201,
    css=GEN_CSS,
)

IMP_CSS = """
.imp{background:#15171C;color:#D7DAE0}
.imp .top{position:absolute;left:0;right:0;top:0;height:40px;border-bottom:1px solid #2A2E37;display:flex;align-items:center;padding:0 22px}
.imp .hl{position:absolute;left:22px;top:60px;margin:0;font:650 31px/1.1 Inter;letter-spacing:-.015em;color:#ECEEF1}
.imp .tiny{background:#3A3F4A;height:4px;border-radius:2px;margin-top:6px}
.imp .panel{position:absolute;border:1px solid #2A2E37;border-radius:4px;padding:12px}
.imp .sd{font:600 8.5px/1 Menlo,monospace;letter-spacing:.08em;color:#D29922;border:1px solid #6B5416;border-radius:3px;padding:3px 5px}
.imp .mk{width:14px;height:36px;border-radius:2px}
"""


def tinyrows(widths, x, y):
    return f"<div class='abs' style='left:{x}px;top:{y}px'>" + "".join(f"<div class='tiny' style='width:{w}px'></div>" for w in widths) + "</div>"


def impeccable_page(covered=False):
    """covered：遮名那一态（P56 胶带下、P65 与一般版同屏），页眉的名字换成实心色块，其余不动。"""
    head_name = (
        "<div style='width:96px;height:14px;border-radius:3px;background:#4A505C'></div>"
        if covered
        else "<div style='font:600 15px Inter;letter-spacing:.01em'>Nightwatch</div>"
    )
    marks = "".join(f"<div class='mk' style='background:{'#3FB950' if k < 28 else '#F85149'}'></div>" for k in range(30))
    services = "".join(
        f"<div style='display:flex;align-items:center;gap:8px;border-top:1px solid #23262E;padding:7px 0'><span style='width:7px;height:7px;border-radius:50%;background:{c}'></span><div class='tiny' style='width:{w}px;margin:0'></div><div style='flex:1'></div><div class='tiny' style='width:40px;margin:0'></div></div>"
        for c, w in (("#3FB950", 120), ("#3FB950", 96), ("#3FB950", 140), ("#F85149", 110), ("#3FB950", 80), ("#3FB950", 124))
    )
    return f"""<div class='root imp' style='position:absolute;inset:0'>
<div class='top'><div style='width:14px;height:14px;border:2px solid #D7DAE0;border-radius:3px;margin-right:9px'></div>
 {head_name}<div style='flex:1'></div>
 <span class='sd'>SAMPLE DATA</span>{''.join(f"<div class='tiny' style='width:{w}px;margin:0 0 0 16px'></div>" for w in (36, 42, 30))}
 <div style='margin-left:16px;width:62px;height:22px;border:1px solid #3A3F4A;border-radius:3px'></div></div>
<h1 class='hl'>Your site goes down.<br>Your phone rings.</h1>
{tinyrows([380, 350, 365, 210], 22, 140)}
{tinyrows([180, 160, 170], 470, 66)}{tinyrows([150, 170, 120, 160], 470, 112)}
<div class='panel' style='left:22px;top:196px;width:697px;height:150px'>
 <div style='display:flex;align-items:center'><div style='font:500 11px Menlo,monospace;color:#9AA1AD'>Every mark is one check, thirty seconds apart. All thirty marks are fifteen minutes.</div><div style='flex:1'></div><span class='sd'>SAMPLE DATA</span></div>
 <div style='display:flex;gap:6px;margin-top:14px;align-items:flex-end'>{marks}<div style='margin-left:14px;font:600 13px Menlo,monospace;color:#D7DAE0;white-space:nowrap'>28 checks up / 2 failed</div></div>
 <div style='font:500 11.5px Inter;color:#9AA1AD;margin-top:14px'>One failure is not enough to call.</div>
 {tinyrows([260, 200], 380, 112)}
</div>
<div class='panel' style='left:22px;top:362px;width:420px;height:262px'>{tinyrows([90], 12, 6)}<div style='margin-top:22px'>{services}</div>{tinyrows([300, 260, 280], 12, 214)}</div>
<div class='panel' style='left:456px;top:362px;width:263px;height:262px'>{tinyrows([110, 150], 12, 6)}
 <div style='position:absolute;left:12px;right:12px;top:52px;height:30px;border:1px solid #3A3F4A;border-radius:3px'></div>
 <div style='position:absolute;left:12px;right:12px;top:92px;height:30px;border:1px solid #3A3F4A;border-radius:3px'></div>
 <div style='position:absolute;left:12px;width:110px;top:134px;height:30px;border-radius:3px;background:#D7DAE0'></div>
 {tinyrows([220, 190, 205, 170, 210], 12, 176)}</div>
{tinyrows([300, 340, 280], 22, 640)}{tinyrows([200, 240], 470, 640)}
{tag(TAG_TEST, 'br', dark=True)}
</div>"""


asset("A-impec", GW, GH, {"": impeccable_page(), "covered": impeccable_page(covered=True)}, seed=202, css=IMP_CSS)

# A-marks：30 格放大，叠加层按格点亮
MW, MH = box(710, 202)
MARK_CELL, MARK_GAP, MARK_X0 = 16, 4, 10
MARK_ROW_W = 30 * MARK_CELL + 29 * MARK_GAP
asset(
    "A-marks",
    MW,
    MH,
    f"""<div class='root' style='position:absolute;inset:0;background:#15171C;color:#D7DAE0'>
<div class='abs' style='left:10px;top:9px;font:500 13.5px Inter;color:#B4BAC5;white-space:nowrap'>Every mark is one check, thirty seconds apart. All thirty marks are fifteen minutes.</div>
<div class='abs row' style='left:{MARK_X0}px;top:34px;gap:{MARK_GAP}px'>{''.join(f"<div style='width:{MARK_CELL}px;height:46px;border:1.5px solid #3A3F4A;border-radius:2px'></div>" for _ in range(30))}</div>
<div class='abs' style='left:10px;top:98px;font:500 13px Inter;color:#9AA1AD'>One failure is not enough to call.</div>
</div>""",
    seed=203,
    overlays={
        # 30 格按口播逐格点亮（写法片段里用 wipe 分步露出：前 28 格绿，第 29、30 格红）
        "": (
            MARK_X0,
            34,
            MARK_ROW_W,
            46,
            f"""<div class='abs row' style='left:0;top:0;gap:{MARK_GAP}px'>{''.join(f"<div style='width:{MARK_CELL}px;height:46px;border-radius:2px;background:{'#3FB950' if k < 28 else '#F85149'}'></div>" for k in range(30))}</div>""",
        ),
        "count": (MW - 10 - 230, 94, 230, 24, "<div style='text-align:right;font:700 15px Menlo,monospace;color:#ECEEF1;white-space:nowrap'>28 checks up / 2 failed</div>"),
    },
)

# A-parts：页面四件
PW, PH = box(813.4, 218.4)


def mini_parts():
    th = "width:156px;height:78px;border-radius:8px;background:linear-gradient(180deg,#0B1022,#121838);position:relative;overflow:hidden"
    items = [
        ("A big headline", "<div class='abs' style='left:12px;top:16px;font:800 15px/1.1 Inter;color:#fff;width:130px'>Your site goes down at 3am.</div><div class='abs' style='left:12px;top:56px;width:90px;height:6px;border-radius:3px;background:rgba(255,255,255,.25)'></div>"),
        ("a phone mockup with an incoming call", "<div class='abs' style='left:52px;top:8px;width:52px;height:86px;border-radius:12px;border:2px solid #3B4374;background:#1B2148;text-align:center;color:#fff;font:300 13px Inter;padding-top:12px'>3:12<div style='font:700 6px Inter;letter-spacing:.1em;margin-top:6px;color:#9AA3C7'>INCOMING</div></div>"),
        ("three feature cards", "".join(f"<div class='abs' style='left:{10 + k * 48}px;top:18px;width:40px;height:44px;border-radius:6px;border:1px solid rgba(255,255,255,.18);background:rgba(255,255,255,.05)'><div style='width:12px;height:12px;border-radius:3px;margin:6px;background:linear-gradient(135deg,#8B5CF6,#22D3EE)'></div></div>" for k in range(3))),
        ("a pricing table", "".join(f"<div class='abs' style='left:{10 + k * 48}px;top:14px;width:40px;height:52px;border-radius:6px;border:1px solid {'#8B5CF6' if k == 1 else 'rgba(255,255,255,.18)'};color:#fff;font:800 11px Inter;padding:5px'>$</div>" for k in range(3))),
    ]
    cols = "".join(
        f"<div style='width:170px'><div style='{th}'>{inner}</div><div style='font:600 13.5px/1.25 Inter;color:var(--ink);margin-top:7px'>{label}</div></div>" for label, inner in items
    )
    # 第 08 步返修：四格重建图自己带 Illustration（成片 0:18 特写里左侧原页面的角标被裁掉）
    return f"<div class='abs row' style='left:12px;top:10px;gap:14px;align-items:flex-start'>{cols}</div>{tag(TAG, 'br')}"


asset("A-parts", PW, PH, mini_parts(), seed=204)

# A-small：最小字 9.5px（第 08 步返修：便签压在右页底边、盖住了右页的重建角标，便签自己带上同一句性质标注，放在观众正读的地方）
SW, SH = box(710, 134.6)
asset(
    "A-small",
    SW,
    SH,
    f"""<div class='abs row' style='left:14px;top:8px;gap:16px'>
<div style='width:48px;height:48px;border-radius:50%;border:3px solid var(--navy);background:#15171C;position:relative;overflow:hidden'>
 {''.join(f"<div class='abs' style='left:6px;top:{8 + k * 7}px;width:{w}px;height:2.5px;border-radius:1px;background:#6B7280'></div>" for k, w in enumerate((30, 24, 32, 20, 28)))}</div>
<div><div style='font:800 23px/1.05 Inter;color:var(--navy)'>smallest text 9.5px</div>
<div style='font:500 14px Inter;color:var(--grey);margin-top:5px'>(as measured in that test)</div></div></div>
{tag(TAG_TEST, 'br')}""",
    seed=205,
)

# ================================================================ B1 站：年份页、67 条

YW, YH = box(675.2, 130.6)
asset(
    "B1-years",
    YW,
    YH,
    f"""{chrome_bar('impeccable.style')}
<div class='abs row' style='left:14px;top:35px;gap:10px'>{''.join(f"<div style='font:800 13px Inter;color:var(--navy);border:1.5px solid var(--navy);border-radius:5px;padding:3px 9px'>{y}</div>" for y in ('2022', '2025', '2026'))}</div>
{tag(TAG, 'br', extra='bottom:5px')}""",
    seed=206,
)

YEAR_W, YEAR_H = 603, 96  # 年份条内容；比占位块高一些（读得清）
YEAR_CSS = """
.yr{position:absolute;left:14px;top:12px;width:150px}
.yr b{display:block;font:800 30px/1 Inter;color:var(--navy)}
.yr i{display:block;font:600 13.5px/1.25 Inter;font-style:normal;color:var(--ink);margin-top:8px}
.mini{position:absolute;right:10px;top:9px;width:420px;height:78px;border-radius:6px;overflow:hidden}
"""
YEAR_TITLE = "Build faster with intelligent workflows"


def year_strip(year, caption, mini):
    return f"<div class='yr'><b>{year}</b><i>{caption}</i></div><div class='mini'>{mini}</div>"


MINI_2022 = f"""<div style='position:absolute;inset:0;background:radial-gradient(circle at 75% 30%,#C026D3 0%,rgba(192,38,211,0) 45%),linear-gradient(135deg,#1E0B4B,#4C1D95 60%,#1E1B4B)'></div>
<div class='abs' style='left:16px;top:14px;width:260px;font:800 17px/1.15 Inter;color:#fff;text-shadow:0 0 12px #E879F9,0 0 26px #A855F7'>{YEAR_TITLE}</div>
<div class='abs' style='left:16px;top:56px;width:96px;height:14px;border-radius:7px;background:#E879F9;box-shadow:0 0 14px #E879F9'></div>
<div class='abs' style='left:300px;top:12px;width:100px;height:56px;border-radius:50%;background:radial-gradient(circle,#F0ABFC,rgba(240,171,252,0) 70%)'></div>"""
MINI_2025 = f"""<div style='position:absolute;inset:0;background:#F2EADB'></div>
<div class='abs' style='left:16px;top:8px;width:388px;border-bottom:1px solid #8C7B62;font:600 8px Inter;letter-spacing:.18em;color:#6B5B45;padding-bottom:4px'>VOL. III · ESSAYS</div>
<div class='abs' style='left:16px;top:24px;width:300px;font:italic 400 20px/1.1 Georgia,serif;color:#2B2218'>{YEAR_TITLE}</div>
<div class='abs' style='left:330px;top:26px;width:72px;height:44px;border:1px solid #8C7B62'></div>"""
MINI_2026 = f"""<div style='position:absolute;inset:0;background:#FFF8E7'></div>
<div class='abs' style='left:12px;top:10px;width:270px;height:58px;border:3px solid #111;box-shadow:5px 5px 0 #111;background:#fff;padding:6px 8px;font:400 13.5px/1.1 Archivo;color:#111'>{YEAR_TITLE}</div>
<div class='abs' style='left:300px;top:10px;width:46px;height:46px;border:3px solid #111;border-radius:50%;background:#FACC15;transform:rotate(-12deg)'></div>
<div class='abs' style='left:350px;top:30px;width:52px;height:30px;border:3px solid #111;background:#F472B6;transform:rotate(8deg);box-shadow:3px 3px 0 #111'></div>
<div class='abs' style='left:254px;top:2px;color:#111'>{icon('star', 22, '#22C55E')}</div>"""

asset("B1-2022", YEAR_W, YEAR_H, year_strip("2022", "purple gradient + neon glow", MINI_2022), seed=207, css=YEAR_CSS)
asset("B1-2025", YEAR_W, YEAR_H, year_strip("2025", "cream paper + italics", MINI_2025), seed=208, css=YEAR_CSS)
asset("B1-2026", YEAR_W, YEAR_H, year_strip("2026", "thick borders, hard shadows, stickers", MINI_2026), seed=209, css=YEAR_CSS)


def tell_tile(k):
    samples = [
        "<div style='width:60px;height:12px;border-radius:6px;background:linear-gradient(90deg,#A855F7,#22D3EE)'></div>",
        "<div style='font:700 7px Inter;letter-spacing:.08em;color:#7C3AED;border:1px solid #C4B5FD;border-radius:9px;padding:3px 6px'>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;</div>",
        "<div style='width:10px;height:10px;border-radius:50%;background:#22C55E;box-shadow:0 0 8px #22C55E'></div>",
        "".join(f"<div style='width:14px;height:18px;border:1px solid #CBD5E1;border-radius:3px;display:inline-block;margin-right:3px'></div>" for _ in range(3)),
        "<div style='width:34px;height:14px;border-radius:3px;background:#F1E9DA;border:1px solid #C9B99A'></div>",
        "<div style='width:40px;height:20px;border:2px solid #111;box-shadow:3px 3px 0 #111'></div>",
        "<div style='width:56px;height:8px;border-radius:4px;background:#CBD5E1'></div>",
        "<div style='width:22px;height:22px;border-radius:50%;background:radial-gradient(circle,#F0ABFC,#fff0)'></div>",
        "<div style='width:44px;height:10px;border-radius:5px;background:linear-gradient(90deg,#6366F1,#EC4899)'></div>",
        "<div style='width:30px;height:16px;border-radius:8px;background:#E2E8F0'></div>",
        "<div style='width:48px;height:6px;background:#94A3B8'></div>",
        "<div style='width:20px;height:20px;border-radius:5px;background:linear-gradient(135deg,#8B5CF6,#22D3EE)'></div>",
    ]
    return f"<div style='width:118px;height:48px;border:1px solid #E1E4E8;border-radius:6px;background:#fff;display:flex;align-items:center;justify-content:center'>{samples[k % len(samples)]}</div>"


TW, TH = box(620.2, 372.0)
asset(
    "B1-67",
    TW,
    TH,
    f"""<div class='abs' style='left:16px;top:12px;font:600 11.5px Inter;color:var(--grey)'>impeccable.style</div>
<div class='abs row' style='left:16px;top:30px;gap:14px;align-items:flex-end'><div style='font:800 66px/0.9 Inter;color:var(--navy);letter-spacing:-.03em'>67</div>
<div style='padding-bottom:4px'><div style='font:800 22px/1.1 Inter;color:var(--navy)'>AI design tells</div>
<div style='display:inline-block;margin-top:7px;font:600 12px Inter;color:var(--coralD);border:1.5px solid var(--coral);border-radius:4px;padding:3px 7px'>count at time of capture</div></div></div>
<div class='abs' style='left:16px;top:118px;display:grid;grid-template-columns:repeat(4,118px);gap:9px 11px'>{''.join(tell_tile(k) for k in range(12))}</div>
{tag(TAG, 'tr')}""",
    seed=210,
)

CW, CH = box(620.2, 238.1)
asset(
    "B1-cyan",
    CW,
    CH,
    f"""<div class='abs' style='left:16px;top:16px;width:150px'><div style='font:800 30px/1 Inter;color:var(--navy)'>2022</div>
<div style='font:600 14px/1.3 Inter;margin-top:10px'>purple gradient + bright cyan</div></div>
<div class='abs' style='left:180px;top:12px;width:352px;height:142px;border-radius:8px;overflow:hidden;background:radial-gradient(circle at 78% 40%,#22D3EE 0%,rgba(34,211,238,0) 38%),linear-gradient(135deg,#2E1065,#6D28D9 55%,#312E81)'>
 <div class='abs' style='left:18px;top:24px;width:190px;height:16px;border-radius:5px;background:rgba(255,255,255,.92)'></div>
 <div class='abs' style='left:18px;top:48px;width:150px;height:16px;border-radius:5px;background:linear-gradient(90deg,#67E8F9,#A5F3FC)'></div>
 <div class='abs' style='left:18px;top:80px;width:200px;height:7px;border-radius:4px;background:rgba(255,255,255,.35)'></div>
 <div class='abs' style='left:18px;top:104px;width:92px;height:24px;border-radius:12px;background:#22D3EE;box-shadow:0 0 16px #22D3EE'></div>
 <div class='abs' style='left:250px;top:30px;width:70px;height:70px;border-radius:50%;border:2px solid #67E8F9;box-shadow:0 0 22px #22D3EE,inset 0 0 18px #22D3EE'></div></div>
{tag(TAG, 'bl')}""",
    seed=211,
)

# ================================================================ B2 站：五个官方范例（重画）

EX_W, EX_H = box(247.2, 386.4)
EX_TAG = "<div class='tag bl' style='font-size:9.5px;padding:3px 5px;left:6px;bottom:6px'>Illustration</div>"
EXAMPLES = {
    "B2-ex1": f"""<div style='position:absolute;inset:0;background:#F6EFE3'></div>
<svg class='abs' style='left:0;top:0' width='{EX_W}' height='190' viewBox='0 0 175 190'>
 <rect width='175' height='190' fill='#E9C9A0'/><circle cx='128' cy='58' r='22' fill='#F7E3B5'/>
 <path d='M0 140 L40 82 L70 118 L104 64 L175 150 L175 190 L0 190Z' fill='#B5683E'/><path d='M0 160 L52 120 L96 150 L140 116 L175 140 L175 190 L0 190Z' fill='#7A3E24'/></svg>
<div class='abs' style='left:12px;top:204px;width:150px;font:italic 400 24px/1.05 Georgia,serif;color:#2A1A10'>Journeys worth remembering</div>
<div class='abs' style='left:12px;top:292px;width:80px;height:1px;background:#7A3E24'></div>{EX_TAG}""",
    "B2-ex2": f"""<div style='position:absolute;inset:0;background:#EDE7FF'></div>
<div class='abs' style='left:18px;top:28px;width:70px;height:70px;border-radius:50%;background:#FF8A5B;box-shadow:inset -8px -10px 0 rgba(0,0,0,.12)'></div>
<div class='abs' style='left:84px;top:62px;width:66px;height:66px;border-radius:18px;background:#5B8CFF;transform:rotate(14deg);box-shadow:inset -8px -10px 0 rgba(0,0,0,.14)'></div>
<div class='abs' style='left:40px;top:118px;width:90px;height:40px;border-radius:20px;background:#FFD23F;box-shadow:inset -6px -8px 0 rgba(0,0,0,.12)'></div>
<div class='abs' style='left:14px;top:186px;width:150px;font:800 27px/1.0 Inter;letter-spacing:-.03em;color:#1F1147'>Make ideas tactile</div>
<div class='abs' style='left:14px;top:262px;width:74px;height:26px;border-radius:13px;background:#1F1147'></div>{EX_TAG}""",
    "B2-ex3": f"""<div style='position:absolute;inset:0;background:#F4F1EA'></div>
<svg class='abs' style='left:30px;top:14px' width='114' height='114' viewBox='0 0 130 130'><circle cx='65' cy='65' r='62' fill='#151515'/>
 {''.join(f"<circle cx='65' cy='65' r='{r}' fill='none' stroke='#2B2B2B' stroke-width='1'/>" for r in (52, 44, 36, 28))}<circle cx='65' cy='65' r='16' fill='#E4572E'/><circle cx='65' cy='65' r='3' fill='#F4F1EA'/></svg>
<div class='abs' style='left:14px;top:146px;width:150px;font:400 34px/0.95 Anton;color:#151515;letter-spacing:.01em'>MUSIC MADE CLEAR</div>
<div class='abs row' style='left:14px;top:254px;gap:3px;align-items:flex-end'>{''.join(f"<div style='width:5px;height:{h}px;background:#E4572E'></div>" for h in (8, 16, 11, 22, 14, 26, 9, 18, 12, 20, 7, 15))}</div>{EX_TAG}""",
    "B2-ex4": f"""<div style='position:absolute;inset:0;background:#FBFBF8'></div>
<div class='abs' style='left:14px;top:18px;display:grid;grid-template-columns:repeat(10,13px);gap:2px'>{''.join(f"<div style='width:13px;height:13px;border-radius:2px;background:{c}'></div>" for c in ((['#DCE6F2'] * 7 + ['#9DB8DD', '#3E6FB3', '#DCE6F2'] + ['#DCE6F2', '#9DB8DD'] * 5 + ['#3E6FB3', '#C8402E', '#DCE6F2', '#9DB8DD', '#DCE6F2'] * 6) * 2)[:100])}</div>
<div class='abs' style='left:14px;top:180px;width:150px;font:700 25px/1.05 Menlo,monospace;color:#1B2A4A;letter-spacing:-.02em'>See the patterns</div>
<div class='abs' style='left:14px;top:252px;width:60px;height:3px;background:#3E6FB3'></div>{EX_TAG}""",
    "B2-ex5": f"""<div style='position:absolute;inset:0;background:#FFFDF6'></div>
<div class='abs' style='left:12px;top:14px;width:151px;display:flex;flex-wrap:wrap;gap:3px'>{''.join(f"<div style='width:{w}px;height:18px;border-radius:3px;background:{c};box-shadow:inset 0 -3px 0 rgba(0,0,0,.18)'></div>" for w, c in [(46, '#D7263D'), (34, '#F4A259'), (64, '#1B998B'), (30, '#2E4057'), (58, '#F4A259'), (56, '#D7263D'), (40, '#1B998B'), (50, '#FFD23F'), (55, '#2E4057'), (36, '#D7263D'), (34, '#FFD23F'), (78, '#1B998B'), (68, '#D7263D'), (44, '#2E4057'), (32, '#F4A259')])}</div>
<div class='abs' style='left:12px;top:150px;width:155px;font:400 25px/1.05 Slab;color:#2E4057'>Every brick has a place</div>
<div class='abs' style='left:12px;top:262px;width:56px;height:8px;background:#D7263D'></div>{EX_TAG}""",
}
for k, (pid, body) in enumerate(EXAMPLES.items()):
    asset(pid, EX_W, EX_H, body, seed=212 + k)

# ================================================================ C 站：专家卡、提示词、钟形曲线

XW, XH = box(252.2, 461.0)
PARA = "<span style='display:inline-block;font:700 11px Inter;color:var(--coralD);border:1.5px solid var(--coral);border-radius:999px;padding:3px 9px'>paraphrase</span>"
asset(
    "C-norman",
    XW,
    XH,
    f"""<div class='abs' style='left:14px;top:16px;width:152px'>
<svg width='62' height='62' viewBox='0 0 62 62'><circle cx='31' cy='31' r='29' fill='#E6EAF2' stroke='#1B2A4A' stroke-width='2'/>
 <circle cx='31' cy='25' r='10' fill='none' stroke='#1B2A4A' stroke-width='2.4'/><path d='M13 52 C16 40 46 40 49 52' fill='none' stroke='#1B2A4A' stroke-width='2.4'/></svg>
<div style='font:800 21px/1.1 Inter;color:var(--navy);margin-top:12px'>Don Norman</div>
<div style='font:500 13.5px/1.35 Inter;color:var(--grey);margin-top:6px'>— often called the father of modern UX</div>
<div style='width:40px;height:2px;background:var(--coral);margin:16px 0 14px'></div>
<div style='font:600 17px/1.3 Georgia,serif;font-style:italic;color:var(--ink)'>“how a thing looks should tell you how to use it”</div>
<div style='margin-top:14px'>{PARA}</div></div>""",
    seed=217,
)

asset(
    "C-williams",
    XW,
    XH,
    f"""<div class='abs' style='left:24px;top:14px;width:132px;height:178px;border-radius:2px 6px 6px 2px;background:#F2C14E;box-shadow:inset 6px 0 0 rgba(0,0,0,.12);padding:12px 10px'>
 <div style='font:800 15px/1.05 Inter;color:#1B2A4A'>The Non-Designer's Design Book</div>
 <div class='abs' style='left:12px;top:104px;width:40px;height:40px;background:#1B2A4A'></div><div class='abs' style='left:58px;top:128px;width:14px;height:14px;background:#1B2A4A'></div>
 <div class='abs' style='left:10px;bottom:10px;font:600 10.5px Inter;color:#1B2A4A'>Robin Williams</div></div>
<div class='abs' style='left:14px;top:206px;width:152px'>
<div style='font:800 19px/1.1 Inter;color:var(--navy)'>Robin Williams</div>
<div style='font:500 12.5px/1.3 Inter;color:var(--grey);margin-top:4px'>the designer, not the actor</div>
<div style='width:40px;height:2px;background:var(--coral);margin:12px 0 10px'></div>
<div style='font:800 26px/1 Inter;color:var(--ink)'>Contrast</div>
<div class='row' style='gap:10px;margin-top:12px;align-items:flex-end'><div style='width:58px;height:58px;background:var(--navy)'></div><div style='width:16px;height:16px;background:var(--navy)'></div></div></div>
{tag(TAG, 'br', extra='font-size:9.5px;padding:3px 5px')}""",
    seed=218,
)

asset(
    "C-rams",
    XW,
    XH,
    """<div class='abs' style='left:14px;top:62px;width:156px'>
<div style='font:700 36px/1.08 Georgia,serif;color:var(--navy)'>Less, but better.</div>
<div style='font:600 16px Inter;color:var(--ink);margin-top:16px'>— Dieter Rams</div>
<div style='width:40px;height:2px;background:var(--coral);margin:22px 0 14px'></div>
<div style='font:500 14px/1.4 Inter;color:var(--grey)'>Every border, every color, every gap should have a job</div></div>""",
    seed=219,
)

VW, VH = box(252.2, 210.3)
asset(
    "C-vignelli",
    VW,
    VH,
    """<div class='abs' style='left:12px;top:10px;width:160px'>
<div style='font:800 16px/1.1 Inter;color:var(--navy)'>Massimo Vignelli</div>
<div style='font:500 11.5px/1.3 Inter;color:var(--grey);margin-top:3px'>— designed the NYC subway map</div></div>
<svg class='abs' style='left:10px;top:70px' width='162' height='60' viewBox='0 0 162 60'>
 <path d='M4 12 H70 L94 36 H158' fill='none' stroke='#EE352E' stroke-width='5'/><path d='M4 48 H52 L76 24 H158' fill='none' stroke='#0039A6' stroke-width='5'/>
 <path d='M30 4 V56' fill='none' stroke='#00933C' stroke-width='5'/>
 <circle cx='30' cy='12' r='4' fill='#fff' stroke='#111' stroke-width='2'/><circle cx='30' cy='48' r='4' fill='#fff' stroke='#111' stroke-width='2'/><circle cx='118' cy='36' r='4' fill='#fff' stroke='#111' stroke-width='2'/></svg>""",
    seed=220,
)

QW, QH = box(536.6, 234.7)
asset(
    "C-prompt",
    QW,
    QH,
    f"""<div class='abs' style='left:14px;top:14px;right:14px;bottom:30px;border:1.5px solid #CDD2DA;border-radius:16px;background:#fff;box-shadow:0 4px 14px rgba(27,42,74,.08)'>
 <div class='abs' style='right:12px;bottom:12px;width:36px;height:36px;border-radius:50%;background:var(--navy);display:flex;align-items:center;justify-content:center'>{icon('send', 18, '#fff')}</div></div>
{tag(TAG, 'bl', extra='bottom:6px;left:14px')}""",
    seed=221,
    overlays={"": (36, 32, 360, 64, "<div style='font:500 20px/1.45 Inter;color:var(--ink)'>Build me a medical website.<br>Make it professional.</div>")},
)

BW, BH = box(536.6, 535.9)
CURVE = "M20 400 C110 398 150 380 185 300 C205 250 215 92 232 92 C249 92 259 250 279 300 C314 380 354 398 445 400"
asset(
    "C-curve",
    BW,
    BH,
    f"""<svg class='abs' style='left:0;top:0' width='{BW}' height='{BH}' viewBox='0 0 {BW} {BH}'>
 <path d='M20 400 H446' stroke='#1B2A4A' stroke-width='2.5'/><path d='M20 400 V60' stroke='#1B2A4A' stroke-width='2.5'/>
 {''.join(f"<path d='M20 {y} H446' stroke='#E3E6EB' stroke-width='1'/>" for y in (130, 200, 270, 340))}</svg>
{tag(TAG, 'br')}""",
    seed=222,
    overlays={
        "": (
            0,
            0,
            BW,
            BH,
            f"""<svg class='abs' style='left:0;top:0' width='{BW}' height='{BH}' viewBox='0 0 {BW} {BH}'>
 <path d='{CURVE}' fill='rgba(27,42,74,.07)' stroke='#1B2A4A' stroke-width='4' stroke-linecap='round'/>
 <circle cx='232' cy='92' r='7' fill='#D97757'/></svg>
<div class='abs' style='left:162px;top:30px;width:140px;text-align:center;font:800 19px Inter;color:var(--coralD)'>most common</div>
""",
        )
    },
)
# ================================================================ D 站：门、杯子、椅子、三条规矩、反例

DW, DH = box(536.6, 352.0)
asset(
    "D-door",
    DW,
    DH,
    f"""<svg class='abs' style='left:60px;top:8px' width='200' height='260' viewBox='0 0 200 260'>
 <rect x='10' y='4' width='180' height='252' fill='#E8DCC6' stroke='#1B2A4A' stroke-width='3'/>
 <rect x='26' y='18' width='148' height='238' fill='#C49A60' stroke='#1B2A4A' stroke-width='3'/>
 <rect x='40' y='34' width='120' height='80' fill='none' stroke='#8E6B3D' stroke-width='2'/><rect x='40' y='130' width='120' height='100' fill='none' stroke='#8E6B3D' stroke-width='2'/>
 <rect x='134' y='92' width='12' height='92' rx='6' fill='#D9DEE6' stroke='#1B2A4A' stroke-width='3'/>
 <rect x='60' y='74' width='60' height='24' rx='3' fill='#fff' stroke='#1B2A4A' stroke-width='2'/>
 <text x='90' y='91' text-anchor='middle' font-family='Inter' font-weight='800' font-size='13' fill='#1B2A4A'>PUSH</text></svg>
<div class='abs' style='left:286px;top:40px;width:170px'>
 <div class='row' style='gap:8px'>{icon('x', 26, '#D9443A')}<span class='hand' style='font-size:24px;color:#B0543A'>pull</span></div>
 <div class='row' style='gap:8px;margin-top:14px'>{icon('check', 26, '#2F8F5B')}<span class='hand' style='font-size:24px;color:#1B2A4A'>push</span></div>
 <div class='hand' style='font-size:17px;line-height:1.2;color:var(--grey);margin-top:26px'>Everyone pulls first, then pushes</div></div>
{tag(TAG, 'br')}""",
    edge_style="scissor",
    seed=223,
)

OW, OH = box(252.2, 184.9)
asset(
    "D-mug",
    OW,
    OH,
    """<svg class='abs' style='left:14px;top:12px' width='100' height='90' viewBox='0 0 100 90'>
 <path d='M8 14 H68 V66 C68 78 58 84 46 84 H30 C18 84 8 78 8 66 Z' fill='#fff' stroke='#1B2A4A' stroke-width='3'/>
 <path d='M68 26 C92 24 94 60 68 62' fill='none' stroke='#D97757' stroke-width='7' stroke-linecap='round'/>
 <path d='M24 6 C20 0 30 -2 26 -8 M44 6 C40 0 50 -2 46 -8' fill='none' stroke='#9CA3AF' stroke-width='2' transform='translate(0 8)'/></svg>
<div class='abs hand' style='left:110px;top:30px;width:70px;font-size:22px;line-height:1;color:#B0543A'>hold here</div>""",
    edge_style="scissor",
    seed=224,
)
asset(
    "D-chair",
    OW,
    OH,
    """<svg class='abs' style='left:20px;top:8px' width='90' height='98' viewBox='0 0 90 98'>
 <path d='M14 4 V56' stroke='#1B2A4A' stroke-width='5' stroke-linecap='round'/><path d='M14 8 H50' stroke='#1B2A4A' stroke-width='5' stroke-linecap='round'/>
 <path d='M10 56 H72' stroke='#D97757' stroke-width='9' stroke-linecap='round'/>
 <path d='M16 60 L12 94 M66 60 L70 94' stroke='#1B2A4A' stroke-width='5' stroke-linecap='round'/></svg>
<div class='abs hand' style='left:118px;top:34px;font-size:28px;color:#B0543A'>sit</div>""",
    edge_style="scissor",
    seed=225,
)

RW, RH = box(502.4, 234.7)
RULE_CSS = """
.rl{position:absolute;left:14px;top:12px;font:800 19px Inter;color:var(--navy);white-space:nowrap}
.rl em{font-style:normal;color:var(--coral)}
.ui{position:absolute;left:14px;right:14px;top:50px;bottom:14px;border:1px solid #DDE1E6;border-radius:10px;background:#fff}
"""


def rule_label(a, b):
    return f"<div class='rl'>{a} <em>→</em> {b}</div>"


BTN = "position:absolute;left:30px;top:30px;width:150px;height:44px;border-radius:10px;font:700 16px/44px Inter;text-align:center;color:#fff"
asset(
    "D-rule1",
    RW,
    RH,
    {
        "": f"{rule_label('looks clickable', 'clicks')}<div class='ui'><div style='{BTN};background:#2F5BD3;box-shadow:0 3px 0 #1E3F99'>Get started</div>{cursor(150, 52)}</div>{tag(TAG, 'br')}",
        "pressed": f"""{rule_label('looks clickable', 'clicks')}<div class='ui'><div style='{BTN};background:#1E3F99;top:33px;box-shadow:none'>Get started</div>
<div class='abs' style='left:136px;top:42px;width:34px;height:34px;border-radius:50%;border:3px solid rgba(47,91,211,.45)'></div>{cursor(150, 54)}
<div class='abs row' style='left:220px;top:38px;gap:8px'>{icon('check', 26, '#2F8F5B')}<div class='bar' style='width:120px;height:10px;margin:0;background:#CFE8DA'></div></div></div>{tag(TAG, 'br')}""",
    },
    seed=226,
    css=RULE_CSS,
)
asset(
    "D-rule2",
    RW,
    RH,
    f"""{rule_label('looks live', 'is live')}<div class='ui'>
<div class='abs row' style='left:26px;top:34px;gap:12px;border:1px solid #CFE8DA;background:#F1FAF4;border-radius:999px;padding:10px 18px'>
 <span style='width:14px;height:14px;border-radius:50%;background:#2FB45A;box-shadow:0 0 0 5px rgba(47,180,90,.2)'></span>
 <span style='font:700 18px Inter;color:#1F5136'>Server OK · 119 ms</span></div></div>{tag(TAG, 'br')}""",
    seed=227,
    css=RULE_CSS,
)
asset(
    "D-rule3",
    RW,
    RH,
    f"""{rule_label('looks typeable', 'types')}<div class='ui'>
<div class='abs' style='left:26px;top:30px;width:340px;height:48px;border:2px solid #2F5BD3;border-radius:8px;box-shadow:0 0 0 4px rgba(47,91,211,.15)'></div></div>{tag(TAG, 'br')}""",
    seed=228,
    css=RULE_CSS,
    overlays={"caret": (46, 90, 4, 30, "<div style='width:3px;height:30px;background:#1B2A4A'></div>")},
)

AW, AH = box(554.2, 234.7)
PILL_PAGE = """<div class='abs' style='left:14px;top:14px;right:14px;bottom:14px;border-radius:10px;background:linear-gradient(180deg,#0B1022,#151B3E)'>
<div class='abs' style='left:24px;top:16px;font:700 17px/1 Inter;letter-spacing:.1em;color:#D7CCFF;border:1px solid rgba(167,139,250,.7);background:rgba(139,92,246,.22);border-radius:999px;padding:9px 18px'>NEW</div>
<div class='abs' style='left:24px;top:60px;width:260px;height:18px;border-radius:5px;background:rgba(255,255,255,.88)'></div>
<div class='abs' style='left:24px;top:86px;width:200px;height:18px;border-radius:5px;background:rgba(255,255,255,.88)'></div>
<div class='abs' style='left:24px;top:116px;width:230px;height:7px;border-radius:4px;background:rgba(255,255,255,.25)'></div></div>"""
asset(
    "D-pill",
    AW,
    AH,
    {
        "": f"{PILL_PAGE}{cursor(88, 54)}{tag(TAG, 'br', dark=True, extra='right:22px;bottom:22px')}",
        "clicked": f"""{PILL_PAGE}<div class='abs' style='left:50px;top:20px;width:56px;height:56px;border-radius:50%;border:3px solid rgba(255,255,255,.55)'></div>{cursor(88, 54)}
<div class='abs hand' style='left:318px;top:40px;width:130px;font-size:26px;line-height:1.05;color:#FFB59B'>Nothing happens.</div>{tag(TAG, 'br', dark=True, extra='right:22px;bottom:22px')}""",
    },
    seed=229,
)
DOT_X, DOT_Y = 270, 34  # 圆点中心（内容坐标）
asset(
    "D-dot",
    AW,
    AH,
    f"""<div class='abs' style='left:14px;top:14px;width:280px;bottom:14px;border:1px solid #DDE1E6;border-radius:10px;background:#fff'>
 <div class='abs' style='left:18px;top:16px'>{bars([120], '#C8CDD5', 12, 0)}{bars([220, 180, 200], 'var(--bar)', 8, 12)}</div></div>
<div class='abs' style='left:{DOT_X - 7}px;top:{DOT_Y - 7}px;width:14px;height:14px;border-radius:50%;background:#9ED9B0'></div>
<svg class='abs' style='left:0;top:0' width='{AW}' height='{AH}'><path d='M{DOT_X + 10} {DOT_Y + 4} C{DOT_X + 50} {DOT_Y + 6} {DOT_X + 70} 50 {DOT_X + 92} 58' fill='none' stroke='#B0543A' stroke-width='2.2' stroke-dasharray='6 5'/></svg>
<div class='abs' style='left:{DOT_X + 96}px;top:30px;width:100px;height:62px;border:2px dashed #B0543A;border-radius:8px'></div>
<div class='abs hand' style='left:{DOT_X + 70}px;top:100px;width:150px;text-align:center;font-size:24px;line-height:1.05;color:#B0543A'>Nothing.</div>
{tag(TAG, 'bl', extra='left:24px;bottom:22px')}""",
    seed=230,
    overlays={"dot": (DOT_X - 14, DOT_Y - 14, 28, 28, "<div style='position:absolute;left:5px;top:5px;width:18px;height:18px;border-radius:50%;background:#22C55E;box-shadow:0 0 0 4px rgba(34,197,94,.3),0 0 12px #22C55E'></div>")},
)
asset(
    "D-card",
    AW,
    AH,
    f"""<div class='abs' style='left:14px;top:14px;right:14px;bottom:14px;border:1px solid #DDE1E6;border-radius:10px;background:#fff;overflow:hidden'>
 <div class='abs' style='left:0;top:0;width:150px;bottom:0;background:#F3F5F8;display:flex;align-items:center;justify-content:center'>
  <div style='width:16px;height:16px;border-radius:50%;background:#22C55E;box-shadow:0 0 0 9px rgba(34,197,94,.18),0 0 0 19px rgba(34,197,94,.08)'></div></div>
 <div class='abs' style='left:170px;top:22px;right:16px'><div style='font:800 22px/1.1 Inter;color:var(--ink)'>Pulsing status dot</div>
  {bars([250, 200], 'var(--bar)', 8, 11)}
  <div style='font:600 13px Inter;color:var(--grey);margin-top:16px'>Source: Impeccable</div></div></div>
{tag(TAG, 'br', extra='right:22px;bottom:22px')}""",
    seed=231,
)
LOG_W, LOG_H = 430, 52
asset(
    "D-r51-log",
    LOG_W,
    LOG_H,
    f"""<div style='position:absolute;inset:0;background:#15171C'></div>
<div class='abs' style='left:12px;top:9px;font:500 9.5px Menlo,monospace;color:#7D8592'>agent log</div>
<div class='abs' style='left:12px;top:24px;font:600 14.5px Menlo,monospace;color:#F2C7B6'><span style='color:#7D8592'>›</span> eyebrow/kicker is absolutely forbidden</div>
{tag(TAG, 'tr', dark=True, extra='font-size:9px;padding:2px 5px;top:6px')}""",
    seed=232,
)
# ================================================================ E 站：报纸头版、三张等大卡片

NW, NH = box(648.0, 480.0)
asset(
    "E-news",
    NW,
    NH,
    f"""<div style='position:absolute;inset:0;background:#F4F1E8'></div>
<div class='abs' style='left:18px;right:18px;top:12px;text-align:center;font:400 30px/1 Slab;color:#1A1A1A'>DAILY NEWS</div>
<div class='abs' style='left:18px;right:18px;top:50px;border-top:3px double #1A1A1A;border-bottom:1px solid #1A1A1A;height:14px'></div>
<div class='abs' style='left:18px;right:18px;top:74px;font:800 46px/1.0 Georgia,serif;letter-spacing:-.01em;color:#111'>Typhoon makes landfall tomorrow</div>
<svg class='abs' style='left:18px;top:178px' width='300' height='190' viewBox='0 0 300 190'><rect width='300' height='190' fill='#D9D5CA'/>
 <path d='M150 95 m-60 0 a60 60 0 1 1 60 60 M150 95 m-36 0 a36 36 0 1 1 36 36 M150 95 m-14 0 a14 14 0 1 1 14 14' fill='none' stroke='#6E6A60' stroke-width='5' stroke-linecap='round'/></svg>
<div class='abs' style='left:334px;top:182px;width:240px'>{bars([230, 240, 200, 236, 220, 160], '#B9B4A8', 7, 9)}
 <div style='font:700 14px Georgia,serif;margin-top:16px;width:120px;height:12px;background:#8D877A;border-radius:2px'></div>{bars([236, 220, 230, 140], '#B9B4A8', 7, 9)}</div>
<div class='abs' style='left:18px;top:374px;width:300px'>{bars([290], '#B9B4A8', 7, 4)}</div>
{tag(TAG, 'br')}""",
    seed=233,
)

KW, KH = box(191.1, 453.3)
FEATURES = [("E-card1", "bolt", "Lightning Fast"), ("E-card2", "shield", "Enterprise Secure"), ("E-card3", "layers", "Built to Scale")]
for k, (pid, ic, title) in enumerate(FEATURES):
    asset(
        pid,
        KW,
        KH,
        f"""<div class='abs' style='left:4px;top:12px;right:4px;bottom:30px;border:1px solid #E1E4EA;border-radius:14px;background:#fff;padding:18px 10px'>
 <div style='width:42px;height:42px;border-radius:11px;background:linear-gradient(135deg,#6366F1,#06B6D4);display:flex;align-items:center;justify-content:center'>{icon(ic, 22, '#fff')}</div>
 <div style='font:800 16px/1.15 Inter;color:var(--ink);margin-top:22px'>{title}</div>{bars([80, 72, 84, 76, 60, 82, 70, 50], 'var(--bar)', 7, 11)}
 <div style='position:absolute;left:10px;right:10px;bottom:18px;height:34px;border-radius:9px;border:1.5px solid #C7CCF5'></div></div>
<div class='tag bl' style='font-size:9px;padding:2px 5px;left:10px;bottom:6px'>Illustration</div>""",
        seed=234 + k,
    )
# ================================================================ F 站：耳机产品页、Lumina、删掉以后

HW, HH = box(691.2, 445.4)


def headphone_page(stage):
    banner = stage >= 1
    timer = stage >= 2
    pct = {0: 100, 1: 40, 2: 32}[stage]
    fill = 2.3 * pct
    top = 40 if banner else 14
    return f"""<div class='abs' style='left:12px;top:12px;width:470px;bottom:12px;border:1px solid #DDE1E6;border-radius:8px;background:#fff;overflow:hidden'>
 {"<div class='abs' style='left:0;right:0;top:0;height:28px;background:#E11D48;color:#fff;font:800 13px/28px Inter;white-space:nowrap;letter-spacing:.04em'>&nbsp;&nbsp;Limited-time offer &nbsp;&nbsp;★&nbsp;&nbsp; Limited-time offer &nbsp;&nbsp;★&nbsp;&nbsp; Limited-time offer</div>" if banner else ""}
 <div class='abs' style='left:16px;top:{top}px'>{bars([60], '#C8CDD5', 9, 0)}</div>
 <svg class='abs' style='left:24px;top:{top + 34}px' width='190' height='190' viewBox='0 0 190 190'><rect width='190' height='190' rx='12' fill='#F1F3F6'/>
  <path d='M45 110 V90 a50 50 0 0 1 100 0 V110' fill='none' stroke='#1B2A4A' stroke-width='9' stroke-linecap='round'/>
  <rect x='32' y='100' width='30' height='52' rx='12' fill='#1B2A4A'/><rect x='128' y='100' width='30' height='52' rx='12' fill='#1B2A4A'/></svg>
 <div class='abs' style='left:232px;top:{top + 40}px'>{bars([190], '#AEB4BE', 14, 0)}{bars([150, 170, 120], 'var(--bar)', 8, 12)}
  <div style='width:130px;height:38px;border-radius:8px;background:var(--navy);margin-top:22px'></div>
  {"<div style='margin-top:14px;display:inline-block;font:800 22px Menlo,monospace;color:#E11D48;border:2px solid #E11D48;border-radius:6px;padding:2px 10px'>02:58</div>" if timer else ""}</div></div>
<div class='abs' style='left:500px;top:24px;width:100px;text-align:center'>
 <div style='font:700 14px Inter;color:var(--ink)'>attention</div>
 <div style='margin:10px auto 0;width:46px;height:236px;border:2px solid var(--navy);border-radius:8px;position:relative;background:#fff'>
  <div style='position:absolute;left:3px;right:3px;bottom:3px;height:{fill - 6 if fill > 6 else fill}px;border-radius:5px;background:{'#2F8F5B' if pct == 100 else '#D97757'}'></div></div>
 <div style='font:800 26px Inter;color:{'#2F8F5B' if pct == 100 else 'var(--coralD)'};margin-top:10px'>{pct}%</div></div>
{tag(TAG, 'bl', extra='left:22px;bottom:20px')}"""


asset("F-head", HW, HH, {"": headphone_page(0), "banner": headphone_page(1), "timer": headphone_page(2)}, seed=237)

LW, LH = box(752.3, 430.2)


def lumina(before):
    if before:
        bg = "background:linear-gradient(135deg,#FDE2F3,#E0E7FF 50%,#CFFAFE)"
        feat_colors = ["#F97316", "#22C55E", "#A855F7"]
        border = "border:3px double #A78BFA"
    else:
        bg = "background:#FFFFFF"
        feat_colors = ["#1B2A4A"] * 3
        border = "border:1px solid #E3E6EB"
    callout = lambda n, x, y: f"<div class='abs' style='left:{x}px;top:{y}px;width:26px;height:26px;border-radius:50%;background:#D97757;color:#fff;font:800 14px/26px Inter;text-align:center;box-shadow:0 2px 0 #B0543A'>{n}</div>" if before else ""
    feats = "".join(
        f"<div style='width:180px;height:84px;border-radius:10px;{border};background:#fff;padding:12px 14px'><div style='width:28px;height:28px;border-radius:8px;background:{c}'></div>{bars([120, 90], 'var(--bar)', 7, 10)}</div>"
        for c in feat_colors
    )
    tiny = "<div class='abs' style='left:30px;top:322px;font:400 8.5px Inter;color:#A0A6B1'>" + ("&nbsp;" * 2).join(["▪▪▪▪▪▪ ▪▪▪▪ ▪▪▪▪▪▪▪"] * 4) + "</div>" if before else ""
    return f"""<div style='position:absolute;inset:0;{bg}'></div>
<div class='abs row' style='left:24px;top:16px;gap:8px'><div style='width:20px;height:20px;border-radius:6px;background:{'linear-gradient(135deg,#8B5CF6,#EC4899)' if before else '#1B2A4A'}'></div><div style='font:800 17px Inter;color:#1B2A4A'>Lumina</div></div>
{"<div class='abs' style='left:24px;top:56px;font:700 10.5px/1 Inter;letter-spacing:.08em;color:#7C3AED;border:1px solid #C4B5FD;background:rgba(255,255,255,.7);border-radius:999px;padding:6px 12px'>✦ NEW</div>" if before else ""}
<div class='abs' style='left:24px;top:80px;width:520px;font:800 33px/1.1 Inter;color:#1B2A4A;letter-spacing:-.015em'>Build the future of work with AI</div>
<div class='abs' style='left:24px;top:124px'>{bars([400, 330], '#B8BEC9' if before else '#C9CED6', 8, 8)}</div>
<div class='abs row' style='left:24px;top:160px;gap:10px'><div style='width:130px;height:38px;border-radius:9px;background:#1B2A4A;color:#fff;font:700 14px/38px Inter;text-align:center'>Get started</div>
 <div style='width:118px;height:38px;border-radius:9px;border:1.5px solid #1B2A4A;color:#1B2A4A;font:700 14px/36px Inter;text-align:center'>Learn more</div></div>
<div class='abs row' style='left:24px;top:218px;gap:14px'>{feats}</div>
{tiny}
{callout(1, 6, 46)}{callout(2, 34, 206)}{callout(3, 640, 50)}{callout(4, 400, 206)}{callout(5, 2, 312)}
{tag(TAG, 'br')}"""


asset("F-lumina", LW, LH, {"": lumina(True), "after": lumina(False)}, seed=238)

FDW, FDH = box(752.3, 252.0)
DEL_ITEMS = ["headline", "subtitle", "buttons", "three features"]


def del_list(n, done):
    items = "".join(
        f"<div class='row' style='gap:10px'><div style='width:30px;height:30px;border-radius:6px;border:2.5px solid var(--navy);display:flex;align-items:center;justify-content:center;background:{'#E7F4EC' if k < n else '#fff'}'>{icon('check', 24, '#2F8F5B') if k < n else ''}</div>"
        f"<span style='font:700 21px Inter;color:var(--ink)'>{t} {'<span style=\"color:#2F8F5B\">✓</span>' if k < n else ''}</span></div>"
        for k, t in enumerate(DEL_ITEMS)
    )
    tail = "<div class='abs' style='left:24px;top:132px;font:800 30px Inter;color:var(--navy)'>— nothing lost</div>" if done else ""
    return f"<div class='abs' style='left:24px;top:20px;display:grid;grid-template-columns:repeat(2,300px);gap:16px 20px'>{items}</div>{tail}"


asset("F-del", FDW, FDH, {f"s{n}": del_list(n, False) for n in range(5)} | {"done": del_list(4, True)}, seed=239)
# ================================================================ G 站：药袋、薯片袋、MediAI

BAGW, BAGH = box(345.6, 445.4)
asset(
    "G-med",
    BAGW,
    BAGH,
    """<svg class='abs' style='left:0;top:0' width='274' height='374' viewBox='0 0 274 374'>
 <path d='M24 30 L250 30 L244 360 L30 360 Z' fill='#FFFFFF' stroke='#9AA3AF' stroke-width='2'/>
 <path d='M24 30 L44 12 L230 12 L250 30' fill='#F3F4F6' stroke='#9AA3AF' stroke-width='2'/>
 <rect x='117' y='48' width='40' height='40' rx='4' fill='#2F8F5B'/><rect x='131' y='54' width='12' height='28' fill='#fff'/><rect x='123' y='62' width='28' height='12' fill='#fff'/></svg>
<div class='abs' style='left:40px;top:108px;width:196px;font:800 33px/1.12 Inter;color:#111'>3 times<br>a day</div>
<div class='abs' style='left:40px;top:196px;width:196px;font:700 25px/1.2 Inter;color:#111'>after meals</div>
<div class='abs' style='left:40px;top:240px;width:196px;font:700 25px/1.2 Inter;color:#111'>1 tablet</div>
<div class='abs' style='left:40px;top:300px'><div class='bar' style='width:150px;height:6px;background:#D1D5DB'></div><div class='bar' style='width:110px;height:6px;background:#D1D5DB'></div></div>""",
    edge_style="scissor",
    seed=240,
)
asset(
    "G-chip",
    BAGW,
    BAGH,
    """<svg class='abs' style='left:0;top:0' width='274' height='374' viewBox='0 0 274 374'>
 <path d='M30 26 L44 34 L58 24 L72 34 L86 24 L100 34 L114 24 L128 34 L142 24 L156 34 L170 24 L184 34 L198 24 L212 34 L226 24 L244 30 L236 190 L246 344 L230 352 L216 344 L202 352 L188 344 L174 352 L160 344 L146 352 L132 344 L118 352 L104 344 L90 352 L76 344 L62 352 L48 344 L30 348 L40 190 Z' fill='#E11D48' stroke='#9F1239' stroke-width='3'/>
 <path d='M137 120 l16 30 34-6-22 26 18 30-32-12-14 32-14-32-32 12 18-30-22-26 34 6z' fill='#FACC15' stroke='#B45309' stroke-width='2'/>
 <ellipse cx='137' cy='292' rx='96' ry='30' fill='#FDE68A' stroke='#B45309' stroke-width='2'/></svg>
<div class='abs' style='left:44px;top:56px;width:190px;text-align:center;font:400 34px/1 Archivo;color:#FFF7D6;text-shadow:3px 3px 0 #9F1239;transform:rotate(-6deg)'>NEW FLAVOR!</div>
<div class='abs' style='left:37px;top:282px;width:200px;text-align:center;font:400 19px/1 Archivo;color:#7C2D12;white-space:nowrap;transform:rotate(-3deg)'>Extra crunchy</div>""",
    edge_style="scissor",
    seed=241,
)

MAW, MAH = box(721.1, 490.0)
asset(
    "G-medai",
    MAW,
    MAH,
    f"""<div style='position:absolute;inset:0;background:linear-gradient(160deg,#E8F1FF,#F4F8FF 55%,#DCE9FF)'></div>
<div class='abs row' style='left:22px;top:16px;gap:8px;right:22px'><div style='width:22px;height:22px;border-radius:6px;background:#1D6FF2'></div>
 <div style='font:800 19px Inter;color:#0B3D91'>MediAI</div><div style='flex:1'></div>{''.join(f"<div class='bar' style='width:{w}px;height:7px;margin:0 0 0 20px;background:#9DB9E6'></div>" for w in (52, 46, 56))}
 <div style='margin-left:20px;width:86px;height:30px;border-radius:15px;background:#1D6FF2'></div></div>
<div class='abs' style='left:22px;top:66px;right:22px;height:52px;border-radius:12px;background:linear-gradient(90deg,#1D6FF2,#22D3EE);display:flex;align-items:center;justify-content:center;font:800 28px Inter;color:#fff;letter-spacing:-.01em;box-shadow:0 8px 24px rgba(29,111,242,.35)'>99% AI accuracy</div>
<div class='abs' style='left:22px;top:146px'>{bars([280], '#9DB9E6', 18, 0)}{bars([240], '#9DB9E6', 18, 10)}{bars([300, 260, 280], '#C3D5F2', 8, 14)}
 <div class='row' style='gap:10px;margin-top:22px'><div style='width:130px;height:40px;border-radius:20px;background:#1D6FF2'></div><div style='width:110px;height:40px;border-radius:20px;border:2px solid #1D6FF2'></div></div></div>
<svg class='abs' style='left:420px;top:128px' width='240' height='270' viewBox='0 0 240 270'>
 <ellipse cx='120' cy='250' rx='90' ry='14' fill='none' stroke='#1D6FF2' stroke-width='2' stroke-dasharray='5 5'/>
 <g fill='none' stroke='#1D6FF2' stroke-width='2.4'><circle cx='120' cy='40' r='22'/><path d='M120 62 V160 M120 80 L78 128 M120 80 L162 128 M120 160 L94 238 M120 160 L146 238'/>
 <ellipse cx='120' cy='110' rx='30' ry='50' stroke-dasharray='4 4'/><ellipse cx='120' cy='110' rx='10' ry='50' stroke-dasharray='4 4'/></g>
 <path d='M196 70 a80 80 0 0 1 0 90' fill='none' stroke='#22D3EE' stroke-width='3'/><path d='M190 158 l8 4 2-9' fill='none' stroke='#22D3EE' stroke-width='3'/></svg>
<div class='tag br' style='color:#9A3412;border-color:#FDBA74;background:#FFF7ED'>hypothetical</div>""",
    seed=242,
)

NEW, NEH = box(721.1, 191.8)
asset(
    "G-need",
    NEW,
    NEH,
    f"""<div style='position:absolute;inset:0;background:#FFFFFF'></div>
<div class='abs' style='left:20px;top:12px;font:800 18px Inter;color:var(--ink)'>help, fast:</div>
<div class='abs row' style='left:20px;top:42px;gap:14px'>
 <div class='row' style='gap:12px;width:300px;height:58px;border-radius:12px;background:#C62828;color:#fff;padding:0 18px;font:800 19px Inter'>{icon('phone', 26, '#fff')}the emergency number</div>
 <div class='row' style='gap:12px;width:276px;height:58px;border-radius:12px;border:2px solid var(--navy);color:var(--navy);padding:0 18px;font:800 19px Inter'>{icon('pin', 26, '#1B2A4A')}the nearest doctor</div></div>
{tag(TAG, 'tr', extra='top:8px')}""",
    seed=243,
)
# ================================================================ I 站：安装、访谈、文件、决策页、禁令、检查

I_CSS = """
.term{position:absolute;inset:0;background:#15171C;color:#D7DAE0}
.term .hd{height:24px;background:#20232A;display:flex;align-items:center;padding:0 10px;gap:6px;border-bottom:1px solid #2E323A}
.term .hd span{width:8px;height:8px;border-radius:50%;background:#3E434D}
.term .hd b{font:600 10.5px Menlo,monospace;color:#8B93A1;margin-left:8px}
.msg{font:500 15px/1.4 Menlo,monospace}
.you{color:#9CC4FF}.agent{color:#E6E8EB}
.ed{position:absolute;inset:0;background:#FFFFFF}
.ed .tab{height:30px;background:#F1F3F6;border-bottom:1px solid #DDE1E6;display:flex;align-items:flex-end;padding-left:10px}
.ed .tab b{background:#fff;border:1px solid #DDE1E6;border-bottom:none;border-radius:6px 6px 0 0;padding:6px 14px;font:700 13px Menlo,monospace;color:var(--navy)}
.ed .ln{font:500 15.5px/1.5 Menlo,monospace;color:var(--ink)}
.ed .ln b{color:var(--navy)}
"""

IGW, IGH = box(574.1, 242.6)
asset(
    "I-gh",
    IGW,
    IGH,
    f"""<div style='position:absolute;inset:0;background:#FFFFFF'></div>
<div class='abs row' style='left:18px;top:16px;gap:12px'><div style='width:38px;height:38px;border-radius:9px;background:var(--navy);display:flex;align-items:center;justify-content:center'>
 {svg(22, 22, "<path d='M4 6 h16 v12 h-16z M8 10 l3 2-3 2 M13 15 h3' fill='none' stroke='#fff' stroke-width='2'/>", '0 0 24 24')}</div>
 <div style='font:700 20px Menlo,monospace;color:var(--navy)'>github.com/pbakaus/impeccable</div></div>
<div class='abs' style='left:18px;top:68px;font:700 19px Inter;color:var(--ink)'>front-end design skill</div>
<div class='abs' style='left:18px;top:98px'>{bars([400, 360, 300], 'var(--bar)', 8, 9)}</div>
{tag(TAG, 'br')}""",
    seed=244,
    css=I_CSS,
)

INW, INH = box(574.1, 216.1)


def install(done):
    reply = "<div class='msg agent' style='margin-top:10px'><span style='color:#3FB950'>✓</span> skill installed: impeccable</div>" if done else "<div class='msg' style='margin-top:10px;color:#6B7280'>▍</div>"
    return f"""<div class='term'><div class='hd'><span></span><span></span><span></span><b>agent</b></div>
<div class='abs' style='left:14px;top:34px;right:14px'><div class='msg you'>› github.com/pbakaus/impeccable<br>&nbsp;&nbsp;install the skill</div>{reply}</div>
{tag(TAG, 'br', dark=True)}</div>"""


asset("I-install", INW, INH, {"": install(False), "done": install(True)}, seed=245, css=I_CSS)

TRW, TRH = 1755, 72
TRACK = ["1 Confirm product facts", "2 Choose a visual direction", "3 Build"]


def track(active):
    chips = []
    for k, t in enumerate(TRACK):
        on = k == active
        st = "background:var(--navy);color:#fff;border-color:var(--navy)" if on else "background:#fff;color:var(--navy);border-color:#9AA6BC"
        chips.append(f"<div style='flex:1;height:52px;border:2.5px solid;border-radius:26px;{st};font:800 24px/48px Inter;text-align:center'>{t}</div>")
    arrow = "<div style='width:60px;text-align:center;font:800 30px Inter;color:var(--coral)'>→</div>"
    return f"<div style='position:absolute;inset:0;background:var(--paper)'></div><div class='abs row' style='left:14px;right:14px;top:10px'>{arrow.join(chips)}</div>"


asset("I-track", TRW, TRH, {"s1": track(0), "s2": track(1), "s3": track(2)}, seed=246)

IDW, IDH = box(574.1, 242.6)


def dialog(asked):
    reply = "<div class='msg agent' style='margin-top:12px;color:#F2C7B6'>Four questions.</div>" if asked else ""
    return f"""<div class='term'><div class='hd'><span></span><span></span><span></span><b>agent</b></div>
<div class='abs' style='left:14px;top:32px;right:14px'><div class='msg you' style='font-weight:700'>› /impeccable</div>
<div class='msg you' style='font-size:13.5px;margin-top:4px'>&nbsp;&nbsp;Uptime monitor for solo engineers:<br>&nbsp;&nbsp;2 failed checks in a row → it calls your phone</div>{reply}</div>
{tag(TAG, 'br', dark=True)}</div>"""


asset("I-dialog", IDW, IDH, {"": dialog(False), "asked": dialog(True)}, seed=247, css=I_CSS)

QAW, QAH = box(574.1, 448.2)
QA = [
    ("What real material can the page use, so it doesn't make up data or customers?", "Sample data is fine if labeled"),
    ("What should happen when someone presses the main button?", "Collect email + URL on the page"),
    ("Besides checking every thirty seconds and calling after two failures, what else does it do?", "Just this one thing"),
    ("And however good it looks, what would make it feel wrong to you?", "No enterprise-SaaS look, but not bare either"),
]


def qa(n):
    rows = "".join(
        f"<div style='margin-top:{0 if k == 0 else 9}px'><div style='font:500 14px/1.32 Inter;color:#C9CED6'><b style='color:#8B93A1'>{k + 1}</b>&nbsp; {q}</div>"
        f"<div style='font:700 15px/1.3 Inter;color:#7EE2A8;margin-top:3px;padding-left:16px'>→ {a}</div></div>"
        for k, (q, a) in enumerate(QA[:n])
    )
    return f"""<div class='term'><div class='hd'><span></span><span></span><span></span><b>agent · interview</b></div>
<div class='abs' style='left:14px;top:34px;right:14px'>{rows}</div>{tag(TAG, 'br', dark=True)}</div>"""


asset("I-qs", QAW, QAH, {f"q{n}": qa(n) for n in range(1, 5)}, seed=248, css=I_CSS)

PRW, PRH = box(574.1, 493.2)
asset(
    "I-product",
    PRW,
    PRH,
    f"""<div class='ed'><div class='tab'><b>PRODUCT.md</b></div>
<div class='abs' style='left:18px;top:46px;right:18px'>
 <div class='ln'><b>Users:</b> Solo engineers maintaining side projects</div>
 <div style='margin:10px 0 14px'>{bars([300, 260], 'var(--bar)', 7, 8)}</div>
 <div class='ln'><b>Confirmed:</b> 30-second checks, two failures, phone call</div>
 <div style='margin:10px 0 14px'>{bars([280], 'var(--bar)', 7, 8)}</div>
 <div class='ln'><b>Explicitly NOT built:</b> quiet hours, SMS, status pages</div>
 <div style='margin-top:12px'>{bars([320, 240, 290, 200], 'var(--bar)', 7, 8)}</div></div>
{tag(TAG, 'br')}</div>""",
    seed=249,
    css=I_CSS,
)

AGW, AGH = box(574.1, 198.4)
asset(
    "I-agents",
    AGW,
    AGH,
    f"""<div class='ed'><div class='tab'><b>AGENTS.md</b></div>
<div class='abs' style='left:18px;top:40px'>{bars([260, 200], 'var(--bar)', 7, 8)}</div>
{tag(TAG, 'tr', extra='top:5px')}</div>""",
    seed=250,
    css=I_CSS,
    overlays={"": (18, 66, 466, 52, "<div style='font:600 15px/1.45 Menlo,monospace;color:#1B2A4A;background:#FFF4D6;border-left:3px solid #D97757;padding:2px 8px'>Before changing the front end, read PRODUCT.md.<br>Use the impeccable skill for design.</div>")},
)

DCW, DCH = box(574.1, 386.4)


def decision_card(title, main):
    hd = "border:2px solid #D97757" if main else "border:1px solid #DDE1E6"
    lab = "<div style='font:800 10px Inter;letter-spacing:.06em;color:#B0543A'>MAIN PROPOSAL</div>" if main else "<div style='font:700 10px Inter;letter-spacing:.06em;color:#8B93A1'>RIVAL</div>"
    secs = "".join(f"<div style='font:700 11px Inter;color:var(--navy);margin-top:9px'>{s}</div>{bars([118, 96], 'var(--bar)', 5, 5)}" for s in ("First viewport", "The case", "Risk"))
    return f"<div style='width:148px;height:226px;border-radius:8px;{hd};background:#fff;padding:10px'>{lab}<div style='font:800 13px/1.15 Inter;color:var(--ink);margin-top:4px;height:30px'>{title}</div>{secs}</div>"


asset(
    "I-decision",
    DCW,
    DCH,
    # 第 08 步返修：底色铺满的绝对定位层画在普通流的地址栏之上，把 127.0.0.1 盖住了；地址栏抬到底色之上
    f"""<div style='position:absolute;inset:0;background:#F6F7F9'></div><div style='position:relative;z-index:1'>{chrome_bar('127.0.0.1')}</div>
<div class='abs' style='left:16px;top:40px;font:800 16px Inter;color:var(--ink)'>Keep it, take an alternate, or re-roll.</div>
<div class='abs row' style='left:16px;top:70px;gap:13px;align-items:flex-start'>{decision_card('lighthouse log', True)}{decision_card('', False)}{decision_card('', False)}</div>
{tag(TAG, 'br')}""",
    seed=251,
)

CHW, CHH = box(574.1, 145.0)
asset(
    "I-choice",
    CHW,
    CHH,
    """<div class='abs row' style='left:12px;top:8px;gap:10px'>
 <div style='height:36px;padding:0 18px;border-radius:8px;background:var(--navy);color:#fff;font:700 15px/36px Inter'>Keep it</div>
 <div style='height:36px;padding:0 16px;border-radius:8px;border:2px solid var(--navy);color:var(--navy);font:700 15px/32px Inter'>take an alternate</div>
 <div style='height:36px;padding:0 16px;border-radius:8px;border:2px solid var(--navy);color:var(--navy);font:700 15px/32px Inter'>re-roll</div></div>
<div class='abs hand' style='left:14px;top:48px;font-size:18px;color:#B0543A'>A person makes the call.</div>""",
    seed=252,
)

COW, COH = box(574.1, 305.0)
asset(
    "I-console",
    COW,
    COH,
    f"""<div style='position:absolute;inset:0;background:#1E2026'></div>
<div class='abs' style='left:16px;top:14px;font:800 19px Inter;color:#ECEEF1'>Dark-First Developer Console</div>
<div class='abs row' style='left:16px;top:46px;gap:8px'>{''.join(f"<div style='font:600 12.5px Inter;color:#C9CED6;border:1px solid #3A3F4A;border-radius:4px;padding:4px 8px;white-space:nowrap'>{t}</div>" for t in ('graphite base', '1px hairline dividers', 'syntax colors only for status'))}</div>
<div class='abs' style='left:16px;top:84px;right:16px;border-top:1px solid #33373F'>{''.join(f"<div style='display:flex;align-items:center;gap:10px;border-bottom:1px solid #33373F;padding:8px 2px'><span style='width:8px;height:8px;border-radius:50%;background:{c}'></span><div style='width:{w}px;height:5px;border-radius:2px;background:#4A4F5A'></div><div style='flex:1'></div><div style='width:50px;height:5px;border-radius:2px;background:#3A3F4A'></div></div>" for c, w in (('#3FB950', 150), ('#3FB950', 120), ('#F85149', 170), ('#3FB950', 100)))}</div>
{tag(TAG, 'br', dark=True)}""",
    seed=253,
)

CFW, CFH = box(574.1, 368.0)
BANS = ["no card soup", "no gradient text", "no decorative eyebrow labels"]


def craft(n):
    lines = "".join(f"<div class='row' style='gap:10px;margin-top:12px'>{icon('ban', 24, '#D9443A')}<span style='font:700 19px Menlo,monospace;color:var(--ink)'>{b}</span></div>" for b in BANS[:n])
    return f"""<div class='ed'><div class='tab'><b>craft-floor.md</b></div>
<div class='abs' style='left:18px;top:42px'>{bars([180], '#C8CDD5', 9, 0)}{lines}</div>
<div class='abs' style='left:18px;top:226px'>{bars([300, 260, 280], 'var(--bar)', 7, 9)}</div>{tag(TAG, 'br')}</div>"""


asset("I-craft", CFW, CFH, {f"s{n}": craft(n) for n in range(4)}, seed=254, css=I_CSS)

FCW, FCH = box(574.1, 145.0)
asset(
    "I-f50",
    FCW,
    FCH,
    f"""<div style='position:absolute;inset:0;background:#FFF6F1;border:2px solid #D97757'></div>
<div class='abs row' style='left:14px;top:10px;gap:6px'>{''.join("<div style='width:44px;height:52px;border:1px solid #CDD2DA;border-radius:5px;background:#fff;padding:5px'><div style='width:12px;height:12px;border-radius:3px;background:linear-gradient(135deg,#6366F1,#06B6D4)'></div><div class='bar' style='width:28px;height:4px;margin-top:6px'></div><div class='bar' style='width:22px;height:4px;margin-top:4px'></div></div>" for _ in range(3))}
 <div style='margin-left:14px;font:800 22px Inter;color:var(--coralD)'>= card soup</div></div>""",
    seed=255,
)

DTW, DTH = box(574.1, 322.8)


def detect(scanned):
    items = "".join(f"<div class='msg' style='font-size:15px;color:#C9CED6;margin-top:4px'>&nbsp;&nbsp;◦ {t} <span style='color:#6B7280'>…</span></div>" for t in ("nested cards", "decorative labels", "gradients"))
    body = (
        f"<div class='msg' style='font-size:13.5px;color:#8B93A1;margin-top:12px'>against the ban list:</div>{items}"
        "<div class='abs' style='left:0;top:178px;font:500 12px Inter;color:#F2C7B6'>it never showed an actual report</div>"
        if scanned
        else ""
    )
    return f"""<div class='term'><div class='hd'><span></span><span></span><span></span><b>terminal</b></div>
<div class='abs' style='left:14px;top:34px;right:14px'><div style='height:22px'></div>{body}</div>{tag(TAG, 'br', dark=True)}</div>"""


asset(
    "I-detect",
    DTW,
    DTH,
    {"": detect(False), "scan": detect(True)},
    seed=256,
    css=I_CSS,
    overlays={"": (14, 34, 420, 24, "<div style='font:600 16px/1.4 Menlo,monospace;color:#E6E8EB'><span style='color:#3FB950'>$</span> impeccable detect index.html</div>")},
)
# ================================================================ J 站：七个现实系统、火警、骰子、灯塔

SVW, SVH = box(721.1, 296.0)
SEVEN = ["hospital night-shift chart", "telephone switchboard", "fire alarm panel", "lighthouse keeper's log", "seismograph drum", "broadcast tally light", "hotel wake-up note"]


def seven(hi):
    rows = "".join(
        f"<div style='display:flex;gap:10px;align-items:center;height:34px;padding:0 10px;border-radius:6px;{'background:#5A2A1E;outline:2px solid #F2A285' if k == hi else ''}'>"
        f"<span style='font:700 14px Menlo,monospace;color:#8B93A1;width:18px'>{k + 1}</span><span style='font:600 16px Inter;color:#E6E8EB'>{t}</span></div>"
        for k, t in enumerate(SEVEN)
    )
    return f"""<div class='term'><div class='hd'><span></span><span></span><span></span><b>agent · real-world systems</b></div>
<div class='abs' style='left:12px;top:34px;right:12px;display:grid;grid-template-columns:1fr 1fr;grid-auto-flow:column;grid-template-rows:repeat(4,38px);column-gap:12px'>{rows}</div>
{tag(TAG, 'br', dark=True)}</div>"""


asset("J-seven", SVW, SVH, {"": seven(-1), "fire": seven(2)}, seed=257, css=I_CSS)

FRW, FRH = box(721.1, 177.3)


def fire(ring):
    lamps = "".join(f"<div style='width:16px;height:16px;border-radius:50%;background:{'#EF4444' if ring and k in (2, 5) else '#4B5563'};{'box-shadow:0 0 10px #EF4444' if ring and k in (2, 5) else ''}'></div>" for k in range(8))
    waves = "<path d='M104 30 a28 28 0 0 1 0 44 M114 22 a40 40 0 0 1 0 60' fill='none' stroke='#EF4444' stroke-width='3' stroke-linecap='round'/>" if ring else ""
    return f"""<div class='abs' style='left:14px;top:10px;width:150px;height:84px;border-radius:8px;background:#2A2D33;border:3px solid #9CA3AF;padding:10px;display:grid;grid-template-columns:repeat(4,16px);gap:10px 18px'>{lamps}</div>
<svg class='abs' style='left:170px;top:0' width='130' height='104' viewBox='0 0 130 104'><circle cx='60' cy='52' r='30' fill='{'#EF4444' if ring else '#B91C1C'}' stroke='#7F1D1D' stroke-width='3'/><circle cx='60' cy='52' r='9' fill='#7F1D1D'/>{waves}</svg>
<div class='abs' style='left:316px;top:22px;width:300px;font:700 19px/1.3 Inter;color:var(--ink)'>silent 99.99% of the time, deafening once</div>
{tag(TAG, 'br')}"""


asset("J-fire", FRW, FRH, {"": fire(False), "ring": fire(True)}, seed=258)

DIW, DIH = box(721.1, 310.7)
PIPS = {2: [(1, 1), (3, 3)], 5: [(1, 1), (3, 1), (2, 2), (1, 3), (3, 3)], 4: [(1, 1), (3, 1), (1, 3), (3, 3)]}


def die(face, rot):
    pips = "".join(f"<circle cx='{x * 22}' cy='{y * 22}' r='7' fill='#1B2A4A'/>" for x, y in PIPS[face])
    return svg(92, 92, f"<g transform='rotate({rot} 44 44)'><rect x='2' y='2' width='84' height='84' rx='16' fill='#fff' stroke='#1B2A4A' stroke-width='4'/>{pips}</g>", "0 0 88 88")


def dice(face, rot, landed):
    result = (
        "<div class='msg' style='margin-top:14px;color:#F2C7B6;font-size:15.5px'>→ #4 lighthouse log / light characteristic</div><div class='msg' style='color:#8B93A1;font-size:14px'>&nbsp;&nbsp;(seed c6f35674)</div>"
        if landed
        else "<div class='msg' style='margin-top:14px;color:#6B7280'>▍</div>"
    )
    return f"""<div class='term'><div class='hd'><span></span><span></span><span></span><b>agent</b></div>
<div class='abs' style='left:14px;top:40px;width:470px'><div class='msg' style='color:#E6E8EB;font-size:16px'>Ran concept-seed direction roll</div>{result}</div>
<div class='abs' style='left:520px;top:70px'>{die(face, rot)}</div>{tag(TAG, 'br', dark=True)}</div>"""


asset("J-dice", DIW, DIH, {"roll1": dice(2, -24, False), "roll2": dice(5, 18, False), "": dice(4, -4, True)}, seed=259, css=I_CSS)

LIW, LIH = box(721.1, 177.3)
BEAM_W = 200
asset(
    "J-light",
    LIW,
    LIH,
    f"""<div style='position:absolute;inset:0;background:#1F2A44'></div>
<svg class='abs' style='left:18px;top:4px' width='70' height='100' viewBox='0 0 70 100'><path d='M24 30 L46 30 L52 96 L18 96 Z' fill='#F4F1E8' stroke='#0F172A' stroke-width='2'/>
 <path d='M20 52 H50 M19 74 H51' stroke='#D97757' stroke-width='6'/><rect x='22' y='16' width='26' height='14' fill='#FDE68A' stroke='#0F172A' stroke-width='2'/><path d='M20 16 L35 4 L50 16 Z' fill='#D97757' stroke='#0F172A' stroke-width='2'/></svg>
<div class='abs' style='left:{60 + BEAM_W + 18}px;top:20px;width:300px;height:68px;background:#F4F1E8;border-radius:3px;padding:8px 12px;box-shadow:2px 3px 0 rgba(0,0,0,.25)'>
 <div style='font:800 11px Inter;letter-spacing:.08em;color:#B0543A'>MAIN PROPOSAL</div>
 <div style='font:800 19px/1.2 Inter;color:#1B2A4A'>lighthouse log / light characteristic</div></div>
{tag(TAG, 'bl', dark=True, extra='left:96px;bottom:6px')}""",
    seed=260,
    overlays={"beam": (60, 6, BEAM_W, 44, svg(BEAM_W, 44, f"<path d='M0 20 L{BEAM_W} 0 L{BEAM_W} 44 Z' fill='rgba(253,230,138,.55)'/>"))},
)
# ================================================================ M 站：代价、简单提示词

MCW, MCH = box(648.0, 386.4)
BAR_X, BAR_W = 170, 380
asset(
    "M-cost",
    MCW,
    MCH,
    f"""<div class='abs' style='left:20px;top:56px;width:140px;text-align:right;font:800 20px Inter;color:var(--ink)'>Generic</div>
<div class='abs' style='left:20px;top:156px;width:140px;text-align:right;font:800 20px Inter;color:var(--ink)'>Impeccable</div>
<div class='abs' style='left:{BAR_X}px;top:30px;width:2px;height:200px;background:var(--navy)'></div>
<div class='abs' style='left:20px;top:262px;font:600 15px Inter;color:var(--grey)'>(as reported)</div>
{tag(TAG, 'br')}""",
    seed=261,
    overlays={
        "": (
            BAR_X + 2,
            44,
            MCW - BAR_X - 6,
            164,
            f"""<div class='abs row' style='left:0;top:0;gap:12px'><div style='width:13px;height:52px;background:#9AA6BC;border-radius:0 6px 6px 0'></div><span style='font:800 22px Inter;color:var(--ink)'>2 min</span></div>
<div class='abs row' style='left:0;top:100px;gap:12px'><div style='width:{BAR_W - 100}px;height:52px;background:#D97757;border-radius:0 6px 6px 0'></div><span style='font:800 22px Inter;color:var(--ink)'>60+ min</span></div>""",
        )
    },
)

SPW, SPH = box(648.0, 318.7)
asset(
    "M-simple",
    SPW,
    SPH,
    f"""<div class='abs' style='left:14px;top:12px;font:600 13px Inter;color:var(--grey)'>a short, simple prompt →</div>
<div class='abs' style='left:14px;top:36px;right:14px;bottom:12px;border:1px solid #DDD6CA;border-radius:8px;overflow:hidden;background:#FBF6EE'>
 <div class='abs row' style='left:20px;top:14px;right:20px'><div style='font:700 15px Georgia,serif;color:#3B2A1A'>●</div><div style='flex:1'></div>{''.join(f"<div class='bar' style='width:{w}px;height:6px;margin:0 0 0 16px;background:#D9CDBB'></div>" for w in (36, 40, 32))}</div>
 <div class='abs' style='left:22px;top:54px;width:300px;font:700 30px/1.08 Georgia,serif;color:#3B2A1A'>Fresh bread, every morning.</div>
 <div class='abs' style='left:22px;top:126px'>{bars([240, 200], '#D9CDBB', 7, 6)}<div style='width:110px;height:30px;border-radius:15px;background:#8A4B2A;margin-top:12px'></div></div>
 <svg class='abs' style='left:340px;top:34px' width='196' height='134' viewBox='0 0 220 150'><rect width='220' height='150' rx='10' fill='#EAD9C1'/>
  <ellipse cx='110' cy='92' rx='80' ry='34' fill='#C98A4B'/><path d='M60 82 q12-14 24 0 M96 78 q12-14 24 0 M132 82 q12-14 24 0' fill='none' stroke='#8A4B2A' stroke-width='4' stroke-linecap='round'/></svg></div>
{tag(TAG, 'br', extra='right:20px;bottom:18px')}""",
    seed=262,
)

# ================================================================ 引用小卡（珊瑚色）

F45W, F45H = box(468.4, 184.9)
asset(
    "C-f45",
    F45W,
    F45H,
    f"""<div style='position:absolute;inset:0;background:#FFF6F1;border:2px solid #D97757'></div>
<div class='abs row' style='left:12px;top:12px;gap:5px'>{''.join(f"<div style='width:30px;height:46px;border-radius:3px;background:{c};border:1px solid rgba(0,0,0,.15)'></div>" for c in ('#E9C9A0', '#EDE7FF', '#F4F1EA', '#FBFBF8', '#FFFDF6'))}</div>
<div class='abs' style='left:190px;top:10px;width:196px;font:700 14.5px/1.3 Inter;color:var(--coralD)'>official examples:<br><span style='color:var(--ink);font-weight:600'>out at the edges, where few pages go</span></div>""",
    seed=263,
)
asset(
    "C-f63",
    F45W,
    F45H,
    f"""<div style='position:absolute;inset:0;background:#FFF6F1;border:2px solid #D97757'></div>
<svg class='abs' style='left:10px;top:8px' width='34' height='48' viewBox='0 0 70 100'><path d='M24 30 L46 30 L52 96 L18 96 Z' fill='#F4F1E8' stroke='#0F172A' stroke-width='4'/><path d='M20 52 H50 M19 74 H51' stroke='#D97757' stroke-width='8'/><path d='M20 16 L35 4 L50 16 Z' fill='#D97757'/></svg>
<div class='abs' style='left:48px;top:16px;width:30px;height:30px;border-radius:50%;background:#B91C1C;border:2px solid #7F1D1D'></div>
<div class='abs' style='left:88px;top:10px;width:300px;font:700 14px/1.3 Inter;color:var(--ink)'>Lighthouse, fire panel → borrow from real life</div>
<div class='abs row' style='left:10px;top:66px;gap:10px'><div style='width:64px;height:40px;border-radius:4px;background:linear-gradient(135deg,#FDE2F3,#E0E7FF 50%,#CFFAFE);border:1px solid #C4B5FD'></div>
 <div style='font:600 13px/1.25 Inter;color:var(--coralD);width:300px'>the template AI serves up by default</div></div>""",
    seed=264,
)


# ================================================================ 印章与便签纸

# 印章只用审稿里有的意思：C-r34「标为缺失」（审稿无英文原文，屏显 MISSING）。其余回访只圈画、不加新字。
STAMPS = {
    "missing": ("MISSING", 40),
}

# ================================================================ 出图


def render_one(job):
    pid, state, spec, raw_dir, work = job
    w, h = spec["w"], spec["h"]
    name = pid if not state else f"{pid}-{state}"
    raw = raw_dir / f"{name}.png"
    shoot(html_doc(w, h, spec["states"][state], spec["css"]), w, h, raw, work)
    out = OUT / f"{name}.png"
    info = edge(raw, out, spec["edge"], spec["seed"])
    return name, {"file": f"{name}.png", "size": info["size"], "window": info["window"], "display_width": info["size"][0] / SCALE, "display_height": info["size"][1] / SCALE, "content": [w, h], "edge": f"parts make edge --style {spec['edge']} --scale {SCALE} --seed {spec['seed']}"}


def render_overlay(job):
    pid, oname, ov, spec, work = job
    x, y, w, h, body = ov
    name = f"{pid}-ov" + (f"-{oname}" if oname else "")
    out = OUT / f"{name}.png"
    shoot(html_doc(w, h, body, spec["css"], clear=True), w, h, out, work)
    return name, {"file": f"{name}.png", "overlay_of": pid, "x": x + EDGE_PAD if spec["edge"] == "torn" else None, "content_x": x, "content_y": y, "width": w, "height": h}


def make_stamp(item):
    key, (text, size) = item
    out = OUT / f"stamp-{key}.png"
    # 按两倍字号做，摆放时 width 写成像素宽的一半（和贴片一样两倍密度，放大到 1.5 倍屏幕比例不糊）
    info = parts("make", "stamp", "--text", text, "--ink", "coral", "--size", str(size * SCALE), "--seed", "3", "--out", str(out))
    return f"stamp-{key}", {"file": out.name, "text": text, "size": info["size"], "display_width": info["size"][0] / SCALE, "display_height": info["size"][1] / SCALE, "made_with": f"parts make stamp --text '{text}' --ink coral --size {size * SCALE} --seed 3"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="只出这些占位块（逗号分隔）")
    a = ap.parse_args()
    only = {s for s in a.only.split(",") if s}
    OUT.mkdir(parents=True, exist_ok=True)
    work = work_root() / "yt-ep02-step07"
    raw_dir = work / "raw"
    info_path = OUT / "info.json"
    info = json.loads(info_path.read_text()) if info_path.exists() else {"files": {}}
    jobs, ojobs = [], []
    for pid, spec in ASSETS.items():
        if only and pid not in only:
            continue
        for state in spec["states"]:
            jobs.append((pid, state, spec, raw_dir, work / "html"))
        for oname, ov in spec["overlays"].items():
            ojobs.append((pid, oname, ov, spec, work / "html"))
    for name, rec in pmap(render_one, jobs):
        info["files"][name] = rec
    for name, rec in pmap(render_overlay, ojobs):
        info["files"][name] = rec
    if not only:
        for name, rec in pmap(make_stamp, list(STAMPS.items())):
            info["files"][name] = rec
    info["display"] = "成图像素 ÷ 2 = 显示像素；window 是内容在成图里的位置（成图像素）；叠加层的 content_x/content_y 相对内容窗（显示像素）"
    info["files"] = dict(sorted(info["files"].items()))
    info_path.write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n")
    # 清单行（相对大文件库根）
    lines = [f"{sha256(p)}  {OUT_REL}/{p.name}" for p in sorted(OUT.iterdir()) if p.is_file()]
    print("\n".join(lines))
    print(f"# {len(jobs)} 张贴片、{len(ojobs)} 张叠加层", file=sys.stderr)


if __name__ == "__main__":
    main()
