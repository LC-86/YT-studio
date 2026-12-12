"""返岗工作台。双倍纸贴与手绘道具。"""
from pathlib import Path
import sys, math
EP=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(EP.parents[1]/'parts'))
from paperkit.drawing import Pic,F,INK,CARD,paper_card,shadow,rrect_pts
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
def label(k,w,h,s,n,col=blue,font='hand'):
    p=Pic(w,h);text(p,w/2,h*.55,s,n,col,font);save(p,k)
def divider(tc):
    p=sheet(1230,526,kraft)
    for i in range(19):p.dot(34+i*64,24,7,cream)
    text(p,615,147,'Sample Part 2  ·  '+tc,66,blue,'mono')
    p.ink([(95,216),(1132,211)],5,red)
    text(p,615,334,'Three Receipts',110,blue)
    from PIL import Image
    # 分隔卡自带满幅衬纸，纸卡轻微旋转时也能盖住前站。
    mat=Image.new('RGBA',(3744,2216),cream)
    card=shadow(p,alpha=.31,off=(5,7),blur=6)
    mat.alpha_composite(card,((mat.width-card.width)//2,(mat.height-card.height)//2))
    mat.save(OUT/'divider.png')
def make():
    p=sheet(1030,558,c('FFE8A0'))
    for y in range(118,540,91):p.ink([(26,y),(1000,y)],2,c('DEBC75'))
    p.ink([(62,15),(62,541)],2,red)
    text(p,101,67,'INBOX   /   01',30,red,'mono','lm')
    text(p,916,66,'BACK TO WORK ?',32,blue,'marker','rm')
    save(p,'memo')
    for k,w,s,n,col in [('title',925,'GPT-6.3 Astra is here!',72,blue),('sorry',890,'Please forgive us',78,red),('last',870,'for the last model.',68,blue),('back',609,'We are so back.',68,blue)]:
        label(k,w,105,s,n,col)
    p=sheet(412,132,mint)
    p.circle(72,65,53,cream,3);p.circle(72,63,32,rose,3)
    p.shape([(40,59),(43,32),(63,21),(79,26),(103,21),(98,54),(83,42),(61,47),(53,42)],kraft,3)
    for x in (61,84):p.dot(x,60,3)
    p.ink([(64,76),(73,79),(81,74)],2)
    p.ink([(40,102),(54,92),(73,105),(88,91),(103,103)],4)
    text(p,256,68,'Sam Altman',41,blue,'hand');save(p,'source')
    p=Pic(120,130)
    for dx in (0,5):p.ink([(31+dx,63),(23+dx,18),(39+dx,6),(73+dx,10),(81+dx,72)],5,slate)
    p.shape([(6,61),(110,61),(97,117),(20,117)],blue,3)
    p.ink([(28,73),(88,72)],4,cream);save(p,'clip')
    p=Pic(78,174)
    p.ink([(13,109),(12,30),(20,13),(47,8),(62,23),(63,140),(50,160),(32,160),(22,141),(23,46),(34,33),(46,45),(46,126)],7,slate)
    save(p,'pin')
    strip('worst',795,135,'6.2   /   Worst launch ever?',50,rose)
    strip('badge',575,169,'Codex  ?',98,mint,blue)
    strip('away',383,75,'OUT OF OFFICE',37,red,cream,'mono')
    p=sheet(1080,151,cream)
    for x in range(18,1080,31):
        for y in (16,135):p.dot(x,y,5,kraft)
    for x in range(48,1040,207):text(p,x,79,'//   6.2',31,slate,'mono','lm')
    save(p,'roll')
    p=sheet(616,379,mint)
    for j,col in enumerate((red,gold,sea)):p.dot(34+35*j,32,11,col)
    text(p,555,43,'Illustration',24,slate,'hand','rm')
    p.ink([(15,59),(596,59)],3,blue)
    text(p,308,124,'6.2   /   SUPPORT',47,blue)
    for i,l in enumerate(['Scores','Teamwork']):text(p,31,202+104*i,l,39,blue,'hand','lm')
    save(p,'window')
    p=Pic(350,227)
    p.shape([(26,201),(63,65),(287,64),(330,201)],red,6)
    p.circle(175,136,73,cream,5)
    for i in range(10):p.dot(175+51*math.cos(i*.628),136+51*math.sin(i*.628),10,blue)
    p.circle(175,136,25,gold,4);save(p,'base')
    p=Pic(376,147)
    p.shape([(12,116),(21,57),(68,28),(149,14),(250,16),(334,39),(363,70),(368,121),(291,133),(275,83),(132,75),(100,88),(89,136)],red,6)
    p.ink([(48,64),(95,40),(164,33)],6,cream);save(p,'phone')
    for i,l in enumerate(['Skimmed files','Stopped halfway','“Done”']):
        strip('fault'+str(i),[344,409,245][i],109,l,44,[gold,rose,cream][i],blue,'hand')
    strip('head',1010,91,'Terminal-Bench   /   cost per solved task',40,blue,cream,'hand')
    for i,(l,col,val) in enumerate(zip(['Astra','Opus 5.5','Fable'],[mint,cream,c('FAD2B5')],['$4.4','~$14','~$50'])):
        p=sheet(370,438,col,30+i)
        for x in range(15,362,23):
            p.dot(x,16,5,kraft);p.ink([(x,147),(x+12,147)],3,slate)
        text(p,185,61,'RECEIPT  /  0'+str(i+1),26,slate,'mono')
        text(p,185,105,l,46,blue)
        for x in range(43,325,8):p.ink([(x,360),(x,399)],2+x%5,blue,amp=.15)
        text(p,185,222,val,98,[sea,blue,red][i]);save(p,'bill'+str(i))
        if i:
            # 使用纸面逐像素轮廓，投影不参与压暗。
            from PIL import Image
            mask=p.out()
            dim=Image.new('RGBA',(mask.width+96,mask.height+96),(0,0,0,0))
            dim.paste((17,44,47,255),(48,48,48+mask.width,48+mask.height),mask.getchannel('A'))
            dim.save(OUT/('shade'+str(i)+'.png'))
    p=Pic(335,112)
    p.shape(rrect_pts(9,9,326,103,8),cream,7,color=red)
    text(p,167,56,'SAME JOB',54,red);save(p,'stamp')
    strip('usage',576,93,'More mileage',43,gold)
if __name__=='__main__':make()
