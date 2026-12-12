"""正文时间为唯一输入。先生成全片字幕，再从原始段号切小样的两段。"""
import sys, json, re, math, hashlib, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from desk import EP, OUT, divider, root
from paperkit.scene import zig,tape,ell
from PIL import Image
G=Path(os.environ['RAYCHUI_TMP'])/'ep10-gate'
D=EP/'sample/data'
D.mkdir(parents=True,exist_ok=True)
(G/'work').mkdir(parents=True,exist_ok=True)
def load(p):return json.loads(p.read_text())
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=1)+'\n')
raw=load(EP/'逐词时间表.json')
flat=[w for s in raw['sentences'] for l in s['lines'] for w in l]
P={};i=0
for j,par in enumerate((EP/'英文配音稿.txt').read_text().strip().split('\n\n'),1):
    k=len(par.split());P[j]=flat[i:i+k];i+=k
assert i==len(flat)
write(EP/'data/words.json',raw)
norm=lambda s:s.strip('.,?!“”":').lower()
maps=[(["open","ai's"],"OpenAI's",["06","08","14"])]
for l in (EP/'口播拼写映射表.md').read_text().splitlines():
    if not l.startswith('|') or '|P' not in l:continue
    _,src,dst,where,_,_=l.split('|')
    assert dst.isascii()
    maps.append((src.lower().split(),dst,re.findall(r'P(\d+)',where)))
maps.sort(key=lambda x:-len(x[0]))
def display(n):
    src=P[n];out=[];i=0
    while i<len(src):
        word=src[i].copy()
        for seq,val,pp in maps:
            if f'{n:02}' not in pp:continue
            chunk=src[i:i+len(seq)]
            if [norm(q['text']) for q in chunk]!=seq:continue
            suffix=re.search(r'[.,?!“”":]*$',chunk[-1]['text'])[0]
            word.update(text=val+suffix,end=chunk[-1]['end']);i+=len(seq)-1
            break
        word['text']=word['text'].replace("Open AI's","OpenAI's")
        out.append(word);i+=1
    return out
def captions(ns,offset):
    sentences=[]
    for n in ns:
        line=[];lines=[]
        def finish():
            if line:lines.append(line[:]);line.clear()
            if lines:
                sentences.append(dict(start=lines[0][0]['start'],end=lines[-1][-1]['end'],lines=lines[:]))
                lines.clear()
        seq=display(n)
        for ix,w in enumerate(seq):
            w={**w,**{k:round(w[k]+offset.get(n,0),3) for k in ['start','end']}}
            if len(' '.join(z['text'] for z in line+[w]))>37 and line:
                lines.append(line);line=[]
                if len(lines)==2:finish()
            line.append(w)
            if w['text'].rstrip('”').endswith(('.','?','!')):finish()
        finish()
    return dict(version=1,sentences=sentences)
write(EP/'data/captions.json',captions(P,{}))
def frame(x):return round(x*60)/60
def start(n):return P[n][0]['start']
def end(n):return P[n][-1]['end']
split=frame(end(2)+.10)
b=split+.8
cut=frame(start(28)-.07)
offset={28:b-cut,29:b-cut}
dur=math.ceil(frame(end(29)+offset[29]+.32)*1000)/1000
def at(n,key):
    return round(next(w['start'] for w in P[n] if norm(w['text'])==key)+offset.get(n,0),3)
A='episodes/'+EP.name+'/'
tc='%02d:%02d'%divmod(round(start(28)),60)
divider(tc)
write(D/'words.json',captions([1,2,28,29],offset))
board=load(EP/'storyboard/storyboard-sample.json')
board['separator'].update(label='Sample Part 2 · '+tc+' Cup Shuffle',at=split)
board['window']['to']=dur
board['canvas']['note']='实配拼样时轴。按 ep10-gate/work/words-spoken.json 解算原段号。非样片段收拢至分隔卡起点，不参与小样。'
write(EP/'storyboard/storyboard-sample.json',board)
# 保持原稿词序，未入样的段只在临时 lint 时间表里折叠
wtab=[]
for j,seq in P.items():
    for w in seq:
        wtab.append(dict(text=w['text'],**{k:round(w[k]+offset.get(j,0) if j in (1,2,28,29) else split if j<28 else dur,3) for k in ('start','end')}))
write(G/'work/words-spoken.json',dict(version=1,sentences=[dict(start=0,end=dur,lines=[wtab])]))
def keys(*pairs):
    return dict(keys=[dict(t=round(t,4),v=round(v,4),ease='linear') for t,v in pairs])
def add(name,x,y,t=None,how='wipe',rot=0,**more):
    w,h=Image.open(OUT/(name+'.png')).size
    el=dict(type='image',id=f'{name}-{len(stations)}-{len(els)}',src=A+'assets/'+name+'.png',x=x-24,y=y-24,width=w/2,height=h/2,rotate=rot,**more)
    if t is not None:
        el['show']=[{'from':max(t-.01,0)}]
        if how=='wipe':el.update(wipe=keys((t,0),(t+.48,1)))
        if how=='slide':el.update(translateY=keys((t,-52),(t+.28,5),(t+.42,0)),opacity=keys((t,0),(t+.22,1)))
        if how=='grow':el.update(scale=keys((t,.02),(t+.31,1.07),(t+.46,1)),style=dict(transformOrigin='50% 50%'))
        if how=='pop':el.update(scale=keys((t,1.23),(t+.29,1)),opacity=keys((t,0),(t+.2,1)),style=dict(transformOrigin='50% 50%'))
    els.append(el)
    return el
stations=[]
STEP=2180
def page(k):
    global els
    els=[]
    stations.append(dict(id=k,region=dict(x=len(stations)*STEP,y=0,width=STEP,height=900),elements=els))
    add('back',405,83,rot=-2)
    add(k,415,73)
    els.extend([tape(383,84,108,-39),tape(1328,53,108,8)])
page('call')
add('quote',756,214,.15)
add('model',783,522,at(1,'gpt')-.1,'slide',-2)
add('wave',768,347,at(1,'astra'))
add('tiles',1005,356,at(1,'mahjong')-.12,'slide',-6)
add('mahjong',1140,525,at(1,'clacking'),'grow',3)
# 只在有声依据的位置圈出峰值。
els.append(dict(type='path',id='impact',x=1246,y=352,width=130,height=166,viewBox='0 0 130 166',
                paths=[dict(d=ell(66,84,58,78),stroke='#CF5036',strokeWidth=4,linecap='round',draw=keys((at(1,'background'),0),(at(1,'background')+.42,1)))],
                show=[{'from':at(1,'background')-.01}]))
page('table')
add('pile',520,228,start(2),'slide',-3,translateX=keys((start(2)+.6,0),(start(2)+1.3,16),(start(2)+1.6,-6),(start(2)+2,0)))
add('short',942,264,at(2,'transcript'))
add('noise',943,439,at(2,'recording'))
add('place',605,514,at(2,'prove')-.1,'pop',-3)
page('arena')
cup=at(28,'three');five=at(28,'five');fast=at(28,'pairs');found=at(29,'found')
ball=add('ball',929,362,b+.09,'grow')
for i in range(5):
    which=five if i in (0,4) else cup
    e=add('cup',885+(i-2)*165,277,which,'grow')
    if not i:continue
    # 每次换位 0.14s，两对同时交叉，球与原中杯共用位移，最后揭开第二只。
    dx=165 if i in (1,3) else -165
    dy=76 if dx>0 else -76
    warm=[] if i>2 else [(cup+.47,0),(cup+.82,dx/2),(cup+1.17,dx),(cup+1.52,dx/2),(cup+1.87,0)]
    wy=[] if i>2 else [(cup+.47,0),(cup+.82,dy),(cup+1.17,0),(cup+1.52,dy),(cup+1.87,0)]
    X=keys(*warm,(fast,0),(fast+.14,dx),(fast+.28,0),(fast+.42,dx))
    Y=wy+[(fast,0),(fast+.07,dy),(fast+.14,0),(fast+.21,dy),(fast+.28,0),(fast+.35,dy),(fast+.42,0)]
    if i==2:
        ball.update(translateX=X,translateY=keys(*Y))
        Y.extend([(found,0),(found+.37,-100)])
    e.update(translateX=X,translateY=keys(*Y))
add('speed',1196,157,at(28,'zero'),'pop',4)
add('fps',505,504,at(29,'thirty'),'slide',-3)
add('frames',708,486,at(29,'four'))
add('punch',1070,485,at(29,'ten'))
add('score',1273,484,found+.25,'grow',4)
# 两段摘录之间，纸卡随镜头横滑，遮住换段；连续 48 帧
moves=[(frame(start(2)-1.03),frame(start(2)+.40)),(split-.32,b+.32)]
cam=[];path=[]
def track(t,x):
    cam.append(dict(t=round(t,5),x=round(810+x,4),y=451,scale=1.22,ease='linear'))

track(0,0)
path=[(0,241,688)]
arrivals=[]
for j,(a,z) in enumerate(moves):
    # J3：脚步在纸面移动 103px。两侧都离开取景时才换到新页，避免高速滑步。
    swap=frame(a+(z-a)*.38)
    arrivals.append((swap-.08,swap+.03))
    path.extend([(a,241+j*STEP),(swap-.08,344+j*STEP),(swap,344+j*STEP),(swap+1/60,241+(j+1)*STEP)])
    path[-4:]=[(t,x,688,'linear') for t,x in path[-4:]]
    for i in range(61):
        u=i/60;v=u**3*(10-15*u+6*u*u)
        track(a+(z-a)*u,STEP*(j+v))
els=stations[1]['elements']
follow=[(q['t'],q['x']-810-STEP) for q in cam if q['t']>=split-.33]
card=add('divider',398,67,translateX=keys(*follow),opacity=keys((split,0),(split+.12,1),(b-.12,1),(b,0)),z=50)
card['show']=[{'from':split,'to':b}]
stations[1]['z']=40
actions=[(0,'present'),(at(1,'independent'),'push'),(at(1,'gpt'),'point'),(at(1,'mahjong'),'think'),(moves[0][0],'walk'),(arrivals[0][0],'talk'),(moves[0][1],'push'),(at(2,'transcript'),'present'),(at(2,'recording'),'point'),(at(2,'prove'),'oops'),(moves[1][0],'walk'),(arrivals[1][0],'talk'),(moves[1][1],'point'),(cup,'push'),(five,'present'),(at(28,'zero'),'panic'),(fast,'push'),(at(29,'chose'),'point'),(at(29,'four'),'think'),(at(29,'ten'),'present'),(found,'cheer')]
assert actions==sorted(actions),actions
Z=zig(path,[(t,z,act,'right') for (t,act),(z,_) in zip(actions,actions[1:]+[(dur,None)])])
# 电话卷线串联两联纸，放在站点纸下。
cord='M 1410 450 C 1580 660 1670 210 1820 410 '+''.join(f'C {x+100} 530 {x-38} 250 {x+42} 410 ' for x in range(1820,2240,42))+'C 2350 560 2510 170 2650 350'
decor=[dict(id='cord',z=0,elements=[dict(type='path',id='coils',x=1400,y=190,width=1300,height=490,viewBox='1400 190 1300 490',paths=[dict(d=cord,stroke='#237A71',strokeWidth=6,linecap='round')])])]
layout=dict(version=1,decor=decor,canvas=dict(width=6720,height=3780,color='paper',paper=dict(src='reference/v11/assets/paper/lab-notes-canvas.png',tile=dict(width=3192,height=1800))),stations=stations)
audio=[dict(src=A+'narration/voice-master.wav',at=0,end=split),dict(src=A+'narration/voice-master.wav',at=b,end=dur,**{'from':cut})]
sfx=[dict(src='sfx/kenney/'+key+'.wav',at=round(t,3),volume=vol) for key,t,vol in [('card-place-4',at(1,'mahjong'),.277),('card-shove-1',split+.25,.260),('book-flip-1',at(29,'four'),.227)]]
write(D/'layout.json',layout)
write(D/'route.json',dict(version=1,duration=dur,frame=dict(width=1920,height=1080),camera=dict(keys=cam),zig=Z,audio=audio,sfx=sfx))
write(EP/'storyboard/keyframes.json',{'01-first':0,'02-mahjong':moves[0][0]-.12,'03-seam':sum(moves[0])/2,'04-transcript':at(2,'recording')-.20,'05-divider':split+.4,'06-swap':fast+.07,'07-score':dur-.19})
files=sorted(OUT.glob('*.png'))+sorted((OUT.parent/'narration').glob('*.wav'))
(EP/'media.sha256').write_text(''.join(hashlib.sha256(x.read_bytes()).hexdigest()+'  '+str(x.relative_to(root()))+'\n' for x in files))
print(tc,split,b,dur,actions)
