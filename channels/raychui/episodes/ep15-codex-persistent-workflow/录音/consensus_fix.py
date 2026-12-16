"""第 15 期逐词时间表第三步（v2 起用，v3 改为锚点相对偏移）：两遍对齐后，个别连读词界仍漂 0.1 秒以上。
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

# v3 起改为「按词序列定位锚点 + 相对锚点起点的偏移」，整轨因前面段落重配而平移时仍然适用（音频本身未变）。
# (词序列, 锚点下标, 目标下标, 字段, 相对锚点起点的秒数)。锚点起点取 data/words.json（停顿处已按电平校准的声学起点，
# 两个锚点前面都有 ≥0.1 秒停顿），不取转写里的 Whisper 起点。偏移由 v2 实测值换算：
#   decide 起 825.66、词界 826.07 → +0.41；Overnight 起 630.08、with 起 630.54 → +0.46
FIXES = [
    (("decide", "where", "it", "stops"), 0, 0, "end", 0.41),
    (("decide", "where", "it", "stops"), 0, 1, "start", 0.41),
    (("overnight", "with", "nobody"), 0, 0, "end", 0.46),
    (("overnight", "with", "nobody"), 0, 1, "start", 0.46),
]


def norm(s):
    return s.strip(".,!?:;\"”").lower()


def main():
    path = fz.WORK / "transcript.json"
    d = json.loads(path.read_text())
    ws = d["words"]
    toks = [norm(w["text"]) for w in ws]
    cal = fz.flat(fz.SRC / "data/words.json")
    ctoks = [norm(w["text"]) for w in cal]
    for seq, a, b, field, off in FIXES:
        hits = [i for i in range(len(toks) - len(seq) + 1) if tuple(toks[i:i + len(seq)]) == seq]
        assert len(hits) == 1, (seq, hits)
        chits = [i for i in range(len(ctoks) - len(seq) + 1) if tuple(ctoks[i:i + len(seq)]) == seq]
        assert len(chits) == 1, (seq, chits)
        anchor, w = cal[chits[0] + a], ws[hits[0] + b]
        value = round(anchor["start"] + off, 3)
        print(seq[b], field, w[field], "→", value)
        w[field] = value
        assert w["start"] < w["end"], w
    path.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
