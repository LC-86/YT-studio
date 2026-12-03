"""在最终整轨的句子边界插入静音，并同步移动逐词时间表和段级时间表（#11 留白）。

只插静音，不改任何已录采样：输出整轨 = 原整轨在各插入点处切开、塞进全零采样后按原顺序接回。
插入点取该句间停顿里最安静的 20 毫秒窗口的中点，再挪到最近的过零点。

用法（需要 RAYCHUI_MEDIA_ROOT 和 uv）：

    git show 9e490ac:channels/raychui/episodes/01-page-three/words.json > /tmp/words-before.json
    git show 9e490ac:channels/raychui/episodes/01-page-three/逐词时间表.tsv > /tmp/words-before.tsv
    git show 9e490ac:channels/raychui/episodes/01-page-three/旁白时间表.md > /tmp/times-before.md
    uv run -q --with numpy python -I scripts/insert_pauses.py \
        --plan pauses.json --words-in /tmp/words-before.json --tsv-in /tmp/words-before.tsv \
        --times-in /tmp/times-before.md \
        --words-out words.json --tsv-out 逐词时间表.tsv --times-out /tmp/times-shifted.md \
        --report /tmp/pauses-report.json

9e490ac 是插入留白前的提交（逐词时间表对应 narration/full-final.wav）。
旁白时间表只改两张表里的时间，表外的说明文字由人改。
"""

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import wave

import numpy as np


def read_wav24(path):
    with wave.open(path) as w:
        assert w.getsampwidth() == 3 and w.getnchannels() == 1, "只认 24 位单声道"
        sr, n = w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
    x = b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16)
    x = np.where(x >= 1 << 23, x - (1 << 24), x)
    return sr, x


def write_wav24(path, sr, x):
    x = x.astype(np.int32)
    u = np.where(x < 0, x + (1 << 24), x).astype(np.uint32)
    b = np.stack([(u & 0xFF), (u >> 8) & 0xFF, (u >> 16) & 0xFF], axis=1).astype(np.uint8).tobytes()
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(3)
        w.setframerate(sr)
        w.writeframes(b)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def r3(v):
    return round(v + 1e-9, 3)


def main():
    ap = argparse.ArgumentParser()
    for k in ["plan", "words-in", "tsv-in", "times-in", "words-out", "tsv-out", "times-out", "report"]:
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args()
    media = os.environ.get("RAYCHUI_MEDIA_ROOT")
    if not media:
        sys.exit("需要 RAYCHUI_MEDIA_ROOT")
    plan = json.load(open(a.plan, encoding="utf-8"))
    src = os.path.join(media, plan["source"])
    if sha256(src) != plan["source_sha256"]:
        sys.exit(f"{plan['source']} 的校验值与 pauses.json 不符，停下")
    sr, x = read_wav24(src)
    xf = x / float(1 << 23)

    rows = list(csv.DictReader(open(a.tsv_in, encoding="utf-8"), delimiter="\t"))
    words = [{"i": int(r["index"]), "p": r["paragraph"], "w": r["word"], "s": float(r["start"]), "e": float(r["end"])} for r in rows]
    assert [w["i"] for w in words] == list(range(1, len(words) + 1))

    # 20 毫秒滑动窗口能量（逐采样累加）
    win = int(sr * 0.02)
    c = np.concatenate([[0.0], np.cumsum(xf * xf)])

    ins = []
    for p in plan["pauses"]:
        k = p["after"]
        prev, nxt = words[k - 1], words[k]
        gap = r3(nxt["s"] - prev["e"])
        target = plan["beat"][p["level"]]
        add = r3(target - gap)
        if add < plan["min_add"]:
            sys.exit(f"第 {k} 词后原停顿 {gap} 秒，已够 {target} 秒，计划里不该有这一处")
        # 词边界的时间可能与实际声音差几十毫秒：在两侧词中点之间、边界前后一点的范围里找最安静处
        lo = max(prev["e"] - 0.15, (prev["s"] + prev["e"]) / 2)
        hi = min(nxt["s"] + 0.25, (nxt["s"] + nxt["e"]) / 2)
        a0, a1 = int(lo * sr), int(hi * sr) - win
        e = (c[a0 + win : a1 + win + 1] - c[a0 : a1 + 1]) / win
        j = a0 + int(np.argmin(e)) + win // 2
        level = 10 * np.log10(e.min() + 1e-12)
        # 最近的过零点（±2 毫秒内）
        r = int(sr * 0.002)
        seg = x[j - r : j + r + 1]
        zc = np.where(np.diff(np.signbit(seg)))[0]
        if len(zc):
            j = j - r + int(zc[np.argmin(np.abs(zc - r))]) + 1
        n_add = int(round(add * sr))
        assert abs(n_add - add * sr) < 1e-6, "新增时长须是整毫秒"
        ins.append({**p, "prev": prev["w"], "next": nxt["w"], "paragraph": prev["p"], "next_paragraph": nxt["p"],
                    "gap": gap, "add": add, "new_gap": r3(gap + add), "sample": j, "t_old": j / sr,
                    "level_db": round(float(level), 1), "n_add": n_add})
    ins.sort(key=lambda d: d["sample"])
    assert len({d["sample"] for d in ins}) == len(ins)

    # 写新整轨
    parts, last = [], 0
    for d in ins:
        parts += [x[last : d["sample"]], np.zeros(d["n_add"], dtype=np.int32)]
        last = d["sample"]
    parts.append(x[last:])
    y = np.concatenate(parts)
    out = os.path.join(media, plan["output"])
    write_wav24(out, sr, y)

    def shift(t):
        return sum(d["add"] for d in ins if d["t_old"] < t)

    # 词：句间停顿两侧的词按插入点归属，其余按词中点
    by_after = {d["after"]: d for d in ins}
    new = []
    for w in words:
        mid = (w["s"] + w["e"]) / 2
        sh = shift(mid)
        s, e = w["s"], w["e"]
        d = by_after.get(w["i"])  # 本词之后插了留白
        if d and e > d["t_old"]:
            e = d["t_old"]
        d = by_after.get(w["i"] - 1)  # 本词之前插了留白
        if d and s < d["t_old"]:
            s = d["t_old"]
        new.append({**w, "s": r3(s + sh), "e": r3(e + sh)})
    nmap = {w["i"]: w for w in new}

    # 原来两词紧挨着（词间不到 0.05 秒）的边界，插入留白后两侧都挨着停顿：
    # 按 #8 的做法用声音起落校准（-45 dBFS，5 毫秒一格）
    yf = y / float(1 << 23)
    hop = int(sr * 0.005)

    def lvl(t):
        i = int(t * sr)
        seg = yf[i : i + hop]
        return 20 * np.log10(np.sqrt((seg * seg).mean()) + 1e-12)

    for d in ins:
        if d["gap"] >= 0.05:
            continue
        t_new = d["t_old"] + shift(d["t_old"])
        t = t_new
        while lvl(t - 0.005) < -45:
            t -= 0.005
        nmap[d["after"]]["e"] = r3(t)
        t = t_new + d["add"]
        while lvl(t) < -45:
            t += 0.005
        nmap[d["after"] + 1]["s"] = r3(t)
        d["recalibrated"] = True

    # words.json：词换成新时间；胶带起止随首末词移动，留白前一条胶带按 #8 规则重算撤下时刻
    wj = json.load(open(a.words_in, encoding="utf-8"))
    idx = 0
    spans = []
    for s in wj["sentences"]:
        first = idx + 1
        for line in s["lines"]:
            for w in line:
                idx += 1
                o = words[idx - 1]
                assert w["text"] == o["w"] and abs(w["start"] - o["s"]) < 1e-6 and abs(w["end"] - o["e"]) < 1e-6, (idx, w, o)
                w["start"], w["end"] = nmap[idx]["s"], nmap[idx]["e"]
        spans.append((first, idx))
    assert idx == len(words)
    S = wj["sentences"]
    for si, s in enumerate(S):
        first, lastw = spans[si]
        s["start"] = r3(s["start"] + (nmap[first]["s"] - words[first - 1]["s"]))
        if lastw in by_after and si + 1 < len(S):
            nfirst = spans[si + 1][0]
            s["end"] = r3(min(nmap[lastw]["e"] + 0.35, nmap[nfirst]["s"] - 0.1))
        else:
            s["end"] = r3(s["end"] + (nmap[lastw]["e"] - words[lastw - 1]["e"]))
    for si in range(len(S) - 1):
        assert S[si]["end"] <= S[si + 1]["start"] + 1e-9, (si, S[si]["end"], S[si + 1]["start"])
    with open(a.words_out, "w", encoding="utf-8") as f:
        json.dump(wj, f, ensure_ascii=False, indent=1)
        f.write("\n")

    with open(a.tsv_out, "w", encoding="utf-8", newline="") as f:
        f.write("index\tparagraph\tword\tstart\tend\n")
        for w in new:
            f.write(f"{w['i']}\t{w['p']}\t{w['w']}\t{w['s']:.3f}\t{w['e']:.3f}\n")

    # 旁白时间表：两张表里的时刻按插入点后移
    def ms(s):
        m, rest = s.split(":")
        return int(m) * 60 + float(rest)

    def fmt(t):
        t = r3(t)
        return f"{int(t // 60):02d}:{t - 60 * int(t // 60):06.3f}"

    md = open(a.times_in, encoding="utf-8").read()
    end_old = len(x) / sr
    end_new = len(y) / sr

    def fix(m):
        t = ms(m.group(0))
        return fmt(end_new) if abs(t - end_old) < 0.0006 else fmt(t + shift(t))

    out_lines = []
    for line in md.split("\n"):
        if re.match(r"^\| (P\d\d|[A-L]) \|", line):
            line = re.sub(r"\d\d:\d\d\.\d\d\d", fix, line)
        out_lines.append(line)
    open(a.times_out, "w", encoding="utf-8").write("\n".join(out_lines))

    rep = {
        "source": plan["source"], "output": plan["output"], "output_sha256": sha256(out),
        "samples_old": int(len(x)), "samples_new": int(len(y)), "duration_old": end_old, "duration_new": end_new,
        "added_total": r3(sum(d["add"] for d in ins)),
        "pauses": [{k: d[k] for k in ["after", "paragraph", "next_paragraph", "prev", "next", "kind", "level", "gap", "add", "new_gap", "level_db", "why"]}
                   | {"sample_old": d["sample"], "t_old": round(d["t_old"], 4), "t_new": round(d["t_old"] + shift(d["t_old"]), 4)} for d in ins],
    }
    json.dump(rep, open(a.report, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"插入 {len(ins)} 处，共 {rep['added_total']} 秒；{end_old:.3f} → {end_new:.3f} 秒；{plan['output']} {rep['output_sha256']}")


if __name__ == "__main__":
    main()
