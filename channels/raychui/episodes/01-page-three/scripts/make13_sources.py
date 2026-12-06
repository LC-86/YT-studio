"""第 07 步（#13 全片，素材区 sources）：真实来源截图。全部是第三方页面原样裁下，性质 real-source。

    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow python -I scripts/make13_sources.py [--recapture]

输出到 $RAYCHUI_MEDIA_ROOT/episodes/01-page-three/assets/full/sources/，结束时打印 shasum 格式的清单行（路径相对
RAYCHUI_MEDIA_ROOT），由主制作者统一登记进 media.sha256（本脚本不改它）。

原图裁片（没加纸边、没缩放）存在 sources/src/<名>.png。src/ 里已有裁片就直接用，重跑结果不变；加 --recapture 才重新从
原片抽帧、重新用无界面 Chrome 截网页（网页内容可能已变，重截后要重新核对）。

每张成图 = 裁片按显示宽度的 1.25 倍缩放 → 页面下方透明的一条里印一行灰色网址（像浏览器打印页的页脚，印在纸上，不是页面的
一部分）→ 部件库 `parts make edge --style torn` 加奶油色撕边纸和投影。另出 <名>-shadow.png（make12 的 deep_shadow 做法），
压在白卡上时垫在下面。页面本身一个像素不改；原片截图的四个圆角改成透明（露出纸），不是页面内容。

从原片（GaryChen…MzklWMQ87Yw/原片.mp4，1920×1080）抽帧，只裁第三方页面，不带原片的字幕、标签、高亮、中文界面：
- xpost.png          Felix Rieseberg 分享文章的 X 帖（23:02 · 13 Oct 2026 · 5.4m Views），原片 00:43.300（42.5–44.1 秒静止、
                     无高亮；44.2 秒后原片放大并加橙色高亮，不用）。P07
- xpost-views.png    同一帧里帖子时间行 “23:02 · 13 Oct 2026 · 5.4m Views” 的放大条（备用：整帖按 560 摆时这行只有约 13 像素）。P07
- essay-title.png    felixrieseberg.com 文章题头（深色）：How to be more ambitious: A tutorial for humans with models / Published
                     13 October 2026 / Reading time 8 min / Topics claude，原片 00:48.000（46.1–50.2 秒静止）。P07
- essay-excerpt.png  文章 “We have been here before” 一节里 self-efficacy、Locke and Latham 35 年、Patrick Collison “Fast” list
                     那一段，原片 09:04.800（543.9–545.3 秒静止、无高亮；545.4 秒起原片逐句加高亮，不用）。下划线是原网页的链接样式。P33
- gizmodo.png        Gizmodo 报道题头（深藏青）：Did Claude Help an Amateur Astronomer Discover a New Planet? / By Webb Wright /
                     Published October 9, 2026, 4:55 PM ET，原片 11:58.000（715.5 秒起静止，原片里只有约 600 像素宽，放大 1.18 倍）。P38

无界面 Chrome（本机 Google Chrome，--headless=new --screenshot，临时用户目录，不装任何东西）截网页，2026-12-04：
- fast.png           patrickcollison.com/fast 开头：“Some examples of people quickly accomplishing ambitious things together.”
                     和 BankAmericard、P-80 两条。页面没有 “Fast” 大标题（只在右侧目录和浏览器标签里），所以只裁正文开头。P33–P34
- altman-title.png   blog.samaltman.com/how-to-be-successful 题头：博客名 Sam Altman、« Back to blog、How To Be Successful。P41
- altman.png         同一页第 5 节：小标题 “5. Make it easy to take risks” 和第一段。P41
- marathon-article.png  伦敦马拉松官网报道题头：Elite info / April, 2026 / Sawe smashes two-hour barrier to make sporting history at the
                     2026 TCS London Marathon / 副题 / 冠军冲线照片上半（cookie 横幅在照片下半，裁掉）。P36

contact.png 是总览（各图按显示宽度排在奶油底上，下面标文件名），info.json 记每张图的尺寸、内容窗、显示宽度、来源、裁切框和
要叠画的点（spots，坐标相对成图左上角、按显示宽度换算）。
"""

import json
import os
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # import make12_assets 时不在脚本目录留 __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image, ImageDraw  # noqa: E402

import make12_assets as m12  # noqa: E402
from make12_assets import CREAM, GREY, INK, MEDIA, SS, deep_shadow, font, parts_make  # noqa: E402

OUT_REL = "episodes/01-page-three/assets/full/sources"
OUT = MEDIA / OUT_REL
SRC = OUT / "src"
WORK = Path(os.environ.get("TMPDIR", "/tmp")) / "yt13-sources"
SOURCES_DIR = Path(os.environ.get("YT_SOURCES", "/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/sources"))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CAPTURED = "2026-12-04"
K = 1.25  # 默认存图倍数：按显示宽度的 1.25 倍画（原始像素不够 2 倍显示宽的，只能照抄，仍是 1.25）
HD_K = m12.HD_K  # 原始截图够用的几张（ITEMS 里写了 k=HD_K）按 2.0 重出：1080P 成片里它们放得更大
EDGE_PAD = 36  # parts make edge torn 在内容四周加的纸边加投影（K=1.25 时成图 = 内容 + 2×36；k 变了按 k/1.25 放大）
CAP_PX = 14  # 页脚网址的显示字号
CAP_H = 26  # 页脚那一条的显示高度


def video_path() -> Path:
    hits = sorted(SOURCES_DIR.glob("*MzklWMQ87Yw/原片.mp4"))
    if not hits:
        sys.exit(f"找不到原片：{SOURCES_DIR}/*MzklWMQ87Yw/原片.mp4")
    return hits[0]


# 每项：名字、显示宽度（整张成图，画布像素）、性质、段落、来源、裁切框（原帧/截图像素 x0,y0,x1,y1）、圆角半径（原像素）、
# 页脚网址、撕边种子、印在卡上的字、spots（名字 → 原像素框；circle=True 的另给圆心和半径）
# k：存图倍数，不写就是 K（1.25）。写 k=HD_K 的是原始裁片 ≥ 内容宽 2 倍的（essay-title 2.2×、altman 3.2×、altman-title 3.2×、
# essay-excerpt 1.99×），不放大像素；xpost（原片只有 1.31 倍）、xpost-views、gizmodo（600 像素宽）等不够的不重出。
ITEMS = [
    dict(
        name="xpost", display=560, segments=["P07"], seed="131",
        source=dict(kind="video", t=43.300), crop=(1101, 141, 1759, 806), radius=14, caption="x.com",
        text="X post by Felix Rieseberg (@felixrieseberg): “Hi, I’m Felix. I’m an eng lead working on Claude. I love watching people take flight and do things they never thought possible. We often describe that as “being more ambitious” when using AI, which is tricky advice to follow. I wrote a tutorial:” · link card “How to be more ambitious: A tutorial for humans with models” · From felixrieseberg.com · 23:02 · 13 Oct 2026 · 5.4m Views · 412 · 3.2k · 24k · 52k；纸边页脚 x.com",
        spots={"views_5.4m": dict(box=(1282, 724, 1364, 736), circle=True, note="“5.4m Views” 外接框（X 原文是小写 m、大写 V）；圈它"),
               "5.4m": dict(box=(1282, 724, 1318, 736), note="只有数字 5.4m"),
               "date": dict(box=(1122, 724, 1267, 736), note="“23:02 · 13 Oct 2026” 发帖时间")},
    ),
    dict(
        name="xpost-views", display=400, segments=["P07"], seed="132",
        source=dict(kind="video", t=43.300), crop=(1112, 713, 1376, 747), radius=0, caption="x.com",
        text="23:02 · 13 Oct 2026 · 5.4m Views（xpost 同一帧的时间行，放大 1.6 倍，略软）；纸边页脚 x.com",
        spots={"views_5.4m": dict(box=(1282, 724, 1364, 736), circle=True, note="“5.4m Views” 外接框；圈它"),
               "date": dict(box=(1122, 724, 1267, 736), note="“23:02 · 13 Oct 2026”")},
    ),
    dict(
        name="essay-title", k=HD_K, display=600, segments=["P07"], seed="133",
        source=dict(kind="video", t=48.000), crop=(362, 122, 1558, 813), radius=14, caption="felixrieseberg.com",
        text="How to be more ambitious: A tutorial for humans with models · PUBLISHED 13 October 2026 · READING TIME 8 min · TOPICS claude；纸边页脚 felixrieseberg.com",
        spots={"title": dict(box=(427, 324, 1314, 549), note="三行标题"),
               "date_row": dict(box=(427, 616, 622, 673), note="PUBLISHED / 13 October 2026")},
    ),
    dict(
        name="essay-excerpt", k=HD_K, display=560, segments=["P33", "P34"], seed="134",
        source=dict(kind="video", t=544.800), crop=(460, 200, 1460, 708), radius=18, caption="felixrieseberg.com",
        text="“While researching the problem of ambition, I learned that psychology has a name for this: self-efficacy. In short, people with high self-efficacy believe in their own abilities more, and in turn actually accomplish more. There’s evidence that self-efficacy can be hacked: Locke and Latham pored over 35 years of goal-setting research to confidently proclaim that humans who are given specific hard goals perform better than those who are simply told to try their best. Stripe founder Patrick Collison maintains a “Fast” list, chronicling the many things humans have accomplished when given both audacious goals and tight deadlines. Some hacks that are well documented:”；纸边页脚 felixrieseberg.com",
        spots={"locke_line": dict(box=(483, 374, 1353, 403), note="第 4 行 “more. There’s evidence that self-efficacy can be hacked: Locke and”"),
               "latham_line": dict(box=(484, 419, 1355, 448), note="第 5 行 “Latham pored over 35 years of goal-setting research to confidently”"),
               "locke_words": dict(box=(1220, 374, 1353, 403), note="第 4 行末 “Locke and”"),
               "latham_word": dict(box=(484, 419, 585, 448), note="第 5 行首 “Latham”"),
               "35_years": dict(box=(742, 419, 846, 448), note="“35 years”"),
               "fast_line": dict(box=(483, 559, 1399, 587), note="第 8 行 “Collison maintains a “Fast” list, chronicling the many things humans”"),
               "fast_words": dict(box=(762, 559, 900, 587), note="“Fast” list（带原网页链接下划线）")},
    ),
    dict(
        name="gizmodo", display=620, segments=["P38", "P39"], seed="135",
        source=dict(kind="video", t=718.000), crop=(142, 198, 738, 790), radius=14, caption="gizmodo.com",
        text="ARTIFICIAL INTELLIGENCE · Did Claude Help an Amateur Astronomer Discover a New Planet? · Billions of exoplanets are believed to be out there awaiting discovery. AI—with its ability to sift through mountains of data—could speed that process along. · BY WEBB WRIGHT · PUBLISHED OCTOBER 9, 2026, 4:55 PM ET · READING TIME 5 MINUTES；纸边页脚 gizmodo.com",
        spots={"title": dict(box=(162, 270, 668, 443), note="三行标题"),
               "byline": dict(box=(162, 695, 685, 709), note="BY WEBB WRIGHT · PUBLISHED OCTOBER 9, 2026, 4:55 PM ET"),
               "author": dict(box=(162, 695, 308, 709), note="BY WEBB WRIGHT"),
               "date": dict(box=(332, 695, 685, 709), note="PUBLISHED OCTOBER 9, 2026, 4:55 PM ET")},
    ),
    dict(
        name="fast", display=520, segments=["P33", "P34"], seed="136",
        source=dict(kind="web", url="https://patrickcollison.com/fast", window=(600, 1000), dsf=2),
        crop=(0, 626, 1030, 990), radius=0, caption="patrickcollison.com/fast",
        text="Some examples of people quickly accomplishing ambitious things together. · BankAmericard. Dee Hock was given 90 days to launch the BankAmericard card (which became the Visa card), starting from scratch. He did. In that period, he signed up more than 100,000 customers. Source: Electronic Value Exchange. · P-80 Shooting Star. Kelly Johnson and his team designed and delivered the P-80 Shooting Star, the first jet fighter used by the USAF, in 143 days. Source: Skunk Works.；纸边页脚 patrickcollison.com/fast",
        spots={"lead": dict(box=(17, 652, 876, 676), note="开头一句 “Some examples of people quickly accomplishing ambitious things together.”")},
    ),
    dict(
        name="altman-title", k=HD_K, display=520, segments=["P41"], seed="137",
        source=dict(kind="web", url="http://blog.samaltman.com/how-to-be-successful", window=(500, 4400), dsf=3),
        crop=(0, 130, 1500, 680), radius=0, caption="blog.samaltman.com/how-to-be-successful",
        text="Sam Altman · « Back to blog · How To Be Successful（页面原文 “To” 大写）；纸边页脚 blog.samaltman.com/how-to-be-successful",
        spots={"blog_name": dict(box=(64, 166, 482, 228), note="博客名 Sam Altman"),
               "title": dict(box=(63, 576, 706, 629), note="How To Be Successful")},
    ),
    dict(
        name="altman", k=HD_K, display=520, segments=["P41"], seed="138",
        source=dict(kind="web", url="http://blog.samaltman.com/how-to-be-successful", window=(500, 4400), dsf=3),
        crop=(0, 11830, 1500, 12330), radius=0, caption="blog.samaltman.com/how-to-be-successful",
        text="5. Make it easy to take risks · Most people overestimate risk and underestimate reward. Taking risks is important because it’s impossible to be right all the time—you have to try many things and adapt quickly as you learn more.；纸边页脚 blog.samaltman.com/how-to-be-successful",
        spots={"heading": dict(box=(63, 11877, 682, 11924), note="第 5 节小标题 “5. Make it easy to take risks”"),
               "first_sentence": dict(box=(63, 12026, 1302, 12073), note="“Most people overestimate risk and underestimate reward.”所在行")},
    ),
    dict(
        name="marathon-article", display=520, segments=["P36"], seed="139",
        source=dict(kind="web", url="https://www.londonmarathonevents.co.uk/london-marathon/article/sawe-smashes-two-hour-barrier-make-sporting-history-2026-tcs-london", window=(560, 1100), dsf=2),
        crop=(32, 350, 1088, 1480), radius=0, caption="londonmarathonevents.co.uk",
        text="Elite info · April, 2026 · Sawe smashes two-hour barrier to make sporting history at the 2026 TCS London Marathon · The Kenyan defends the men’s crown as three men dip under the previous world record · 冠军冲线照片上半；纸边页脚 londonmarathonevents.co.uk",
        spots={"title": dict(box=(66, 520, 1027, 729), note="三行标题"),
               "date": dict(box=(64, 391, 399, 475), note="Elite info 标签和 April, 2026")},
    ),
]


# ---------------------------------------------------------------- 取原图
def capture_video(it, path: Path):
    WORK.mkdir(parents=True, exist_ok=True)
    frame = WORK / f"frame-{it['source']['t']:.3f}.png"
    if not frame.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{it['source']['t']:.3f}", "-i", str(video_path()),
                        "-frames:v", "1", str(frame)], check=True)
    Image.open(frame).convert("RGB").crop(it["crop"]).save(path)


def capture_web(it, path: Path):
    s = it["source"]
    WORK.mkdir(parents=True, exist_ok=True)
    shot = WORK / f"web-{it['name']}.png"
    w, h = s["window"]
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                    f"--user-data-dir={WORK / 'chrome-profile'}", "--hide-scrollbars", f"--force-device-scale-factor={s['dsf']}",
                    "--virtual-time-budget=8000", f"--window-size={w},{h}", f"--screenshot={shot}", s["url"]],
                   check=True, capture_output=True, timeout=180)
    Image.open(shot).convert("RGB").crop(it["crop"]).save(path)


# ---------------------------------------------------------------- 成图
def kk(it) -> float:
    return it.get("k", K)


def edge_pad(it) -> int:
    """撕边工序在内容四周加的纸边加投影（像素）：K=1.25 时 36，存图倍数高了按 k / 1.25 放大（--scale）。"""
    s = kk(it) / K
    return EDGE_PAD if s == 1 else 2 * round(18 * s)


def face_width(it) -> int:
    return round(it["display"] * kk(it)) - 2 * edge_pad(it)


def flat(it, raw: Image.Image, path: Path) -> dict:
    """裁片缩放到内容宽，圆角透明，下方加一条透明页脚印网址。返回页面在内容窗里的位置和缩放比。"""
    fw = face_width(it)
    s = fw / raw.width
    fh = round(raw.height * s)
    page = raw.convert("RGBA").resize((fw, fh), Image.LANCZOS)
    if it["radius"]:
        r = it["radius"] * s
        m = Image.new("L", (fw * 4, fh * 4), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, fw * 4 - 1, fh * 4 - 1], radius=r * 4, fill=255)
        page.putalpha(m.resize((fw, fh), Image.LANCZOS))
    k = kk(it)
    cap_h = round(CAP_H * k)
    im = Image.new("RGBA", (fw, fh + cap_h), (0, 0, 0, 0))
    im.paste(page, (0, 0))
    # 页脚：灰色网址，2 倍超采样画
    t = Image.new("RGBA", (fw * SS, cap_h * SS), GREY[:3] + (0,))
    f = font(500, CAP_PX * k)
    ImageDraw.Draw(t).text((2 * SS, (cap_h - 4) * SS), it["caption"], font=f, fill=GREY, anchor="ls")
    cap_w = f.getlength(it["caption"]) / SS + 2
    im.alpha_composite(t.resize((fw, cap_h), Image.LANCZOS), (0, fh))
    im.save(path)
    return dict(scale=s, page_h=fh, cap_h=cap_h, cap_w=cap_w)


def to_display(win, geo, crop, box, K=K):
    """原像素框 → 成图显示坐标（成图像素 / 存图倍数）。"""
    x0, y0, x1, y1 = box
    s = geo["scale"]
    fx0, fy0 = win["x"] + (x0 - crop[0]) * s, win["y"] + (y0 - crop[1]) * s
    fx1, fy1 = win["x"] + (x1 - crop[0]) * s, win["y"] + (y1 - crop[1]) * s
    return [round(fx0 / K, 1), round(fy0 / K, 1), round((fx1 - fx0) / K, 1), round((fy1 - fy0) / K, 1)]


def build(it, recapture: bool) -> dict:
    raw_path = SRC / f"{it['name']}.png"
    if recapture or not raw_path.exists():
        (capture_video if it["source"]["kind"] == "video" else capture_web)(it, raw_path)
    raw = Image.open(raw_path)
    fp = WORK / f"{it['name']}-flat.png"
    geo = flat(it, raw, fp)
    out = OUT / f"{it['name']}.png"
    kq = kk(it)
    s = kq / K
    if s == 1:
        r = parts_make("edge", "--style", "torn", "--in", str(fp), "--width", str(face_width(it)), "--seed", it["seed"], "--out", str(out))
    else:  # --width 写原尺寸（K=1.25 时）的宽，--scale 放大 s 倍
        r = parts_make("edge", "--style", "torn", "--in", str(fp), "--width", repr(face_width(it) / s), "--seed", it["seed"], "--scale", repr(s), "--out", str(out))
    deep_shadow(out, OUT / f"{it['name']}-shadow.png", shrink=s)  # 深投影不要高清，仍按 K（1.25）存
    win = r["window"]
    spots = {}
    for k, sp in it["spots"].items():
        if sp["box"] is None:
            continue
        b = to_display(win, geo, it["crop"], sp["box"], kq)
        d = dict(box=b, note=sp["note"])
        if sp.get("circle"):
            pad = 8  # 圈比字框四周各宽出 8 像素；字是横长的，给椭圆
            d["circle"] = dict(center=[round(b[0] + b[2] / 2, 1), round(b[1] + b[3] / 2, 1)],
                               rx=round(b[2] / 2 + pad, 1), ry=round(b[3] / 2 + pad, 1))
        spots[k] = d
    cy = win["y"] + geo["page_h"]
    spots["caption"] = dict(box=[round(win["x"] / kq, 1), round(cy / kq, 1), round(geo["cap_w"] / kq, 1), CAP_H],
                            note=f"纸边页脚网址 “{it['caption']}”（灰字 {CAP_PX} 像素，不是页面内容）")
    s = it["source"]
    if s["kind"] == "video":
        t = s["t"]
        src = dict(kind="原片截帧", video="sources/…MzklWMQ87Yw/原片.mp4（1920×1080）", timecode=f"{int(t // 60):02d}:{t % 60:06.3f}",
                   crop_xywh=[it["crop"][0], it["crop"][1], it["crop"][2] - it["crop"][0], it["crop"][3] - it["crop"][1]],
                   method="ffmpeg -ss <时间> -frames:v 1，只裁第三方页面；四角圆角改透明")
    else:
        src = dict(kind="网页截图", url=s["url"], captured=CAPTURED,
                   method=f"Google Chrome 158 --headless=new --screenshot --window-size={s['window'][0]},{s['window'][1]} --force-device-scale-factor={s['dsf']}",
                   crop_xywh=[it["crop"][0], it["crop"][1], it["crop"][2] - it["crop"][0], it["crop"][3] - it["crop"][1]],
                   crop_note="裁切框是截图像素（CSS 像素 × 设备像素比）")
    return dict(
        file=f"{it['name']}.png", shadow=f"{it['name']}-shadow.png", src=f"src/{it['name']}.png",
        size=r["size"], window=win,
        page={"x": win["x"], "y": win["y"], "width": win["width"], "height": geo["page_h"]},
        display_width=it["display"], display_size=[round(r["size"][0] / kq), round(r["size"][1] / kq)], save_k=kq,
        nature="real-source", segments=it["segments"], text=it["text"], spots=spots, source=src,
    )


def contact(info: dict, path: Path):
    """总览：各图按显示宽度排在奶油底上，下面标文件名。"""
    tiles = []
    for v in (v for v in info.values() if "file" in v):
        im = Image.open(OUT / v["file"]).convert("RGBA")
        w, h = v["display_size"]
        tiles.append((v["file"], im.resize((w, h), Image.LANCZOS)))
    maxw, gap, lab = 1900, 30, 34
    rows, row, x = [], [], gap
    for name, im in tiles:
        if row and x + im.width + gap > maxw:
            rows.append(row)
            row, x = [], gap
        row.append((name, im))
        x += im.width + gap
    rows.append(row)
    H = gap + sum(max(i.height for _, i in r) + lab + gap for r in rows)
    sheet = Image.new("RGBA", (maxw, H), CREAM)
    d = ImageDraw.Draw(sheet)
    f = font(600, 18 / SS * 1.0)  # font() 按 SS 放大，这里直接画在 1 倍画布上
    y = gap
    for r in rows:
        x = gap
        rh = max(i.height for _, i in r)
        for name, im in r:
            sheet.alpha_composite(im, (x, y))
            d.text((x + 8, y + im.height + 6), name, font=f, fill=INK)
            x += im.width + gap
        y += rh + lab + gap
    sheet.convert("RGB").save(path)


def main():
    recapture = "--recapture" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    SRC.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    info = {it["name"]: build(it, recapture) for it in ITEMS}
    info["_notes"] = {
        "display": "display_width 是整张成图（含撕边纸和投影）的建议显示宽度，画布像素；成图像素 = 显示 × save_k（默认 1.25；essay-title、essay-excerpt、altman-title、altman 是 2.0）。spots 坐标相对成图左上角、已按显示宽度换算。",
        "page": "page 是第三方页面本身在成图里的位置（成图像素）；window 是撕边工序给的内容窗，比 page 多下方页脚一条。",
        "caption": "每张图下方纸边上印的灰色网址是本期加的出处页脚，不是页面内容。",
        "shadow": "<名>-shadow.png 是 deep_shadow 做的深投影，比成图四周各多 30 像素，压在白卡上时垫在下面（z: -1），向右下偏 (6, 10)。",
    }
    (OUT / "info.json").write_text(json.dumps(info, indent=1, ensure_ascii=False) + "\n")
    contact(info, OUT / "contact.png")
    import hashlib

    files = sorted(OUT.glob("*.png")) + sorted(SRC.glob("*.png")) + [OUT / "info.json"]
    for p in files:
        print(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(MEDIA)}")


if __name__ == "__main__":
    main()
