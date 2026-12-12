"""第九期全片草图动态预演（workflows/02 第 6 节，只用 ffmpeg）：每段一张 960×540 草图卡，配真实整轨旁白。
    RAYCHUI_MEDIA_ROOT=… uv run --quiet --with pillow python -I scripts/make_animatic.py
卡片：设计诊所画布地图（1/5 缩放），当前站点高亮、镜头框、小炸位置、段号与时刻、口播开头、画面要点（《中英对照审稿》）。
写到 $RAYCHUI_TMP/ep09-gate/09-impeccable-workflow-sketch-previz.mp4。"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
EP = HERE.parent
sys.path.insert(0, str(HERE))
from make_review import ZH  # noqa: E402

MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
VOICE = MEDIA / "episodes/09-impeccable-workflow/narration/voice-master.wav"
OUT = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep09-gate"
FONTS = MEDIA / "reference/v11/assets/fonts"
CJK = "/System/Library/Fonts/STHeiti Medium.ttc"
SC = 0.2  # 画布 4800×2700 → 960×540
ST = {  # 站：区域（画布）、颜色、名字
    1: ((1780, 960, 3120, 1800), "#14213D", "① PATIENT · v1 page"),
    2: ((160, 140, 1700, 960), "#D64545", "② TRIAGE · critique / audit"),
    3: ((1900, 140, 4640, 860), "#2F6B4F", "③ SPECIALIST WING"),
    4: ((3300, 1000, 4640, 2000), "#3E7D5A", "④ FITTING TABLE · live"),
    5: ((1700, 1920, 4200, 2560), "#3B5BA5", "⑤ BINDERY · document"),
    6: ((160, 1100, 1560, 2560), "#D97757", "⑥ PRINCIPLES"),
}
PARA_ST = [1] * 3 + [2] * 12 + [3] * 8 + [4] * 3 + [5] * 7 + [6, 6, 0, 0, 1, 1]  # 39 段 → 站（0 = 闭环全景）
UNIT = {1: "U0 冷开场", 4: "U1 分诊", 16: "订阅句", 17: "U2 分科 + live", 27: "U3 锁风格", 34: "U4 闭环"}


def f(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def base():
    im = Image.new("RGB", (960, 540), (246, 241, 228))
    d = ImageDraw.Draw(im)
    for y in range(0, 540, 12):
        d.line([(0, y), (960, y)], fill=(234, 227, 210))
    for k, ((x0, y0, x1, y1), col, name) in ST.items():
        d.rounded_rectangle([x0 * SC, y0 * SC, x1 * SC, y1 * SC], 6, fill=(252, 249, 241), outline=(150, 140, 125), width=1)
        d.text((x0 * SC + 6, y0 * SC + 4), name, font=ImageFont.truetype(CJK, 13), fill=(150, 140, 125))
    R = lambda x0, y0, x1, y1, c: d.rectangle([x0 * SC, y0 * SC, x1 * SC, y1 * SC], fill=c)  # noqa: E731  各站元素示意（画布坐标）
    R(2260, 1040, 3160, 1580, "#14213D"); R(2260, 1040, 3160, 1075, "#E9E4D8"); R(2314, 1265, 2476, 1310, "#F2A541")
    R(240, 290, 840, 590, "#2B2724"); R(880, 280, 1110, 450, "#CFE8DC"); R(900, 480, 1130, 650, "#F4E6D4")
    for i, c in enumerate(("#D64545", "#E8893A", "#E9C46A", "#8AA6C1")):
        R(1270, 440 + i * 120, 1360, 484 + i * 120, c)
    for i in range(7):
        R(2000 + i * 370, 300, 2300 + i * 370, 420, "#CFE8DC")
    for i, c in enumerate(("#FFF7E6", "#FFFFFF", "#EDE7F6")):
        R(3400 + i * 400, 1200, 3720 + i * 400, 1700, c)
    R(1900, 2050, 2600, 2450, "#3B5BA5"); R(2800, 2050, 3600, 2450, "#FFFFFF")
    R(300, 1300, 1400, 2300, "#FFFDF7")
    return im


def card(n, text, zh, t0, loop=False):
    im = base()
    d = ImageDraw.Draw(im, "RGBA")
    k = PARA_ST[n - 1]
    if k:
        (x0, y0, x1, y1), col, name = ST[k]
        d.rounded_rectangle([x0 * SC, y0 * SC, x1 * SC, y1 * SC], 6, fill=None, outline=col, width=4)
        d.text((x0 * SC + 6, y0 * SC + 4), name, font=ImageFont.truetype(CJK, 13), fill=col)
        cx, cy = (x0 + x1) / 2 * SC, (y0 + y1) / 2 * SC
        d.rectangle([cx - 160, cy - 90, cx + 160, cy + 90], outline=(38, 35, 31, 200), width=2)  # 镜头框 1600×900 画布
        d.ellipse([cx - 150, cy + 50, cx - 134, cy + 66], fill="#D97757")  # 小炸
        d.text((cx - 168, cy + 68), "Zig", font=f("Kalam-Bold.ttf", 14), fill=(38, 35, 31))
    if not k or loop:  # 闭环：⑥→②→③→④→⑤→⑥ 的珊瑚箭头
        pts = [(86, 360), (180, 110), (650, 100), (800, 300), (600, 450), (200, 470), (86, 360)]
        d.line(pts, fill="#D97757", width=5, joint="curve")
        d.text((400, 230), "LOOP", font=f("PermanentMarker-Regular.ttf", 40), fill="#D97757")
    d.rounded_rectangle([12, 400, 948, 530], 10, fill=(255, 253, 248, 235), outline=(38, 35, 31), width=2)
    m, s = divmod(t0, 60)
    unit = next(v for kk, v in sorted(UNIT.items(), reverse=True) if n >= kk)
    d.text((26, 408), f"P{n:02d} · {unit} · {int(m)}:{s:04.1f}", font=ImageFont.truetype(CJK, 20), fill=(38, 35, 31))
    eng = " ".join(text.split()[:16]) + (" …" if len(text.split()) > 16 else "")
    d.text((26, 438), eng, font=f("Kalam-Bold.ttf", 18), fill=(46, 90, 140))
    d.text((26, 470), ("画面：" + (zh or "（承上，镜头随小炸）"))[:52], font=ImageFont.truetype(CJK, 17), fill=(38, 35, 31))
    d.text((26, 498), "Sketch previz · 草图预演，非成片", font=ImageFont.truetype(CJK, 13), fill=(120, 112, 100))
    return im


def main():
    paras = [p for p in re.split(r"\n\s*\n", (EP / "英文配音稿.txt").read_text()) if p.strip()]
    words = json.loads((EP / "逐词时间表.json").read_text())
    flat = [w for s in words["sentences"] for l in s["lines"] for w in l]
    starts, i = [], 0
    for p in paras:
        starts.append(flat[i]["start"])
        i += len(p.split())
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(VOICE)],
                               capture_output=True, text=True, check=True).stdout)
    cards = OUT / "cards"
    cards.mkdir(parents=True, exist_ok=True)
    lines, edges = [], [0.0] + starts[1:] + [dur]
    for n, p in enumerate(paras, 1):
        png = cards / f"P{n:02d}.png"
        card(n, p, ZH[n - 1][2], starts[n - 1], loop=n >= 37).save(png)
        lines += [f"file '{png}'", f"duration {edges[n] - edges[n - 1]:.3f}"]
    outro = cards / "outro.png"
    im = card(39, "If you enjoyed this video, please like, share, save, and subscribe…", "片尾全景 → 小炸跳到镜头前说固定结束语（outro 资产）", dur, loop=True)
    im.save(outro)
    lines += [f"file '{outro}'", "duration 10.800", f"file '{outro}'"]
    (OUT / "beats.txt").write_text("\n".join(lines) + "\n")
    mp4 = OUT / "09-impeccable-workflow-sketch-previz.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(OUT / "beats.txt"), "-i", str(VOICE),
                    "-filter_complex", "[0:v]scale=960:540,fps=10,format=yuv420p[v];[1:a]apad=pad_dur=10.8[a]",
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "32", "-c:a", "aac", "-b:a", "64k",
                    "-t", f"{dur + 10.8:.3f}", str(mp4)], check=True)
    print(mp4)


if __name__ == "__main__":
    main()
