"""频道手绘装饰，不是官方品牌图标，不得登记进 registry.json 或用于通过 RL7。

sticker(name, size) 返回带刀模白边和投影的透明 PIL 图，size 含留白。
"""
import math
import random
from PIL import Image, ImageDraw, ImageFilter

NAMES = ('openai', 'codex', 'claude', 'blender', 'cpp')

def sticker(name, size=256):
    if name not in NAMES:
        raise ValueError(name)
    rnd = random.Random(name)
    im = Image.new('RGBA', (768, 768))
    d = ImageDraw.Draw(im)
    def point(x,y): return (round(384+x*4), round(370+y*4))
    def disk(x,y,r,c): d.ellipse([point(x-r,y-r),point(x+r,y+r)],c)
    def pen(points, color, width, angle=0):
        a=math.radians(angle)
        def tilt(x,y):
            return point(x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a))
        p=[tilt(x+rnd.uniform(-.42,.42),y+rnd.uniform(-.4,.4)) for x,y in points]
        d.line(p,color,round(width*4),joint='curve')
        for x,y in (p[0],p[-1]):
            r=width*2
            d.ellipse((x-r,y-r,x+r,y+r),color)
    if name=='openai':
        # 六道穿插的圆肩，共用中央正六边形的边。
        ink='#143E3B'
        for i in range(6):
            arc=[(41*math.cos(j*.01),-29+41*math.sin(j*.01)) for j in range(314,558,4)]
            pen([(-41,0)]+arc,ink,11,i*60)
        for i in range(6):
            pen([(-41,0),(0,23.67)],ink,11,i*60)
    elif name=='codex':
        d.rounded_rectangle((point(-69,-66),point(69,66)),160,'#2459C7')
        for x in range(-48,50,8):
            pen([(x,58),(x+11,51)],'#4676DF',1.6)
        pen([(-38,-29),(-8,-2),(-38,27)],'white',12)
        pen([(4,28),(38,28)],'#97F1E0',12)
    elif name=='claude':
        for i in range(15):
            a=i*24+rnd.uniform(-6,6)
            pen([(0,0),(rnd.uniform(-5,5),rnd.uniform(53,69))],'#D8603A',rnd.uniform(8,14),a)
    elif name=='blender':
        orange='#EE7730'
        for pts in [[(-63,30),(-18,-22)], [(-69,-20),(24,-20)], [(-7,-51),(48,-20)]]:
            pen(pts,orange,18)
        d.ellipse((point(-38,-31),point(69,53)),orange)
        disk(15,10,30,'white');disk(15,10,22,'#216AB2')
    else:
        d.polygon([point(73*math.cos(i*math.pi/3),73*math.sin(i*math.pi/3)) for i in range(6)],'#28659E')
        pen([(-15+31*math.cos(i/10),31*math.sin(i/10)) for i in range(8,56)],'white',13)
        for x in (15,40):
            pen([(x-8,0),(x+8,0)],'white',6)
            pen([(x,-8),(x,8)],'white',6)
    im=im.resize((384,384),Image.Resampling.LANCZOS)
    mask=im.getchannel('A').filter(ImageFilter.MaxFilter(29)).filter(ImageFilter.GaussianBlur(1))
    disk_mask=ImageDraw.Draw(mask)
    disk_mask.ellipse((118,114,266,262),255)
    shadow=Image.new('RGBA',im.size)
    shadow.paste((46,34,20,102),(5,9,389,393),mask.filter(ImageFilter.GaussianBlur(6)))
    shadow.paste('white',(0,0,384,384),mask)
    shadow.alpha_composite(im)
    return shadow.resize((size,size),Image.Resampling.LANCZOS)
