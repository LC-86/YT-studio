"""工位内各纸件独立命名。主画区 1120×610，人物和字幕各留一侧。"""
from film import *
from press import txt,px,new,roundbox,mount,place,window,SRC
from illustrate import Draw,picture,cutout,ink,navy,blue,teal,green,coral,gold,milk,pink
from PIL import ImageDraw,ImageFont
from desk import F,sheet,c
import random,re
sys.path.insert(0,str(EP.parents[1]/'brand'))
from stickers import sticker,NAMES

tapes=[(224,180,109,152),(118,193,177,163),(242,143,124,142)]
labels={}
def begin(i):
    global I,items,X,Y
    I=i;items=st[i]['elements'];X=462 if i%2 else 160;Y=88
def latest():return items[-1]
def mark(t,im,x,y,desc,angle=0,style='wipe',dur=.85,tape=False,depth=7,**tr):
    uid=f'{titles[I]}_{len(items):02}'
    w,h=im.width/2,im.height/2
    tabs=[(w*.72,7,(-1 if I%2 else 1)*7,tapes[I%3])] if tape else []
    mount(im,uid,depth,tabs)
    v=dict(type='image',id=uid,x=X+x-24,y=Y+y-24,width=w+48,height=h+48,src=A+'assets/'+uid+'.png',rotate=angle)
    if t is not None:
        v['show']=[{'from':round(t-.01,4)}]
        if style=='wipe':v['wipe']=K((t,0),(t+.31*dur,.37),(t+.49*dur,.41),(t+dur,1))
        elif style=='land':
            v.update(translateY=K((t,-91),(t+.44,7),(t+.63,0)),rotate=K((t,angle+7),(t+.42,angle-1.2),(t+.65,angle)),opacity=K((t,0),(t+.32,1)))
        elif style=='stamp':
            v.update(scale=K((t,0),(t+.27,1.13),(t+.46,.97),(t+.6,1)),rotate=K((t,angle+14),(t+.3,angle-2),(t+.51,angle)))
        elif style=='pan':
            v.update(translateX=K((t,116),(t+.62,-4),(t+.88,0)),opacity=K((t,0),(t+.3,1)))
        elif style!='move':raise ValueError(style)
    v.update(tr);items.append(v);labels[uid]=desc
    return v
def off(v,t,d=.52):
    old=v.get('opacity',{}).get('keys',[])
    v['opacity']=dict(keys=old+K((t,1),(t+d,0))['keys'])
    if 'show' in v:v['show'][0]['to']=round(t+d+.02,4)
    return v
def shot(t,key,x,y,w,angle,area=None,**tr):
    name='x-'+key
    with Image.open(SRC/(name+'.png')) as p:
        a,b=p.size if not area else (area[2]-area[0],area[3]-area[1])
    h=round(b*(w-26)/a)+28
    im=new(w,h);roundbox(im,(1,1,w-1,h-1),15,'white','#C4CACE')
    place(im,name,13,15,w-26,area)
    return mark(t,im,x,y,name,angle,'land',tape=True,depth=10,**tr)
def art(t,key,x,y,angle=0,**tr):
    return mark(t,picture(key),x,y,key,angle,'land',tape=True,depth=9,**tr)
def shape(t,key,x,y,**tr):
    return mark(t,cutout(key),x,y,key,style='move',depth=3,**tr)
def icon(t,key,x,y,size=88,angle=-8):
    return mark(t,sticker(key,2*size),x,y,key,angle,'stamp',depth=0)
def pen(t,lines,desc='ink',**kw):
    uid=f'{titles[I]}_{len(items):02}';paths=[];xs=[];ys=[]
    for path,offset,dur,width,color in lines:
        v=list(map(float,re.findall(r'-?[0-9.]+',path)))
        xs+=v[::2];ys+=v[1::2]
        a=t+offset
        paths.append(dict(d=path,stroke=color,strokeWidth=width,linecap='round',linejoin='round',
                          draw=K((a,0),(a+dur,1)),opacity=K((a,0),(a+.045,1))))
    x=min(xs)-24;y=min(ys)-24;w=max(xs)-x+24;h=max(ys)-y+24
    v=dict(type='path',id=uid,x=X+x,y=Y+y,width=w,height=h,viewBox=f'{x} {y} {w} {h}',paths=paths,**kw)
    items.append(v);labels[uid]=desc;return v
def inkline(t,d,dur=.94,col=coral,width=6,desc='mark',**kw):
    return pen(t,[(d,0,dur,width,col)],desc,**kw)
def line(t,x,y,w,dy=-3,col=coral,dur=.94,sw=6):
    return inkline(t,f'M{x} {y} Q{x+w/2} {y+dy*.5+3} {x+w} {y+dy}',dur,col,sw,'underline')
def loop(t,x,y,rx,ry,col=coral,dur=1.15):
    return inkline(t,ell(x,y,rx,ry),dur,col,5,'circle')
def check(t,x,y,col=teal):
    return inkline(t,f'M{x} {y} L{x+14} {y+17} L{x+52} {y-25}',.65,col,10,'check')
def fit(im,x,y,s,w,n,col,font='hand',align=True):
    while F(font,n/2).getlength(s)>2*w:n-=1
    assert n>=14,(s,n)
    txt(im,x,y,s,n,col,face=font,center=align)
def note(t,s,x,y,w,h=79,angle=-3,bg='#FFDB83',col=ink,style='wipe',font='hand',n=39,**tr):
    im=sheet(w,h,c(bg[1:]),49+I).out()
    fit(im,w/2,h*.55,s,w-30,min(n,h*.68),col,font)
    return mark(t,im,x,y,s,angle,style,**tr)
def stamp(t,s,x,y,w,angle=-6,col=coral):
    im=new(w,78);roundbox(im,(4,4,w-4,74),9,'#FFF7E1',col)
    roundbox(im,(9,9,w-9,69),6,None,col)
    fit(im,w/2,43,s,w-35,36,col,'marker')
    return mark(t,im,x,y,s,angle,'stamp',depth=4)
def glyph(t,s,x,y,w=460,h=60,n=39,col=ink,font='hand',style='wipe',dur=.92,**tr):
    im=new(w,h);fit(im,3,h*.54,s,w-7,n,col,font,False)
    return mark(t,im,x,y,s,0,style,dur,depth=0,**tr)
def head(t,title,x,y,w=590,h=348,**tr):
    im=window(w,h,title)
    return mark(t,im,x,y,title,style='pan',depth=9,**tr)
def cli(t,s,x,y,w=520,col=navy,n=26,dur=1.06):
    assert len(s)*n*.604<w-3,(s,w)
    im=new(w,47)
    txt(im,1,24,s,n,col,bold=True)
    return mark(t,im,x,y,s,0,'wipe',dur,depth=0)
def ticket(t,x,y,w,h,top,bottom,color='#FFF9E9',angle=0):
    im=sheet(w,h,c(color[1:]),I+15).out()
    fit(im,25,38,top,w-100,23,teal,'mono',False)
    draw=ImageDraw.Draw(im)
    for u in range(19,w-19,17):
        for v in [67,h-56]:draw.line(px(u,v,u+8,v),'#6B8284',3)
    fit(im,23,h-27,bottom,w-55,18,ink,'mono',False)
    return mark(t,im,x,y,top,angle,'land',tape=True)
def waveform(t,x,y,w,d=3,col=teal):
    r=random.Random(int(x+y))
    pts=[(f'M{u} {y-h} L{u} {y+h}',(u-x)*d/w,.13,5,col) for u in range(x,x+w,10) for h in [r.randint(3,24)]]
    return pen(t,pts,'waveform')
def diagram(t,coords,duration=1.5,col=teal,width=7):
    return inkline(t,'M'+' L'.join(f'{x} {y}' for x,y in coords),duration,col,width,'route')
def anim(t,z,vals):
    return K(*[(t+i*(z-t)/(len(vals)-1),v) for i,v in enumerate(vals)])
def portrait(t,x,y,w):
    # 没有原帖头像的转述使用示意图，姓名留在带 Illustration 的窗口上。
    d=Draw(w,w)
    d.oval(w/2,w/2,w*.48,w*.48,'#F5D490',ink)
    d.oval(w/2,w*.42,w*.23,w*.25,milk,ink)
    d.oval(w/2,w*.24,w*.24,w*.105,navy)
    for u in (.39,.61):d.oval(u*w,.44*w,.036*w,.036*w,ink)
    d.line((w*.44,w*.55,w*.5,w*.58,w*.56,w*.55),ink,2)
    d.poly((w*.18,w*.78,w*.32,w*.65,w*.68,w*.65,w*.82,w*.78,w*.51,w*.97),teal,ink)
    mark(t,d.im,x,y,'Illustration',-4,'stamp',depth=3)

def panorama():
    # 纸卷连起全桌，出画前显露页码与四周木色包边。站点全是真实工作层。
    d=Draw(2500,1425)
    d.rect(3,3,2494,1419,None,'#A67D50',28)
    d.rect(15,15,2470,1395,None,'#E3BB87',23)
    points=[((x+900)/4,(y+352)/4) for x,y in origins]
    for (x,y),(u,v) in zip(points,points[1:]):
        d.line((x,y,u,v),'#DFC69B',31)
        d.line((x,y,u,v),'#FBE5BA',28)
        for i in range(1,28):
            f=i/28
            d.oval(x+f*(u-x),y+f*(v-y),2.4,2.4,'#C99C66')
    for i,(x,y) in enumerate(points):
        d.oval(x-170,y-78,24,24,[teal,coral,blue][i%3],milk)
        d.label(x-170,y-78,f'{i+1:02}',21,milk)
    d.label(1250,1360,'B A C K   T O   W O R K     /     C O D E X',42,ink)
    for x in (489,2011):
        d.line((x-142,1359,x+142,1359),coral,5)
        d.oval(x,1359,12,12,gold,ink)
    central=st[-1]['elements']
    # 分组只包工位牌和三勾。互动便签独立离场，避免整组的透明边缘碰到字幕。
    for v in central[:10]:
        v['x']-=150;v['y']-=65
    st[-1]['elements']=[dict(id='badge-close',type='group',x=150,y=65,width=1108,height=603,
        scale=K((616.66,1),(617.37,1.42),(617.53,1.38)),translateX=K((616.66,0),(617.42,162)),
        style=dict(transformOrigin='50% 50%'),children=central[:10]),*central[10:]]
    labels['badge-close']='最后收拢三项检查'
    d.im.save(OUT/'workbench.png')
    labels['desk-route']='回岗工作台的整卷纸路与编号'
    return [dict(id='roll-map',elements=[dict(id='desk-route',type='image',x=0,y=0,width=10000,height=5700,src=A+'assets/workbench.png',show=[{'from':616.27}],opacity=K((616.29,0),(617.19,1)))])]
def print_pages():
    from numbers_desk import accounts
    from field import worlds
    from return_desk import review
    accounts();worlds();review()
    # 一个纸件上的标题、徽章、下划线、数字共用分镜对象；图层仍独立运动。
    bindings={
        'Backlash':[(1,2),(3,4),(5,6),(8,9),(11,12)],
        'Index':[(1,2,3),(4,5),(6,7,8,9),(10,11,12,13)],
        'Bench':[(1,2),(3,4,5,6),(7,8,9,10)],
        'Receipts':[(11,12)],
        'Race':[(1,2),(3,4),(5,6),(7,8,9),(10,11),(14,15)],
        'Tests':[(1,2),(3,4),(6,7),(9,10)],
        'Rates':[(1,2),(3,4),(6,7),(8,9),(10,11),(12,13),(15,16,17)],
        'Sutro':[(1,2,3),(7,8),(10,11),(17,18)],
        'Replay':[(1,2),(12,13,14),(15,16)],
        'Linea':[(1,2),(3,4,5),(11,12,13)],
        'Maths':[(2,3),(6,7,8),(10,11,12,13),(14,15,16)],
        'Frames':[(2,3),(9,10)],
        'Return':[(1,2),(3,4),(5,6),(10,11)],
        'Review':[(1,2),(3,4),(5,6),(8,9)],
        'Context':[(2,3,4),(5,6),(9,10,11)],
        'Checklist':[(1,2),(3,4),(5,6),(7,8),(11,12)]}
    bundles={}
    for section in st:
        for ids in bindings.get(section['id'],[]):
            batch=[section['elements'][i] for i in ids]
            name=batch[0]['id']
            labels[name]=' / '.join(labels[item['id']] for item in batch)
            for item in batch[1:]:
                prev=item['id'];item['id']=name+'-'+prev
                labels[item['id']]=labels[prev]
            bundles[name]=[v['id'] for v in batch]
    write(H/'bundles.json',bundles)
    background=panorama()
    write(H/'labels.json',labels)
    publish(background)
