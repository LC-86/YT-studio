"""从 outro.txt 重做片尾结束语：合成录音 → 选条 → 调速、去首尾静音、对齐整轨响度 → 逐词时间 → 字幕句 → outro.json。

    channels/raychui/outro/make            # 用法见同目录 README.md

改了 outro.txt（或 performance.json）重跑这一条命令即可。合成和转写在本机 Qwen3-TTS 运行环境里只读调用
（tts_helper.py，环境见同目录 README.md「改文字、重录、重渲」）；其余处理用 ffmpeg 和 numpy。

写出（都在本目录，录音在大文件库）：
- $RAYCHUI_MEDIA_ROOT/outro/outro.wav：结束语录音，格式同频道整轨（24 kHz、24 位、单声道）
- words.json：逐词时间，画布底座 words.json 格式，时间相对录音开头
- outro.json：结束语这一组数据（录音、字幕、前景小炸的表演和位置），时间相对结束语开头
- media.sha256：结束语用到的大文件清单（章程格式），重录时只换录音那一行
- 录音记录.md：本次合成的种子、选条、调速、响度、对齐抽查结果
中间件（几条合成、转写）放 --work 目录（默认本机工作目录下的 raychui-outro/<指纹>，见 tools/workdir），按文本和设置的指纹缓存，同样的输入不重做。
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parents[2] / "tools/workdir"))  # 本机工作目录的约定
from workroot import WorkDirError, require_disk, work_root  # noqa: E402

CHANNEL = HERE.parent  # channels/raychui
# 本机依赖（主编放行，只读调用，带 -I -B；该目录其余内容不读）
TTS_DIR = Path(os.environ.get("RAYCHUI_TTS_DIR", "."))
TTS_PYTHON = TTS_DIR / ".venv/bin/python"
TTS_MODEL = TTS_DIR / "models/Qwen3-TTS-12Hz-1.7B-Base-bf16"
WHISPER = "mlx-community/whisper-large-v3-turbo"

RATE = 24000  # 同本期整轨
TARGET_WPM = 178.0  # #8 后期处理的语速
WPM_TOLERANCE = 0.03  # 语速差在 3% 以内不调速
SILENCE_DB = -50.0  # 去首尾静音的门限（#8 停顿按 -50 dBFS 计）
EDGE_DB = -45.0  # 词前后有停顿时，按声音起落校准起止的门限（#11 同）
HEAD_PAD, TAIL_PAD = 0.04, 0.10  # 去静音后首尾留的秒数
PAUSE = 0.10  # 两词之间空出这么多秒算停顿
SPLIT = 0.10  # 两词相接处有这么长的静音，算作停顿拆开
MIN_TALK = 0.8  # 两个手势之间空出不到这么多秒，就不放下手讲话，上一个手势一直做到下一个
TAPE_LEAD, TAPE_TAIL, TAPE_GAP = 0.1, 0.35, 0.1  # 字幕胶带：首词前、末词后、下一条前（同期目录 words.json）
ONE_LINE, MAX_LINE = 52, 60  # 52 字符以内排一行，每行不超过 60
OUT_WAV_REL = "outro/outro.wav"
TOKENS: list[str] = []  # 定稿的词（edges 按字母数重分时用）


# ---------- 文本 ----------
def read_text() -> str:
    lines = [l.strip() for l in (HERE / "outro.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    if len(lines) != 1:
        sys.exit(f"outro.txt 要正好一行文字（现在 {len(lines)} 行）")
    return lines[0]


def tokens(text: str) -> list[str]:
    """按空格切词，单独的破折号并进前一个词（底座说明：可以把破折号并进前一个词）。"""
    out: list[str] = []
    for w in text.split():
        if re.fullmatch(r"[—–-]+", w) and out:
            out[-1] += " " + w
        else:
            out.append(w)
    return out


def norm(w: str) -> str:
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))


def display(w: str) -> str:
    """字幕上的写法：撇号用弯引号，同本期 words.json。"""
    return w.replace("'", "’")


# ---------- 合成与转写（运行环境里执行） ----------
def takes_spec(n: int) -> list[dict]:
    # 取种规则同 #8（第 k 条种子 7300+313k+段号，温度第 1 条 0.82、其余 0.73+0.025×(k mod 5)）；结束语记作第 43 段
    return [dict(k=k, seed=7300 + 313 * k + 43, temperature=round(0.82 if k == 1 else 0.73 + 0.025 * (k % 5), 3))
            for k in range(1, n + 1)]


def run_helper(mode: str, job: dict, work: Path) -> None:
    path = work / f"{mode}-job.json"
    path.write_text(json.dumps(job, ensure_ascii=False, indent=1))
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "TMPDIR": str(work)}
    # 转写模型的缓存放 MySSD：没设 HF_HOME 时跟 XDG_CACHE_HOME（本机是 /Volumes/MySSD/80-Runtime/dev-cache/xdg）
    env.setdefault("HF_HOME", str(Path(os.environ.get("XDG_CACHE_HOME", work)) / "huggingface"))
    proc = subprocess.run([str(TTS_PYTHON), "-I", "-B", str(HERE / "tts_helper.py"), mode, str(path)],
                          capture_output=True, text=True, env=env)
    if proc.returncode:
        sys.exit(f"{mode} 失败：\n{proc.stdout[-2000:]}\n{proc.stderr[-4000:]}")


def transcribe(items: list[tuple[Path, Path]], text: str, work: Path) -> None:
    todo = [dict(audio=str(a), out=str(o)) for a, o in items if not o.exists()]
    if todo:
        run_helper("transcribe", dict(model=WHISPER, prompt=text, items=todo), work)


# ---------- 音频 ----------
def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        assert w.getnchannels() == 1 and w.getframerate() == RATE, path
        width = w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if width == 2:
        return np.frombuffer(raw, "<i2").astype(np.float64) / 32768.0
    if width == 3:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
        v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        return np.where(v >= 1 << 23, v - (1 << 24), v).astype(np.float64) / float(1 << 23)
    raise ValueError(f"{path}: {width * 8} 位")


def write_wav16(path: Path, x: np.ndarray) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def levels(x: np.ndarray, win: float = 0.005) -> np.ndarray:
    """每 win 秒一格的电平（dBFS）。"""
    n = int(RATE * win)
    m = len(x) // n
    rms = np.sqrt(np.mean(x[: m * n].reshape(m, n) ** 2, axis=1) + 1e-12)
    return 20 * np.log10(rms)


def trim(x: np.ndarray) -> tuple[np.ndarray, float]:
    """去掉首尾静音（低于 SILENCE_DB），留 HEAD_PAD / TAIL_PAD。返回去掉的开头秒数。"""
    lv = levels(x, 0.01)
    loud = np.nonzero(lv > SILENCE_DB)[0]
    a = max(0, int((loud[0] * 0.01 - HEAD_PAD) * RATE))
    b = min(len(x), int(((loud[-1] + 1) * 0.01 + TAIL_PAD) * RATE))
    return x[a:b], a / RATE


def ffmpeg(*args: str) -> str:
    proc = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-y", *args], capture_output=True, text=True)
    if proc.returncode:
        sys.exit(f"ffmpeg 失败：{' '.join(args)}\n{proc.stderr[-2000:]}")
    return proc.stderr


def loudness(path: Path, start: float | None = None, end: float | None = None) -> tuple[float, float]:
    """(综合响度 LUFS, 真峰值 dBTP)"""
    cut = [] if start is None else ["-ss", f"{start:.3f}", "-to", f"{end:.3f}"]
    err = ffmpeg(*cut, "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-")
    summary = err[err.rfind("Summary:"):]
    i = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summary).group(1))
    tp = float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summary).group(1))
    return i, tp


# ---------- 对齐 ----------
def spoken(heard: list[dict]) -> list[dict]:
    """转写里只有标点的“词”（例如单独的破折号）并进前一个词。"""
    out: list[dict] = []
    for w in heard:
        if not norm(w["word"]) and out:
            out[-1] = dict(out[-1], end=max(out[-1]["end"], w["end"]))
        elif norm(w["word"]):
            out.append(dict(w))
    return out


def align(toks: list[str], heard: list[dict]) -> tuple[list[list[float]], int]:
    """把转写的词时间对到定稿的词上；对不上的按字母数在相邻已知时间之间分。返回 [[起, 止]…] 和对上的词数。"""
    a = [norm(t) for t in toks]
    b = [norm(w["word"]) for w in heard]
    times: list[list[float] | None] = [None] * len(toks)
    matched = 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
            for i, j in zip(range(i1, i2), range(j1, j2)):
                times[i] = [heard[j]["start"], heard[j]["end"]]
                matched += tag == "equal"
    i = 0
    while i < len(toks):
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(toks) and times[j] is None:
            j += 1
        lo = times[i - 1][1] if i else 0.0
        hi = times[j][0] if j < len(toks) else (heard[-1]["end"] if heard else lo + 0.3 * (j - i))
        weights = [max(1, len(norm(t))) for t in toks[i:j]]
        acc = lo
        for k, wgt in zip(range(i, j), weights):
            d = (hi - lo) * wgt / sum(weights)
            times[k] = [acc, acc + d]
            acc += d
        i = j
    return times, matched  # type: ignore[return-value]


def edges(x: np.ndarray, times: list[list[float]]) -> tuple[list[list[float]], list[dict]]:
    """前后有停顿的词，起止按声音起落（高于 EDGE_DB）校准。返回新的时间和每处校准的记录。"""
    lv = levels(x)  # 5 ms 一格
    step = 0.005
    loud = lv > EDGE_DB
    out = [list(t) for t in times]
    log = []
    n = len(out)
    # 转写常把词间的停顿算进前一个词：两词相接处附近有一段至少 SPLIT 秒的静音，就把边界拆到静音两头
    for i in range(n - 1):
        if out[i + 1][0] - out[i][1] > PAUSE:
            continue
        a = int(max(out[i][0] + 0.05, out[i][1] - 0.35) / step)
        b = int(min(out[i + 1][1] - 0.05, out[i + 1][0] + 0.35) / step)
        best, run = None, 0
        for k in range(a, min(b, len(loud))):
            run = run + 1 if not loud[k] else 0
            if run * step >= SPLIT and (best is None or run > best[1]):
                best = (k - run + 1, run)
        # 静音前面这个词自己要有声音（至少 60 ms），否则静音其实在它前面，交给下面按起落校准起点
        if best is not None and loud[int(out[i][0] / step):best[0]].sum() * step >= 0.06:
            k0, length = best
            while k0 + length < len(loud) and not loud[k0 + length]:
                length += 1
            log.append(dict(word=i, edge="split", heard=round(out[i][1], 3), sound=round(k0 * step, 3)))
            out[i][1] = round(k0 * step, 3)
            out[i + 1][0] = round((k0 + length) * step, 3)
    for i in range(n):
        gap_before = i == 0 or out[i][0] - out[i - 1][1] > PAUSE
        gap_after = i == n - 1 or out[i + 1][0] - out[i][1] > PAUSE
        if gap_before:
            lo = max(0.0, out[i][0] - 0.25) if i == 0 else max(out[i - 1][1], out[i][0] - 0.25)
            hi = min(out[i][1], out[i][0] + 0.2)
            a, b = int(lo / step), int(hi / step)
            idx = [k for k in range(a, b) if loud[k:k + 4].all()]  # 连续 20 ms 有声
            if idx:
                new = round(idx[0] * step, 3)
                log.append(dict(word=i, edge="start", heard=round(out[i][0], 3), sound=new))
                out[i][0] = new
        if gap_after:
            lo = max(out[i][0], out[i][1] - 0.2)
            hi = (len(x) / RATE) if i == n - 1 else min(out[i + 1][0], out[i][1] + 0.3)
            a, b = int(lo / step), int(hi / step)
            idx = [k for k in range(a, min(b, len(loud))) if loud[k]]
            if idx:
                new = round((idx[-1] + 1) * step, 3)
                log.append(dict(word=i, edge="end", heard=round(out[i][1], 3), sound=new))
                out[i][1] = new
    # 起点校准后只剩一点点的词（转写把它的起点放进了前面的静音），和紧接着的下一个词按字母数重分
    for i in range(n - 1):
        if out[i][1] - out[i][0] < 0.06 and out[i + 1][0] - out[i][1] <= PAUSE:
            a, b = out[i][0], out[i + 1][1]
            wa, wb = max(1, len(norm(TOKENS[i]))), max(1, len(norm(TOKENS[i + 1])))
            mid = round(a + (b - a) * wa / (wa + wb), 3)
            log.append(dict(word=i, edge="share", heard=round(out[i][1], 3), sound=mid))
            out[i][1] = mid
            out[i + 1][0] = mid
    for i in range(1, n):  # 不倒序、不重叠
        out[i][0] = max(out[i][0], out[i - 1][0])
        out[i - 1][1] = min(out[i - 1][1], max(out[i][0], out[i - 1][0]))
    return [[round(a, 3), round(max(a, b), 3)] for a, b in out], log


# ---------- 字幕 ----------
def split_lines(words: list[str]) -> list[list[int]] | None:
    """一条胶带分行：52 字符以内一行；否则两行，挑两行长度最接近、最好断在标点后的位置；放不下返回 None。"""
    text = lambda ws: " ".join(ws)
    if len(text(words)) <= ONE_LINE:
        return [list(range(len(words)))]
    best = None
    for k in range(1, len(words)):
        a, b = text(words[:k]), text(words[k:])
        if len(a) > MAX_LINE or len(b) > MAX_LINE:
            continue
        cost = abs(len(a) - len(b)) - (12 if re.search(r"[,;:—–.!?]$", words[k - 1]) else 0)
        if best is None or cost < best[0]:
            best = (cost, k)
    if best is None:
        return None
    return [list(range(best[1])), list(range(best[1], len(words)))]


def tapes(toks: list[str]) -> list[list[list[int]]]:
    """按句末标点分句，一句一条胶带；两行放不下的在最靠中间的逗号处拆成两条。返回每条胶带的分行（词序号）。"""
    sentences, cur = [], []
    for i, t in enumerate(toks):
        cur.append(i)
        if re.search(r"[.!?][\"”’']?$", t):
            sentences.append(cur)
            cur = []
    if cur:
        sentences.append(cur)
    out = []

    def place(idx: list[int]):
        lines = split_lines([toks[i] for i in idx])
        if lines is not None:
            out.append([[idx[j] for j in line] for line in lines])
            return
        commas = [j for j in range(1, len(idx)) if re.search(r"[,;:—–]$", toks[idx[j - 1]])] or list(range(1, len(idx)))
        k = min(commas, key=lambda j: abs(j - len(idx) / 2))
        place(idx[:k])
        place(idx[k:])

    for s in sentences:
        place(s)
    return out


def words_json(toks: list[str], times: list[list[float]], duration: float) -> dict:
    groups = tapes(toks)
    sentences = []
    for gi, g in enumerate(groups):
        first, last = g[0][0], g[-1][-1]
        start = max(0.0, times[first][0] - TAPE_LEAD)
        if sentences:
            start = max(start, sentences[-1]["end"])
        end = times[last][1] + TAPE_TAIL
        if gi + 1 < len(groups):
            end = min(end, times[groups[gi + 1][0][0]][0] - TAPE_GAP)
        end = min(max(end, times[last][1]), duration)
        sentences.append(dict(start=round(start, 3), end=round(end, 3), lines=[
            [dict(text=display(toks[i]), start=times[i][0], end=times[i][1]) for i in line] for line in g]))
    return dict(version=1, sentences=sentences)


# ---------- 表演 ----------
def performance(words: dict, perf: dict) -> dict:
    """performance.json + 逐词时间 → outro.json 的 front 和总长（时间相对结束语开头）。"""
    flat = [w for s in words["sentences"] for line in s["lines"] for w in line]
    at = perf["speechAt"]
    end_speech = at + flat[-1]["end"]
    duration = round(end_speech + perf["tail"], 3)
    jump = perf["jump"]
    facing = perf["facing"]
    actions = [dict(action=jump["action"], facing=facing, start=0.0, end=jump["duration"])]
    cur = 0
    for g in perf["gestures"]:
        hit = next((i for i in range(cur, len(flat)) if norm(flat[i]["text"]).startswith(g["word"])), None)
        if hit is None:
            sys.exit(f"performance.json：手势 {g['action']} 要对准的词“{g['word']}”在结束语里找不到（按顺序找）")
        cur = hit + 1
        start = round(at + flat[hit]["start"] - g["lead"], 3)
        prev = actions[-1]
        least = jump["duration"] if prev is actions[0] else prev["start"] + perf.get("minGap", 0.3)
        if start < least:
            sys.exit(f"performance.json：手势 {g['action']}（{start} 秒）离上一个动作太近，至少要到 {least:.3f} 秒")
        if prev["end"] > start or (prev is not actions[0] and start - prev["end"] < MIN_TALK):
            prev["end"] = start  # 上一个手势还没做完，或做完到下一个之间太短（手放下又抬起），就一直做到下一个
        elif prev["end"] < start:  # 做完了，中间讲话
            actions.append(dict(action=perf["between"], facing=facing, start=prev["end"], end=start))
        actions.append(dict(action=g["action"], facing=facing, start=start,
                            end=duration if g.get("toEnd") else round(start + perf["gestureHold"], 3)))
    if actions[-1]["end"] < duration:
        actions.append(dict(action=perf["between"], facing=facing, start=actions[-1]["end"], end=duration))
    for x in actions:
        x["end"] = round(min(x["end"], duration), 3)
    stand = perf["stand"]
    keys = [dict(t=jump["takeoff"], **{"from": "canvas"}),
            dict(t=jump["land"], x=stand["x"], y=stand["y"], height=stand["height"], hop=jump["hop"], ease="linear")]
    front = dict(frame=perf["frame"], resolution=perf["resolution"], actions=actions, keys=keys)
    if "backdrop" in perf:  # 身后全景虚化（底座 front.backdrop），时间相对结束语开头
        front["backdrop"] = dict(perf["backdrop"])
    if "buttons" in perf:  # 结束语按钮（底座 front.buttons）：每个按钮在说到它的词那一刻被点
        b = perf["buttons"]
        items = []
        for it in b["items"]:
            hit = next((w for w in flat if norm(w["text"]).startswith(it["word"])), None)
            if hit is None:
                sys.exit(f"performance.json：按钮 {it['id']} 要对准的词“{it['word']}”在结束语里找不到")
            items.append({k: v for k, v in it.items() if k != "word"} | dict(at=round(at + hit["start"], 3)))
        front["buttons"] = dict(**{k: v for k, v in b.items() if k != "items"}, items=items)
    # 音效：对准某个动作开始后 offset 秒（重录后手势时刻变了，音效跟着动作走）
    sfx = []
    for x in perf.get("sfx", []):
        act = next((a for a in actions if a["action"] == x["action"]), None)
        if act is None:
            sys.exit(f"performance.json：音效 {x['src']} 要对准的动作 {x['action']} 在表演里没有")
        at = round(act["start"] + x["offset"], 3)
        if not 0 <= at < duration:
            sys.exit(f"performance.json：音效 {x['src']}（{at} 秒）落在结束语之外（0–{duration} 秒）")
        sfx.append(dict(src=x["src"], at=at, volume=x["volume"]))
    return dict(duration=duration, speechEnd=round(end_speech, 3), front=front, sfx=sorted(sfx, key=lambda x: x["at"]))


def perform_lines(outro: dict) -> list[str]:
    """录音记录里“小炸的表演”一节（含音效）。"""
    lines = ["## 小炸的表演（相对结束语开头）", "", f"录音从 {outro['voice']['at']} 秒开始，口播在 {outro['speechEnd']} 秒说完，结束语共 {outro['duration']} 秒。", ""]
    for act in outro["front"]["actions"]:
        lines.append(f"- {act['start']:.3f}–{act['end']:.3f}　`{act['action']}`（{act['facing']}）")
    if outro.get("sfx"):
        lines += ["", "音效（素材取大文件库，音量同正片）：", ""]
        lines += [f"- {x['at']:.3f}　`{x['src']}`　音量 {x['volume']}" for x in outro["sfx"]]
    return lines


def outro_doc(text: str, voice: dict, show: dict) -> dict:
    doc = dict(version=1, text=text, voice=voice, words="words.json", duration=show["duration"], speechEnd=show["speechEnd"], front=show["front"])
    if show["sfx"]:
        doc["sfx"] = show["sfx"]
    return doc


def perform_only() -> None:
    """只按 performance.json 重算表演和音效：录音、逐词时间不动（沿用现有 words.json 和 outro.json 的 voice）。"""
    words = json.loads((HERE / "words.json").read_text())
    old = json.loads((HERE / "outro.json").read_text())
    show = performance(words, json.loads((HERE / "performance.json").read_text()))
    outro = outro_doc(old["text"], old["voice"], show)
    (HERE / "outro.json").write_text(json.dumps(outro, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    rec = HERE / "录音记录.md"
    head = rec.read_text(encoding="utf-8").split("## 小炸的表演")[0]
    rec.write_text(head + "\n".join(perform_lines(outro)) + "\n", encoding="utf-8")
    print(f"完成：outro.json（{outro['duration']} 秒，{len(outro['front']['actions'])} 个动作、{len(show['sfx'])} 条音效），录音记录.md 的表演一节")


# ---------- 主流程 ----------
def main() -> None:
    ap = argparse.ArgumentParser(description="从 outro.txt 重做片尾结束语（录音、逐词时间、outro.json）")
    ap.add_argument("--takes", type=int, default=4, help="合成几条（默认 4）")
    ap.add_argument("--take", type=int, help="指定用第几条（默认：逐词转写对上定稿、语速最接近 178 词/分的那条）")
    ap.add_argument("--work", type=Path, help="中间件目录（默认本机工作目录 RAYCHUI_TMP 的 raychui-outro 下按指纹建，RAYCHUI_OUTRO_WORK 可改）")
    ap.add_argument("--reference-track", type=Path, help="对齐响度用的整轨（重录时必给；第一期用的是 $RAYCHUI_MEDIA_ROOT/episodes/01-page-three/narration/full-final-paced.wav）")
    ap.add_argument("--reference-words", type=Path, help="整轨的逐词时间表，只含正文（取末尾几句的时段；重录时必给）")
    ap.add_argument("--reference-sentences", type=int, default=4, help="取整轨末尾几句对齐响度（默认 4）")
    ap.add_argument("--perform-only", action="store_true", help="只按 performance.json 重算表演和音效（录音、逐词时间不动，不需要 TTS 环境）")
    a = ap.parse_args()
    if a.perform_only:
        perform_only()
        return

    media = os.environ.get("RAYCHUI_MEDIA_ROOT")
    if not media:
        sys.exit("需要环境变量 RAYCHUI_MEDIA_ROOT（频道大文件库）")
    if not os.environ.get("RAYCHUI_TTS_DIR") or not TTS_PYTHON.is_file() or not TTS_MODEL.is_dir():
        sys.exit("请将 RAYCHUI_TTS_DIR 指向包含 .venv 和 models 的本地语音环境")
    media = Path(media)
    if a.reference_track is None or a.reference_words is None:
        sys.exit("重录结束语要给 --reference-track 和 --reference-words：对齐响度用的整轨和它只含正文的逐词时间表（见 README.md）")
    ref_track = a.reference_track
    ref_audio = media / "voice/reference.mp3"
    ref_text = (CHANNEL / "voice/reference.txt").read_text(encoding="utf-8").strip()
    text = read_text()
    toks = tokens(text)
    spec = takes_spec(a.takes)

    key = hashlib.sha256(json.dumps([text, str(TTS_MODEL), ref_text, hashlib.sha256(ref_audio.read_bytes()).hexdigest(),
                                     spec], ensure_ascii=False).encode()).hexdigest()[:16]
    # 中间件不放内置盘（主编规定，#14）：默认放本机工作目录下，--work 或 RAYCHUI_OUTRO_WORK 可另指
    try:
        own = a.work or os.environ.get("RAYCHUI_OUTRO_WORK")
        if a.work:
            work = require_disk(a.work)
        else:
            work = (require_disk(own) if own else work_root() / "raychui-outro") / key
    except WorkDirError as err:
        sys.exit(str(err))
    work.mkdir(parents=True, exist_ok=True)
    print(f"中间件：{work}")

    # 1. 合成
    missing = [s for s in spec if not (work / f"take{s['k']}.wav").exists()]
    if missing:
        print(f"合成 {len(missing)} 条…")
        run_helper("synth", dict(model=str(TTS_MODEL), ref_audio=str(ref_audio), ref_text=ref_text, text=text,
                                 takes=[dict(seed=s["seed"], temperature=s["temperature"],
                                             out=str(work / f"take{s['k']}.wav")) for s in missing]), work)

    # 2. 转写每条，选条
    transcribe([(work / f"take{s['k']}.wav", work / f"take{s['k']}.json") for s in spec], text, work)
    rows = []
    for s in spec:
        heard = spoken(json.loads((work / f"take{s['k']}.json").read_text())["words"])
        got = [norm(w["word"]) for w in heard]
        exact = got == [norm(t) for t in toks]
        span = heard[-1]["end"] - heard[0]["start"] if heard else 1.0
        rows.append(dict(**s, exact=exact, heard=" ".join(w["word"].strip() for w in heard),
                         wpm=round(len(toks) / span * 60, 1), raw_seconds=round(len(read_wav(work / f"take{s['k']}.wav")) / RATE, 3)))
    if a.take:
        chosen = next(r for r in rows if r["k"] == a.take)
    else:
        ok = [r for r in rows if r["exact"]]
        if not ok:
            sys.exit("没有一条的转写和定稿逐词一致：\n" + "\n".join(f"第 {r['k']} 条：{r['heard']}" for r in rows))
        chosen = min(ok, key=lambda r: (abs(r["wpm"] - TARGET_WPM), r["k"]))
    print(f"选用第 {chosen['k']} 条（种子 {chosen['seed']}，温度 {chosen['temperature']}，{chosen['wpm']} 词/分）")

    # 3. 调速、去首尾静音、对齐响度
    src = work / f"take{chosen['k']}.wav"
    tempo = TARGET_WPM / chosen["wpm"]  # atempo 的倍数：小于 1 放慢
    if abs(tempo - 1) > WPM_TOLERANCE:
        stretched = work / f"take{chosen['k']}-tempo.wav"
        ffmpeg("-i", str(src), "-af", f"atempo={tempo:.5f}", "-ar", str(RATE), "-ac", "1", "-c:a", "pcm_s16le", str(stretched))
        src = stretched
    else:
        tempo = 1.0
    x, _ = trim(read_wav(src))
    trimmed = work / "trimmed.wav"
    write_wav16(trimmed, x)
    ref_words = json.loads(a.reference_words.read_text())["sentences"]
    tail = [w for s in ref_words[-a.reference_sentences:] for line in s["lines"] for w in line]
    ref_i, ref_tp = loudness(ref_track, tail[0]["start"], tail[-1]["end"])
    own_i, _ = loudness(trimmed)
    gain = ref_i - own_i
    out_wav = media / OUT_WAV_REL
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_wav.with_name(out_wav.name + ".part.wav")
    ffmpeg("-i", str(trimmed), "-af", f"volume={gain:.3f}dB", "-ar", str(RATE), "-ac", "1", "-c:a", "pcm_s24le",
           "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", str(tmp))
    os.replace(tmp, out_wav)
    fin_i, fin_tp = loudness(out_wav)
    final = read_wav(out_wav)
    seconds = round(len(final) / RATE, 3)
    print(f"录音 {seconds} 秒，{fin_i} LUFS（整轨末尾 {a.reference_sentences} 句 {ref_i} LUFS），真峰值 {fin_tp} dBTP -> {out_wav}")

    # 4. 逐词时间：转写成品；另用前面垫 0.6 秒静音的一份再转写一次，作抽查的对照
    padded = work / "final-padded.wav"
    write_wav16(padded, np.concatenate([np.zeros(int(0.6 * RATE)), final]))
    final16 = work / "final.wav"
    write_wav16(final16, final)
    for p in (work / "final.json", work / "final-padded.json"):
        p.unlink(missing_ok=True)
    transcribe([(final16, work / "final.json"), (padded, work / "final-padded.json")], text, work)
    heard = spoken(json.loads((work / "final.json").read_text())["words"])
    other = [dict(w, start=w["start"] - 0.6, end=w["end"] - 0.6) for w in spoken(json.loads((work / "final-padded.json").read_text())["words"])]
    TOKENS[:] = toks
    raw_times, matched = align(toks, heard)
    times, edge_log = edges(final, raw_times)
    other_times, other_matched = align(toks, other)

    # 抽查：两词相连的边界与另一次转写比；前后有停顿的边界看声音起落校准动了多少
    joined = []
    for i in range(1, len(toks)):
        if times[i][0] - times[i - 1][1] <= PAUSE:
            joined.append(abs(times[i][0] - other_times[i][0]))
    words = words_json(toks, times, seconds)
    (HERE / "words.json").write_text(json.dumps(words, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # 5. outro.json
    perf = json.loads((HERE / "performance.json").read_text())
    show = performance(words, perf)
    digest = hashlib.sha256(out_wav.read_bytes()).hexdigest()
    outro = outro_doc(text, dict(src=OUT_WAV_REL, at=perf["speechAt"], seconds=seconds, sha256=digest), show)
    (HERE / "outro.json").write_text(json.dumps(outro, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    # 清单里录音那一行换成新的，按钮图和音效的行照旧
    manifest = HERE / "media.sha256"
    kept = [l for l in manifest.read_text().splitlines() if l.strip() and l.split("  ", 1)[1] != OUT_WAV_REL] if manifest.exists() else []
    manifest.write_text("\n".join([f"{digest}  {OUT_WAV_REL}", *kept]) + "\n")

    # 6. 记录
    write_record(dict(text=text, rows=rows, chosen=chosen, tempo=tempo, seconds=seconds, gain=gain, ref_i=ref_i,
                      ref_tp=ref_tp, fin_i=fin_i, fin_tp=fin_tp, matched=matched, other_matched=other_matched,
                      n=len(toks), joined=joined, edge_log=edge_log, toks=toks, times=times, digest=digest,
                      ref_n=a.reference_sentences, words=words, outro=outro))
    print(f"完成：words.json（{len(words['sentences'])} 条胶带、{len(toks)} 词）、outro.json（{outro['duration']} 秒）、media.sha256、录音记录.md")


def write_record(r: dict) -> None:
    c = r["chosen"]
    lines = [
        "# 结束语录音记录",
        "",
        "由 `make` 生成，每次重做覆盖。改文字或表演后重跑，这里随之更新。",
        "",
        f"**文字**　{r['text']}",
        "",
        "## 合成与选条",
        "",
        "本机 Qwen3-TTS 12Hz 1.7B Base（MLX bf16），RayChui 参考录音 `voice/reference.mp3` 及逐字文本 `channels/raychui/voice/reference.txt`，"
        "整段一个生成段。取种规则同 #8：第 k 条种子 7300+313k+43（结束语记作第 43 段），温度第 1 条 0.82、其余 0.73+0.025×(k mod 5)。",
        "",
        "| 条 | 种子 | 温度 | 原长（秒） | 语速（词/分） | 转写与定稿逐词一致 |",
        "|---:|---:|---:|---:|---:|---|",
    ]
    for row in r["rows"]:
        lines.append(f"| {row['k']} | {row['seed']} | {row['temperature']} | {row['raw_seconds']} | {row['wpm']} | {'是' if row['exact'] else '否：' + row['heard']} |")
    lines += [
        "",
        f"选用第 {c['k']} 条：转写与定稿逐词一致的几条里语速最接近每分钟 {TARGET_WPM:g} 词（#8 后期处理的语速）。",
        "",
        "## 后期处理",
        "",
        f"- 调速：{'按每分钟 %g 词调成 %.3f 倍时长（ffmpeg atempo %.5f）' % (TARGET_WPM, 1 / r['tempo'], r['tempo']) if r['tempo'] != 1 else '语速差在 3%% 以内，不调速'}。",
        f"- 去首尾静音：低于 {SILENCE_DB:g} dBFS 的首尾去掉，留开头 {HEAD_PAD} 秒、结尾 {TAIL_PAD} 秒。成品 {r['seconds']} 秒。",
        f"- 响度：对齐本期整轨末尾 {r['ref_n']} 句（{r['ref_i']} LUFS），增益 {r['gain']:+.2f} dB；成品 {r['fin_i']} LUFS，真峰值 {r['fin_tp']} dBTP。",
        "- 格式同本期整轨：24 kHz、24 位、单声道 PCM WAV。",
        f"- SHA-256 `{r['digest']}`，登记在本目录 `media.sha256`。",
        "",
        "## 逐词时间与抽查",
        "",
        f"转写成品，按定稿对齐：{r['matched']}/{r['n']} 词与转写逐词对上（另一次转写 {r['other_matched']}/{r['n']}）。前后有停顿的词，起止按声音起落（{EDGE_DB:g} dBFS）校准。",
        "",
        f"- 两个相连词之间的边界（{len(r['joined'])} 处）：与另一次独立转写比对（那次在录音前垫了 0.6 秒静音，换了截取方式），"
        f"最大偏差 {max(r['joined']) if r['joined'] else 0:.3f} 秒，平均 {sum(r['joined']) / max(1, len(r['joined'])):.3f} 秒。",
        f"- 前后有停顿的边界（{len(r['edge_log'])} 处，其中 {sum(e['edge'] == 'split' for e in r['edge_log'])} 处是转写把停顿算进了前一个词、按静音拆开的，{sum(e['edge'] == 'share' for e in r['edge_log'])} 处是起点挪到声音起点后和下一个词按字母数重分的）："
        f"都按声音起落校准，转写给的位置与声音起落相差最大 {max((abs(e['heard'] - e['sound']) for e in r['edge_log']), default=0):.3f} 秒。",
        "",
        "| 词 | 起 | 止 |",
        "|---|---:|---:|",
    ]
    for t, (a, b) in zip(r["toks"], r["times"]):
        lines.append(f"| {display(t)} | {a:.3f} | {b:.3f} |")
    lines += ["", "## 字幕胶带", ""]
    for s in r["words"]["sentences"]:
        lines.append(f"- {s['start']:.3f}–{s['end']:.3f}：" + " / ".join(" ".join(w["text"] for w in line) for line in s["lines"]))
    lines += [""] + perform_lines(r["outro"])
    (HERE / "录音记录.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
