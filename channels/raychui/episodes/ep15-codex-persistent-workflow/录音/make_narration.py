"""第十五期整期英文旁白母带（沿用第十四期 v5 语速稳态流程，不插读图停顿）：按段合成多条 → 转写选条 → 去首尾静音、统一响度 → 按段间停顿和独占留白拼成整轨。

在 Qwen3-TTS 运行环境的 Python 里跑（要 numpy；合成和转写也在同一环境，见 tts_worker.py）：

    <TTS 目录>/.venv/bin/python -I -B make_narration.py --takes 1 [--extra P03:4,P16:4]

输入：studio-b runs/ep15-codex-persistent-workflow/voiceover.txt（v1 共 51 段，空行分段，段号 P01…P51）；频道参考录音（主仓大文件库，只读）和逐字文本。
中间件：$RAYCHUI_TMP/ep15-narration/（每条合成和转写按文本与设置缓存，同样输入不重做）。
写出（WPM 按合成副本实读词数，选条 172–192，atempo 锁 0.97–1.03，数字之间补气口）：
- 本工作区 samples/raychui/channel-media/episodes/ep15-codex-persistent-workflow/narration/full.wav（/samples/ 已忽略，不进仓）（24 kHz、24 位、单声道，未插读图停顿）
- 同目录 picks.json：每段选用的条、种子、温度、语速、裁切、增益、在整轨的起止
- 同目录 synth-copy.txt：合成副本（只改读法，字词同定稿），逐段一行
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
REPO = Path(os.environ.get("YT_STUDIO_REPO", str(SRC.parents[3])))
TTS_DIR = Path("/Volumes/MySSD/20-Content/youtube/RayChui/_shared/voice-tests/local-tts-20261103")
TTS_PYTHON = TTS_DIR / ".venv/bin/python"
TTS_MODEL = TTS_DIR / "models/Qwen3-TTS-12Hz-1.7B-Base-bf16"
WHISPER = "mlx-community/whisper-large-v3-turbo"
MEDIA = Path(os.environ.get("RAYCHUI_MEDIA_ROOT", str(REPO / "samples/raychui/channel-media")))
REF_AUDIO = Path("/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media/voice/reference.mp3")  # 只读
REF_SHA = "668c36db964a44be2a1971db23e08570f62733099525e8e4261335495d07b4be"
EPISODE = "ep15-codex-persistent-workflow"
VOICEOVER = Path("/Volumes/MySSD/80-Runtime/studio-b/runs/ep15-codex-persistent-workflow/voiceover.txt")
OUT_DIR = MEDIA / "episodes" / EPISODE / "narration"
WORK = Path(os.environ.get("RAYCHUI_TMP", "/Volumes/MySSD/80-Runtime/tmp")) / "ep15-narration"

RATE = 24000
# v5 语速稳态（Owner 2026-12-15 关口 2）：WPM 一律按合成副本（数字、符号已展开）的实读词数计，
# 242.7% 算 7 个词（two hundred forty-two point seven percent），不再按稿面算 1 个。
# 目标 180 实读词/分，自然收选 172–192；atempo 只许 0.97–1.03 微调，超出就多抽新条，绝不暴力变速。
TARGET_WPM = 180.0
WPM_BAND = (172.0, 192.0)
TEMPO_LIMIT = (0.97, 1.03)
SILENCE_DB = -50.0
HEAD_PAD, TAIL_PAD = 0.04, 0.10
GAP_PARA = 0.40
GAP_SECTION = 0.55
GAP_TIGHT = 0.35
TIGHT: set[int] = set()
PARA_LUFS = -20.5

N_PARAS = 51
SECTIONS = {1: "B1 钩子", 4: "B2 全家共用储值卡", 11: "B3 主案例上车", 14: "B3 Security 站", 21: "B3 Meter 站", 26: "B3 Gate 站", 29: "B3 Transfer 站", 35: "B3 Freight 站", 41: "B4 泼冷水", 49: "B5 最小一步", 51: "B6 回扣"}
# 段内呼吸气口：(段号, 前一词, 后一词, 目标静音秒)。数字之间、限定语之前补足自然停顿，不挤数字。
# 前后词用正则整词匹配转写词（只留小写字母和数字；转写把 242.7% 写成 "242" ".7%"，54% 写成 "54%"）
# 段内气口：(段号, 前一词, 后一词, 目标静音秒)。相邻两组数字之间、限定语之前补足 0.25–0.35 秒，不挤数字。
# 转写把 78.5% 写成 "78" ".5%"（去标点后为 78、5），$0.40 写成 "40 cents"。
# manual-fix-1（副审 Attempt #1 抓出断词）：原规则在 prev 词尾前 0.25 秒到 next 词头后 0.25 秒里找「最长静段」补零，
# 这五处原条都没有自然停顿（natural 0.03），最长静段于是落在词内塞音闭塞上：to|kens、in|put、five|percent、com|pared。
# 现改为每处给出原条（take 文件）里人工核过的真实词界切点（秒）：5 ms 电平谷 ≤ -38 dBFS，谷前为上一词尾音
#（percent 的 t 除阻、tokens 的 s、input 的 t 除阻已结束），谷后紧接下一词元音。P46 times→compared 词界没有任何
# 低于 -32 dB 的谷（连读），唯一深谷是 compared 的 p 闭塞，故取消该处气口，保留原条自然读法。
# manual-fix-1 热修（Codex 实听复验）：句内补零哪怕落在词界，听感上仍把 percent、forty、input 的辅音切开，
# 故 P02、P37 彻底取消句内气口，让原条自然连读；原先插进去的静音总长原样挪到同段的句末真实静谷里
# （见 SENT_PADS），两段成品长度与 manual-fix-1 逐样本一致，其后全片时间轴、画面、字幕、音效零漂移。
BREATHS: list[tuple[int, str, str, float, float]] = []
# 句末补静音：(段号, 原条里句间静谷的切点秒, 该段成品锁定样本数)。在变速之后、切点处补零到锁定长度。
# P02 切在 "effort." 与 "That" 之间（原条 17.04–17.12 秒低于 -70 dBFS）；P37 切在 "tokens." 与 "So" 之间（12.32–12.65 秒为底噪 -60 dBFS 静谷）。
SENT_PADS: list[tuple[int, float, int]] = [(2, 17.08, 513120), (37, 12.45, 426669)]
HOLDS: list = []  # 母带不插读图停顿；停顿版另存 paced.wav
# 只改读法（读音表见 profile「读音与语速数据」与《口播拼写映射表.md》），稿面与字幕不变。按顺序替换，长词在前。
SYNTH_REPLACE: list[tuple[str, str]] = [
    (r"ChatGPT", "Chat G P T"), (r"GPT-6\.3", "GPT six point three"), (r"GPT-6\.2", "GPT six point two"),
    (r"OpenAI", "Open AI"), (r"78\.5%", "seventy-eight point five percent"), (r"67\.3%", "sixty-seven point three percent"),
    (r"\$0\.40", "forty cents"), (r"\$40\b", "forty dollars"), (r"\$8\b", "eight dollars"),
    (r"stdin/stdout", "standard in, standard out"), (r"--config", "config"), (r"\.env\b", "dot E N V"),
    (r"\benv\b", "E N V"), (r"\.codex\b", "dot codex"), (r"Node\.js", "Node J S"),
    (r"codex\.resumeThread\(\)", "codex dot resume thread"), (r"resumeThread\(\)", "resume thread"),
    (r"runStreamed\(\)", "run streamed"), (r"\brun\(\)", "run"), (r"item\.completed", "item dot completed"),
    (r"turn\.completed", "turn dot completed"), (r"event\.usage", "event dot usage"),
    (r"CODEX_THREAD_ID", "codex thread I D"), (r"CODEX_API_KEY", "codex A P I key"), (r"\bthread ID\b", "thread I D"),
    (r"default_permissions", "default permissions"), (r"action_required", "action required"),
    (r"workingDirectory", "working directory"), (r"skipGitRepoCheck", "skip Git repo check"), (r"outputSchema", "output schema"),
    (r"\bok\b", "okay"), (r":root\b", "colon root"), (r"\bTOML\b", "tommel"), (r"configOverrides", "config overrides"), (r"\bJSONL\b", "J S O N L"), (r"\bJSON\b", "Jason"),
    (r"\bAPI\b", "A P I"), (r"\bCLI\b", "C L I"), (r"\bSDK\b", "S D K"), (r"\bREADME", "read me"),
]


def paragraphs() -> list[str]:
    text = VOICEOVER.read_text(encoding="utf-8")
    paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", text) if p.strip()]
    if len(paras) != N_PARAS:
        sys.exit(f"配音稿应为 {N_PARAS} 段，现为 {len(paras)}")
    return paras


def synth_copy(p: str) -> str:
    for a, b in SYNTH_REPLACE:
        p = re.sub(a, b, p)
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
    if 2000 <= n < 2100 and n % 100 >= 10:
        return "twenty " + num_words(n % 100)
    return num_words(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + num_words(n % 1000))


def expand(word: str) -> list[str]:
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


SAME = {
    "its": "it's",
    "openai": "open ai",
    "openai's": "open ai's",
    "chatgpt": "chat g p t",
    "gpt": "g p t",
    "api": "a p i",
    "cli": "c l i",
    "sdk": "s d k",
    "jsonl": "j s o n l",
    "json": "jason",
    "env": "e n v",
    "readme": "read me",
    "readme's": "read me's",
    "id": "i d",
    "ok": "okay",
    "js": "j s",
    "stdin": "standard in",
    "stdout": "standard out",
    "runstreamed": "run streamed",
    "resumethread": "resume thread",
    "workingdirectory": "working directory",
    "skipgitrepocheck": "skip git repo check",
    "outputschema": "output schema",
    "codecs": "codex",
    "github": "git hub",
    "typescript": "type script",
}


def canon(tokens: list[str]) -> list[str]:
    s = " ".join(tokens)
    for a, b in SAME.items():
        s = re.sub(rf"\b{re.escape(a)}\b", b, s)
    return s.split()


def heard_tokens(words: list[dict]) -> list[str]:
    t = "".join(w["word"] for w in words)
    t = re.sub(r"(\d)\s+\.(\d)", r"\1.\2", t)
    return canon(norm_tokens(t))


def script_tokens(p: str) -> list[str]:
    return canon(norm_tokens(p))


def diff(script: list[str], heard: list[str]) -> list[str]:
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=script, b=heard, autojunk=False).get_opcodes():
        if tag != "equal":
            out.append(f"{tag}: 稿「{' '.join(script[i1:i2])}」 听「{' '.join(heard[j1:j2])}」")
    return out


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


def spoken_words(synth_text: str) -> int:
    """实读词数：按合成副本（数字已展开）空格计词。"""
    return len(synth_text.split())


def tempo_for(wpm: float) -> float:
    """在 0.97–1.03 内把实读语速往 172–192 收；带内原速。"""
    if wpm > WPM_BAND[1]:
        f = WPM_BAND[1] / wpm
    elif wpm < WPM_BAND[0]:
        f = WPM_BAND[0] / wpm
    else:
        return 1.0
    return min(max(f, TEMPO_LIMIT[0]), TEMPO_LIMIT[1])


def band_miss(wpm: float) -> float:
    """乘上允许倍率后离 172–192 还差多少词/分（0 = 可自然落带）。"""
    w = wpm * tempo_for(wpm)
    return max(0.0, WPM_BAND[0] - w, w - WPM_BAND[1])


def add_breaths(seg: np.ndarray, words: list[dict], offset: float, rules: list[tuple[str, str, float, float]]) -> tuple[np.ndarray, list]:
    """在 prev→next 两词的真实词界切点补零到目标气口长度。cut_at 为原条里的秒数（人工核过的电平谷），
    这里做两道防呆：切点必须落在 prev 词头之后、next 词头后 0.12 秒之内；切点 5 ms 电平 ≤ -38 dBFS。
    成品另由 verify_breaks（finalize 之后）按新逐词表核对静段不落在词内。"""
    toks = []
    for w in words:
        t = re.sub(r"[^a-z0-9]", "", w["word"].lower())
        if t:
            toks.append((t, w["start"] - offset, w["end"] - offset))
        elif toks:  # 单独的 "%" 之类并进前一词
            toks[-1] = (toks[-1][0], toks[-1][1], w["end"] - offset)
    inserts, report = [], []
    for prev, nxt, target, cut_at in rules:
        hit = None
        for i in range(len(toks) - 1):
            if re.fullmatch(prev, toks[i][0]) and re.fullmatch(nxt, toks[i + 1][0]) and not any(r[0] == i for r in inserts):
                hit = i
                break
        if hit is None:
            sys.exit(f"气口规则 {prev}→{nxt} 在转写里找不到")
        c = cut_at - offset
        if not (toks[hit][1] < c <= toks[hit + 1][1] + 0.12):
            sys.exit(f"气口 {prev}→{nxt} 切点 {cut_at} 不在两词词界附近（{toks[hit][1] + offset:.3f}–{toks[hit + 1][1] + offset:.3f}）")
        cut = int(round(c * RATE))
        n5 = int(0.005 * RATE)
        lv5 = 20 * np.log10(np.sqrt(np.mean(seg[cut - n5 // 2: cut + n5 // 2] ** 2)) + 1e-12)
        if lv5 > -38:
            sys.exit(f"气口 {prev}→{nxt} 切点电平 {lv5:.1f} dBFS，不是静谷")
        # 自然静段：切点两侧连续低于 -45 dBFS 的 5 ms 格
        have = 0.0
        for d in (-1, 1):
            k = 1
            while k < 40:
                a0 = cut + d * k * n5
                if 20 * np.log10(np.sqrt(np.mean(seg[min(a0, a0 + d * n5): max(a0, a0 + d * n5)] ** 2)) + 1e-12) > -45:
                    break
                k += 1
            have += (k - 1) * 0.005
        need = max(0.0, target - have)
        inserts.append((hit, cut, need))
        report.append(dict(between=f"{prev}→{nxt}", cut_take_sec=cut_at, cut_level_db=round(lv5, 1), natural=round(have, 3),
                           added=round(need, 3), total=round(have + need, 3)))
    for _, cut, need in sorted(inserts, key=lambda r: -r[1]):
        if need > 0:
            seg = np.concatenate([seg[:cut], np.zeros(int(round(need * RATE))), seg[cut:]])
    return seg, report


def tempo(x: np.ndarray, factor: float, work: Path, tag: str) -> np.ndarray:
    a, b = work / f"{tag}-in.wav", work / f"{tag}-out.wav"
    write_wav(a, x)
    ffmpeg("-i", str(a), "-af", f"atempo={factor:.5f}", "-ar", str(RATE), "-ac", "1", "-c:a", "pcm_s16le", str(b))
    return read_wav(b)


def run_worker(mode: str, job: dict) -> None:
    path = WORK / f"{mode}-job.json"
    path.write_text(json.dumps(job, ensure_ascii=False, indent=1))
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "TMPDIR": str(WORK)}
    env.setdefault("HF_HOME", "/Volumes/MySSD/80-Runtime/hf-cache")
    p = subprocess.run([str(TTS_PYTHON), "-I", "-B", str(HERE / "tts_worker.py"), mode, str(path)], env=env)
    if p.returncode:
        sys.exit(f"{mode} 失败（退出码 {p.returncode}）")


def take_spec(n: int, k: int) -> dict:
    return dict(k=k, seed=7300 + 313 * k + n, temperature=round(0.82 if k == 1 else 0.73 + 0.025 * (k % 5), 3))


def fp(text: str, spec: dict) -> str:
    import hashlib
    return hashlib.sha256(f"{TTS_MODEL.name}|{REF_SHA}|{text}|{spec['seed']}|{spec['temperature']}".encode()).hexdigest()[:12]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--takes", type=int, default=1)
    ap.add_argument("--extra", default="", help="给某几段加条，如 P03:4,P16:4（总条数）")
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
    counts = {n: args.takes for n in range(1, N_PARAS + 1)}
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

    picks_path = OUT_DIR / "picks.json"
    old = json.loads(picks_path.read_text()) if picks_path.exists() else {}
    repick = {int(x.lstrip("P")) for x in filter(None, args.repick.split(","))}
    forced = {int(a.lstrip("P")): int(b) for a, b in (x.split(":") for x in filter(None, args.force.split(",")))}
    picks = {}
    cand_report = {}
    for n, p in enumerate(paras, 1):
        st = script_tokens(plan[n]["text"])
        cands = []
        for s in plan[n]["specs"]:
            x = read_wav(Path(s["out"]))
            a, b = trim_bounds(x)
            heard = json.loads(Path(s["json"]).read_text())
            ht = heard_tokens(heard["words"])
            d = diff(st, ht)
            dur = (b - a) / RATE
            wpm = spoken_words(plan[n]["text"]) / dur * 60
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
            ok = [c for c in cands if c["longest_pause"] <= 0.6] or cands
            chosen = min(ok, key=lambda c: (len(c["diffs"]), round(band_miss(c["wpm"]), 1), abs(c["wpm"] - TARGET_WPM)))
        picks[key] = chosen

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
        c["prompted_diffs"] = diff(script_tokens(plan[n]["text"]), heard_tokens(json.loads(Path(c["prompted"]).read_text())["words"]))
    (WORK / "candidates.json").write_text(json.dumps(cand_report, ensure_ascii=False, indent=1))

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
        factor = tempo_for(c["wpm"])
        assert TEMPO_LIMIT[0] <= factor <= TEMPO_LIMIT[1], (key, factor)
        breaths = []
        rules = [(pv, nx, t, c) for m, pv, nx, t, c in BREATHS if m == n]
        if rules:
            seg, breaths = add_breaths(seg, json.loads(Path(c["transcript"]).read_text())["words"], a / RATE, rules)
        if factor != 1.0:
            seg = tempo(seg, factor, seg_dir, key)
        for m, cut_at, lock in SENT_PADS:
            if m != n:
                continue
            cut = int(round((cut_at - a / RATE) / factor * RATE))
            n5 = int(0.005 * RATE)
            lv5 = 20 * np.log10(np.sqrt(np.mean(seg[cut - n5 // 2: cut + n5 // 2] ** 2)) + 1e-12)
            pad = lock - len(seg)
            if lv5 > -50 or not 0 <= pad < int(0.8 * RATE):
                sys.exit(f"{key} 句末补静音不成立：切点电平 {lv5:.1f} dBFS，需补 {pad} 样本")
            seg = np.concatenate([seg[:cut], np.zeros(pad), seg[cut:]])
            breaths.append(dict(sentence_pad_at_take_sec=cut_at, cut_level_db=round(lv5, 1), added=round(pad / RATE, 4), locked_samples=lock))
        tmpf = seg_dir / f"{key}.wav"
        write_wav(tmpf, seg)
        lufs, _ = loudness(tmpf)
        gain = PARA_LUFS - lufs
        seg = seg * 10 ** (gain / 20)
        write_wav(tmpf, seg)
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
                              raw_wpm=c["wpm"], spoken_words=spoken_words(plan[n]["text"]), tempo=round(factor, 5),
                              final_wpm=round(c["wpm"] * factor, 1), in_band=band_miss(c["wpm"]) == 0, breaths=breaths, trim_samples=c["trim"], gain_db=round(gain, 2),
                              lufs_before=lufs, holds_inside=[], diffs=c["diffs"], prompted_diffs=c["prompted_diffs"],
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
                          tempo_changed={k: v["tempo"] for k, v in out_picks.items() if v["tempo"] != 1.0},
                          tempo_range=[min(v["tempo"] for v in out_picks.values()), max(v["tempo"] for v in out_picks.values())],
                          off_band={k: v["final_wpm"] for k, v in out_picks.items() if not v["in_band"]},
                          paras_with_diffs=bad), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
