"""第十五期片尾响度对齐版：从共享 outro/outro.wav（只读，不改动）生成本期 data/assets/outro/outro-matched.wav（24 kHz 24 位单声道，-14.0 LUFS，真峰值 ≤ -1.2 dBTP，时长不变）。"""
import subprocess,re,sys
M='/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio/samples/raychui/channel-media'
SRC=f'{M}/outro/outro.wav'
from pathlib import Path
OUT=str(Path(__file__).resolve().parents[1]/'data/assets/outro/outro-matched.wav')
TMP='/Volumes/MySSD/80-Runtime/tmp/ep16-outro.part.wav'
def ff(*a):
    p=subprocess.run(['ffmpeg','-hide_banner','-nostdin','-y',*a],capture_output=True,text=True)
    if p.returncode: sys.exit(p.stderr[-2000:])
    return p.stderr
def meas(f):
    e=ff('-i',f,'-af','ebur128=peak=true','-f','null','-'); s=e[e.rfind('Summary:'):]
    return float(re.search(r'I:\s+(-?[\d.]+) LUFS',s)[1]), float(re.search(r'Peak:\s+(-?[\d.]+) dBFS',s)[1])
import os; os.makedirs(os.path.dirname(OUT),exist_ok=True)
gain=6.4; lim=-2.2
for it in range(12):
    ff('-i',SRC,'-af',f'volume={gain:.3f}dB,aresample=96000,alimiter=limit={10**(lim/20):.5f}:level=0:latency=1:attack=1:release=60,aresample=24000',
       '-ar','24000','-ac','1','-c:a','pcm_s24le',TMP)
    i,tp=meas(TMP); print(it,round(gain,3),lim,i,tp)
    if abs(i+14.0)<=0.05 and tp<=-1.2: break
    if tp>-1.2: lim-=0.2
    gain+=-14.0-i
os.replace(TMP,OUT)
d=subprocess.run(['ffprobe','-v','error','-show_entries','stream=sample_rate,channels,codec_name:format=duration','-of','compact',OUT],capture_output=True,text=True).stdout
print(d, meas(OUT))
