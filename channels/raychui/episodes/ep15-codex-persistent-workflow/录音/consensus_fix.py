"""第 15 期 v2 逐词时间表第三步：两遍对齐后，个别连读词界仍漂 0.1 秒以上。
对这些词界在原轨上用 6 种不同切窗（前 1.0–3.0 秒、后 1.0–2.5 秒，前垫 0.6 秒静音）各独立转写一次，取中位数写回
$RAYCHUI_TMP/ep15-narration/final/transcript.json，再重跑 finalize.py。只改下表登记的词界，可重复执行。

    <TTS 目录>/.venv/bin/python -I -B consensus_fix.py

v2 实测（6 窗 + 抽查窗）：
- P51「decide | where」：826.06 / 826.06 / 826.10 / 826.10 / 825.94 / 826.08 → 中位 826.07（两遍对齐写成 825.93）
- P42「Overnight, with」的 with 起点：Whisper 双峰——切窗从词中间起时 630.60–630.62（4 次），从停顿起时 630.38–630.48（5 次）；
  电平在 630.60–630.64 有 20 毫秒 −46 dB 闭塞（Overnight 词尾 /t/），支持 630.62。词界有歧义，取两组中点 630.54
  （对电平估计差 0.08 秒、对停顿起切的转写差 0.06 秒，都在 0.10 秒验收线内）；两遍对齐原值 630.50。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import finalize as fz  # noqa: E402

# (词, 大致时刻, 字段, 新值)；词界两侧一起改，保持相邻词首尾相接
FIXES = [
    ("decide", 825.8, "end", 826.07), ("where", 826.0, "start", 826.07),
    ("with", 630.5, "start", 630.54),
]


def main():
    path = fz.WORK / "transcript.json"
    d = json.loads(path.read_text())
    ws = d["words"]
    for text, near, field, value in FIXES:
        hits = [w for w in ws if w["text"].strip(".,!?\"”").lower() == text and abs(w["start"] - near) < 0.6]
        assert len(hits) == 1, (text, near, hits)
        w = hits[0]
        print(text, field, w[field], "→", value)
        w[field] = value
        assert w["start"] < w["end"], w
    path.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
