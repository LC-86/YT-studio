"""从整轨切出试听片段，统一响度后内嵌进一个本机可直接打开的 HTML。在 Qwen3-TTS 运行环境的 Python 里跑。

    <TTS 目录>/.venv/bin/python -I -B make_listen_page.py

写：上一级选题目录《读音与开场试听.html》（单文件，音频以 MP3 内嵌，file:// 直接打开）。
"""
from __future__ import annotations

import base64
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_narration as mn  # noqa: E402

CLIP_LUFS = -16.0  # 试听片段统一响度
OUT = mn.SRC / "读音与开场试听.html"
WORK = mn.WORK / "listen"

CLIPS = [
    dict(id="open", title="开场 P01–P04", paras=("P01", "P04"), group="开场语气",
         text="P01–P04 全文（约 50 秒）",
         qs=["听 P01 的「According to the tester」：你听出这是在转述别人的测试，而不是讲述者自己做的吗？",
             "P02「Honestly, it's good.」听起来是真心夸，还是像反讽？",
             "P03 说到「then Nightowl」后停了 2 秒，再说「and the page still works every time」：这 2 秒配上画面换名够不够看清？不配画面单听，会不会像卡住了？",
             "P03 结尾听到的是「the moment you closed the tab」还是「close the tab」？（转写四次里有一次听成 close）",
             "P04 结尾你能说出「about two minutes」和「more than an hour」分别对应哪一版吗？"]),
    dict(id="p24", title="P24 · Dieter Rams", paras=("P24", "P24"), group="读音",
         text="Dieter Rams put it in three words: less, but better. …",
         qs=["「Dieter Rams」听起来是「DEE-ter RAHMS」（迪特·拉姆斯）吗？有没有读成别的音？",
             "「less, but better」逗号处有没有停一下？"]),
    dict(id="p29", title="P29 · Massimo Vignelli", paras=("P29", "P29"), group="读音",
         text="This is the one that matters most. Massimo Vignelli, who designed the New York subway map, …",
         qs=["「Vignelli」听起来接近意大利语的「vee-NYEL-lee」（维涅利）吗？还是读成了「vig-NEL-ee」之类的英文拼读？你能接受哪一种？",
             "「Massimo」读得自然吗？"]),
    dict(id="p34", title="P34 · Vignelli's", paras=("P34", "P34"), group="读音",
         text="Because nobody told it. … None of Vignelli's three questions get answered. …",
         qs=["这里的「Vignelli's」和 P29 读得一样吗？"]),
    dict(id="p62", title="P62 · Norman, Rams, Vignelli", paras=("P62", "P62"), group="读音",
         text="None of this is new. Norman, Rams, and Vignelli worked this way decades ago. …",
         qs=["三个名字「Norman, Rams, and Vignelli」各自听得清吗？「Rams」「Vignelli」和前面几段读法一致吗？"]),
    dict(id="p50", title="P50 · bans（加听）", paras=("P50", "P50"), group="加听",
         text="… The AI habits we've been talking about are written down here as bans. …",
         qs=["「written down here as bans」：你听到的是 bans（禁令）还是 bands？转写四条都写成 bands，可能只是转写的偏差，需要人耳确认。"]),
    dict(id="mid", title="中段 P44–P46（第 04 步交接的验听点）", paras=("P44", "P46"), group="加听",
         text="Then comes the cleverest step. … Why not let the AI choose? … Landing on the lighthouse doesn't mean …",
         qs=["P45「Why not let the AI choose?」重音落在 AI 上了吗？问完有没有留半拍再一口气讲理由？",
             "听完 P46，你能用一句话说出：抽到灯塔意味着什么、不意味着什么吗？"]),
]


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    picks = json.loads((mn.OUT_DIR / "picks.json").read_text())
    cards = []
    for c in CLIPS:
        a = max(0.0, picks[c["paras"][0]]["start"] - 0.15)
        b = picks[c["paras"][1]]["end"] + 0.25
        raw = WORK / f"{c['id']}.wav"
        mn.ffmpeg("-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", str(mn.OUT_DIR / "full.wav"), "-c:a", "pcm_s16le", str(raw))
        lufs, _ = mn.loudness(raw)
        gain = CLIP_LUFS - lufs
        mp3 = WORK / f"{c['id']}.mp3"
        mn.ffmpeg("-i", str(raw), "-af", f"volume={gain:.2f}dB,alimiter=limit=0.89:level=false", "-c:a", "libmp3lame",
                  "-b:a", "128k", str(mp3))
        out_lufs, tp = mn.loudness(mp3)
        data = base64.b64encode(mp3.read_bytes()).decode()
        qs = "".join(f"<li>{html.escape(q)}</li>" for q in c["qs"])
        cards.append(f"""
<section class="card">
  <div class="tag">{html.escape(c['group'])}</div>
  <h2>{html.escape(c['title'])}</h2>
  <p class="meta">整轨 {mn_fmt(a)}–{mn_fmt(b)} · {b - a:.1f} 秒 · 试听响度 {out_lufs:.1f} LUFS</p>
  <audio controls preload="metadata" src="data:audio/mpeg;base64,{data}"></audio>
  <p class="text">{html.escape(c['text'])}</p>
  <ol>{qs}</ol>
</section>""")
    OUT.write_text(PAGE.replace("{{CARDS}}", "".join(cards)).replace("{{LUFS}}", f"{CLIP_LUFS:.0f}"), encoding="utf-8")
    print(OUT)


def mn_fmt(t: float) -> str:
    m, s = divmod(t, 60)
    return f"{int(m)}:{s:04.1f}"


PAGE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>读音与开场试听</title>
<style>
:root{--bg:#faf6ec;--card:#fff;--ink:#1d1c1a;--muted:#6b665e;--line:#e4ddcc;--accent:#d2552f}
@media (prefers-color-scheme:dark){:root{--bg:#1b1a18;--card:#252321;--ink:#f1ece2;--muted:#a59f94;--line:#3a3733;--accent:#f08a63}}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 -apple-system,"PingFang SC","Helvetica Neue",sans-serif}
main{max-width:760px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:24px;margin:0 0 4px}.lead{color:var(--muted);margin:0 0 20px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:14px 0}
.tag{display:inline-block;font-size:12px;color:var(--accent);border:1px solid var(--accent);border-radius:99px;padding:0 8px}
h2{font-size:18px;margin:6px 0 2px}.meta{color:var(--muted);font-size:13px;margin:0 0 8px}
audio{width:100%}.text{font-family:Georgia,serif;color:var(--muted);font-size:14px;margin:8px 0}
ol{margin:6px 0 0;padding-left:20px}li{margin:4px 0}
</style></head><body><main>
<h1>读音与开场试听</h1>
<p class="lead">第二期整期英文旁白（RayChui 音色，本机合成）里切出的片段，每段统一到 {{LUFS}} LUFS，音量一样大，直接点播放。读音表里没有的 Vignelli、Dieter Rams 先用合成默认读法；请按每段下面的问题听，回复里写「哪段、哪个问题、你的感受」即可。</p>
{{CARDS}}
</main></body></html>
"""

if __name__ == "__main__":
    main()
