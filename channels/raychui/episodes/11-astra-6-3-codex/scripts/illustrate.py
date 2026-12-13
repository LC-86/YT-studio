"""手帐插图。主画纸 600×360，车、船、鲸鱼与工位配件独立印刷、独立运动。"""
import math,random
from press import new,px,txt,roundbox,ImageDraw,Image,ImageFilter,np
ink,navy,blue,teal,green,coral,gold,milk,pink='#173745','#293756','#4589BD','#228578','#9ECE9F','#DD563B','#FFCB56','#FFF9E9','#FCA895'

class Draw:
    def __init__(self,w=600,h=360):
        self.im=new(w,h);self.d=ImageDraw.Draw(self.im)
    def rect(self,x,y,w,h,c,l=None,r=0):
        self.d.rounded_rectangle(px(x,y,x+w,y+h),2*r,c,l,4)
    def oval(self,x,y,rx,ry,c,l=None):
        self.d.ellipse(px(x-rx,y-ry,x+rx,y+ry),c,l,4)
    def poly(self,coords,c,l=ink):
        self.d.polygon(px(*coords),c,l,4)
    def line(self,coords,c=ink,w=3):
        self.d.line(px(*coords),c,round(2*w),joint='curve')
    def label(self,x,y,s,n=18,c=ink):
        txt(self.im,x,y,s,n,c,center=True,bold=True)
    def sky(self,top,bottom):
        colors=[np.array(bytes_to_rgb(h)) for h in (top,bottom)]
        for y in range(360):
            self.line((0,y,600,y),tuple(np.rint(colors[0]+(colors[1]-colors[0])*y/360).astype(int)),2)
    def finish(self,title):
        # 边沿烫印色，细碎颗粒只进画面，不擦掉小字号注记。
        a=np.asarray(self.im).astype(np.int16)
        a[:,:,:3]+=np.random.default_rng(41).normal(0,4,(*a.shape[:2],1)).astype(np.int16)
        art=Image.fromarray(np.clip(a,0,255).astype('uint8'))
        paper=new(626,425);roundbox(paper,(1,1,625,424),6,'#FFFDF7','#C9C2B3')
        paper.alpha_composite(art,px(13,13))
        txt(paper,23,401,title,24,ink,face='hand')
        txt(paper,495,397,'Illustration',16,'#495C65',face='inter5')
        return paper

def bytes_to_rgb(s):return list(bytes.fromhex(s.strip('#')))
def house(d,x,y,w,h,paint,roof):
    d.rect(x,y,w,h,paint,ink)
    d.poly((x+w,y,x+w+14,y-10,x+w+14,y+h-10,x+w,y+h),'#AA7256')
    d.poly((x-6,y+4,x+w*.4,y-27,x+w+12,y-31,x+w+18,y-6,x+w,y+4),roof)
    d.line((x+w*.4,y-26,x+w,y+4),ink,2)
    d.rect(x+w*.4,y+h-24,13,24,ink)
    for u in (x+5,x+w-15):d.rect(u,y+9,10,13,gold,ink,1)
def picture(name):
    d=Draw();r=random.Random(65)
    if name=='baths':
        d.sky('#97CFE6','#F9DFC0')
        d.poly((0,191,600,191,600,360,0,360),'#D9B383',None)
        for j in range(12):
            x=6+j*52
            d.rect(x,138,46,62,'#FAEBC9',ink)
            d.rect(x+6,147,34,38,teal,ink,8)
        for j in range(3):
            x=12+196*j
            for k in range(2):
                y=218+k*63
                d.poly((x+31,y,x+184,y,x+158,y+49,x,y+49),'#6AC2BC',ink)
                for z in range(10):
                    u=x+r.randint(36,147);v=y+r.randint(6,45)
                    d.line((u,v,u+13,v-1),milk,1)
            d.line((x,335,x,108,x+95,22,x+191,108,x+191,336),navy,6)
            d.line((x,108,x+191,108,x+95,22,x+95,108),ink,3)
            for k in range(1,8):
                u=x+24*k
                d.line((u,108,u,110-min(k,8-k)*20),ink,2)
        return d.finish('Sutro Baths   /   structural study')
    if name=='city':
        d.sky('#94BCD1','#E6EFF1')
        for i in range(9):
            x=i*73-24;h=r.randint(81,173);y=172-h
            d.rect(x,y,70,h,[coral,'#9A6663','#C99765','#63819C'][i%4],ink)
            for a in range(3):
                for b in range(0,h-19,32):
                    d.rect(x+7+a*21,y+10+b,12,17,r.choice([gold,milk,ink]),ink)
        d.rect(0,166,600,65,'#57778A')
        d.rect(0,229,600,131,ink)
        d.rect(12,241,576,102,'#F8E4BD',ink,8)
        for i in range(14):
            x=40*i
            d.line((x,196,x+24,196),milk,3)
            d.line((x,209,x-9,226),r.choice([pink,gold,'#ADC3DA']),4)
            d.line((x,243,x,336),'#CBB9A0',1)
        for x in (66,247,484):
            d.rect(x,241,10,94,teal,ink);d.rect(x+13,249,78,18,ink);d.label(x+50,259,'NYC',14,milk)
        d.line((0,319,600,319),gold,5)
        d.rect(322,107,22,54,ink,None,5);d.oval(333,118,7,7,coral);d.line((334,154,334,184),ink)
        for j in range(75):
            x=r.randrange(600);y=r.randrange(214)
            d.line((x,y,x-6,y+10),'#CEE4EC',1)
        return d.finish('New York   /   street + subway')
    if name=='metro':
        d.sky('#FAEED3','#FFF9E8')
        d.line((0,284,121,216,222,249,302,217,397,135,501,153,600,107),'#98D4E9',31)
        for j,color in enumerate([coral,teal,'#B285CC',blue,'#E6A015','#B86887']):
            pts=(25,52+j*44,148+j*30,52+j*44,334+j*24,238-j*34,570,238-j*34)
            d.line(pts,color,8)
            for a,b,c,e in zip(pts[::2],pts[1::2],pts[2::2],pts[3::2]):
                for f in [0,.5,1]:d.oval(a+(c-a)*f,b+(e-b)*f,6,6,milk,ink)
        d.rect(18,302,562,43,navy,None,10)
        for j in range(16):
            x=39+j*34;d.oval(x,323,14,14,[gold,pink,green,milk][j%4]);d.label(x,323,str(j+1),15)
        return d.finish('Paris   /   16 lines · schematic')
    if name=='rail':
        d.sky('#EAD195','#D1A278')
        for j in range(14):
            x=j*48
            d.rect(x,r.randrange(0,39),35,60,r.choice([teal,coral,blue,gold]),ink,7)
        d.im=d.im.filter(ImageFilter.GaussianBlur(14));d.d=ImageDraw.Draw(d.im)
        d.poly((13,331,83,82,519,82,587,331,575,349,24,349),'#99704E')
        d.poly((13,331,83,82,519,82,587,331),'#BDD49E')
        d.oval(298,208,236,95,'#B29671',ink);d.oval(298,208,210,73,green,ink)
        for j in range(62):
            a=j*math.pi/31;x=math.cos(a);y=math.sin(a)
            d.line((298+234*x,208+93*y,298+212*x,208+75*y),ink,3)
        house(d,164,163,54,52,milk,coral)
        for x,y in [(120,164),(244,201),(471,222),(390,153)]:
            d.line((x,y,x,y+27),navy,6);d.oval(x,y,16,22,teal,ink)
        return d.finish('Garage workbench   /   scale railway')
    if name=='town':
        d.sky('#5CA4C1','#F6D9AF')
        for x,y in ((65,278),(240,246),(511,263)):d.oval(x,y,220,127,teal,ink)
        d.oval(265,362,412,186,green)
        d.line((0,249,157,262,335,227,600,338),'#F4D79D',26)
        for j in range(7):
            house(d,17+j*81,[168,197,251,139,240,178,192][j],59,r.randint(45,78),r.choice([milk,'#FAD58E',pink]),r.choice([coral,blue,navy]))
        for x,y in [(62,244),(171,255),(324,211),(476,265)]:
            d.oval(x,y,7,7,gold,ink);d.rect(x-6,y+6,12,19,coral,ink,4)
        return d.finish('Mossmere   /   drawn in code')
    if name=='pitch':
        for i in range(12):d.rect(i*50,0,52,360,['#238679','#309580'][i%2])
        d.rect(17,16,566,328,None,milk)
        d.oval(300,180,59,59,None,milk);d.line((300,18,300,344),milk)
        d.rect(456,71,125,209,None,milk);d.rect(530,130,51,104,None,milk)
        for j,(x,y) in enumerate([(332,92),(370,191),(429,113),(460,227),(523,190),(192,149),(304,245),(129,203)]):
            d.oval(x,y,16,16,coral if j<5 else milk,ink);d.label(x,y,str(j+1),15,milk if j<5 else ink)
        d.oval(325,253,8,8,milk,ink)
        return d.finish('Match review   /   movement study')
    if name=='ocean':
        d.sky('#596C88','#D8E9E3')
        for j in range(21):
            x=r.randrange(600);y=r.randrange(29,80)
            d.oval(x,y,r.randrange(32,74),23,r.choice(['#7898AC','#B4C8D6','#91B3C1']))
        for j,col in enumerate(['#578FA8','#327B95','#2E728E','#286079','#224D62']):
            pts=[]
            for x in range(-10,620,5):pts.extend([x,164+43*j+21*math.sin(x/33+j)+12*math.cos(x/17)])
            d.poly((*pts,602,360,-10,360),col,None);d.line(pts,milk,3)
        return d.finish('Browser scene   /   a light in the storm')
    if name=='circuit':
        d.sky('#F5EBDA','#FFF7EF')
        path=(53,240,146,88,275,87,365,178,513,50,553,84,461,276,343,312,308,246,132,292,53,240)
        for w,col in [(45,coral),(35,milk),(27,navy)]:d.line(path,col,w)
        for j in range(16):d.line((54+j*31,34,73+j*31,34),[ink,milk][j%2],10)
        d.label(215,173,'LINEA GT',34);d.label(224,207,'ENDURANCE',18,teal)
        return d.finish('Circuit notes   /   tire wear')
    if name=='orbit':
        d.sky('#304579','#72BAD3')
        for j in range(75):d.oval(r.randrange(600),r.randrange(161),1.6,1.6,milk)
        d.oval(331,533,455,425,blue,'#B6F4FF')
        d.poly((98,213,220,168,305,184,380,239,279,256,244,304,173,254,93,245),green,None)
        for i in range(8):d.oval(r.randrange(565),r.randrange(217,342),67,13,'#D0ECF5')
        d.oval(380,239,9,9,coral,milk);d.label(466,239,'TAIPEI',23,milk)
        return d.finish('01   /   orbit to street level')
    if name=='neon':
        d.sky('#415887','#99BADA')
        for i in range(14):
            x=i*47;y=r.randint(60,149);h=255-y
            d.rect(x,y,43,h,r.choice([navy,'#365074','#4F7293']),ink)
            for k in range(4):
                for v in range(0,h-10,21):d.rect(x+6+k*9,y+7+v,4,7,r.choice([gold,pink,'#72DBE5',navy]))
        d.line((144,16,144,213),milk,4)
        for i in range(8):
            y=39+21*i;d.poly((117,y,171,y,165,y+20,123,y+20),teal,'#BCFBFA')
        d.rect(0,245,600,115,'#48658B')
        for i in range(74):
            x=r.randrange(600);y=r.randrange(252,361)
            d.line((x,y,x+r.randrange(3,21),y-1),r.choice([pink,gold,'#A1DCED']),1.8)
        d.rect(272,136,282,116,'#FFE1A0',navy)
        d.rect(257,127,312,46,'#E74675',milk,5);d.label(410,151,'OPEN  ·  24H',28,milk)
        for j in range(5):d.rect(281+53*j,181,45,62,'#8AE2D8',navy)
        for j in range(92):
            x=r.randrange(600);y=r.randrange(353)
            d.line((x,y,x-3,y+10),'#BCD6E9',1)
        return d.finish('02   /   fictional shop · rainy street')
    raise KeyError(name)
def cutout(name):
    if name=='car':
        d=Draw(98,41);d.poly((3,34,5,16,25,14,34,3,65,3,76,15,92,18,96,34),coral)
        d.poly((31,14,38,6,62,6,69,14),milk)
        for x in [23,76]:d.oval(x,32,8,8,ink);d.oval(x,32,3,3,milk)
    elif name=='train':
        d=Draw(205,52)
        for j in range(3):
            x=j*68;d.rect(x,2,66,43,milk,ink,6);d.rect(x,31,66,8,coral)
            for i in range(3):d.rect(x+6+19*i,9,15,16,teal,ink,2)
            for i in [12,51]:d.oval(x+i,45,6,6,navy)
    elif name=='home':
        d=Draw(95,105);house(d,8,36,67,58,milk,coral)
    elif name=='whale':
        d=Draw(185,87)
        d.poly((111,32,154,32,150,9,171,25,181,8,178,41,115,66),blue,ink)
        d.oval(75,47,68,35,blue,ink);d.oval(44,41,5,5,ink)
        d.line((16,57,49,71,76,70),milk,5)
        d.poly((71,52,113,77,108,57),navy)
        d.line((70,12,65,5,55,4),teal);d.line((74,12,80,5,90,5),teal)
    elif name=='boat':
        d=Draw(247,76)
        d.poly((4,15,88,33,166,31,243,12,205,59,164,73,60,70),gold,ink)
        d.line((28,39,84,53,176,51,223,37),coral,9)
        for x in (79,154):d.line((x-21,5,x+26,68),navy,8)
    elif name=='lamp':
        d=Draw(69,87);d.oval(34,44,32,40,'#F5AC394F')
        d.oval(34,24,10,14,None,ink);d.rect(19,26,30,36,gold,ink,6)
        d.rect(15,59,39,7,coral,ink);d.line((32,51,35,39),milk,8)
    elif name=='flag':
        d=Draw(65,74);d.line((9,5,9,71),navy,5)
        for i in range(5):
            for j in range(3):d.rect(11+10*i,6+10*j,10,10,[ink,milk][(i+j)%2])
    else:raise KeyError(name)
    return d.im
