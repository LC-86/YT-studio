"""第三期整期英文旁白：按段合成多条 → 转写选条 → 去首尾静音、统一响度 → 按段间停顿和独占留白拼成整轨。

在 Qwen3-TTS 运行环境的 Python 里跑（要 numpy；合成和转写也在同一环境，见 tts_worker.py）：

    <TTS 目录>/.venv/bin/python -I -B make_narration.py [--takes 4] [--extra P03:4,P16:4]

输入：同目录上一级的《英文配音稿.txt》（43 段，空行分段，段号 P01…P43）；频道参考录音和逐字文本。
中间件：$RAYCHUI_TMP/ep07-narration/（每条合成和转写按文本与设置缓存，同样输入不重做）。
写出：
- $RAYCHUI_MEDIA_ROOT/episodes/07-hooks/narration/full.wav（24 kHz、24 位、单声道）
- 同目录 picks.json：每段选用的条、种子、温度、语速、裁切、增益、在整轨的起止
- 同目录 synth-copy.txt：合成副本（只改读法，字词同定稿），逐段一行
局部重录：删掉 picks 里那段的锁定（--repick P12）或加条（--extra P12:4），重跑即可，其余段的选条和音频不变。
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
REPO = Path(os.environ.get("YT_STUDIO_REPO", "/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio"))
TTS_DIR = Path("/Volumes/MySSD/20-Content/youtube/RayChui/_shared/voice-tests/local-tts-20261103")
TTS_PYTHON = TTS_DIR / ".venv/bin/python"
TTS_MODEL = TTS_DIR / "models/Qwen3-TTS-12Hz-1.7B-Base-bf16"
WHISPER = "mlx-community/whisper-large-v3-turbo"
MEDIA = Path(os.environ.get("RAYCHUI_MEDIA_ROOT", str(REPO / "samples/raychui/channel-media")))
REF_AUDIO = MEDIA / "voice/reference.mp3"
REF_SHA = "668c36db964a44be2a1971db23e08570f62733099525e8e4261335495d07b4be"
EPISODE = "07-hooks"
OUT_DIR = MEDIA / "episodes" / EPISODE / "narration"
WORK = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep07-narration"

RATE = 24000
TARGET_WPM = 186.0  # 第一期最终整轨段内语速中位数（words.json 按段实测 185.9）
WPM_BAND = (165.0, 205.0)  # 选中条的段内语速在此区间外才调速，调到区间边上（第一期段内语速 163–235 词/分，这里收窄两头）
SILENCE_DB = -50.0
HEAD_PAD, TAIL_PAD = 0.04, 0.10
GAP_PARA = 0.70  # 段间停顿：第一期段间停顿中位数 0.70 秒
GAP_SECTION = 1.00  # 换章节时，或上一段以问句收尾（追问后留半拍；第一期这两类段间停顿都是 1.0 秒）
GAP_TIGHT = 0.35  # 下一段直接接着上一段的最后一句（第一期这类 0.2–0.5 秒）
TIGHT: set[int] = set()
PARA_LUFS = -20.5  # 每段统一到这个响度（第一期登记整轨 -20.52 LUFS）

# 章节起始段（第 04 步审稿：冷开场、第 1–7 章、片中订阅句、收尾）
SECTIONS = {1: "开场", 3: "1", 8: "2", 10: "3", 14: "订阅", 15: "4", 20: "5", 27: "6", 34: "7", 38: "8", 42: "收尾"}

# 独占留白（第 04 步审稿「读图」）：(段号, 在哪个词之后；None 表示段末, 留白总秒数，含自然停顿，只计一次)
HOLDS = [
    (16, None, 1.0),  # 前后顺序图四个点
    (21, None, 2.0),  # 第一张请求卡
    (25, "file#2", 1.0),  # 红杆和文件名
    (39, "eleven.", 1.0),  # 两条尺
]

# 合成副本的读法替换（字词归属不变，只改拼写让模型读对）。依据见《本期讲述提示.md》
SYNTH_REPLACE = [
    ("Claude Code", "Clawd Code"),  # 频道读音表
    ("CLAUDE.md", "Clawd dot M D"),  # 读音表文件名读法
    ("dot Claude", "dot Clawd"), ("Env files", "E N V files"),  # P24：env 逐字母读，避免听成 end
    ("PostToolUse", "post tool use"), ("PreToolUse", "pre tool use"), ("SessionStart", "session start"),
    ("npm run lint", "N P M run lint"),
    ("August 2026", "August twenty twenty-six"),
]


# ---------- 文本 ----------
def paragraphs() -> list[str]:
    text = (SRC / "英文配音稿.txt").read_text(encoding="utf-8")
    paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", text) if p.strip()]
    if len(paras) != 43:
        sys.exit(f"配音稿应为 43 段，现为 {len(paras)}")
    return paras


def synth_copy(p: str) -> str:
    for a, b in SYNTH_REPLACE:
        p = p.replace(a, b)
    return p


ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def num_words(n: int) -> str:
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000:
        return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + num_words(n % 100))
    if 2000 <= n < 2100 and n % 100 >= 10:  # 年份：twenty twenty-two
        return "twenty " + num_words(n % 100)
    return num_words(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + num_words(n % 1000))


def expand(word: str) -> list[str]:
    """转写里的数字、百分号、点号写法展开成词，便于和定稿逐词比较。"""
    w = word.lower().replace("’", "'").replace("-", " ").replace("%", " percent")
    out = []
    for t in w.split():
        m = re.fullmatch(r"\$?(\d+)(?:\.(\d+))?([a-z']*)[.,!?;:\"]*", t.strip("\"“”'(),"))
        if m:
            out += num_words(int(m.group(1))).split()
            if m.group(2):
                out += ["point"] + [ONES[int(c)] for c in m.group(2)]
            if m.group(3):
                out.append(m.group(3))
            continue
        out += [x for x in re.split(r"[^a-z0-9']+", t) if x]
    return out


def norm_tokens(text: str) -> list[str]:
    toks = []
    for w in text.split():
        toks += expand(w)
    return [t.strip("'") for t in toks if t.strip("'")]


# 同音或写法差异，比较时视为一致（转写拼写问题，不是读错）
SAME = {
    "nightowl": "night owl", "pingpal": "ping pal", "nightwatch": "night watch", "ok": "okay",
    "productmd": "product dot m d", "agentsmd": "agents dot m d", "md": "m d", "3d": "three d",
    "ux": "u x", "sms": "s m s", "am": "a m", "a.m": "a m", "craftfloor": "craft floor",
    "clawd": "claude", "posttooluse": "post tool use", "pretooluse": "pre tool use", "sessionstart": "session start", "npm": "n p m", "ts": "t s", "e n v": "env", "aitone": "ai tone", "github": "git hub", "eff": "f", "builder.io": "builder dot i o", "builderio": "builder dot i o", "moveclip": "move clip", "move clip()": "move clip", "opus": "opus", "rereroll": "re roll", "reroll": "re roll", "cofounder": "co founder",
    "everyone": "every one", "handpicked": "hand picked", "homepage": "home page", "grey": "gray", "it's": "its",
}


def heard_tokens(words: list[dict]) -> list[str]:
    """转写整段拼起来再展开：转写会把 99.99 拆成「99」「.99」、把 PRODUCT.md 写成 product.md 或「product, .md」。"""
    t = "".join(w["word"] for w in words)
    t = re.sub(r"(\d)\s+\.(\d)", r"\1.\2", t)
    t = re.sub(r"(\w)[,\s]*\.md\b", r"\1 dot md", t, flags=re.I)
    t = re.sub(r"(^|[\s\w])\.(json|env|ts|claude)\b", r"\1 dot \2", t, flags=re.I)
    return canon(norm_tokens(t))


def canon(tokens: list[str]) -> list[str]:
    s = " ".join(tokens)
    for a, b in SAME.items():
        s = re.sub(rf"\b{re.escape(a)}\b", b, s)
    return s.split()


def script_tokens(p: str) -> list[str]:
    p = p.replace("CLAUDE.md", "claude dot m d").replace("August 2026", "August 2026")
    p = p.replace("PRODUCT.md", "product dot m d").replace("AGENTS.md", "agents dot m d").replace("3D", "three d")
    p = p.replace("a.m.", "a m").replace("UX", "u x").replace("SMS", "s m s")
    return canon(norm_tokens(p))


def diff(script: list[str], heard: list[str]) -> list[str]:
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=script, b=heard, autojunk=False).get_opcodes():
        if tag != "equal":
            out.append(f"{tag}: 稿「{' '.join(script[i1:i2])}」 听「{' '.join(heard[j1:j2])}」")
    return out


# ---------- 音频 ----------
def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        assert w.getnchannels() == 1 and w.getframerate() == RATE, path
        raw = w.readframes(w.getnframes())
        width = w.getsampwidth()
    if width == 2:
        return np.frombuffer(raw, "<i2").astype(np.float64) / 32768.0
    b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
    v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
    return np.where(v >= 1 << 23, v - (1 << 24), v).astype(np.float64) / float(1 << 23)


def write_wav(path: Path, x: np.ndarray, bits: int = 16) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part.wav")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(1)
        w.setframerate(RATE)
        if bits == 16:
            w.setsampwidth(2)
            w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
        else:
            v = np.round(np.clip(x, -1, 1 - 1 / (1 << 23)) * (1 << 23)).astype(np.int32)
            b = np.stack([v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF], axis=1).astype(np.uint8)
            w.setsampwidth(3)
            w.writeframes(b.tobytes())
    tmp.rename(path)


def levels(x: np.ndarray, win: float) -> np.ndarray:
    n = int(RATE * win)
    m = len(x) // n
    return 20 * np.log10(np.sqrt(np.mean(x[: m * n].reshape(m, n) ** 2, axis=1) + 1e-12))


def trim_bounds(x: np.ndarray) -> tuple[int, int]:
    lv = levels(x, 0.01)
    loud = np.nonzero(lv > SILENCE_DB)[0]
    a = max(0, int((loud[0] * 0.01 - HEAD_PAD) * RATE))
    b = min(len(x), int(((loud[-1] + 1) * 0.01 + TAIL_PAD) * RATE))
    return a, b


def ffmpeg(*args: str) -> str:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-y", *args], capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"ffmpeg 失败：{' '.join(args)}\n{p.stderr[-2000:]}")
    return p.stderr


def loudness(path: Path) -> tuple[float, float]:
    err = ffmpeg("-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-")
    s = err[err.rfind("Summary:"):]
    i = float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1))
    tp = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", s).group(1)
    return i, float(tp)


def tempo(x: np.ndarray, factor: float, work: Path, tag: str) -> np.ndarray:
    """保音调变速，factor>1 变快。"""
    a, b = work / f"{tag}-in.wav", work / f"{tag}-out.wav"
    write_wav(a, x)
    ffmpeg("-i", str(a), "-af", f"atempo={factor:.5f}", "-ar", str(RATE), "-ac", "1", "-c:a", "pcm_s16le", str(b))
    return read_wav(b)


# ---------- 合成与转写 ----------
def run_worker(mode: str, job: dict) -> None:
    path = WORK / f"{mode}-job.json"
    path.write_text(json.dumps(job, ensure_ascii=False, indent=1))
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "TMPDIR": str(WORK)}
    env.setdefault("HF_HOME", "/Volumes/MySSD/80-Runtime/hf-cache")  # 转写模型缓存（画布底座 README 同）
    p = subprocess.run([str(TTS_PYTHON), "-I", "-B", str(HERE / "tts_worker.py"), mode, str(path)], env=env)
    if p.returncode:
        sys.exit(f"{mode} 失败（退出码 {p.returncode}）")


def take_spec(n: int, k: int) -> dict:
    # 取种规则同第一期 #8：第 k 条种子 7300+313k+段号；温度第 1 条 0.82，其余 0.73+0.025×(k mod 5)
    return dict(k=k, seed=7300 + 313 * k + n, temperature=round(0.82 if k == 1 else 0.73 + 0.025 * (k % 5), 3))


def fp(text: str, spec: dict) -> str:
    import hashlib
    return hashlib.sha256(f"{TTS_MODEL.name}|{REF_SHA}|{text}|{spec['seed']}|{spec['temperature']}".encode()).hexdigest()[:12]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--takes", type=int, default=4)
    ap.add_argument("--extra", default="", help="给某几段加条，如 P03:8,P16:6（总条数）")
    ap.add_argument("--repick", default="", help="重新选条的段，如 P12,P30")
    ap.add_argument("--force", default="", help="指定选条，如 P12:3")
    args = ap.parse_args()

    for d in (WORK, OUT_DIR):
        if not Path("/Volumes/MySSD").is_dir():
            sys.exit("MySSD 未挂载")
        d.mkdir(parents=True, exist_ok=True)
    import hashlib
    if hashlib.sha256(REF_AUDIO.read_bytes()).hexdigest() != REF_SHA:
        sys.exit("参考录音校验值不符")
    ref_text = (REPO / "channels/raychui/voice/reference.txt").read_text(encoding="utf-8").strip()

    paras = paragraphs()
    counts = {n: args.takes for n in range(1, 44)}
    for item in filter(None, args.extra.split(",")):
        k, v = item.split(":")
        counts[int(k.lstrip("P"))] = int(v)

    takes_dir = WORK / "takes"
    takes_dir.mkdir(exist_ok=True)
    items, plan = [], {}
    for n, p in enumerate(paras, 1):
        text = synth_copy(p)
        specs = []
        for k in range(1, counts[n] + 1):
            s = take_spec(n, k)
            s["out"] = str(takes_dir / f"P{n:02d}-k{k}-{fp(text, s)}.wav")
            s["json"] = s["out"].replace(".wav", ".json")
            specs.append(s)
        plan[n] = dict(text=text, specs=specs)
        todo = [dict(seed=s["seed"], temperature=s["temperature"], out=s["out"]) for s in specs if not Path(s["out"]).exists()]
        if todo:
            items.append(dict(id=f"P{n:02d}", text=text, takes=todo))
    if items:
        run_worker("synth", dict(model=str(TTS_MODEL), ref_audio=str(REF_AUDIO), ref_text=ref_text, items=items))
    tr = [dict(audio=s["out"], out=s["json"]) for n in plan for s in plan[n]["specs"] if not Path(s["json"]).exists()]
    if tr:
        run_worker("transcribe", dict(model=WHISPER, items=tr))

    # ---------- 选条 ----------
    picks_path = OUT_DIR / "picks.json"
    old = json.loads(picks_path.read_text()) if picks_path.exists() else {}
    repick = {int(x.lstrip("P")) for x in filter(None, args.repick.split(","))}
    forced = {int(a.lstrip("P")): int(b) for a, b in (x.split(":") for x in filter(None, args.force.split(",")))}
    picks = {}
    cand_report = {}
    for n, p in enumerate(paras, 1):
        st = script_tokens(p)
        cands = []
        for s in plan[n]["specs"]:
            x = read_wav(Path(s["out"]))
            a, b = trim_bounds(x)
            heard = json.loads(Path(s["json"]).read_text())
            ht = heard_tokens(heard["words"])
            d = diff(st, ht)
            dur = (b - a) / RATE
            wpm = len(p.split()) / dur * 60
            # 段内最长静音（防止中途卡住或长停）
            lv = levels(x[a:b], 0.01)
            quiet = lv < -45
            longest, run = 0, 0
            for q in quiet:
                run = run + 1 if q else 0
                longest = max(longest, run)
            cands.append(dict(k=s["k"], seed=s["seed"], temperature=s["temperature"], file=s["out"], transcript=s["json"],
                              diffs=d, dur=round(dur, 3), wpm=round(wpm, 1), longest_pause=round(longest * 0.01, 2),
                              trim=[a, b]))
        cand_report[f"P{n:02d}"] = [{k: v for k, v in c.items() if k not in ("file", "transcript", "trim")} for c in cands]
        key = f"P{n:02d}"
        if n in forced:
            chosen = next(c for c in cands if c["k"] == forced[n])
        elif key in old and n not in repick and any(c["k"] == old[key]["k"] for c in cands):
            chosen = next(c for c in cands if c["k"] == old[key]["k"])
        else:
            ok = [c for c in cands if c["longest_pause"] <= 1.2] or cands
            chosen = min(ok, key=lambda c: (len(c["diffs"]), abs(c["wpm"] - TARGET_WPM)))
        picks[key] = chosen
    # 选中的条再按定稿作提示转写一次：句中留白按它找词；剩下的差异用它作第二意见
    ptr = []
    for n, p in enumerate(paras, 1):
        c = picks[f"P{n:02d}"]
        c["prompted"] = c["transcript"].replace(".json", ".prompted.json")
        if not Path(c["prompted"]).exists():
            ptr.append(dict(audio=c["file"], out=c["prompted"], prompt=p))
    if ptr:
        run_worker("transcribe", dict(model=WHISPER, items=ptr))
    for n, p in enumerate(paras, 1):
        c = picks[f"P{n:02d}"]
        c["prompted_diffs"] = diff(script_tokens(p), heard_tokens(json.loads(Path(c["prompted"]).read_text())["words"]))
    (WORK / "candidates.json").write_text(json.dumps(cand_report, ensure_ascii=False, indent=1))

    # ---------- 处理并拼接 ----------
    seg_dir = WORK / "segments"
    seg_dir.mkdir(exist_ok=True)
    holds = {(n, w): t for n, w, t in HOLDS}
    track: list[np.ndarray] = []
    pos = 0
    out_picks = {}
    for n, p in enumerate(paras, 1):
        key = f"P{n:02d}"
        c = picks[key]
        x = read_wav(Path(c["file"]))
        a, b = c["trim"]
        seg = x[a:b]
        factor = 1.0
        if c["wpm"] > WPM_BAND[1]:
            factor = WPM_BAND[1] / c["wpm"]
        elif c["wpm"] < WPM_BAND[0]:
            factor = WPM_BAND[0] / c["wpm"]
        if factor != 1.0:
            seg = tempo(seg, factor, seg_dir, key)
        # 句中独占留白：在指定词后的静音最低点切开，补足到规定总秒数
        inserted = []
        heard = json.loads(Path(c["prompted"]).read_text())["words"]
        for (hn, word), total in holds.items():
            if hn != n or word is None:
                continue
            base, _, occ = word.partition("#")
            occ = int(occ or 1)
            target = re.sub(r"[^a-z]", "", base.lower())
            idx = [i for i, w in enumerate(heard) if re.sub(r"[^a-z]", "", w["word"].lower()) == target]
            if len(idx) < occ:
                sys.exit(f"{key} 转写里找不到第 {occ} 个「{base}」，无法放留白")
            i = idx[occ - 1]
            t0 = (heard[i]["end"] - a / RATE) / factor
            t1 = (heard[i + 1]["start"] - a / RATE) / factor if i + 1 < len(heard) else t0 + 0.3
            # 在 [t0-0.05, t1+0.05] 内找 10 ms 最静的一格
            lv = levels(seg, 0.01)
            lo, hi = max(0, int((t0 - 0.05) * 100)), min(len(lv), int((t1 + 0.05) * 100) + 1)
            cut_cell = lo + int(np.argmin(lv[lo:hi]))
            # 静音段的起止（-45 dBFS）
            s0 = cut_cell
            while s0 > 0 and lv[s0 - 1] < -45:
                s0 -= 1
            s1 = cut_cell
            while s1 + 1 < len(lv) and lv[s1 + 1] < -45:
                s1 += 1
            natural = (s1 + 1 - s0) * 0.01
            add = max(0.0, total - natural)
            cut = int((cut_cell + 0.5) * 0.01 * RATE)
            seg = np.concatenate([seg[:cut], np.zeros(int(add * RATE)), seg[cut:]])
            inserted.append(dict(after=word, natural=round(natural, 2), added=round(add, 2), total=total))
        # 统一响度
        tmpf = seg_dir / f"{key}.wav"
        write_wav(tmpf, seg)
        lufs, _ = loudness(tmpf)
        gain = PARA_LUFS - lufs
        seg = seg * 10 ** (gain / 20)
        write_wav(tmpf, seg)
        # 段前停顿
        if n > 1:
            hold_end = holds.get((n - 1, None))
            if hold_end:
                gap = hold_end
            elif n in SECTIONS or paras[n - 2].rstrip('"”').endswith("?"):
                gap = GAP_SECTION
            elif n in TIGHT:
                gap = GAP_TIGHT
            else:
                gap = GAP_PARA
            track.append(np.zeros(int(round(gap * RATE))))
            pos += int(round(gap * RATE))
        start = pos
        track.append(seg)
        pos += len(seg)
        out_picks[key] = dict(k=c["k"], seed=c["seed"], temperature=c["temperature"], take_file=Path(c["file"]).name,
                              raw_wpm=c["wpm"], tempo=round(factor, 5), trim_samples=c["trim"], gain_db=round(gain, 2),
                              lufs_before=lufs, holds_inside=inserted, diffs=c["diffs"], prompted_diffs=c["prompted_diffs"],
                              start=round(start / RATE, 3), end=round(pos / RATE, 3),
                              hold_after=holds.get((n, None)))
    tail = int(0.3 * RATE)
    track.append(np.zeros(tail))
    full = np.concatenate(track)
    write_wav(WORK / "full-16.wav", full)
    lufs, tp = loudness(WORK / "full-16.wav")
    full = full * 10 ** ((PARA_LUFS - lufs) / 20)
    write_wav(OUT_DIR / "full.wav", full, bits=24)
    lufs, tp = loudness(OUT_DIR / "full.wav")
    picks_path.write_text(json.dumps(out_picks, ensure_ascii=False, indent=1))
    (OUT_DIR / "synth-copy.txt").write_text("\n".join(f"P{n:02d}\t{plan[n]['text']}" for n in plan) + "\n")
    bad = {k: v["diffs"] for k, v in out_picks.items() if v["diffs"]}
    print(json.dumps(dict(duration=round(len(full) / RATE, 3), lufs=lufs, true_peak=tp,
                          tempo_changed=[k for k, v in out_picks.items() if v["tempo"] != 1.0],
                          paras_with_diffs=bad), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
