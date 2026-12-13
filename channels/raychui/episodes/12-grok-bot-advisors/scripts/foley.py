"""第 12 期手帐桌拟音。按 50ms K 加权峰值对齐 voice-master.wav（重音 -15.5~-16 dB，轻声 -21~-23 dB）。"""
import sys
import wave
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mix import SR, load, kweight, speech_db  # noqa: E402
from assets import OUT, root  # noqa: E402


def make_sounds():
    v = speech_db(load(OUT.parent / "narration/voice-master.wav"))
    rng = np.random.default_rng(12)

    def timed(sec):
        return np.arange(round(SR * sec)) / SR

    def noise(t):
        return rng.normal(0, 1, len(t))

    def hit(t, f):
        return (np.sin(6.283 * f * t) + 0.38 * np.sin(6.283 * f * 2.74 * t) + 0.35 * noise(t)) * np.exp(-t * 54)

    def make(key, x, rel):
        win = SR // 20
        a = kweight(x)
        level = 10 * np.log10(np.max(np.convolve(a * a, np.ones(win) / win, "valid")) + 1e-12)
        y = np.int16(np.clip(x * 10 ** ((v + rel - level) / 20), -1, 1) * 32767)
        with wave.open(str(OUT / (key + ".wav")), "wb") as w:
            w.setparams((1, 2, SR, len(y), "NONE", "not compressed"))
            w.writeframes(y.tobytes())

    # 轻声：手写笔划、纸页翻动、纸卡滑入
    t = timed(0.65)
    pencil = noise(t) * np.sin(np.pi * t / 0.65) ** 2 * (0.14 + 0.06 * np.sin(42 * t))
    make("pencil", pencil, -22.0)

    t = timed(0.58)
    s = load(root() / "sfx/kenney/book-flip-1.wav")
    paper = np.interp(t, np.linspace(0, 0.58, len(s)), s)
    make("page_turn", paper + 0.05 * noise(t) * np.sin(np.pi * t / 0.58) ** 3, -21.5)

    t = timed(0.55)
    shove = load(root() / "sfx/kenney/card-shove-1.wav")
    slide = np.interp(t, np.linspace(0, 0.55, len(shove)), shove)
    make("card_slide", slide, -22.0)

    # 重音：黄铜卡落座、木质印章拍下、重卡拍落
    t = timed(0.45)
    place = load(root() / "sfx/kenney/card-place-3.wav")
    card_heavy = np.interp(t, np.linspace(0, 0.45, len(place)), place)
    make("card_place", card_heavy, -15.8)

    t = timed(0.50)
    stamp = hit(t, 132) + 0.42 * hit(t, 330) + 0.25 * np.roll(hit(t, 198), round(0.08 * SR))
    make("stamp_hit", stamp, -15.6)

    t = timed(0.40)
    brass = hit(t, 760) + 0.45 * hit(t, 1140) * np.exp(-t * 28)
    make("brass_click", brass, -16.0)


if __name__ == "__main__":
    make_sounds()
    print("Generated ep12 foley wavs in", OUT)
