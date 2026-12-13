"""工作台拟音。每处是同一个物件的摩擦和碰撞，按 50ms K 加权峰值配平。"""
import wave, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from mix import SR,load,kweight,speech_db
from desk import OUT,root

def make_sounds():
    v=speech_db(load(OUT.parent/'narration/voice-master.wav'))
    rng=np.random.default_rng(10)
    def timed(n):return np.arange(round(SR*n))/SR
    def noise(t):return rng.normal(0,1,len(t))
    def hit(t,f):
        return (np.sin(6.283*f*t)+.4*np.sin(6.283*f*2.81*t)+.4*noise(t))*np.exp(-t*56)
    def make(key,x,rel):
        win=SR//20;a=kweight(x);level=10*np.log10(np.max(np.convolve(a*a,np.ones(win)/win,'valid')))
        y=np.int16(np.clip(x*10**((v+rel-level)/20),-1,1)*32767)
        with wave.open(str(OUT/(key+'.wav')),'wb') as w:
            w.setparams((1,2,SR,len(y),'NONE','not compressed'));w.writeframes(y.tobytes())
    t=timed(.81)
    pencil=noise(t)*np.sin(np.pi*t/.81)**2*(.14+.07*np.sin(47*t))
    make('clack',hit(t,939)+.73*np.roll(hit(t,1123),round(.115*SR))+pencil,-16)
    t=timed(.59)
    s=load(root()/'sfx/kenney/book-flip-1.wav')
    paper=np.interp(t,np.linspace(0,.59,len(s)),s)
    make('turn',paper+.06*noise(t)*np.sin(np.pi*t/.59)**3,-22)
    t=timed(.51)
    make('seal',hit(t,127)+.39*hit(t,345)+.28*np.roll(hit(t,193),round(.095*SR)),-21)
    make('pencil',pencil,-21)
    make('leaf',.8*paper+.09*noise(timed(.59))*np.sin(np.pi*timed(.59)/.59)**2,-22)
    make('fold',paper[::-1]+np.roll(paper,4100)*.58,-22)
    t=timed(.71)
    air=np.convolve(noise(t),np.ones(60)/60,'same')*np.sin(np.pi*t/.71)**4
    make('air',air,-23)
    make('tick',hit(t,1300)+.38*np.roll(hit(t,1780),3100),-16)
    make('tap',hit(t,566)+np.roll(hit(t,410),6600)*.58,-16)
if __name__=='__main__':make_sounds()
