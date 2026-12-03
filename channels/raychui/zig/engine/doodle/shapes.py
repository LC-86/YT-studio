from .engine import *
def sub(k,i,n,ov=0.35):
    # progress of part i of n, parts overlap slightly
    span=1.0/(n-(n-1)*ov) if n>1 else 1.0; st=i*span*(1-ov)
    return clamp((k-st)/span)
def rr(x,y,w,h,r=14):
    pts=[]
    for cx,cy,a0 in ((x+w-r,y+r,-90),(x+w-r,y+h-r,0),(x+r,y+h-r,90),(x+r,y+r,180)):
        for i in range(7): a=math.radians(a0+i*15); pts.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    return pts
def ell(cx,cy,rx,ry,n=44,a0=-90,sweep=360):
    return [(cx+rx*math.cos(math.radians(a0+sweep*i/n)),cy+ry*math.sin(math.radians(a0+sweep*i/n))) for i in range(n+1)]
def arc(x0,y0,x1,y1,bend=0.3,n=30):
    mx,my=(x0+x1)/2,(y0+y1)/2; dx,dy=x1-x0,y1-y0; cx,cy=mx-dy*bend,my+dx*bend
    return [((1-t)**2*x0+2*(1-t)*t*cx+t*t*x1,(1-t)**2*y0+2*(1-t)*t*cy+t*t*y1) for t in [i/n for i in range(n+1)]]
def arrow(p,pts,k,c=INK,w=5,seed=11,head=22):
    p.path(pts,c,w,k,seed)
    if k>0.97:
        (x0,y0),(x1,y1)=pts[max(0,len(pts)-3)],pts[-1]; a=math.atan2(y1-y0,x1-x0)
        for s in (2.6,-2.6): p.path([(x1+head*math.cos(a+s),y1+head*math.sin(a+s)),(x1,y1)],c,w,1,seed+int(s*10),pen=False)
def xmark(p,cx,cy,r,k,c=RED,w=9):
    p.path([(cx-r,cy-r),(cx+r,cy+r)],c,w,sub(k,0,2,0),71)
    p.path([(cx+r,cy-r),(cx-r,cy+r)],c,w,sub(k,1,2,0),72)
def check(p,x,y,sz,k,c=GREEN,w=8):
    p.path([(x-sz*.5,y),(x-sz*.12,y+sz*.4),(x+sz*.6,y-sz*.5)],c,w,k,81)
def stick(p,x,y,k=1,c=INK,w=6,pose='stand',seed=0,face='neutral'):
    # head center at (x,y-150); feet at y
    hx,hy=x,y-150
    p.path(ell(hx,hy,30,30),c,w,sub(k,0,5),seed+1)
    p.path([(x,y-120),(x,y-50)],c,w,sub(k,1,5),seed+2)
    if pose=='sit':
        p.path([(x,y-50),(x+45,y-50),(x+45,y)],c,w,sub(k,2,5),seed+3); p.path([(x,y-50),(x+30,y-45),(x+30,y)],c,w,sub(k,2,5),seed+4)
        arms=[[(x,y-105),(x+40,y-80),(x+80,y-82)],[(x,y-105),(x+35,y-75),(x+75,y-70)]]
    elif pose=='shrug':
        p.path([(x,y-50),(x-28,y)],c,w,sub(k,2,5),seed+3); p.path([(x,y-50),(x+28,y)],c,w,sub(k,2,5),seed+4)
        arms=[[(x,y-105),(x-40,y-90),(x-55,y-125)],[(x,y-105),(x+40,y-90),(x+55,y-125)]]
    elif pose=='hold':
        p.path([(x,y-50),(x-28,y)],c,w,sub(k,2,5),seed+3); p.path([(x,y-50),(x+28,y)],c,w,sub(k,2,5),seed+4)
        arms=[[(x,y-105),(x-30,y-80),(x-10,y-62)],[(x,y-105),(x+30,y-80),(x+10,y-62)]]
    elif pose=='toss':
        p.path([(x,y-50),(x-28,y)],c,w,sub(k,2,5),seed+3); p.path([(x,y-50),(x+28,y)],c,w,sub(k,2,5),seed+4)
        arms=[[(x,y-105),(x-35,y-85),(x-45,y-60)],[(x,y-105),(x+40,y-120),(x+70,y-150)]]
    else:
        p.path([(x,y-50),(x-28,y)],c,w,sub(k,2,5),seed+3); p.path([(x,y-50),(x+28,y)],c,w,sub(k,2,5),seed+4)
        arms=[[(x,y-105),(x-35,y-80),(x-45,y-55)],[(x,y-105),(x+35,y-80),(x+45,y-55)]]
    for i,a in enumerate(arms): p.path(a,c,w,sub(k,3,5),seed+5+i)
    fk=sub(k,4,5)
    if fk>0:
        p.path([(hx-11,hy-6),(hx-10,hy-2)],c,w,fk,seed+8,pen=False); p.path([(hx+11,hy-6),(hx+10,hy-2)],c,w,fk,seed+9,pen=False)
        if face=='smile': p.path(ell(hx,hy+4,13,9,12,20,140),c,w-1,fk,seed+10,pen=False)
        elif face=='confused': p.path([(hx-12,hy+14),(hx-3,hy+10),(hx+5,hy+15),(hx+13,hy+11)],c,w-1,fk,seed+10,pen=False)
        else: p.path([(hx-10,hy+12),(hx+10,hy+12)],c,w-1,fk,seed+10,pen=False)
def laptop(p,x,y,w,k,screen=None,seed=20):
    h=w*.62
    if screen and k>0.5: p.poly(rr(x+8,y+8,w-16,h-16,8),screen,a=clamp((k-.5)*3))
    p.path(rr(x,y,w,h,14),INK,6,sub(k,0,2),seed,closed=False)
    p.path([(x-w*.08,y+h+28),(x+w*1.08,y+h+28),(x+w,y+h),(x,y+h),(x-w*.08,y+h+28)],INK,6,sub(k,1,2),seed+1)
def window(p,x,y,w,h,k,seed=30,c=INK,dots=True):
    p.path(rr(x,y,w,h,16),c,6,sub(k,0,3),seed)
    p.path([(x,y+48),(x+w,y+48)],c,5,sub(k,1,3),seed+1)
    if dots and k>0.5:
        for i,cc in enumerate((RED,YEL,GREEN)): p.poly(ell(x+30+i*28,y+24,8,8,10),cc,a=clamp((k-.5)*3))
def chat_lines(p,x,y,w,k,seed=40,c=GREY):
    rows=[(0,.6),(.35,1.0),(0,.75),(.45,1.0)]
    for i,(a,b) in enumerate(rows):
        yy=y+i*52; p.path(rr(x+w*a,yy,w*(b-a),36,16),c,4,sub(k,i,4),seed+i)
def folder(p,x,y,w,k,fill=YEL,seed=50,a=1.0):
    h=w*.72
    pts=[(x,y+18),(x,y),(x+w*.38,y),(x+w*.46,y+18),(x+w,y+18),(x+w,y+h),(x,y+h)]
    if k>0.6: p.poly(pts,fill,a=a*clamp((k-.6)*3)*.85,seed=seed)
    p.path(pts,INK,6,k,seed,closed=True,a=a)
def file_icon(p,x,y,sc=1.0,label=None,a=1.0,edits=0.0,k=1.0,seed=60,fill=(255,255,255),lc=INK):
    p.push(x,y,sc); w,h,f=90,116,28; X,Y=x-w/2,y-h/2
    pts=[(X,Y),(X+w-f,Y),(X+w,Y+f),(X+w,Y+h),(X,Y+h)]
    if k>0.5: p.poly(pts,fill,a=a)
    p.path(pts,INK,6,k,seed,closed=True,a=a)
    if k>0.8:
        p.path([(X+w-f,Y),(X+w-f,Y+f),(X+w,Y+f)],INK,5,1,seed+1,a=a,pen=False)
        for i in range(3):
            c=ORANGE if edits>(i+.5)/3 else GREY
            p.path([(X+16,Y+50+i*20),(X+w-18-(i==2)*20,Y+50+i*20)],c,6,1,seed+2+i,a=a,pen=False)
    p.pop()
    if label: p.text(label,x,y+h*sc/2+28*sc,32*sc,lc,'hand',a=a,pen=False)
def bubble(p,x,y,w,h,k,seed=90,c=INK,tail='left'):
    p.path(rr(x,y,w,h,40),c,6,sub(k,0,2),seed)
    tx=x+w*.25 if tail=='left' else x+w*.75
    p.path([(tx-20,y+h-2),(tx-40,y+h+40),(tx+20,y+h-2)],c,6,sub(k,1,2),seed+1)
def underline(p,x0,x1,y,k,c=ORANGE,w=8,seed=99):
    p.path([(x0,y),((x0+x1)/2,y+6),(x1,y-3)],c,w,k,seed)
def highlight(p,x,y,w,h,k,c=YEL,a=.55):
    if k>0: p.poly([(x,y),(x+w*k,y+3),(x+w*k,y+h),(x,y+h-3)],c,a=a,seed=7)
