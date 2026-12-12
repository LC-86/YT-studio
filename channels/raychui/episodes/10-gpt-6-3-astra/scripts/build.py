"""正文时间为唯一输入。先生成全片字幕，再从原始段号切小样的两段。"""
import sys, json, re, math, hashlib, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from desk import EP, OUT, divider, root
from paperkit.scene import zig,tape,ell,arrow_d,hand_d
from kinetic import MOTION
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
    el=dict(type='image',id=f'{name}-{len(stations)}-{len(els)}',src=A+'assets/'+name+'.png',x=x-24,y=y-24,width=w/2,height=h/2,rotate=more.pop('rotate',rot),**more)
    if t is not None:
        el['show']=[{'from':max(t-.01,0)}]
        if how=='wipe':el.setdefault('wipe',keys((t,0),(t+.48,1)))
        if how=='slide':el.setdefault('translateY',keys((t,-52),(t+.28,5),(t+.42,0)));el.update(opacity=keys((t,0),(t+.22,1)))
        if how=='grow':el.update(scale=keys((t,.02),(t+.31,1.07),(t+.46,1)),style=dict(transformOrigin='50% 50%'))

    els.append(el)
    return el
STEP=1810
stations=[]
def page(name):
    global els
    els=[]
    stations.append(dict(id=name,region=dict(x=len(stations)*STEP,y=0,width=STEP if len(stations)<2 else 2600,height=1200),elements=els))
def window(t,z=dur):
    return [dict({'from':round(t,5)},to=round(z,5))]
def seq(key,x,y,w,h,t,fps,n):
    els.append(dict(type='frames',id=key,src=A+'assets/motion/'+key+'-%04d.png',x=x,y=y,width=w,height=h,
                    fps=fps,count=n,clock=dict(start=t,end=t+(n-1)/fps),show=window(t)))
def ink(name,lines,**kw):
    paths=[];xs=[];ys=[]
    for d,t,seconds,*style in lines:
        sw,col=style or (6,'#CD402A')
        v=list(map(float,re.findall(r'-?[\d.]+',d)))
        xs+=v[::2];ys+=v[1::2]
        path=dict(d=d,stroke=col,strokeWidth=sw,linecap='round',linejoin='round')
        if t is not None:path['draw']=keys((t,0),(t+seconds,1))
        paths.append(path)
    x=min(xs)-16;y=min(ys)-16;w=max(xs)-x+16;h=max(ys)-y+16
    els.append(dict(type='path',id=name,x=x,y=y,width=w,height=h,viewBox=f'{x} {y} {w} {h}',paths=paths,**kw))
def layers(name,idx,**kw):
    stack=els[idx:];del els[idx:]
    x,y,w,h=(95,60,1150,590) if name=='handset' else (442,180,1086,481)
    for e in stack:
        e['x']-=x;e['y']-=y
    els.append(dict(type='group',x=x,y=y,width=w,height=h,id=name,children=stack,**kw))
def wiggle(v,a,z,h,f):
    return dict(value=v,wave=dict(fn='sin',freq=f,amp=h,**{'from':a,'to':z}))
def pin(x,y,angle):
    els.append(tape(x,y,118,angle))
page('call')
# 电话垫、独立听筒和空白来电单。红笔从话音开始连到声峰。
add('pad',146,116,rot=-7)
add('receiver',162,148,rot=wiggle(-8,0,2.15,3.6,3.2),translateY=wiggle(0,0,2.15,4,3.2))
add('memo',464,116,rot=-3)
add('said',509,174,0,rot=-3,wipe=keys((0,0),(1.49,1)))
# 铜线从听筒下端拐出，穿过两张纸底的空隙。
ink('ring',[(f'M {x} {y} Q {x-33} {y+22} {x-27} {y+57}',i*.13,.32,6,'#CF5036') for i,(x,y) in enumerate([(214,178),(187,158),(161,144)])],opacity=keys((1.4,1),(1.96,0)))
# 按来电纸形铺半透明蓝墨，保留前景声带和厚牌的原色。
ink('shade-call',[('M116 139 L456 96 L461 135 L1187 97 L1198 290 L469 329 L516 601 L180 645 Z',None,0,1,'#213F45')])
els[-1]['paths'][0].update(fill='#203E47',opacity=keys((4.89,0),(5.65,.235),(7.28,.235),(8.1,0)))
layers('handset',0,scale=keys((0,1.018),(1.8,1)))
add('grid',450,366,rot=1)
add('model',519,299,3.15,'slide',-4,translateX=keys((4.94,0),(5.55,-292)))
for i in range(2):
    t=5.45+i*.19
    add('ivory'+str(i),529+i*110,294,show=window(t),opacity=keys((t,0),(t+.12,1)),
        translateY=keys((t,143),(t+.39,-36),(t+.54,9),(t+.76,0)),
        translateX=keys((t,125-i*35),(t+.45,-9),(t+.76,0)),
        rotate=keys((t,22-49*i),(t+.44,-21+42*i),(t+.66,-6+18*i),(t+.83,-12+19*i)))
add('trace',465,371,2.18,wipe=keys((2.18,0),(4.53,.46),(5.7,.71),(6.35,1)),rot=1)
ink('peak',[(hand_d([(703,256),(884,248),(964,245)]),1.02,.54),
            (ell(960,479,87,111),5.56,.76),(arrow_d(805,362,884,403,17,-11),6.48,.47),
            ('M 1039 365 L 1060 330 M 1056 380 L 1100 358',7.08,.34)])
add('mahjong',969,278,6.46,'grow',4)
# 绿绒剪报压在听写纸下，录音从缺失的行内翻出。
page('table')
add('felt',458,166,rot=-5);pin(418,179,-44)
seq('table',463,266,483,322,8.84,30,112)
add('transcript',934,161,rot=2)
add('record',920,517,14.04,'slide',-2,translateY=keys((14.04,-145),(14.56,12),(14.78,0)),
    rotate=keys((14.04,6),(14.49,-4),(14.78,-2)))
ink('missing',[('M 970 386 Q 1101 391 1263 389',11.82,.79),
               ('M 1304 366 C 1302 311 1396 310 1391 354 C 1389 384 1345 378 1346 412',12.67,.61),
               ('M1346 437 L1346 443',13.45,.12,12,'#CD402A'),
               (ell(1262,573,71,66),14.73,.61),(arrow_d(1185,613,1065,625,18,-15),15.36,.35)])
els[-1]['x']+=58;els[-1]['y']+=36
add('place',630,604,16.27,'slide',-4)
page('arena')
add('edge',460,120,rot=-2)
add('headline',460,120,rot=-1,opacity=keys((18.76,0),(19.13,1),(28.68,1),(29.25,0)))
add('oval',460,120,rot=-1);pin(402,127,-39);pin(1381,98,16)
seq('cups',440,92,1060,558,b,60,1178)
add('speed',1096,186,24.58,'slide',-5)
els[-1]['opacity']=keys((24.58,0),(24.9,1),(28.68,1),(29.24,0))
ink('motion',[(arrow_d(765,298,972,299,22,-116),20.46,.57),
              (arrow_d(969,549,754,546,22,-109),21.01,.5),
              (arrow_d(1147,298,1354,299,22,-116),26.68,.41),
              (arrow_d(1349,549,1145,546,22,-109),27.17,.39)],
    opacity=keys((20.5,.74),(21.57,.74),(21.97,0),(26.51,0),(26.84,.83),(28.49,.83),(28.63,0)),
    translateX=keys((26.4,0),(26.61,-190),(27.30,-190),(27.38,0),(27.91,0),(27.98,-190)))
# 一层带圆角的描图纸遮光，杯子继续跑完最后一次交换。
ink('shade',[('M 458 122 L1479 113 L1487 636 L465 653 Z',None,0,1,'#22464C')],
    opacity=keys((28.86,0),(29.54,.54),(33.9,.54),(34.65,0)))
els[-1]['paths'][0]['fill']='#173740'
add('credit',1260,137,rot=-3)
add('strip',468,318,29.12,'slide',-1,translateX=keys((29.12,468),(29.78,-27),(30.05,0)),
    translateY=keys((29.12,-74),(30.05,0)),rotate=keys((29.12,-11),(29.84,2),(30.23,0)))
add('math',647,214,29.66,wipe=keys((29.66,0),(30.49,.36),(31.52,.65),(32.24,1)),rot=-1)
marks=[]
for i,t in enumerate((30.08,30.92,31.73,32.55)):
    x=489+249*i
    marks.append((hand_d([(x,362),(x+239,362),(x+239,590),(x,590),(x,362)],seed=i),t,.36,10,'#D63521'))
    marks.append((arrow_d(x+35,556,x+60+47*i,535,12,-12),t+.39,.27,5,'#147069'))
marks.append(('M1101 295 Q1192 304 1292 286',33.12,.49))
ink('frames',marks)
for i,path in enumerate(els[-1]['paths'][:8]):
    t=marks[2*(i//2)][1];path.update(opacity=keys((t+.68,1),(t+.89,.36),(33.49,.36),(33.8,1)))
for i,t in enumerate((30.08,30.92,31.73,32.55)):
    x=494+249*i
    els[-1]['paths'].append(dict(d=f'M{x} 366 h230 v218 h-230 Z',stroke='#173740',strokeWidth=1,fill='#173740',
        opacity=keys((t-.15,.32),(t,0),(t+.7,0),(t+.82,.29),(33.43,.29),(33.74,0))))
layers('film',-3,translateX=keys((33.85,0),(34.67,-810)),rotate=keys((33.85,0),(34.67,-3)),opacity=keys((34.09,1),(34.65,0)),show=window(29,34.69))
els[-1]['x']+=53
add('ledger',1412,104,34.02,'slide',0,rotate=keys((34.02,15),(34.51,-3),(34.74,0)),
    translateX=keys((34.02,276),(34.51,-16),(34.74,0)))
marks=[]
for i in range(30):
    x=1511+i%10*48;y=229+i//10*59
    marks.append((f'M{x-13} {y-2} L{x-1} {y+11} L{x+16} {y-14}',34.68+.052*i,.125,6,'#147764'))
ink('count',marks+[(f'M{1073+48*math.cos(j*.79):.1f} {466+48*math.sin(j*.79):.1f} L{1073+86*math.cos(j*.79):.1f} {466+86*math.sin(j*.79):.1f}',36.44+j*.045,.18,8,'#F9AF0C') for j in range(8)])
add('won',1529,439,show=window(36.94),scale=keys((36.94,1.72),(37.18,.91),(37.31,1.07),(37.5,1)),
    rotate=keys((36.94,8),(37.18,-9),(37.47,-6)),opacity=keys((36.94,0),(37.12,1)))
# 先迈步再跟随。五次缓动是首尾速度、加速度都为零的轨迹。
cam=[dict(t=0,x=875,y=480,scale=1.15,ease='linear')]
def move(t,z,x,y,s):
    q=cam[-1]
    for j in range(41):
        u=j/40;k=u**3*(10-15*u+6*u*u)
        cam.append(dict(t=round(t+(z-t)*u,5),ease='linear',**{f:round(q[f]+k*(a-q[f]),5) for f,a in zip(['x','y','scale'],[x,y,s])}))
move(1.84,3.18,851,475,1.204)
move(4.18,5.99,820,480,1.315)
move(7.58,9.32,STEP+844,484,1.16)
move(10.82,12.46,STEP+928,492,1.31)
move(14.03,15.28,STEP+934,510,1.32)
move(15.86,17.34,STEP+874,484,1.16)
move(split-.32,b+.32,2*STEP+872,485,1.16)
move(20.73,22.69,2*STEP+952,486,1.297)
move(24.68,25.84,2*STEP+941,495,1.243)
move(28.8,30.33,2*STEP+952,512,1.32)
move(33.78,35.21,2*STEP+1332,476,1.158)
move(36.08,37.43,2*STEP+1361,478,1.258)
# 分隔卡在拼样时固定到画心，背景沿同一根纸线继续走。
els=stations[1]['elements']
follow=[(q['t'],q['x']-STEP-874) for q in cam if q['t']>=split-.33 and q['t']<=b+.33]
card=add('divider',334,115,translateX=keys(*follow),opacity=keys((split,0),(split+.135,1),(b-.135,1),(b,0)),
    rotate=keys((split,-4),(split+.19,0),(b-.17,0),(b,3)),z=50)
card['show']=[{'from':split,'to':b}]

# 步子与同站特写交替。拼样跳段时两端均在取景外才更换位置。
path=[(0,1500,689)]
actions=[]
def act(t,name,face='right'):actions.append((round(t,3),name,face))
def walk(a,z,x,y=689):
    prev=path[-1];act(a,'walk','right' if x>prev[1] else 'left')
    path.extend([(a,*prev[1:3]),(z,x,y,'linear')])
act(0,'think','left');act(1.74,'present','left');act(3.11,'point','left')
walk(4.08,5.41,1380,675);act(5.41,'push','left');act(6.37,'surprise','left')
walk(7.49,9.33,STEP+213);act(9.33,'present');act(10.09,'push')
walk(10.68,11.91,STEP+339,674);act(11.91,'point');act(12.97,'think');act(13.92,'push')
act(15.26,'oops');walk(15.72,16.97,STEP+232);act(16.97,'shrug')
walk(17.55,18.15,STEP+340);act(18.15,'talk')
path.extend([(18.21,STEP+340,689),(18.23,STEP*2+222,689,'linear')])
act(18.61,'point');act(19.72,'slap')
walk(20.61,22.06,STEP*2+380,676);act(22.06,'present');act(22.86,'think');act(23.86,'oops')
walk(24.57,25.57,STEP*2+308);act(25.57,'panic');act(26.58,'surprise');act(27.25,'panic','left');act(27.7,'panic')
walk(28.76,29.78,STEP*2+407,690);act(29.78,'push');act(30.89,'think');act(31.79,'point');act(32.79,'present')
walk(33.67,34.99,STEP*2+757,681);act(34.99,'slap');act(35.93,'point');act(36.84,'cheer')
path.extend([(36.91,STEP*2+757,681),(37.19,STEP*2+757,614,'cubic'),(37.49,STEP*2+757,681,'cubic')])
Z=zig(path,[(t,z,ac,face) for (t,ac,face),(z,_,_) in zip(actions,actions[1:]+[(dur,None,None)])])
cord='M 306 492 C 176 681 444 681 659 704 '+''.join(f'C {x+51} 733 {x-5} 654 {x-9} 698 Q {x-11} 718 {x+36} 704 ' for x in range(659,2130,36))+'C 2190 704 2170 517 2350 566'
decor=[dict(id='cord',z=0,elements=[dict(type='path',id='coils',x=190,y=430,width=2160,height=340,viewBox='190 430 2160 340',translateY=wiggle(0,0,7.72,7,2.7),paths=[dict(d=cord,stroke='#237A71',strokeWidth=6,linecap='round')])])]
layout=dict(version=1,decor=decor,canvas=dict(width=6720,height=3780,color='paper',paper=dict(src='reference/v11/assets/paper/lab-notes-canvas.png',tile=dict(width=3192,height=1800))),stations=stations)
audio=[dict(src=A+'narration/voice-master.wav',at=0,end=split),dict(src=A+'narration/voice-master.wav',at=b,end=dur,**{'from':cut})]
sfx=[dict(src=A+'assets/'+k+'.wav',at=t,volume=1) for k,t in [('clack',5.64),('turn',18.17),('seal',37.16)]]
write(D/'layout.json',layout)
write(D/'route.json',dict(version=1,duration=dur,frame=dict(width=1920,height=1080),camera=dict(keys=cam),zig=Z,audio=audio,sfx=sfx))
write(EP/'storyboard/keyframes.json',{'01-first':0,'02-mahjong':7.4,'03-seam':8.45,'04-transcript':15.72,'05-divider':split+.4,'06-swap':27.433,'07-film':32.87,'08-score':37.72})
files=sorted(OUT.glob('*.png'))+sorted(OUT.glob('*.wav'))+sorted(MOTION.glob('*.png'))+sorted((OUT.parent/'narration').glob('*.wav'))
(EP/'media.sha256').write_text(''.join(hashlib.sha256(x.read_bytes()).hexdigest()+'  '+str(x.relative_to(root()))+'\n' for x in files))
