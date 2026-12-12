"""13 站复写卷。定调动画复用原元素、轨道和粒度，换场只用静音重排出的空隙。"""
import sys,copy,shutil,subprocess,re,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from timeline import *
from paperkit.scene import zig,ell,arrow_d,hand_d,tape
P=split(read(H/'aligned.json'))
S={n:a[0]['start'] for n,a in P.items()}
E={n:a[-1]['end'] for n,a in P.items()}
SD=EP/'sample/data'
sample=read(SD/'layout.json');sr=read(SD/'route.json')
# 每联采用站内坐标，票夹间的余量留给卷线与装订。
grid=[(0,0),(1,0),(2,0),(3,0),(4,0),(4,1),(4,2),(3,2),(2,2),(1,2),(0,2),(0,1),(1,1),(2,1)]
origins=[(460+1810*x,955+1390*y) for x,y in grid]
right=[1,0,1,0,1,1,1,0,1,0,1,0,1,0]
titles='Call Transcript Court Rewind Code Persistent Rates Permissions Listen Tea Tuner Shuffle Bills Verdict'.split()
st=[dict(id=k,region=dict(x=x,y=y,width=1810,height=1030),elements=[]) for k,(x,y) in zip(titles,origins)]
def T(n,x=0):return round(S[n]+x,4)
def K(*a):return dict(keys=[dict(t=round(t,5),v=round(v,5),ease='linear') for t,v in a])
def shift(x,dt):
    if type(x)==dict:
        return {k:round(v+dt,5) if k in ('t','from','to','start','end') and isinstance(v,(float,int)) else shift(v,dt) for k,v in x.items()}
    return [shift(v,dt) for v in x] if type(x)==list else x
def local(i,x,y):
    a,b=origins[i];return a+x,b+y
def frame(i,x,y,z):return (*local(i,x,y),z)
def shot(i,z=0):
    if i==0:return frame(i,875,480,1.15)
    if i==1:return frame(i,844,484,1.16)
    if i==11:return frame(i,872,485,1.16)
    return frame(i,(860-66*z if right[i] else 865+72*z),495+8*z,1.16+.143*z)
def foot(i,z=0):
    x=1500 if i==0 else 213 if i==1 else 222 if i==11 else (1510-z*142 if right[i] else 220+z*146)
    return local(i,x,689-z*14)
dt=T(28)-18.833
for i,j,t in [(0,0,0),(1,1,1.34),(11,2,dt)]:
    st[i]['elements']=[shift(x,t) for x in sample['stations'][j]['elements'] if not x.get('id','').startswith('divider')]
    for x in st[i]['elements']:
        if x['type']=='frames':x['show']=[{'from':x['clock']['start']}]
        if x.get("id","").startswith("won-"):x["show"][0].pop("to",None)
        if x.get('id')=='table':x['id']='shuffled'
decor=copy.deepcopy(sample['decor'])
for e in decor[0]['elements']:e['x'],e['y']=local(0,e['x'],e['y'])
cam=[];path=[];acts=[];travel=[];sounds=[];windows=[]
def camera(t,b):
    cam.append(dict(t=round(t,5),x=round(b[0],4),y=round(b[1],4),scale=round(b[2],5),ease='linear'))
def move(a,b,to):
    q=cam[-1];assert q['t']<a,(q,a)
    for j in range(49):
        u=j/48;k=u**3*(10-15*u+6*u*u)
        camera(a+u*(b-a),[q[f]+k*(x-q[f]) for f,x in zip(('x','y','scale'),to)])
def face(i):return 'left' if right[i] else 'right'
def act(t,name,look):
    acts.append((round(t,3),name,look))
def walk(a,b,target):
    x,y=path[-1][1:3];act(a,'walk','right' if target[0]>x else 'left')
    path.extend([(a,x,y),(b,*target,'linear')])
def seam(i):
    n=starts[i];a=E[n-1]+.034;b=S[n]-.034
    old=path[-1][1:3];goal=foot(i);dx=goal[0]-old[0];dy=goal[1]-old[1]
    pad=.031 if i==10 else 0
    move(a-pad,b+pad,shot(i));travel.append([n,a-pad,b+pad])
    if abs(dy)>500 or abs(dx)>=770:
        # 跨大幅或上下两层时随跳起姿势越过纸脊，沿光滑弧线落在下一页。
        act(a-.14,'jump_in','left' if dx<0 else 'right')
        for j in range(19):
            u=j/18;k=u**3*(10-15*u+6*u*u)
            path.append((a+.107+(b-a-.21)*u,round(old[0]+dx*k,3),round(old[1]+dy*k-104*math.sin(math.pi*u)**2,3),'linear'))
    else:
        walk(a-.16 if i==1 else a+.025,b+.08 if i==1 else b-.03,goal)
    act(b+.08 if i==1 or abs(dy)>500 or abs(dx)>=770 else b-.03,'present',face(i))
def sample_path(i,t1,t2,off,base):
    for q in sr['camera']['keys']:
        if t1<=q['t']<=t2:camera(q['t']+off,frame(i,q['x']-base,q['y'],q['scale']))
    for q in sr['zig']['path']:
        if t1<=q['t']<=t2:path.append((q['t']+off,*local(i,q['x']-base,q['y']),'linear'))
    for q in sr['zig']['actions']:
        if t1<=q['start']<=t2:act(q['start']+off,q['action'],q['facing'])
sample_path(0,0,7.41,0,0)
seam(1)
sample_path(1,9.5,17.4,1.34,1810)
def breathe(i,a,b):
    # 纸页两端往返各一步，停点用手指带出模型细节。
    count=2 if b-a<26 else 4 if b-a<50 else 6
    cur=path[-1][1:3]
    for j in range(count):
        u=(j+.54)/count;t=a+u*(b-a)
        z=1-j%2
        target=foot(i,z)
        if i==11:
            target=local(i,887 if z else 746,676)
            pos=frame(i,1438 if z else 1340,493,1.289 if z else 1.162)
        elif i==1:
            target=local(i,349 if z else 232,685)
            pos=frame(i,930 if z else 858,498,1.28 if z else 1.16)
        else:pos=shot(i,z)
        walk(t-.09,t+1.26,target);act(t+1.26,'point' if z else 'present',face(i));move(t,t+1.6,pos)
breathe(1,T(3),E[3])
for i in range(2,len(st)):
    seam(i)
    if i==11:
        sample_path(i,19.4,38.4,dt,3620)
    a=S[starts[i]] if i!=11 else S[30]
    b=E[starts[i+1]-1] if i<13 else E[36]
    breathe(i,a,b)
OUTRO=614.165
act(612.29,'cheer','right')
move(612.404,614.127,(4985,2820,.202))
# 补齐口播的短手势。走路和已定调动作不被截断。
poses=['nod','push','think','point','slap','present','shrug','comment','surprise','point','think','push','present']
actions=[]
for (a,name,side),(b,_,_) in zip(acts,acts[1:]+[(627.8,None,None)]):
    assert b>a,(a,b,name)
    n=1 if name=='walk' else math.ceil((b-a)/2.02)
    for j in range(n):
        pose=name if not j else poses[len(actions)%len(poses)]
        actions.append((a+(b-a)*j/n,a+(b-a)*(j+1)/n,pose,side))
Z=zig(path,actions)
write(H/'zig.json',Z)
write(H/'travel.json',travel)
write(H/'camera.json',cam)
def publish():
    import tempfile
    lay=dict(version=1,canvas=dict(sample['canvas'],width=10000,height=5700),stations=st,decor=decor)
    route=dict(version=1,duration=OUTRO,frame=sr['frame'],camera=dict(keys=cam),zig=Z,audio=[dict(src=A+'narration/paced.wav',at=0,end=612.76)],sfx=sounds)
    route['zig']['actions']=[a for a in Z['actions'] if a['start']<OUTRO]
    route['zig']['actions'][-1]['end']=OUTRO
    ch=EP.parents[1]
    with tempfile.TemporaryDirectory(dir=H) as d:
        p=Path(d);write(p/'layout.json',lay);write(p/'route.json',route);shutil.copy(H/'display.json',p/'words.json')
        subprocess.run(['npm','run','--silent','outro','--','--data',str(p),'--outro',str(ch/'outro/outro.json'),'--at',str(OUTRO),'--out',str(p/'end')],cwd=ch/'stage',check=True)
        D.mkdir(exist_ok=True)
        for k in ['layout','route','words']:shutil.copy(p/'end'/(k+'.json'),D)
def cue(t,key):sounds.append(dict(src=A+'assets/'+key+'.wav',at=round(t,4),volume=1))
for j,(n,a,b) in enumerate(travel):cue((a+b)/2-.49-(.25 if n==7 else 0),['pull','wind','fold','leaf'][j%4])
for key,ts in dict(clack=[5.64,315,344,587],tap=[45,132,184,222,363,411,471,524,571],
        tick=[65,152,210,261,327,509,600],note=[78,238,449],
        flap=[383],pen=[22,58,174,290,398],turn=[102,274,438,533.48],seal=[37.16+dt],pan=[612.49]).items():
    for t in ts:cue(t,key)
sounds.sort(key=lambda x:x['at'])
