"""整轨旁白过频道人声处理链（mix.CHAIN，同第一/二/七期）后母带到 −14 LUFS、真峰值 ≤ −1 dBTP（限幅 −1.2）。
    RAYCHUI_MEDIA_ROOT=… python3 -I scripts/voice_master.py
读 narration/full.wav，写 narration/voice-master.wav（48 kHz 24 位单声道，路线 audio 和草图预演用它）。"""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mix import CHAIN, master, measure  # noqa: E402

D = Path(os.environ["RAYCHUI_MEDIA_ROOT"]) / "episodes/09-impeccable-workflow/narration"
pre = D / "voice-chain.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(D / "full.wav"), "-af", CHAIN, "-ac", "1", "-c:a", "pcm_f32le", str(pre)], check=True)
master(pre, D / "voice-master.wav")
pre.unlink()
I, tp, _ = measure(D / "voice-master.wav")
print(f"voice-master.wav：{I} LUFS，真峰值 {tp} dBTP")
