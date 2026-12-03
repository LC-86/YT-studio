# Doodle engine: wobbly hand-drawn strokes, springs, camera, pen tip. 1920x1080 world units, 2x supersample.
import math, json, os, random
from PIL import Image, ImageDraw, ImageFont
W, H, SS, FPS = 1920, 1080, 2, 30
INK=(34,30,27); ORANGE=(240,108,52); YEL=(255,206,64); RED=(222,64,58); GREEN=(40,150,100)
GREY=(170,164,154); DARK=(52,46,58); PAPER=(250,246,236); TEAL=(28,140,140); PINK=(236,120,150)
# RayChui v11 parity: v11 was drawn with Permanent Marker as 'marker' (vendored in ../fonts); 'hand'/'thin' are unused by Zig.
_FONT_DIR=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','fonts')
FONTS={'hand':('/System/Library/Fonts/Noteworthy.ttc',1),'marker':(os.path.join(_FONT_DIR,'PermanentMarker-Regular.ttf'),0),
       'thin':('/System/Library/Fonts/MarkerFelt.ttc',0)}
_fc={}
def font(kind,size):
    k=(kind,int(size))
    if k not in _fc:
        p,i=FONTS[kind]; _fc[k]=ImageFont.truetype(p,max(4,int(size)),index=i)
    return _fc[k]
def clamp(x,a=0.0,b=1.0): return a if x<a else b if x>b else x
def ease(x): x=clamp(x); return x*x*(3-2*x)
def eio(x): x=clamp(x); return 4*x*x*x if x<.5 else 1-(-2*x+2)**3/2
def eout(x): x=clamp(x); return 1-(1-x)**3
def spring(u,dur=0.38):
    if u<=0: return 0.0
    x=u/dur
    if x>3: return 1.0
    return 1-math.exp(-5.5*x)*math.cos(7*x)
def prog(t,t0,dur): return ease((t-t0)/dur) if dur>0 else (1.0 if t>=t0 else 0.0)
def lerp(a,b,k): return a+(b-a)*k

class Painter:
    def __init__(s,img,t):
        s.img=img; s.d=ImageDraw.Draw(img,'RGBA'); s.t=t; s.boil=int(t*10)
        s.cam=(1.0,W/2,H/2); s.stack=[]; s.pens=[]; s.alpha=1.0
    # transforms: local -> world (stack of (ax,ay,scale,dx,dy,rot)), world -> screen via cam
    def push(s,ax=0,ay=0,sc=1.0,dx=0,dy=0,rot=0.0): s.stack.append((ax,ay,sc,dx,dy,rot))
    def pop(s): s.stack.pop()
    def scale_total(s):
        k=s.cam[0]
        for f in s.stack: k*=f[2]
        return k
    def tp(s,x,y):
        for ax,ay,sc,dx,dy,rot in reversed(s.stack):
            x,y=(x-ax)*sc,(y-ay)*sc
            if rot: c,n=math.cos(rot),math.sin(rot); x,y=x*c-y*n,x*n+y*c
            x,y=x+ax+dx,y+ay+dy
        z,fx,fy=s.cam
        return ((x-fx)*z+W/2)*SS,((y-fy)*z+H/2)*SS
    def col(s,c,a=1.0):
        a=a*s.alpha
        return (c[0],c[1],c[2],int(255*clamp(a))) if len(c)==3 else (c[0],c[1],c[2],int(c[3]*clamp(a)))
    def wob(s,pts,seed,amp=1.4,closed=False,live=False):
        if closed: pts=pts+[pts[0]]
        out=[]; step=7.0
        for (x0,y0),(x1,y1) in zip(pts,pts[1:]):
            L=math.hypot(x1-x0,y1-y0); n=max(1,int(L/step))
            for i in range(n): out.append((lerp(x0,x1,i/n),lerp(y0,y1,i/n)))
        out.append(pts[-1])
        r=random.Random(seed*7919+(s.boil if live else 0)); p1,p2=r.random()*6.28,r.random()*6.28
        res=[]
        for i,(x,y) in enumerate(out):
            res.append((x+amp*math.sin(i*.31+p1)+amp*.5*math.sin(i*.83+p2),y+amp*math.cos(i*.27+p2)+amp*.5*math.sin(i*.71+p1)))
        return res
    def path(s,pts,c=INK,w=5,k=1.0,seed=1,closed=False,a=1.0,pen=True,amp=1.4):
        if k<=0 or len(pts)<2: return
        k=1.0 if k>0.998 else k
        p=s.wob(pts,seed,amp,closed,live=k<1)
        if k<1:
            cum=[0]
            for (x0,y0),(x1,y1) in zip(p,p[1:]): cum.append(cum[-1]+math.hypot(x1-x0,y1-y0))
            tgt=cum[-1]*k; q=[p[0]]
            for i in range(1,len(p)):
                if cum[i]<=tgt: q.append(p[i])
                else:
                    f=(tgt-cum[i-1])/max(1e-6,cum[i]-cum[i-1]); q.append((lerp(p[i-1][0],p[i][0],f),lerp(p[i-1][1],p[i][1],f))); break
            p=q
            if pen: s.pens.append(s.tp(*p[-1]))
        sp=[s.tp(x,y) for x,y in p]; ww=max(1,int(w*SS*s.scale_total())); cc=s.col(c,a)
        if len(sp)>=2: s.d.line(sp,fill=cc,width=ww,joint='curve')
        r=ww/2
        for x,y in (sp[0],sp[-1]): s.d.ellipse([x-r,y-r,x+r,y+r],fill=cc)
    def poly(s,pts,c,a=1.0,seed=3):
        p=s.wob(pts,seed,1.0,True); s.d.polygon([s.tp(x,y) for x,y in p],fill=s.col(c,a))
    def text(s,txt,x,y,size=40,c=INK,kind='hand',k=1.0,anchor='mm',a=1.0,pen=True):
        if k<=0: return
        n=len(txt); m=int(math.ceil(n*clamp(k)))
        sc=s.scale_total(); f=font(kind,size*SS*sc)
        r=random.Random(sum(map(ord,txt))+(s.boil if k<1 else 0)); jx,jy=r.uniform(-.8,.8),r.uniform(-.8,.8)
        X,Y=s.tp(x+jx,y+jy)
        if m<n:
            full=f.getbbox(txt,anchor=anchor); part=txt[:m]
            # draw partial anchored at the left of the full string so letters don't slide
            X0=X+full[0]; s.d.text((X0,Y),part,font=f,fill=s.col(c,a),anchor='l'+anchor[1])
            if pen and m>0: pb=f.getbbox(part,anchor='l'+anchor[1]); s.pens.append((X0+pb[2],Y))
        else: s.d.text((X,Y),txt,font=f,fill=s.col(c,a),anchor=anchor)
    def pen_tip(s):
        if not s.pens: return
        x,y=s.pens[-1]; d=s.d; L=150*SS; ang=math.radians(-55); ux,uy=math.cos(ang),math.sin(ang)
        nx,ny=-uy,ux; w=13*SS
        def P(a,b): return (x+ux*a+nx*b, y+uy*a+ny*b)
        d.polygon([P(0,0),P(26*SS,-w*.55),P(26*SS,w*.55)],fill=(40,36,34,255))
        d.polygon([P(26*SS,-w),P(L,-w),P(L,w),P(26*SS,w)],fill=(240,108,52,255))
        d.polygon([P(L*.72,-w),P(L,-w),P(L,w),P(L*.72,w)],fill=(34,30,27,255))
        d.line([P(30*SS,-w*.5),P(L*.7,-w*.5)],fill=(255,170,130,255),width=3*SS)
