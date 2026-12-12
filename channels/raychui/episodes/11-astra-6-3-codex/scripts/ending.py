"""固定片尾原声和按钮音效只在预演母带附加一次。整片仍用 npm run outro。"""
import json,os,sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mix import load,master,measure,CHAIN,SR,np
ep=Path(__file__).resolve().parents[1]
media=Path(os.environ['RAYCHUI_MEDIA_ROOT'])
D=media/'episodes'/ep.name/'narration'
o=json.loads((ep.parents[1]/'outro/outro.json').read_text())
x=load(media/o['voice']['src'],CHAIN)
tail=np.zeros(round(SR*o['duration']),dtype='float32')
i=round(o['voice']['at']*SR);tail[i:i+len(x)]=x
for cue in o['sfx']:
    y=load(media/cue['src'])*cue['volume']
    i=round(cue['at']*SR);tail[i:i+len(y)]+=y
f=D/'ending.wav'
subprocess.run(['ffmpeg','-y','-loglevel','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-c:a','pcm_f32le',str(f)],input=tail.tobytes(),check=True)
master(f,D/'ending-master.wav')
out=D/'with-outro.wav'
subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(D/'voice-master.wav'),'-i',str(D/'ending-master.wav'),'-filter_complex','[0:a][1:a]concat=n=2:v=0:a=1','-c:a','pcm_s24le',str(out)],check=True)
f.unlink();(D/'ending-master.wav').unlink()
print('含固定片尾',measure(out)[:2])
