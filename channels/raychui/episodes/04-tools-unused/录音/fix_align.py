"""逐词时间表手工校正（第 05 步之后，成片自查发现）：对齐把 P04「twenty-six thousand eight hundred.」四个词放进了
整轨 76.21–77.71 秒的一段全零静音里（转写的时间戳漂了），实际这四个词在 74.68–76.21 秒（10 ms 能量曲线里看得出
「Fully loaded」73.80–74.40、冒号停顿、再 7 个音节到 76.21）。词放错位导致停顿压缩没压这 1.5 秒，成片中段静音 1.48 秒，
字幕也晚了约 1.5 秒。按能量曲线的音节谷值重写这六个词的起止，句子起止跟着首末词。

    python3 -I 录音/fix_align.py     # 原地改 逐词时间表.json，已改过的跳过
"""
import json
from pathlib import Path

F = Path(__file__).resolve().parent.parent / "逐词时间表.json"
FIX = [("Fully", 73.80, 74.04), ("loaded:", 74.04, 74.40), ("twenty-six", 74.68, 75.22),
       ("thousand", 75.26, 75.70), ("eight", 75.74, 75.96), ("hundred.", 75.96, 76.21)]

t = json.loads(F.read_text())
for s in t["sentences"]:
    ws = [w for l in s["lines"] for w in l]
    if [w["text"] for w in ws] == [x[0] for x in FIX]:
        if ws[2]["start"] == FIX[2][1]:
            print("已校正过，跳过"); break
        for w, (txt, a, b) in zip(ws, FIX):
            w["start"], w["end"] = a, b
        s["start"], s["end"] = ws[0]["start"], ws[-1]["end"]
        F.write_text(json.dumps(t, ensure_ascii=False, indent=1) + "\n")
        print("已校正：", [(w["text"], w["start"], w["end"]) for w in ws]); break
else:
    raise SystemExit("没找到 Fully loaded: twenty-six thousand eight hundred. 这一句")
