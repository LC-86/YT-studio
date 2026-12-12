"""回岗工作台。词时只读，开场与收银机沿用定调版，固定片尾交给频道命令。"""
from pathlib import Path
import os, sys, math, json, subprocess, hashlib, tempfile, shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
from desk import EP,OUT,root
from paperkit.scene import zig,ell
from PIL import Image

from timing import H,read,write,shifted,split,starts
D=EP/'film'
A='episodes/'+EP.name+'/'
edits=read(H/'edits.json')
P=split(read(H/'aligned.json'))
raw=split(read(EP/'逐词时间表.json'))
S={n:v[0]['start'] for n,v in P.items()}
E={n:v[-1]['end'] for n,v in P.items()}
def T(n,word=0,occ=0):
    if isinstance(word,str):
        return [w['start'] for w in P[n] if w['text'].strip('“”":,!.?').lower()==word][occ]
    return shifted(raw[n][0]['start']+word,edits)
OUTRO=617.573
titles='Inbox Support Backlash Index Bench Receipts Race Tests Rates Sutro Manhattan Paris Railroad Mossmere Replay Storm Linea Budget Maths Descent Frames Return Review Context Checklist'.split()
grid=[(i,0) for i in range(5)]+[(4,i) for i in range(1,5)]+[(i,4) for i in range(3,-1,-1)]+[(0,i) for i in (3,2,1)]+[(1,1),(2,1),(3,1),(3,2),(3,3),(2,3),(1,3),(1,2),(2,2)]
origins=[(465+1810*x,280+1050*y) for x,y in grid]
st=[dict(id=k,region=dict(x=x,y=y,width=1810,height=1040),elements=[]) for k,(x,y) in zip(titles,origins)]
sample=read(EP/'sample/data/layout.json')
sr=read(EP/'sample/data/route.json')
def shift(x,dt):
    if type(x)==dict:
        return {k:round(v+dt,5) if k in ('t','from','to','start','end') and isinstance(v,(float,int)) else shift(v,dt) for k,v in x.items()}
    return [shift(v,dt) for v in x] if type(x)==list else x
dt=S[8]-raw[8][0]['start']+round(sr['audio'][1]['from']-sr['audio'][1]['at'],6)
for i,j in [(0,0),(1,1),(5,2)]:
    st[i]['elements']=[shift(x,dt if i==5 else .69 if i==1 else 0) for x in sample['stations'][j]['elements'] if not x['id'].startswith('divider')]
# 保留完整推文，用较小的伴随相纸为原图暗部留白。
st[0]['elements'][0]['children'][0]['scale']=.925
def K(*pairs):
    return dict(keys=[dict(t=round(t,5),v=round(v,5),ease='linear') for t,v in pairs])
def local(i,x,y):
    a,b=origins[i];return a+x,b+y
def face(i):return 'left' if i%2==0 else 'right'
def camera(t,pos):
    x,y,z=pos
    cam.append(dict(t=round(t,5),x=round(x,4),y=round(y,4),scale=round(z,5),ease='linear'))
def move(a,b,pos):
    q=cam[-1];assert a>q['t'] and b>a,(a,b,q)
    for j in range(49):
        u=j/48;k=u**3*(10-15*u+6*u*u)
        camera(a+(b-a)*u,[q[f]+k*(x-q[f]) for f,x in zip(('x','y','scale'),pos)])
def act(t,name,side):acts.append((round(t,3),name,side))
def walk(a,b,target):
    x,y=path[-1][1:3];act(a,'walk','right' if target[0]>x else 'left')
    path.extend([(a,x,y),(b,*target,'linear')])
def foot(i,z=0):
    return local(i,(1550-106*z if i%2==0 else 241+106*z),686-9*z)
def view(i,z=0):
    # 以靠外的脚点为界，始终给 644 px 的整张动作精灵留足半幅。
    center=(867-29*z if i%2 else 926+21*z)
    return (*local(i,center,476+7*z),1.152+.06*z)
cam=[];path=[];acts=[];travel=[];sounds=[]
for q in sr['camera']['keys']:
    t=q['t']
    if 13.4<=t<=15.56:t=13.665+(t-13.4)*1.31/2.16
    elif t>15.56:t+=.69
    # 提问气泡也留在画内，沿入站曲线渐进修正。
    u=min(1,max(0,(t-10.58)/2.72));v=min(1,max(0,(t-13.665)/1.31))
    pad=83*(u*u*(3-2*u)-v*v*(3-2*v))
    if t<26.7:
        # 贴近终端时仍让问号、抬起的手和鞋都留在画内。
        scale=q['scale']
        if t>=14.975:
            pad-=max(0,q['x']-2712)*.69
            scale=1.16+(scale-1.16)*.46
        if t<8.2:scale-=.06*math.sin(math.pi*t/8.2)**2
        if 14.975<t<26.5:scale-=.054*math.sin(math.pi*(t-14.975)/11.525)**2
        if 23.82<t<26.69:scale-=.045*math.sin(math.pi*(t-23.82)/2.87)**2
        if 12.95<t<14.34:scale-=.115*math.sin(math.pi*(t-12.95)/1.39)**2
        if 14.24<t<15.55:scale-=.176*math.sin(math.pi*(t-14.24)/1.31)**2
        camera(t,(*local(0,q['x']+pad,q['y']),scale))
def entry_time(t):
    # 让实走的重心落在无字幕取景窗里，保留首尾收脚。
    return {13.3:13.54,15.56:15.03}.get(t,t+(.69 if t>15.56 else 0))
for q in sr['zig']['path']:
    if q['t']<=26.5:path.append((entry_time(q['t']),*local(0,q['x'],q['y']),'linear'))
for q in sr['zig']['actions']:
    if q['start']<26.5:act(entry_time(q['start']),q['action'],q['facing'])
def seam(i):
    n=starts[i];mid=(S[n]+E[n-1])/2
    # 抬脚与收脚分摊到前后两句，最快的跨越在段间完成。
    a=mid-.655;b=mid+.655
    # 浴场向左回折入城。先让出左沿，再跟着实际步幅抵达街口。
    goal=(*local(i,965,476),1.147) if i==10 else view(i)
    move(a,b,goal);travel.append((n,a,b))
    x,y=path[-1][1:3];tx,ty=foot(i);dx,dy=tx-x,ty-y
    if abs(dy)<20 and abs(dx)<715:
        walk(a-.02,b+.02,(tx,ty)) if i==10 else walk(a-.173,b+.183,(tx,ty))
    else:
        act(a-.08,'jump_in','left' if dx<0 else 'right')
        for j in range(25):
            u=j/24;k=u**3*(10-15*u+6*u*u)
            path.append((a+u*(b-a),round(x+dx*k,3),round(y+dy*k-90*math.sin(math.pi*u)**2,3),'linear'))
    act(b+(.02 if i==10 else .183),'present',face(i))
def breathe(i,a,b):
    m=max(2,round((b-a)/4.9))
    for j in range(m):
        q=a+(b-a)*j/m;r=a+(b-a)*(j+1)/m
        v=1-j%2
        endshot=(*local(i,837,476),1.147) if i==9 and j==m-1 else view(i,v)
        move(q+.10,r-.14,endshot)
        if j%2==0 or i==24:
            t=(q+r)*.5-.56
            walk(t,t+1.08,foot(i,1-(j//2)%2 if i!=24 else v))
            act(t+1.08,['point','push','present','think','nod'][i%5],face(i))
        else:
            act((q+r)/2-.61,'wave' if (i+j)%3 else 'cheer',face(i))
for i in range(2,len(st)):
    seam(i)
    last=starts[i+1] if i+1<len(st) else None
    stop=(S[last]+E[last-1])/2-.9 if last else 615.93
    breathe(i,travel[-1][2]+.16,stop)
# 横跨纸脊时脚步的收脚帧落后于镜头，拉开半拍，让全身始终留在纸上。
for n,a,b in travel:
    if n not in (6,15,20,29,37):continue
    for q in cam:
        u=(q['t']-b+.88)/1.61
        if 0<u<1:q['scale']=round(q['scale']-(.095 if n==15 else .201)*math.sin(u*math.pi)**2,5)
act(616.01,'cheer','left')
move(616.202,617.527,(4990,2830,.193))
poses=['nod','push','think','point','slap','present','shrug','comment','surprise','point','think','push','present']
actions=[]
for (a,name,side),(b,_,_) in zip(acts,acts[1:]+[(OUTRO,None,None)]):
    assert b>a,(a,b,name)
    count=1 if name in ('walk','jump_in') else math.ceil((b-a)/1.94)
    for j in range(count):
        pose=name if not j else poses[len(actions)%len(poses)]
        actions.append((a+j*(b-a)/count,a+(j+1)*(b-a)/count,pose,side))
Z=zig(path,actions)
def cue(t,key):sounds.append(dict(src=A+'assets/'+key+'.wav',at=round(t,4),volume=1))
cue(T(3,'up'),'clack');cue(13.99,'air');travel.insert(0,(3,13.665,14.975))
for j,(n,a,b) in enumerate(travel[1:]):
    key=['leaf','turn','air','fold'][j%4]
    # 翻纸声主峰在起声约 0.48 秒后，提前 9 帧让它贴近跨站中点。
    cue((a+b)/2-(.47 if key=='turn' else .32),key)
for key,events in {'tick':[(9,'hour'),(18,'sixteen'),(27,'billion'),(30,'percent'),(34,'scan')],
        'seal':[(8,'fraction'),(17,'subscribe'),(22,'code'),(28,'license'),(37,'merge')],
        'pencil':[(4,'venturebeat'),(13,'two'),(15,'subway'),(20,'prompt'),(25,'arrows'),(32,'taipei'),(39,'conclusion')],
        'tap':[(10,'suite'),(21,'house'),(26,'lightning'),(33,'ready'),(36,'steer')]}.items():
    for n,w in events:cue(T(n,w),key)
cue(616.53,'fold')
sounds.sort(key=lambda x:x['at'])
def publish(background):
    lay=dict(version=1,canvas=dict(sample['canvas'],width=10000,height=5700),stations=st,decor=background)
    route=dict(version=1,duration=OUTRO,frame=sr['frame'],camera=dict(keys=cam),zig=Z,audio=[dict(src=A+'narration/paced.wav',at=0,end=616.513)],sfx=sounds)
    ch=EP.parents[1]
    with tempfile.TemporaryDirectory(dir=H) as temp:
        p=Path(temp);write(p/'layout.json',lay);write(p/'route.json',route);shutil.copy(H/'display.json',p/'words.json')
        subprocess.run(['npm','run','--silent','outro','--','--data',str(p),'--outro',str(ch/'outro/outro.json'),'--at',str(OUTRO),'--out',str(p/'end')],cwd=ch/'stage',check=True)
        D.mkdir(exist_ok=True)
        for k in ['layout','route','words']:shutil.copy(p/'end'/(k+'.json'),D)
    def assets(x):
        if isinstance(x,dict):
            for v in x.values():yield from assets(v)
        elif isinstance(x,list):
            for v in x:yield from assets(v)
        elif isinstance(x,str) and x.endswith(('.png','.wav')):yield root()/x
    files=set(assets(lay))|set(assets(sample))|set(assets(sr))|set(assets(read(D/'route.json')))
    for folder,ext in [('sources','png'),('narration','wav')]:files.update((OUT.parent/folder).glob('*.'+ext))
    files.update(OUT.glob('*.wav'))
    files.update((OUT.parent/'film').glob(EP.name+'-full-v*.mp4'))
    write(H/'travel.json',travel)
    (EP/'media.sha256').write_text(''.join(hashlib.sha256(x.read_bytes()).hexdigest()+'  '+str(x.relative_to(root()))+'\n' for x in sorted(files)))
