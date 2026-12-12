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
# 原图坐标映射为纸面坐标。标注和旋转的剪报共用一个中心。
def mounted(x,y,w,h,angle,u,v):
    a=math.radians(angle)
    return (x+w/2+(u-w/2)*math.cos(a)-(v-h/2)*math.sin(a),
            y+h/2+(u-w/2)*math.sin(a)+(v-h/2)*math.cos(a))
def on_card(card,pts):
    return 'M'+' L'.join('%.2f %.2f'%mounted(*card,u,v) for u,v in pts)
def around(card,x,y,rx,ry):
    return on_card(card,[(x+rx*math.cos(i*.12)*(1+.016*math.sin(i*7)),
                          y+ry*math.sin(i*.12)*(1+.034*math.cos(i*5))) for i in range(-15,41)])
sam_card=(171,177,1094,438,-1.4)
vb_card=(148,185,670,187,-3.2)
matt_card=(778,118,630,531,2.5)
retire=keys((1.42,0),(1.84,1),(bad-.52,1),(bad-.1,.23),(bad+.89,0))
# 整帖和从同一帖放大的赛车视频封面，随后拉出原文特写。
add('racePrint',668,166,rot=5)
add('samFull',160,50,rot=-3)
els[:]=[dict(type='group',id='press-kit',x=0,y=0,width=1300,height=688,children=els[:],
    translateX=keys((0,27),(1.65,0),(2.58,-70)),opacity=keys((1.52,1),(2.37,0)))]
add('postSam',171,177,rot=-1.4,opacity=retire,
    translateX=keys((1.42,-300),(2.24,9),(2.55,0)),
    translateY=keys((1.42,-186),(2.45,0),(bad-.52,0),(bad+.64,29)),
    scale=keys((1.42,.428),(2.25,1.018),(2.52,1)))
trace('underline',on_card(sam_card,[(47,255),(96,253),(167,256),(232,252),(280,254)]),at(1,'please'),.75,5,'#E33837')
trace('circle',around(sam_card,645,233,111,30),we,.83,4,'#E33837')
for item in els[2:]:item['opacity']=retire
writeon('roll',1121,460,why+.59,seam+.61,-5)
news=add('newsVB',156,193,bad-.32,'slide',rotate=keys((bad-.32,-8),(bad+.09,-1),(bad+.27,-3.2)),
    translateX=keys((bad-.32,-126),(bad+.19,0)))
news.update(width=1048*.67,height=327*.67)
add('postMatt',778,118,bad+.65,'slide',rotate=keys((bad+.65,9),(bad+1.12,2.5)),
    translateX=keys((bad+.65,133),(bad+1.16,0)))
trace('worst-line',on_card(vb_card,[(x*.67,y*.67) for x,y in [(72,135),(129,133),(238,135),(381,134),(468,132)]]),bad+.34,.66,3.5)
trace('ask',around(matt_card,224,88,69,18),at(2,'worst')-.16,.74,3.5)
add('deskTag',296,426,why-.06,'grow',opacity=keys((why-.06,0),(why+.15,1)),rotate=keys((why-.06,12),(why+.28,-5),(why+.52,-2)))
page('support')
add('shell',465,126)
# 先打命令，再按读文件、动代码、交差三步回显。
def print_line(i,t,z):
    add('command'+str(i),495,[190,245,329,412][i],t,wipe=keys((t,0),(t+(z-t)*.28,.33),(t+(z-t)*.45,.37),(z,1)))
print_line(0,seam+.63,score+.78)
print_line(1,job-.62,job+.93)
print_line(2,skim+.41,half+.04)
print_line(3,was-.53,was+.01)
add('base',1242,370,rot=5)
cord='M1260 443 '+''.join(f'Q{x-20} {y+30} {x+13} {y+19} Q{x+18} {y+4} {x+9} {y+11} ' for x,y in [(1284+i*26,456+int(54*math.sin(i*.43))) for i in range(11)])
trace('cord',cord,seam+.44,1.34,5,'#215266')
add('phone',1222,330,translateY=keys((job,0),(support,-154),(hang-.27,-180),(hang,2),(hang+.12,-21),(hang+.29,0)),
    rotate=keys((job,5),(support,-21),(hang-.27,-14),(hang,7),(hang+.25,4)))
trace('ring','M1260 217 L1220 190 M1295 181 L1250 126 M1368 155 L1350 107',support,.76,8)
trace('ring2','M1515 154 L1552 126 M1557 188 L1612 162 M1578 232 L1628 236',support+.77,.71,8)
for j,(x,t) in enumerate(zip([507,918],[skim,half])):
    add('fault'+str(j),x,560+j*8,t-.23,'slide',(-4,3)[j],translateX=keys((t-.23,95),(t+.12,-10),(t+.31,0)))
trace('skip','M510 278 Q439 284 442 391 Q439 527 547 549 M529 520 L547 549 L508 560',skim-.23,.64,5)
trace('tests','M814 406 Q960 407 1063 405 Q1200 402 1199 550 M1178 525 L1199 550 L1219 521',half-.17,.66,5)
trace('false','M527 413 L632 459 M626 414 L531 465',was,.43,9)
# 等待下一条输出时光标留在上一行末尾。
for j,(x,y,t,z) in enumerate([(1150,215,score+.78,job-.62),(1048,271,job+.93,skim+.41),(1050,357,half+.04,was-.53),(643,438,was+.02,split)]):
    trace('cursor'+str(j),f'M{x} {y-13} L{x} {y+13}',t,.05,8,'#24749A')
    els[-1]['paths'][0]['opacity']=keys((t-.01,0),*[(t+i*.18,1 if i%3<2 else .1) for i in range(int((z-t)/.18)+1)],(z,0))
page('receipts')
# 出纸口裁住票顶，票面从终端底下推出，避免经过命令行。
header=writeon('benchmark',445,65,b,b+.92,0)
header['z']=4
trace('progress','M671 192 L1154 192',b+.83,1.22,9,'#0D9974')
for j,(x,t) in enumerate(zip([463,811,1153],prices)):
    y=[230,212,246][j];rot=[-5,1,6][j];a=b+.82 if not j else t-.66
    add('receipt'+str(j),x,y,a,'slide',rot,translateY=keys((a,-503),(t-.27,19),(t-.05,0)),rotate=keys((a,rot-14),(t-.15,rot+2),(t+.11,rot)))
    bill=els.pop()
    bill['y']-=184
    els.append(dict(type='group',id='print'+str(j),x=0,y=184,width=1640,height=541,
                    style=dict(overflow='hidden'),children=[bill]))
    trace('bar'+str(j),f'M{x+44} {y+311} L{x+44+[26,81,284][j]} {y+311}',t+.38,.75,19,['#16877A','#DB9139','#C64327'][j])
    if j:
        add('dimReceipt'+str(j),x,y,rot=rot,opacity=keys((stamp-.83,0),(stamp,.29),(dur-.25,.29),(dur,.20)))
# 两张陪衬票共享一段压暗动画，轮廓和倾角仍按各自票面取。
shades=[v for v in els if v.get('id','').startswith('dimReceipt')]
for v in shades:
    els.remove(v)
    v['x']-=750;v['y']-=130
    fade=v.pop('opacity')
els.append(dict(type='group',id='focus',x=750,y=130,width=870,height=589,opacity=fade,children=shades))
add('clip',389,178,rot=-13,z=5)
trace('winner',ell(646,452,173,93),stamp-1,.86,9)
pop('stamp',501,548,stamp,-9)
trace('ok','M731 337 L749 357 L799 298',stamp+.37,.58,12,'#087A68')
if not short:
    pop('usage',876,565,at(8,'codex'),-4)
    trace('range','M877 670 L1439 637',at(8,'usage'),1.2,14,'#16877A')
move(.12,3.48,897,454,1.23)
move(we-.9,6.27,813,461,1.288)
move(6.31,10.54,932,480,1.157)
move(10.58,seam-1.02,817,478,1.22)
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
pen_layer(stations[1],['cord','skip','tests','ring','ring2','false','cursor0','cursor1','cursor2','cursor3'])
pen_layer(stations[2],['progress','bar0','bar1','bar2','winner','ok'])
els[-1]['z']=6
decor=[]
write(EP/'storyboard/keyframes.json',{'01-first':0,'02-apology':sam+.62,'03-codex':seam-1.1,'04-seam':seam+.16,'05-divider':split+.4,'06-bills':stamp+.44,'07-read':dur-.17})
Z=zig(path,[(t,z,ac,face) for (t,ac,face),(z,_,_) in zip(actions,actions[1:]+[(dur,None,None)])])
layout=dict(version=1,decor=decor,canvas=dict(width=6720,height=3780,color='paper',paper=dict(src=A+'assets/graphPaper.png',tile=dict(width=1440,height=960))),stations=stations)
audio=[dict(src=A+'narration/voice-master.wav',at=0,end=split),dict(src=A+'narration/voice-master.wav',at=b,end=speechEnd if short else dur,**{'from':cut})]
sfx=[dict(src=A+'assets/'+k+'.wav',at=t,volume=1) for k,t in [('clack',hang),('turn',split+.07),('seal',stamp)]]
write(D/'layout.json',layout)
write(D/'route.json',dict(version=1,duration=dur,frame=dict(width=1920,height=1080),camera=dict(keys=cam),zig=Z,audio=audio,sfx=sfx))
def used_images(elements):
    for el in elements:
        if el.get('type')=='image' and el['src'].startswith(A):
            yield OUT/Path(el['src']).name
        yield from used_images(el.get('children',[]))
files=sorted({OUT/'graphPaper.png',*(p for st in stations for p in used_images(st['elements']))})+sorted((OUT.parent/'sources').glob('*.png'))+sorted(OUT.glob('*.wav'))+sorted((OUT.parent/'narration').glob('*.wav'))
(EP/'media.sha256').write_text(''.join(hashlib.sha256(x.read_bytes()).hexdigest()+'  '+str(x.relative_to(root()))+'\n' for x in files))
