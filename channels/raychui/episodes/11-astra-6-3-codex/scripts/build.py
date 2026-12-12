"""正文时间为唯一输入。先生成全片字幕，再从原始段号切小样的两段。"""
import sys, json, re, math, hashlib, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from desk import EP, OUT, divider, root
from paperkit.scene import zig,tape,ell

from PIL import Image
G=Path(os.environ['RAYCHUI_TMP'])/'ep11-gate'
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
maps=[]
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
            word.update(text=("“" if word["text"].startswith("“") else "")+val+suffix,end=chunk[-1]['end']);i+=len(seq)-1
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
split=frame(end(3)+.12)
b=split+.8
cut=frame(start(8)-.08)
offset={8:b-cut}
cost=next(i for i,w in enumerate(P[8]) if norm(w['text'])=='cost')
short=end(8)+offset[8]+.61>42
if short:P[8],tail=P[8][:cost+1],P[8][cost+1:]
dur=frame(end(8)+offset[8]+.62)
assert 36<=dur<=42,dur
def at(n,key):
    return round(next(w['start'] for w in P[n] if norm(w['text'])==key)+offset.get(n,0),3)
A='episodes/'+EP.name+'/'
tc='%02d:%02d'%divmod(int(start(8)),60)
divider(tc)
write(D/'words.json',captions([1,2,3,8],offset))
board=load(EP/'storyboard/storyboard-sample.json')
board['separator'].update(label='Sample Part 2 · '+tc+' Three Receipts',at=split)
board['window']=dict(paras=['P01','P02','P03','P08'],to=dur,**{'from':0})
beats=board['units'][0]['beats']
if short and beats[-1]['id']=='B12':beats.pop()
speechEnd=frame(end(8)+offset[8]+.09)
if short:P[8]+=tail
board['canvas']['note']='实配拼样时轴。按 ep11-gate/work/words-spoken.json 解算原段号。非样片段收拢至分隔卡起点，不参与小样。'
write(EP/'storyboard/storyboard-sample.json',board)
# 保持原稿词序，未入样的段只在临时 lint 时间表里折叠
wtab=[]
for j,seq in P.items():
    for w in seq:
        wtab.append(dict(text=w['text'],**{k:round(min(dur,w[k]+offset.get(j,0)) if j in (1,2,3,8) else split if j<8 else dur,3) for k in ('start','end')}))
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
def ink(name,lines,**kw):
    paths=[];xs=[];ys=[]
    for d,t,seconds,*style in lines:
        sw,col=style or (6,'#CD402A')
        v=list(map(float,re.findall(r'-?[\d.]+',d)))
        xs+=v[::2];ys+=v[1::2]
        path=dict(d=d,stroke=col,strokeWidth=sw,linecap='round',linejoin='round')
        if t is not None:path.update(draw=keys((t,0),(t+seconds,1)),opacity=keys((t,0),(t+.035,1)))
        paths.append(path)
    x=min(xs)-16;y=min(ys)-16;w=max(xs)-x+16;h=max(ys)-y+16
    els.append(dict(type='path',id=name,x=x,y=y,width=w,height=h,viewBox=f'{x} {y} {w} {h}',paths=paths,**kw))
def wiggle(v,a,z,h,f):
    return dict(value=v,wave=dict(fn='sin',freq=f,amp=h,**{'from':a,'to':z}))
def pin(x,y,angle):
    els.append(tape(x,y,118,angle))
cam=[dict(t=0,x=875,y=480,scale=1.15,ease='linear')]
def move(t,z,x,y,s):
    q=cam[-1]
    for j in range(41):
        u=j/40;k=u**3*(10-15*u+6*u*u) if abs(x-q["x"])>500 else u*u*(3-2*u)
        cam.append(dict(t=round(t+(z-t)*u,5),ease='linear',**{f:round(q[f]+k*(a-q[f]),5) for f,a in zip(['x','y','scale'],[x,y,s])}))
path=[(0,1500,689)]
actions=[]
def act(t,name,face='right'):actions.append((round(t,3),name,face))
def walk(a,z,x,y=689):
    prev=path[-1];act(a,'walk','right' if x>prev[1] else 'left')
    path.extend([(a,*prev[1:3]),(z,x,y,'linear')])
def writeon(name,x,y,t,z,angle=-3):
    return add(name,x,y,t,rot=angle,wipe=keys((t,0),(t+(z-t)*.39,.44),(t+(z-t)*.51,.46),(z,1)))
def trace(k,d,t,l=.57,w=7,c='#C74026'):
    ink(k,[(d,t,l,w,c)])
def pop(name,x,y,t,r):
    return add(name,x,y,t,'grow',r,rotate=keys((t,r+15),(t+.32,r-3),(t+.55,r)))
we=at(1,'we');back=at(1,'back');sam=at(1,'sam')
bad=start(2);why=at(2,'so');seam=start(3);score=at(3,'scores');job=at(3,'working')
support=at(3,'support');hang=at(3,'up');skim=at(3,'skimmed');half=at(3,'halfway')
was=next(w['start'] for w in reversed(P[3]) if norm(w['text'])=='was')
prices=[at(8,k) for k in ['four','fourteen','fifty']]
stamp=at(8,'fraction')
page('inbox')
add('memo',222,123,rot=-3,translateY=wiggle(0,0,bad,2,.62))
pin(276,133,-24);add('pin',1130,72,rot=11)
writeon('title',269,210,0,at(1,'please'))
writeon('sorry',294,297,at(1,'please'),at(1,'us')+.25)
trace('underline','M518 401 Q743 371 973 371',at(1,'us'),.52)
writeon('last',310,398,at(1,'for'),we-.05)
writeon('back',245,507,we,back+.13)
trace('circle',ell(550,563,304,69),back+.13,.72)
pop('source',883,508,sam,4)
els[-1].update(width=370,height=145)
# 便签翻到空白面，前一页的笔迹与署名一起收起。
for item in els[3:]:
    item['opacity']=keys((bad-.51,1),(bad-.12,0))
add('worst',304,208,bad,'slide',3,rotate=keys((bad,-10),(bad+.44,5),(bad+.67,3)))
writeon('badge',406,361,bad+.63,why,2)
add('away',550,569,bad+1,'grow',rotate=wiggle(-3,bad+1,seam,2,.79))
trace('worst-line','M384 309 Q686 321 1027 332',at(2,'worst'),.81)
trace('ask',ell(695,445,304,97),why,1.21,8,'#15766D')
writeon('roll',1051,462,why+.67,seam+.67,-5)
page('support')
add('window',534,163,rot=-3)
pin(975,134,9)
add('base',1164,376,rot=5)
cord='M1192 434 '+''.join(f'Q{x-20} {y+30} {x+13} {y+19} Q{x+18} {y+4} {x+9} {y+11} ' for x,y in [(1213+i*26,456+int(54*math.sin(i*.43))) for i in range(11)])
trace('cord',cord,seam+.44,1.34,5,'#215266')
trace('score','M768 391 L822 386 L887 354 L940 372 L1050 324 M1018 318 L1050 324 L1044 354',score-.33,1,9,'#188075')
trace('bad-team','M782 457 Q929 488 1057 454 M867 423 L929 498 M930 421 L865 503',job-.93,1.1)
add('phone',1144,337,translateY=keys((job,0),(support,-154),(hang-.27,-180),(hang,2),(hang+.12,-21),(hang+.29,0)),
    rotate=keys((job,5),(support,-21),(hang-.27,-14),(hang,7),(hang+.25,4)))
trace('ring','M1171 229 L1123 203 M1218 187 L1181 131 M1293 154 L1270 106',support,.76,8)
trace('ring2','M1470 163 L1508 134 M1505 195 L1563 173 M1513 243 L1575 245',support+.77,.71,8)
for j,(x,t) in enumerate(zip([526,856,1260],[skim,half,was-.19])):
    add('fault'+str(j),x,553+j*10,t-.23,'slide',(-5,3,-7)[j],translateX=keys((t-.23,114),(t+.12,-13),(t+.31,0)))
trace('false','M1288 565 L1464 674 M1457 557 L1293 682',was,.43,11)
page('receipts')
writeon('head',515,102,b,b+1,0)
for j,(x,t) in enumerate(zip([463,811,1153],prices)):
    y=[230,212,246][j];rot=[-5,1,6][j];a=b+.82 if not j else t-.66
    add('bill'+str(j),x,y,a,'slide',rot,translateY=keys((a,-386),(t-.27,19),(t-.05,0)),rotate=keys((a,rot-14),(t-.15,rot+2),(t+.11,rot)))
    trace('bar'+str(j),f'M{x+44} {y+311} L{x+44+[26,81,284][j]} {y+311}',t+.38,.75,19,['#16877A','#DB9139','#C64327'][j])
    if j:
        add('shade'+str(j),x,y,rot=rot,opacity=keys((stamp-.83,0),(stamp,.29),(dur-.25,.29),(dur,.20)))
# 两张陪衬票共享一段压暗动画，轮廓和倾角仍按各自票面取。
shades=[v for v in els if v.get('id','').startswith('shade')]
for v in shades:
    els.remove(v)
    v['x']-=750;v['y']-=130
    fade=v.pop('opacity')
els.append(dict(type='group',id='focus',x=750,y=130,width=870,height=589,opacity=fade,children=shades))
add('clip',464,155,rot=-13)
trace('winner',ell(646,452,173,93),stamp-1,.86,9)
pop('stamp',501,548,stamp,-9)
trace('ok','M704 348 L732 377 L799 298',stamp+.37,.58,12,'#087A68')
if not short:
    pop('usage',876,565,at(8,'codex'),-4)
    trace('range','M877 670 L1439 637',at(8,'usage'),1.2,14,'#16877A')
move(.12,3.48,930,475,1.21)
move(we-.9,6.27,818,479,1.288)
move(6.31,10.54,1000,480,1.157)
move(10.58,seam-1.02,860,478,1.22)
move(seam-.92,seam+1.24,STEP+902,477,1.16)
move(seam+1.3,support-.1,STEP+1000,467,1.24)
move(support,hang,STEP+933,463,1.255)
move(hang+.08,was,STEP+850,480,1.16)
move(split-.18,b+.18,2*STEP+850,480,1.16)
move(b+.2,prices[1]-.35,2*STEP+1000,472,1.27)
move(prices[1]-.31,stamp-.86,2*STEP+840,474,1.173)
move(stamp-.82,dur-.05,2*STEP+880,495,1.248)
els=stations[1]['elements']
follow=[(q['t'],q['x']-STEP-850) for q in cam if split-.19<=q['t']<=b+.19]
add('divider',-62,24,translateY=-74,translateX=keys(*follow),rotate=keys((split-.18,-3),(split+.25,0),(b+.18,3)),
    opacity=keys((split-.18,0),(split,1),(b,1),(b+.075,0)),show=window(split-.18,b+.075),z=50)
act(0,'flip','left');act(1.48,'present','left');act(2.65,'point','left')
walk(we-.34,we+.65,1380);act(we+.65,'push','left');act(sam,'surprise','left')
walk(bad,bad+1.34,1497);act(bad+1.34,'oops','left');act(why,'point','left')
walk(seam-1.02,seam+1.24,STEP+283);act(seam+1.24,'point');act(job,'think')
walk(support-.91,support,STEP+366);act(support,'present');act(hang,'surprise')
walk(skim,half,STEP+224);act(half,'point');act(was,'oops')
path.extend([(split+.36,STEP+224,689),(split+.39,2*STEP+263,689,'linear')])
act(split,'flip');act(b,'flip');act(prices[0]-.32,'point')
walk(prices[1]-.58,prices[1]+.53,2*STEP+346);act(prices[1]+.53,'wave');act(prices[2],'surprise')
walk(stamp-.81,stamp,2*STEP+227);act(stamp,'slap');act(stamp+.56,'cheer')
if not short:act(at(8,'usage'),'nod')
# 每件纸物的笔迹共用一层，保留笔划的独立 draw 时间。
def pen_layer(station,ids):
    global els
    els=station['elements']
    strokes=[v for v in els if v.get('id') in ids]
    lines=[p for v in strokes for p in v['paths']]
    index=els.index(strokes[-1])
    ink('pen-'+ids[0],[(p['d'],None,0,p['strokeWidth'],p['stroke']) for p in lines])
    merged=els.pop()
    merged['paths']=lines
    if 'opacity' in strokes[0]:merged['opacity']=strokes[0]['opacity']
    els.insert(index,merged)
    for v in strokes:els.remove(v)
pen_layer(stations[0],['underline','circle'])
pen_layer(stations[0],['worst-line','ask'])
pen_layer(stations[1],['cord','score','bad-team','ring','ring2','false'])
pen_layer(stations[2],['bar0','bar1','bar2','winner','ok'])
decor=[]
write(EP/'storyboard/keyframes.json',{'01-first':0,'02-apology':sam+.62,'03-codex':seam-1.1,'04-seam':seam+.16,'05-divider':split+.4,'06-bills':stamp+.44,'07-read':dur-.17})
Z=zig(path,[(t,z,ac,face) for (t,ac,face),(z,_,_) in zip(actions,actions[1:]+[(dur,None,None)])])
layout=dict(version=1,decor=decor,canvas=dict(width=6720,height=3780,color='paper',paper=dict(src='reference/v11/assets/paper/lab-notes-canvas.png',tile=dict(width=3192,height=1800))),stations=stations)
audio=[dict(src=A+'narration/voice-master.wav',at=0,end=split),dict(src=A+'narration/voice-master.wav',at=b,end=speechEnd if short else dur,**{'from':cut})]
sfx=[dict(src=A+'assets/'+k+'.wav',at=t,volume=1) for k,t in [('clack',hang),('turn',split+.07),('seal',stamp)]]
write(D/'layout.json',layout)
write(D/'route.json',dict(version=1,duration=dur,frame=dict(width=1920,height=1080),camera=dict(keys=cam),zig=Z,audio=audio,sfx=sfx))
files=sorted(x for x in OUT.glob('*.png') if not x.name.startswith('price'))+sorted(OUT.glob('*.wav'))+sorted((OUT.parent/'narration').glob('*.wav'))
(EP/'media.sha256').write_text(''.join(hashlib.sha256(x.read_bytes()).hexdigest()+'  '+str(x.relative_to(root()))+'\n' for x in files))
