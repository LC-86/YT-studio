"""小样和正片共用的深度排序、纸张和逐帧动作。世界单位按显示像素，杯阵每秒 60 张。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from desk import (OUT, Pic, paper_card, arc, bez, rrect_pts, text, tile, illus, save, c,
                  strip, wave, INK, CARD, blue, cream, gold, kraft, mint, red, rose, sea, slate)
from PIL import Image, ImageDraw
from math import sin, cos, pi
MOTION=OUT/'motion'
MOTION.mkdir(exist_ok=True)
def paper(w,h,col,seed):
    p=Pic(w,h,seed=seed)
    paper_card(p,w,h,col,grain=17,amp=5)
    return p
def clip(p,x,y):
    p.shape([(x-24,y),(x+24,y),(x+19,y+27),(x-18,y+27)],blue,2)
    for w,col in [(6,blue),(3,CARD)]:
        p.ink([(x-11,y+12),(x-16,y-20)]+arc(x,y-20,16,180,360)+[(x+11,y+12)],w,col)
def brass(p,x,y):
    pts=[(x+33,y+12),(x-20,y+12)]+arc(x-20,y,12,90,270)+[(x+30,y-12)]+arc(x+30,y+6,18,-90,90)+[(x-6,y+24)]
    for w,col in [(7,INK),(4,gold)]:p.ink(pts,w,col)
def label(p,w):
    illus(p,w-22,38,size=18)
def pads():
    p=paper(348,510,kraft,2)
    p.ink([(21,21),(326,21),(326,487),(21,487),(21,21)],3,cream,dash=(12,9))
    text(p,161,454,'INCOMING CALL',28,blue,'mono')
    for i in range(3):p.dot(127+i*42,49,8,[red,gold,sea][i])
    save(p,'pad')
    p=Pic(282,384)
    for d,col in [(13,blue),(0,sea)]:
        p.shape(bez((122,42+d),(6,44+d),(3,313+d),(120,333+d))+[(172,289+d)]+bez((172,289+d),(90,260+d),(92,125+d),(181,99+d)),col,4)
    p.ink(bez((94,86),(41,123),(47,245),(82,286)),6,mint)
    for cx,cy in [(173,88),(169,292)]:
        p.circle(cx,cy+12,76,blue,4);p.circle(cx,cy,76,sea,4)
        p.ink(arc(cx,cy,65,174,288),5,mint)
        p.circle(cx,cy,48,blue,4);p.dot(cx,cy,6,kraft)
        for i in range(9):p.dot(cx+29*cos(i*pi*2/9),cy+29*sin(i*pi*2/9),5,cream)
    save(p,'receiver')
    p=paper(730,193,CARD,12)
    p.ink([(24,56),(708,56)],2,sea);text(p,35,32,'01   /   PHONE LOG',24,sea,'mono','lm')
    label(p,730);brass(p,433,9)
    # 纸面低粘和纸胶带，避开正文。
    p.fill([(8,160),(123,146),(120,153),(125,160),(121,170),(126,176),(12,191)],(236,189,92,190),grain=22,fibers=True)
    for i in range(9):p.ink([(18+11*i,180-i),(24+11*i,164-i)],2,cream)
    p.ink([(42,145),(678,145)],1,slate,dash=(8,6))
    save(p,'memo')
    p=Pic(650,92);text(p,325,50,'“Working late at the office.”',46,blue,'hand');save(p,'said')
    p=paper(770,217,cream,7)
    for x in range(20,765,28):p.ink([(x,14),(x,201)],1,(222,208,169,255))
    for y in range(17,209,28):p.ink([(12,y),(757,y)],1,(222,208,169,255))
    p.ink([(14,111),(754,111)],2,slate)
    save(p,'grid')
    p=Pic(735,215);wave(p,6,108,724,119);save(p,'trace')
    for i in range(2):
        p=Pic(101,133);tile(p,5,5,i);save(p,'ivory'+str(i))
    p=paper(556,495,sea,8)
    p.ink([(25,23),(529,23),(529,472),(25,472),(25,23)],3,gold)
    p.ink([(36,34),(519,34),(519,460),(36,460),(36,34)],2,cream,dash=(8,9))
    text(p,252,79,'MAHJONG',42,CARD)
    save(p,'felt')
    p=paper(580,447,CARD,11);label(p,580)
    for j in range(12):p.dot(29,33+j*34,6,kraft)
    for y in range(108,428,56):p.ink([(63,y),(553,y)],1,slate)
    p.ink([(60,14),(60,427)],2,red)
    text(p,84,74,'TRANSCRIPT',39,blue,'mono','lm')
    for j,s in enumerate(['“Working late','at the office.”']):text(p,94,145+56*j,s,42,blue,'hand','lm')
    clip(p,331,12);save(p,'transcript')
    p=paper(598,161,mint,14);text(p,29,33,'RECORDING',23,blue,'mono','lm');wave(p,26,91,551,78)
    save(p,'record')
    p=paper(1020,525,c('E2BD8B'),33)
    p.ink([(20,17),(1000,17),(1000,499),(20,499),(20,17)],2,cream,dash=(14,11))
    for j in range(11):p.dot(32+95*j,486,7,blue)
    save(p,'edge')
    p=Pic(1020,525)
    strip("credit",137,38,"Illustration",18,cream,blue,"inter5")
    text(p,48,60,'04  /  FOLLOW THE BALL',29,blue,'mono','lm')
    save(p,'headline')
    p=Pic(1020,525)
    p.shape(arc(508,310,491,0,360,90,174),sea,4)
    p.shape(arc(508,295,491,0,360,90,174),mint,4)
    p.ink(arc(508,295,467,0,360,90,152),3,sea,dash=(18,7))
    for i in range(5):
        x=128+i*190;p.ink([(x-22,382),(x+22,382)],4,sea)
    save(p,'oval')
    p=paper(1030,317,blue,221)
    for x in range(19,1015,32):
        for y in (23,291):p.rect(x,y-6,x+19,y+6,cream,3)
    for i in range(4):
        x=25+249*i;p.rect(x,47,x+232,267,cream,5)
        text(p,x+28,75,str(i+1),27,blue,'mono')
        p.ink([(x+27,231),(x+208,231)],3,sea)
        p.ink(arc(x+117,182,72,180,360,28,56),3,red,dash=(6,6))
        u=i/3;cx=x+46+142*u;cy=190-56*sin(pi*u)
        p.shape([(cx-34,cy+36),(cx-25,cy-36),(cx+25,cy-36),(cx+34,cy+36)],red,3)
        p.ink([(cx-27,cy-17),(cx+27,cy-17)],7,CARD);p.dot(cx,cy+9,9,gold)
    save(p,'strip')
    p=paper(668,100,cream,82)
    text(p,335,54,'30 fps  ×  0.14 s  ≈  4 frames',43,blue,'hand')
    save(p,'math')
    p=paper(592,545,CARD,21)
    for j in range(13):p.dot(26,36+39*j,8,kraft)
    p.ink([(53,14),(53,530)],2,red)
    text(p,80,55,'10 clips × 3 tries',44,blue,'hand','lm')
    p.ink([(75,87),(565,87)],3,sea)
    for j in range(3):
        y=125+j*59
        for i in range(10):
            x=99+i*48
            p.shape(rrect_pts(x-18,y-17,x+18,y+17,5),mint,2)
    p.ink([(75,302),(565,302)],2,blue,dash=(9,6))
    clip(p,132,-8);save(p,'ledger')
    p=Pic(395,176)
    for k in (7,17):p.ink(rrect_pts(k,k,393-k,173-k,16),6 if k==7 else 2,red)
    text(p,197,92,'30/30',95,red);save(p,'won')

# 纸杯路径在桌面上做半圆，投影深度同时决定大小、落影、绘制顺序。
def clamp(x):return min(1,max(0,x))
def ease(x):
    u=clamp(x);return u*u*(3-2*u)
def change(t,s,d):return ease((t-s)/d)
def cup_body():
    p=Pic(172,192)
    p.shape([(10,164),(30,24),(142,24),(162,164)]+arc(86,164,76,0,180,34,18),red,4)
    p.fill([(31,27),(63,33),(58,177),(13,163)],(244,126,85,255),grain=14)
    p.fill([(126,31),(140,26),(158,165),(122,175)],(163,55,43,255),grain=13)
    p.shape(arc(86,24,56,0,360,38,14),rose,4)
    p.ink(arc(86,25,39,170,345,28,7),3,cream)
    p.shape(arc(86,57,60,180,0,24,12)+arc(86,77,63,0,180,24,13),cream,3)
    p.ink([(42,103),(37,140)],5,cream)
    p.shape(arc(86,151,77,180,0,32,15)+arc(86,163,79,0,180,32,17),rose,3)
    return p.out()
SWAPS=[]
def turns(t,period,count,*pairs):
    for j in range(count):SWAPS.append((t+j*period,period,pairs))
turns(20.51,.58,2,(1,2))
turns(22.31,.47,2,(2,3),(0,1))
turns(23.4,.32,2,(1,2),(3,4))
turns(24.13,.22,2,(2,3))
turns(24.73,.14,6,(1,2))
turns(25.76,.14,4,(2,3))
turns(26.67,.34,2,(0,1),(2,3))
turns(27.36,.14,4,(1,2),(3,4))
turns(27.97,.14,4,(0,1),(2,3))
turns(28.56,.43,2,(1,2),(3,4))
def pose(i,t):
    slot=i;depth=lean=0
    for a,d,pairs in SWAPS:
        if t<a:break
        for left,right in pairs:
            if slot not in (left,right):continue
            side=1 if slot==left else -1
            if t>=a+d:slot+=side
            else:
                phase=pi*(t-a)/d;depth=side*sin(phase)
                slot+=side*(1-cos(phase))/2
                lean=depth*12*cos(phase)
            break
    start=[21.74,19.87,19.77,19.97,21.87][i]
    u=clamp((t-start)/.44)
    lift=234*(1-u*u)+21*sin(pi*clamp((t-start-.44)/.22))
    lean+=(-1)**i*(1-u)*17
    if i==2:
        lift+=215*change(t,36.06,.49)+24*sin(pi*clamp((t-36.23)/.43))-10*sin(pi*clamp((t-36.66)/.35))
        lean-=13*change(t,36.05,.54)
    # 计分时先将四个陪衬杯分两拨收入桌边，主杯向计分卡靠拢。
    retreat=change(t,34.01+.12*abs(i-2),.77)
    dx=retreat*(103 if i==2 else (440 if i>2 else -440))
    if i!=2:
        lift+=61*sin(pi*retreat)
        lean+=23*sin(pi*retreat)*(i-2)
    return depth,530+190*(slot-2)+dx,324+82*depth,lift,1+.145*depth,lean,clamp(u*3)*(1 if i==2 else 1-retreat**3)
Q=1.35
def box(x,y,w,h):return tuple(round(a*Q) for a in (x-w,y-h,x+w,y+h))
def sequence():
    body=cup_body()
    def cup(im,p,opacity=1):
        depth,x,y,lift,scale,r,fade=p
        if not fade:return
        tile=body.resize((round(172*scale*Q),round(192*scale*Q)),Image.Resampling.BILINEAR)
        if abs(r)>.02:tile=tile.rotate(r,expand=True,resample=Image.Resampling.BILINEAR)
        if fade*opacity<1:tile.putalpha(tile.getchannel('A').point(lambda a:a*fade*opacity))
        im.alpha_composite(tile,(round(x*Q-tile.width/2),round((y-lift)*Q-tile.height/2)))
    for k in range(1178):
        t=(1126+k)/60
        f=MOTION/f'cups-{k:04}.png'
        if 29.45<t<34.01 or 35.05<t<36.04 or t>37.21:
            if f.exists(): f.unlink()
            f.hardlink_to(last)
            continue
        im=Image.new('RGBA',(round(1060*Q),round(558*Q)))
        dr=ImageDraw.Draw(im);actors=sorted((pose(i,t),i) for i in range(5))
        for (z,x,y,h,s,r,fade),i in actors:
            if not fade:continue
            for j in range(4):
                dr.ellipse(box(x+6+h*.06,y+82*s,89*s-j*6,23*s-j*4),fill=(22,63,61,int(fade*(45+j*25)*(1-h/410))))
            if abs(z)>.03:
                pts=[pose(i,t-.004*j) for j in range(20)]
                dr.line([(int(px*Q),int(py*Q)) for _,px,py,*_ in pts],fill=(216,73,44,136),width=9)
        if t<20.2 or t>36.05:
            u=clamp((t-18.79)/.44);x=530-96*(1-u)**2+103*change(t,34.01,.77)
            y=374-284*(1-u*u)-58*sin(pi*clamp((t-19.23)/.28))-16*sin(pi*clamp((t-19.51)/.17))
            if t>18.79:
                dr.ellipse(box(x+6,410,39,9),fill=(33,72,49,93))
                for dx,dy,r,col in [(0,0,35,INK),(0,0,31,(217,136,18,255)),(-3,-5,27,gold),(-11,-13,8,CARD)]:
                    dr.ellipse(box(x+dx,y+dy,r,r),fill=col)
        for p,i in actors:
            if abs(p[0])>.06:
                for delay,alpha in [(.058,.13),(.028,.23)]:cup(im,pose(i,t-delay),alpha)
            cup(im,p)
        if f.exists(): f.unlink()
        im.save(f,compress_level=2);last=f
def shuffle():
    # 斜铺的厚牌沿各自的小椭圆搓动，错开起止。
    tiles=[Image.open(OUT/f'ivory{i}.png').convert('RGBA').resize((185,232)) for i in range(2)]
    for k in range(112):
        im=Image.new('RGBA',(966,644))
        t=k/30;u=change(t,.1,3.45)
        for i in range(7):
            phase=t*(4.5+i*.25)+i*1.6
            x=144+(i%4)*222+(114 if i>=4 else 0)+38*sin(phase)*sin(u*pi)
            y=171+int(i>=4)*278+39*cos(phase)*sin(u*pi)
            a=tiles[i%2].rotate(15*sin(phase)+i*5-16,resample=Image.Resampling.BICUBIC,expand=True)
            im.alpha_composite(a,(round(x-a.width/2),round(y-a.height/2)))
        im.save(MOTION/f'table-{k:04}.png',compress_level=1)
if __name__=='__main__':
    pads();sequence();shuffle()
