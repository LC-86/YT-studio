"""原图剪报及标明 Illustration 的终端。坐标以 1080p 纸面像素计，图层两倍输出。"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from desk import OUT, F
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

SRC=OUT.parent/'sources'
INK='#233445'
GREEN='#007459'
MONO='/System/Library/Fonts/Menlo.ttc'
def px(*vals):return tuple(round(v*2) for v in vals)
def new(w,h):return Image.new('RGBA',px(w,h))
def roundbox(im,box,r,fill,line=None):
    ImageDraw.Draw(im).rounded_rectangle(px(*box),2*r,fill,line,2)
def txt(im,x,y,text,size,color=INK,*,center=False,bold=False,face=None):
    font=F(face,size/2) if face else ImageFont.truetype(MONO,2*size,index=int(bold))
    draw=ImageDraw.Draw(im)
    draw.text(px(x,y),text,font=font,fill=color,anchor='mm' if center else 'lm')
    return draw.textlength(text,font=font)/2
def place(im,source,x,y,width,area=None):
    with Image.open(SRC/(source+'.png')) as shot:
        piece=shot.crop(area) if area else shot
        h=width*piece.height/piece.width
        im.alpha_composite(piece.convert('RGBA').resize(px(width,h),Image.Resampling.LANCZOS),px(x,y))
def mount(im,name,depth=0,tape=()):
    dest=new(im.width/2+48,im.height/2+48)
    if depth:
        mask=dest.getchannel('A')
        mask.paste(im.getchannel('A'),px(27,24+depth))
        mask=mask.filter(ImageFilter.GaussianBlur(depth*2)).point(lambda v:round(v*.25))
        dest.paste((44,39,30,255),(0,0,*dest.size),mask)
    dest.alpha_composite(im,px(24,24))
    # 纸胶带的半透明纤维和齿边在卡片内随剪报一起移动。
    for x,y,angle,color in tape:
        patch=new(146,36)
        draw=ImageDraw.Draw(patch)
        draw.polygon([(5+(i%2)*5,4*i) for i in range(19)]+[(287-(i%2)*5,4*i) for i in reversed(range(19))],color)
        for k in range(10,285,5):draw.line((k,1,k+3,69),(255,255,255,55),1)
        patch=patch.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
        dest.alpha_composite(patch,(round(2*(x+24)-patch.width/2),round(2*(y+24)-patch.height/2)))
    if name=='newsVB':
        pin=Image.open(OUT/'pin.png').resize(px(46,74),Image.Resampling.LANCZOS)
        dest.alpha_composite(pin.rotate(14,expand=True,resample=Image.Resampling.BICUBIC),px(541,0))
    dest.save(OUT/(name+'.png'))

def clippings():
    sand=(225,184,106,163)
    sage=(118,185,162,146)
    # 全帖与同一原帖里的视频封面近景。两张相纸先以不同倾角叠放，再展开原文。
    full=new(478,610)
    roundbox(full,(1,1,477,609),14,'white','#BAC2C9')
    place(full,'x-sama-apology',9,10,460)
    mount(full,'samFull',8,[(324,9,7,sand)])
    race=new(677,432)
    roundbox(race,(1,1,676,431),6,'white','#C5BCB0')
    place(race,'x-sama-apology',17,16,643,(19,349,584,668))
    txt(race,35,404,'@OpenAI    /    GPT-6.3 Astra',23,face='hand')
    txt(race,510,404,'DEC 11  2026',16,'#795348',bold=True)
    mount(race,'racePrint',9,[(456,8,-9,sage)])
    sam=new(1094,438)
    roundbox(sam,(1,1,1093,437),20,'white','#BCC5CB')
    place(sam,'x-sama-apology-text',18,19,1057,(0,0,604,190))
    ImageDraw.Draw(sam).line(px(38,362,1056,362),'#D6DDE1',2)
    place(sam,'x-sama-apology',23,373,487,(10,682,280,711))
    mount(sam,'postSam',9,[(141,6,8,sand),(927,5,-9,sage)])
    vb=new(1000,279)
    roundbox(vb,(1,1,999,278),9,'white','#BEBEB5')
    place(vb,'web-venturebeat',17,12,966,(0,20,920,269))
    txt(vb,68,48,'VentureBeat',29,'#1E2632',face='inter7')
    txt(vb,294,48,'/   AI',19,'#A1482F',bold=True)
    mount(vb,'newsVB',8,[(828,9,-7,sand)])
    matt=new(630,531)
    roundbox(matt,(1,1,629,530),14,'white','#C8CFD2')
    place(matt,'x-matt-62',12,10,606)
    mount(matt,'postMatt',8,[(357,8,-6,sage)])
    badge=new(403,171)
    badge.alpha_composite(Image.open(OUT/'badge.png').resize(px(413,141),Image.Resampling.LANCZOS),px(-6,-9))
    badge.alpha_composite(Image.open(OUT/'away.png').resize(px(303,86),Image.Resampling.LANCZOS).rotate(5,expand=True,resample=Image.Resampling.BICUBIC),px(71,64))
    mount(badge,'deskTag')

def window(w,h,title):
    im=new(w,h)
    roundbox(im,(1,1,w-1,h-1),15,'#F9FBFE','#A1ACB9')
    roundbox(im,(2,2,w-2,54),14,'#E2E7ED')
    draw=ImageDraw.Draw(im)
    draw.rectangle(px(2,30,w-2,54),'#E2E7ED')
    draw.line(px(2,54,w-2,54),'#B6C1CD',2)
    for j,color in enumerate(['#FF5F57','#FFBD2E','#28C840']):
        x=28+28*j
        draw.ellipse(px(x-9,19,x+9,37),color,'#A09D97',1)
    txt(im,w/2,28,title,20,center=True,bold=True)
    txt(im,w-116,28,'Illustration',16,'#53677C',face='inter5')
    return im

def console():
    im=window(744,425,'codex — gpt-6.2-astra · ~/app')
    roundbox(im,(20,364,724,409),9,'#E7EDF6')
    txt(im,37,386,'~/app',19,'#375E96',bold=True)
    txt(im,125,386,'·  main',19,'#506377')
    txt(im,543,386,'gpt-6.2-astra',18,'#536479')
    roundbox(im,(219,372,401,402),7,'#CCEAE6')
    txt(im,235,386,'● LOCAL SESSION',17,GREEN,bold=True)
    mount(im,'shell',9)
    rows=[
        [('$ ',GREEN),('codex ',INK),('"fix login timeout & run tests"','#284D95')],
        [('▸ ',GREEN),('read 2/18 files ',INK),('(skipped 16)','#95452A')],
        [('▸ ',GREEN),('edited auth.ts ',INK),('(tests not run)','#95452A')],
        [('✓ Done.',GREEN)]]
    for j,parts in enumerate(rows):
        line=new([685,551,582,155][j],78 if j in (1,2) else 51)
        if j==1:
            ImageDraw.Draw(line).polygon(px(42,9,291,5,288,42,34,45),'#FFEA88')
        x=3
        for words,col in parts:x+=txt(line,x,26,words,28,col,bold=j==3)
        if j==1:
            txt(line,37,59,'└─ src/auth.ts   ·   src/login.ts',20,'#586A82')
        if j==2:
            txt(line,37,59,'└─ diff: +3 −1',20,GREEN)
            txt(line,239,59,'⚠  SKIPPED   npm test',20,'#A3441E',bold=True)
        assert x<line.width/2
        mount(line,'command'+str(j))
    im=window(1098,153,'Terminal-Bench  ·  cost per solved task')
    txt(im,30,89,'$ terminal-bench eval --model gpt-6.3-astra',30,INK)
    roundbox(im,(927,68,1068,110),12,'#C9F3DD','#94D9B6')
    txt(im,998,89,'✓ PASS',24,GREEN,center=True,bold=True)
    txt(im,31,127,'▸ solved task',20,GREEN,bold=True)
    roundbox(im,(221,122,715,132),5,'#D3DEEA')
    txt(im,757,127,'exit 0   ·   USD / task',20,'#506377')
    mount(im,'benchmark',7)

def grid():
    # 低对比度、无接缝的米色方格底。
    rng=np.random.default_rng(11)
    arr=np.empty((960,1440,3),dtype=np.float32)
    arr[:]=[251,248,237]
    arr+=rng.normal(0,1.6,(960,1440,1))
    arr[::48]-=[15,11,6]
    arr[:,::48]-=[15,11,6]
    Image.fromarray(arr.clip(0,255).astype('uint8')).save(OUT/'graphPaper.png')

if __name__=='__main__':
    clippings()
    console()
    grid()
