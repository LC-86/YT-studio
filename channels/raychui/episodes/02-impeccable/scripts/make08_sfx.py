# 卡 08：全片分镜要的 2 个新音效 + 62 个音效的对照表。
#   assets-v5/sfx/made/eraser-swipe.wav  F14 橡皮擦扫过纸面（自制合成，CC0 等同：本频道自制，无第三方素材）
#   assets-v5/sfx/made/phone-ring2.wav   L05 老式电话铃两下短响（自制合成）
#   assets-v5/sfx/sfx.json               全片制作卡 §3 的 62 条：时间、节拍、层、文件（大文件库相对路径）、时长、主击时刻
# 合成写法照 channels/raychui/sfx/make_sfx.py：48 kHz 双声道 16 bit，峰值 −1 dBFS，固定随机种子（重跑哈希不变）。
# 卡 08 不许进频道库，所以新音效只放本期 assets-v5/sfx/，不改 channels/raychui/sfx/CATALOG.md。
# 用法：RAYCHUI_MEDIA_ROOT=... uv run --quiet --with numpy python make08_sfx.py
import json, os, re, subprocess, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
CARD = HERE.parent / "storyboard" / "全片制作卡.md"
MEDIA = Path(os.environ["RAYCHUI_MEDIA_ROOT"])
OUT = MEDIA / "episodes/02-impeccable/assets-v5/sfx"
SR = 48000


def save(a, path):
    a = a / np.abs(a).max() * 10 ** (-1 / 20)
    st = np.stack([a, a], 1).astype(np.float32)
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_s16le", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-map_metadata", "-1", str(path)],
                   input=st.tobytes(), check=True)


def env_fade(a, fin=0.003, fout=0.02):
    n = len(a); i = int(fin * SR); o = int(fout * SR)
    a[:i] *= np.linspace(0, 1, i); a[n - o:] *= np.linspace(1, 0, o)
    return a


def bandpass(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * g, len(x))


def eraser(dur=0.5, seed=8081):
    """橡皮擦快速扫过纸面：高频粉噪声（2.5–8 kHz），扫动的粗糙感靠 60 Hz 左右的不规则颗粒调制，起得快、收得慢"""
    n = int(dur * SR); t = np.arange(n) / SR; rng = np.random.default_rng(seed)
    x = rng.standard_normal(n)
    x = bandpass(x, 2500, 8000)
    grain = np.abs(bandpass(rng.standard_normal(n), 30, 120)); grain = 0.55 + grain / grain.max()
    e = np.minimum(1, t / 0.035) * np.exp(-np.maximum(0, t - 0.08) / 0.16)
    return env_fade(x * grain * e)


def ring2(dur=0.5):
    """老式电话铃两下短响：铃锤约 22 Hz 敲两个铃碗（基频 900/1130 Hz，非谐波泛音弱），每下 0.14 秒，间隔 0.18 秒，压低 3 kHz 以上"""
    n = int(dur * SR); t = np.arange(n) / SR; a = np.zeros(n)
    for start in (0.0, 0.18):
        tt = t - start; on = (tt >= 0)
        burst = on * np.minimum(1, np.maximum(tt, 0) / 0.004) * np.where(tt < 0.14, 1, np.exp(-(tt - 0.14) / 0.05))
        clap = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 22 * np.maximum(tt, 0)))
        tone = sum(amp * np.sin(2 * np.pi * f * np.maximum(tt, 0)) for f, amp in ((900, 1.0), (1130, 0.8), (2480, 0.18), (3110, 0.1)))
        a += tone * clap * burst
    a = bandpass(a, 300, 3000)
    return env_fade(a)


def hit_time(path):
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    a = np.abs(np.frombuffer(pcm, np.float32)); w = int(0.01 * SR)
    sm = np.convolve(a, np.ones(w) / w, "same")
    return round(len(a) / SR, 3), round(int(np.argmax(sm >= 0.7 * sm.max())) / SR, 3)  # 主击＝包络第一次到峰值七成


NEW = {
    "made/eraser-swipe.wav": dict(fn=eraser, beat="F14", want=0.5, source="自制合成（make08_sfx.py eraser）", license="自制（本频道，无第三方素材）",
                                  sound="橡皮擦快速扫过纸面一下，高频沙沙声为主"),
    "made/phone-ring2.wav": dict(fn=ring2, beat="L05", want=0.5, source="自制合成（make08_sfx.py ring2）", license="自制（本频道，无第三方素材）",
                                 sound="老式电话铃很轻的两下短响，压低高频"),
}


def cues():
    txt = CARD.read_text()
    sec = txt[txt.index("## 3. 音效清单"):txt.index("**新做的音效")]
    rows = []
    for line in sec.splitlines():
        m = re.match(r"\|\s*([\d.]+)（[\d:.]+）\s*\|\s*(\w+)\s*\|\s*(重音|轻声)\s*\|(.*?)\|(.*?)\|\s*(-?\d+) dB\s*\|", line)
        if not m:
            continue
        at, beat, layer, ftxt, sound, db = m.groups()
        f = re.search(r"`([^`]+\.wav)`", ftxt)
        if f:
            p = f.group(1)
            lib = p if p.startswith("episodes/") else p  # sfx/kenney/... sfx/made/... 都是大文件库根目录相对路径
            new = False
        else:
            name = {"F14": "made/eraser-swipe.wav", "L05": "made/phone-ring2.wav"}[beat]
            lib = f"episodes/02-impeccable/assets-v5/sfx/{name}"; new = True
        rows.append(dict(at=float(at), beat=beat, layer=layer, file=lib, new=new, sound=sound.strip(), rel_db=int(db)))
    return rows


def main():
    info = {}
    for name, d in NEW.items():
        p = OUT / name
        save(d["fn"](), p)
        dur, hit = hit_time(p)
        info[name] = dict(beat=d["beat"], duration=dur, hit=hit, want=d["want"], source=d["source"], license=d["license"], sound=d["sound"])
        print(f"{name}: 时长 {dur} 秒（清单约 {d['want']} 秒），主击 {hit} 秒")
    rows = cues()
    for r in rows:
        p = MEDIA / r["file"]
        if p.exists():
            r["duration"], r["hit"] = hit_time(p)
        else:
            r["duration"] = r["hit"] = None
    missing = [r["file"] for r in rows if r["duration"] is None]
    data = dict(about="全片制作卡 §3 的 62 个音效。file 是大文件库（RAYCHUI_MEDIA_ROOT）相对路径；at 是文件开始时间（秒）；hit 是文件内主击时刻（秒）。",
                new=info, cues=rows)
    (OUT / "sfx.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    print(f"sfx.json：{len(rows)} 条，大文件库里找不到的文件：{missing or '无'}")
    if len(rows) != 62 or missing:
        sys.exit(1)


if __name__ == "__main__":
    main()
