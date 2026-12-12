"""只重新分配原声中的安静区间，字音样本不变。输出正文及其双时间表。"""
import sys,os,json,subprocess,math
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from desk import EP,OUT,root
from mix import load,SR
H=Path(os.environ['RAYCHUI_TMP'])/'ep10-stage3a'
H.mkdir(exist_ok=True)
N=OUT.parent/'narration'
A='episodes/'+EP.name+'/'
D=EP/'film'
def read(p):return json.loads(p.read_text())
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
def flat(d):return [w for s in d['sentences'] for l in s['lines'] for w in l]
def wav(p,x):
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-c:a','pcm_s24le',str(p)],input=x.astype('f4').tobytes(),check=True)
starts=[1,2,4,7,9,11,13,16,19,22,26,28,31,34]
def split(words):
    w=flat(words);i=0;paras={}
    for n,s in enumerate((EP/'英文配音稿.txt').read_text().strip().split('\n\n'),1):
        j=i+len(s.split());paras[n]=w[i:j];i=j
    assert i==len(w)
    return paras
def retime():
    audio=load(N/'voice-master.wav');words=read(EP/'data/words.json');captions=read(EP/'data/captions.json')
    P=split(words)
    levels=10*np.log10(np.mean(audio[:len(audio)//480*480].reshape(-1,480)**2,axis=1)+1.e-12)
    edges=np.diff(np.r_[0,levels < -40,0])
    quiet=list(zip(np.where(edges==1)[0],np.where(edges==-1)[0]))
    insert=[]
    for p in starts[1:]:
        a=P[p-1][-1]['end'];b=P[p][0]['start']
        mid=round((a+b)*50);assert levels[mid]<-36,(p,levels[mid])
        insert.append((mid,round(100*((1.83 if p==2 else 1.47)-b+a))))
    # 片尾冻结前留出全景运动的时间。
    need=sum(q for t,q in insert)+141
    keep=[i for i in quiet if 18.5<i[0]/100<612 and not 463<i[0]/100<484 and not 236<i[0]/100<238 and not 533<i[0]/100<535
          and not any(i[0]-4<=t<=i[1]+4 for t,_ in insert)]
    for floor in range(25,8,-1):
        cap=sum(max(0,b-a-floor) for a,b in keep)
        if cap>=need:break
    print('seconds to redistribute',need/100,'quiet threshold',floor/100,cap/100)
    assert cap>=need
    changes=[(t,t,k) for t,k in insert];acc=0;used=0
    for a,b in keep:
        acc+=max(0,b-a-floor)
        k=round(need*acc/cap)-used
        if k>0:
            l=(a+b-k)//2;changes.append((l,l+k,0));used+=k
    changes.sort();parts=[];last=0
    for a,b,k in changes:
        part=audio[last:a*480].copy();n=min(144,len(part)//2)
        part[:n]*=np.linspace(0,1,n);part[-n:]*=np.linspace(1,0,n)
        parts.extend((part,np.zeros(k*480)));last=b*480
    parts.append(audio[last:]);out=np.concatenate(parts)
    wav(N/'paced.wav',out)
    def shift(t):return round(t+sum(k-min(b-a,max(0,t*100-a)) for a,b,k in changes if t*100>a)/100,4)
    for d,p in [(words,'aligned'),(captions,'display')]:
        for obj in d['sentences']+flat(d):
            for key in ('start','end'):obj[key]=shift(obj[key])
        write(H/(p+'.json'),d)
    P=split(words)
    paras=[[w['text'].replace(' ','_') for w in flat(captions) if w['start']>=seq[0]['start'] and w['end']<=seq[-1]['end']] for seq in P.values()]
    assert sum(map(len,paras))==len(flat(captions))
    (EP/'storyboard/display.txt').write_text('\n\n'.join(' '.join(s) for s in paras)+'\n')
    write(H/'silence-edits.json',[list(map(int,z)) for z in changes])
    print('P ranges',[(p,P[p][0]['start'],P[p][-1]['end']) for p in P])
if __name__=='__main__':retime()
