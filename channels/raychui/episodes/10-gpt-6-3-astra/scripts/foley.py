"""三处拟音。每处是同一个物件的摩擦和碰撞，按 50ms K 加权峰值配平。"""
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
if __name__=='__main__':make_sounds()

def page_sounds():
    from timeline import wav,N
    v=speech_db(load(N/'paced.wav'))
    rng=np.random.default_rng(172)
    for i,key in enumerate(('leaf','wind','fold','pull','pan','tick','note','pen','flap','tap')):
        t=np.arange(int((1.49 if i==4 else .98 if i<5 else .51)*SR))/SR
        u=t/t[-1];r=rng.normal(size=len(t))
        airy=np.convolve(r,np.hanning(30+6*i),'same')
        x=(airy+.25*r)*np.sin(np.pi*u)**2*(1+.3*np.sin((i+2)*7*u))
        if i>4:
            x=x*.045+np.sin(6.283*t*[430,349.2,217,165,729][i-5])*np.exp(-t*[43,10,35,41,40][i-5])
        a=kweight(x);w=SR//20
        db=10*np.log10(np.max(np.convolve(a*a,np.ones(w)/w,'valid')))
        wav(OUT/(key+'.wav'),x*10**((v+(-16 if i in [5,6,9] else -21)-db)/20))
