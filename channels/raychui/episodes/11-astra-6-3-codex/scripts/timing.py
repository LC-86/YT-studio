"""按 10ms 分块搬运原有静音。跨工位时给长镜头腾出无字幕区，保留原片长和字音。"""
from pathlib import Path
import json,os,subprocess,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from desk import EP,OUT
from mix import load,np,SR

starts=[1,3,4,6,7,8,9,10,11,12,15,18,20,22,24,26,27,29,30,32,34,35,37,39,40]
H=Path(os.environ['RAYCHUI_TMP'])/'ep11-stage3a'
H.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_text())
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
def flatten(doc):return [w for s in doc['sentences'] for line in s['lines'] for w in line]
def split(doc):
    words=flatten(doc);P={};idx=0
    for n,para in enumerate((EP/'英文配音稿.txt').read_text().strip().split('\n\n'),1):
        count=len(para.split());P[n]=words[idx:idx+count];idx+=count
    assert idx==len(words)
    return P
def shifted(t,edits):
    return round(t+sum(k-min(b-a,max(0,t*100-a)) for a,b,k in edits if t*100>a)/100,5)
def prepare():
    words=read(EP/'逐词时间表.json');P=split(words)
    captions=read(EP/'data/captions.json')
    path=OUT.parent/'narration'
    audio=load(path/'voice-master.wav')
    block=SR//100
    levels=10*np.log10(np.mean(audio[:len(audio)//block*block].reshape(-1,block)**2,axis=1)+1.e-12)
    bounds=np.diff(np.r_[0,levels<-42,0])
    edits=[]
    for n in starts[1:]:
        a=P[n-1][-1]['end'];b=P[n][0]['start']
        m=round((a+b)*50);assert levels[m]<-40
        edits.append((m,m,round((1.38-b+a)*100)))
    # 片尾开始拉远时，正文字幕已退出。
    need=sum(k for _,_,k in edits)+106
    quiet=[(int(a),int(b)) for a,b in zip(np.where(bounds==1)[0],np.where(bounds==-1)[0])
           if a>2690 and b<61700 and not 8980<a<10440 and not any(a-3<=m<=b+3 for m,_,_ in edits)]
    for floor in range(22,6,-1):
        cap=sum(max(0,b-a-floor) for a,b in quiet)
        if cap>=need:break
    assert cap>=need
    used=acc=0
    for a,b in quiet:
        acc+=max(0,b-a-floor);k=round(need*acc/cap)-used
        if k:
            m=(a+b-k)//2;edits.append((m,m+k,0));used+=k
    edits.sort();last=0;parts=[]
    for a,b,k in edits:
        v=audio[last:a*block].copy()
        v[:96]*=np.linspace(0,1,96);v[-96:]*=np.linspace(1,0,96)
        parts.extend([v,np.zeros(k*block,dtype='f4')]);last=b*block
    parts.append(audio[last:]);track=np.concatenate(parts)
    assert len(track)==len(audio)-106*block
    subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-c:a','pcm_s24le',str(path/'paced.wav')],input=track.tobytes(),check=True)
    write(H/'edits.json',edits)
    for doc,name in [(words,'aligned'),(captions,'display')]:
        for w in doc['sentences']+flatten(doc):
            for k in ('start','end'):w[k]=shifted(w[k],edits)
        write(H/(name+'.json'),doc)
    print('保留静音底长',floor,'×10ms，重排',need/100,'秒，正文',len(track)/SR)
if __name__=='__main__':prepare()
