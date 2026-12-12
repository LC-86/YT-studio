"""声画考场手帐。显示尺寸绘制，输出双倍纹理，带投影。"""
from pathlib import Path
import sys, math
EP=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(EP.parents[1]/'parts'))
from paperkit.drawing import Pic,F,INK,CARD,paper_card,shadow,illus,arc,bez,rrect_pts
from paperkit.media import root
OUT=root()/'episodes'/EP.name/'assets'
OUT.mkdir(parents=True,exist_ok=True)
def c(s):return tuple(bytes.fromhex(s))+(255,)
blue,sea,red,gold,kraft,mint,rose,cream,slate=map(c,'183F46 197E74 CF5036 F9C857 CEA473 CBE6D6 F4B09A FBF2D7 526769'.split())
def text(p,x,y,s,n,ink=INK,font='marker',anchor='mm'):
    p.text((x,y),s,F(font,n),ink,anchor=anchor)
def save(p,k):
    shadow(p,alpha=.31,off=(5,7),blur=6).save(OUT/(k+'.png'))
def sheet(w,h,col=CARD,seed=45):
    p=Pic(w,h,seed=seed); paper_card(p,w,h,col,grain=12,amp=2)
    return p
def strip(k,w,h,s,n,col,ink=INK,font='marker'):
    p=sheet(w,h,col);text(p,w/2,h*.53,s,n,ink,font);save(p,k)
def wave(p,x,y,w,h):
    for j in range(96):
        z=abs(math.sin(j*1.83))*.48+.3
        a=(.18+.8*sum(math.exp(-((j-q)/3)**2) for q in (12,30,39,61,69,85)))*h*z
        xx=x+j*w/96
        p.ink([(xx,y-a),(xx,y+a)],w/161,red if 56<j<74 else blue,amp=.45)
def tile(p,x,y,k):
    p.shape(rrect_pts(x+3,y+10,x+90,y+120,10),sea,3)
    p.shape(rrect_pts(x,y,x+88,y+109,10),CARD,3)
    if k==0:
        for xx,yy,col in [(22,26,red),(66,82,red),(44,54,sea),(66,26,sea),(22,82,sea)]:
            p.circle(x+xx,y+yy,10,col,1);p.dot(x+xx,y+yy,4,CARD)
    else:
        for xx in (24,45,66):
            for yy in (26,81):
                p.ink([(x+xx-3,y+yy-13),(x+xx+2,y+yy+11)],8,red if xx==45 else sea)
                p.ink([(x+xx-7,y+yy),(x+xx+7,y+yy-3)],3,blue)
def panel(k,col,num,title):
    p=sheet(1050,550,col)
    for j in range(17):p.dot(26,25+j*31,6,kraft)
    p.ink([(49,10),(49,538)],2,red)
    text(p,75,49,num,26,red,'mono','lm')
    text(p,260,50,title,36,blue,'marker','lm')
    illus(p,1012,58,size=20)
    p.ink([(70,87),(1018,87)],2,blue)
    return p
def make():
    save(sheet(1070,560,kraft),'back')
    p=panel('call',cream,'TEST 01','The overtime call')
    p.shape(rrect_pts(85,120,285,488,34),mint,4)
    for y in (198,395):
        p.circle(197,y,65,sea,4);p.circle(197,y,43,blue,2)
        for i in range(8):p.dot(197+26*math.cos(i*.785),y+26*math.sin(i*.785),4,cream)
    p.shape(bez((151,161),(71,198),(77,394),(154,441))+[(177,393)]+bez((177,393),(131,326),(137,250),(177,202)),sea,4)
    for j in range(8):p.ink(arc(190+17*j,468,13,175,539,25,ry=20),3,blue)
    p.ink(bez((321,469),(365,450),(296,386),(351,373)),4,blue)
    p.shape(rrect_pts(331,125,994,252,14),CARD,2)
    for y in (336,383,430):p.ink([(352,y),(979,y)],1,slate,dash=(6,7))

    for j in range(4):p.dot(925+15*j,489,5,sea if j==0 else gold)
    save(p,'call')
    p=Pic(640,90);text(p,320,47,'“Working late at the office.”',43,blue,'hand');save(p,'quote')
    p=Pic(625,176);wave(p,8,86,610,102);save(p,'wave')
    strip('model',295,65,'GPT-6.3 Astra',32,gold)
    p=Pic(222,158);tile(p,10,29,0);tile(p,114,5,1);save(p,'tiles')
    strip('mahjong',253,70,'Mahjong?',40,red,CARD)
    p=panel('table',mint,'CLUE 01','What the words miss')
    p.shape([(94,133),(446,118),(462,492),(83,500)],sea,4)
    p.ink([(111,154),(421,140),(436,473),(107,477),(111,154)],3,gold)
    p.shape(rrect_pts(502,132,997,292,8),CARD,2)
    text(p,525,166,'TRANSCRIPT',22,red,'mono','lm')
    text(p,522,344,'BACKGROUND',22,blue,'mono','lm')
    p.ink([(528,419),(970,419)],2,slate,dash=(7,6))
    save(p,'table')
    p=Pic(328,280)
    for j,(x,y) in enumerate([(6,13),(110,5),(218,22),(56,149),(163,141)]):tile(p,x,y,j%2)
    save(p,'pile')
    p=Pic(445,90);text(p,220,44,'“Working late at the office.”',31,INK,'hand');save(p,'short')
    p=Pic(443,110);wave(p,4,55,434,66);save(p,'noise')
    strip('place',292,70,'Location unknown',29,gold,INK,'hand')
    p=panel('arena',cream,'TEST 04','Follow the ball')
    p.fill(bez((71,298),(292,45),(764,48),(1014,298))+bez((1014,298),(796,509),(315,509),(71,298)),mint,grain=13)
    p.ink(bez((71,298),(292,45),(764,48),(1014,298)),4,blue)
    p.ink(bez((1014,298),(796,509),(315,509),(71,298)),4,blue)
    p.ink([(116,351),(977,351)],5,blue)
    save(p,'arena')
    p=Pic(141,145)
    p.shape([(10,128),(28,14),(113,14),(131,128)],red,4)
    p.shape([(25,33),(117,33),(120,52),(22,52)],CARD,2)
    p.ink([(36,65),(30,113)],5,rose);p.shape(rrect_pts(5,122,136,138,5),rose,3)
    save(p,'cup')
    p=Pic(53,53);p.circle(26,26,22,gold,4);p.dot(19,19,6,CARD);save(p,'ball')
    strip('speed',215,66,'0.14 s / swap',28,gold,blue,'hand')
    strip('fps',193,62,'30 fps',32,sea,CARD)
    p=sheet(357,86,blue)
    for j in range(4):
        x=12+j*86
        p.rect(x,14,x+75,72,cream,3)
        p.shape([(x+10+9*j,62),(x+15+9*j,24),(x+36+9*j,24),(x+41+9*j,62)],red,1)
        for i in range(5):
            for yy in (6,79):p.rect(x+i*15,yy-2,x+i*15+8,yy+2,CARD)
    save(p,'frames')
    p=sheet(205,84,mint)
    for j in range(30):
        x,y=17+j%10*19,20+j//10*22;p.ink([(x-5,y),(x-1,y+4),(x+6,y-6)],3,sea)
    save(p,'punch')
    strip('score',171,85,'30/30',45,gold)
def divider(time):
    p=sheet(1080,566,kraft)
    p.ink([(49,43),(1028,43),(1028,522),(49,522),(49,43)],3,blue,dash=(13,8))
    text(p,540,140,'Sample Part 2',61,blue)
    p.shape([(114,225),(967,207),(960,356),(122,363)],cream,0.6)
    text(p,541,287,time+'  ·  Cup Shuffle',69,blue,'hand')
    text(p,534,434,'SIGNAL  /  SIGHT',30,red,'mono')
    save(p,'divider')
if __name__=='__main__':make()
