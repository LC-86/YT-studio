"""13 站草图，录音后逐段按时间表推移纸窗。仅预演，不能当整片渲染入口。"""
import json,math,subprocess,sys,os,textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parent))
from desk import OUT,EP,root
G=Path(os.environ['RAYCHUI_TMP'])/'ep10-gate'
F=root()/'reference/v11/assets/fonts'
track=OUT.parent/'narration/with-outro.wav'
length=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(track)]))
def read(p):return json.loads(p.read_text())
W=[w for s in read(EP/'data/words.json')['sentences'] for l in s['lines'] for w in l]
starts=[];cur=0
for p in (EP/'英文配音稿.txt').read_text().strip().split('\n\n'):
    starts.append(W[cur]['start']);cur+=len(p.split())
starts[0]=0
colors=['#143f45','#d35237','#1b7c75','#f8c754','#fcf4dd','#c7e6d7','#d6ac77','#fffdf5']
ink,red,sea,gold,paper,mint,kraft,white=colors
names=['Overtime?','Sight + sound','Replay','Code meter','Persistent','Price per task','Permissions','Listen','Tea orders','Measure','Cup shuffle','Two receipts','Ask first']
# 不等宽的纸件沿上缘、耳廓、眼形胶片和复写联展开
boxes=[(71,105,610,420),(632,80,1086,390),(1114,86,1450,387),(1470,79,1860,422),
       (1510,453,1865,748),(1124,410,1492,729),(760,430,1101,690),(58,454,720,730),
       (63,746,437,1028),(460,748,843,1019),(1313,764,1856,1025),(879,762,1290,1027),(756,703,1100,740)]
units=[1,4,7,9,11,13,16,19,22,26,28,31,34]
labels=['The call · Working late?','Only the recording has the clack','Same call, two answers','Dan Shipper / Every','When does the racket hit?','One angle → 3D + wrist motion','20 min per clip · $0.58 / hour','LVBench   $5.11 → $0.26','855 prompts · Matt Lee / Datadog','Tokens → drawings → video','Check, retry, check again','24h test · 67.3% → 78.5%','7 of 9 · $4.40 vs $49.98','$8 in / $40 out · same rates','Subscribe','Plus, Pro, Business · 3×','Ask before changing files','Direct ×3 / tools ×1','28s · $0.11','30 tools · 7:41 · $2.04','Which order belongs to whom?','15 / 14 / 15 details','Staggered   25:37 · $9.30','Together   30:00 timeout','Taro boba? Matcha latte?','Semitone · 8/9 vs 3/3','341.3 vs 349.2 Hz / −40 cents','Two pairs · 0.14 seconds','30 fps · 30/30','232 stills · 3/3','Four rounds, 18 questions','$24.01 / 54 vs $24.14 / 10','Different tests · 5.4×','Free choice → code first','Pool hall?  4:58 · $1.16','Listen directly / measure pitch']
def font(n,face='Kalam-Bold.ttf'):return ImageFont.truetype(str(F/face),n)
def say(d,x,y,s,n,col=ink,face='Kalam-Bold.ttf',anchor='mm'):
    d.text((x,y),s,fill=col,font=font(n,face),anchor=anchor)
def pic(im,key,x,y,w):
    o=Image.open(OUT/(key+'.png')).convert('RGBA')
    o=o.resize((w,round(w*o.height/o.width)),Image.Resampling.LANCZOS)
    im.paste(o,(x,y),o)
def sheet():
    im=Image.new('RGB',(1920,1080),paper);d=ImageDraw.Draw(im)
    for i in range(0,1920,24):d.line((i,0,i,1080),fill='#eddfc7')
    for j in range(0,1080,24):d.line((0,j,1920,j),fill='#eddfc7')
    say(d,70,39,'SIGNAL  /  SIGHT     •     FIELD NOTES',30,ink,'PermanentMarker-Regular.ttf','lm')
    say(d,1852,35,'ILLUSTRATION    /    PANORAMA STUDY',22,red,'Inter-700.ttf','rm')
    for j,(l,t,r,b) in enumerate(boxes):
        if j==12:continue
        w=r-l;h=b-t;mid=(l+r)//2
        if j==0:
            pic(im,'call',l,t,w);pic(im,'wave',l+168,t+124,306);pic(im,'quote',l+178,t+78,310);pic(im,'tiles',l+346,t+148,118);pic(im,'mahjong',l+346,t+218,140);continue
        if j==10:
            pic(im,'arena',l,t,w)
            for k in range(5):pic(im,'cup',l+66+k*85,t+91,92)
            pic(im,'frames',l+93,t+205,192);pic(im,'score',l+318,t+207,95);continue
        def box(a,b,c,e,color,rad=8):
            d.rounded_rectangle((l+a,t+b,l+c,t+e),rad,color,ink,2)
        def dot(x,y,rr,color):d.ellipse((l+x-rr,t+y-rr,l+x+rr,t+y+rr),color,ink,2)
        def line(pts,c=ink,size=4):d.line([(x+l,y+t) for x,y in pts],c,size)
        def txt(x,y,s,n=26,col=ink):say(d,x+l,y+t,s,n,col)
        d.polygon([(l+4,t+12),(r+6,t+1),(r+10,b+6),(l,b+9)],fill=kraft)
        d.polygon([(l,t),(r,t-3),(r-1,b-4),(l-6,b)],fill=[white,mint,white,paper][j%4],outline=ink,width=2)
        txt(w/2,34,names[j].upper(),30)
        if j==1:
            box(36,71,w-32,h-40,sea)
            for y in [117,172,230]:line([(40,y),(w-33,y)],white,2)
            line([(w//2,75),(w//2,h-43)],white)
            line([(45,210),(118,122),(215,107),(289,135),(380,223)],gold,6)
            dot(290,135,12,gold);txt(220,289,'Impact + trajectory',23)
        if j==2:
            for x in [89,246]:
                dot(x,133,63,sea);dot(x,133,32,paper);dot(x,133,11,red)
            line([(86,195),(248,195)],ink,5)
            txt(168,230,'60 min / 3 clips',30);txt(168,272,'$5.11   /   $0.26',27,red)
        if j in [3,6]:
            box(21,68,w-22,h-39,mint)
            for k,col in enumerate(['#ff605c','#ffbd44','#00ca4e']):dot(44+k*22,88,7,col)
            if j==3:
                for k,u in enumerate([205,125,220,160]):
                    line([(43,128+k*30),(u,128+k*30)],sea if k%2 else red,9)
                dot(286,174,59,paper);line([(286,174),(253,147)],red,7);txt(279,266,'~1/2 tokens',24)
            else:
                txt(174,134,'Inspect this folder',24);txt(173,182,'Ask before edits',24,red)
        if j==4:
            d.arc((l+59,t+59,r-59,b-49),174,365,sea,11)
            txt(w/2,146,'∞',76,red);txt(w/2,211,'24h test budget',26);txt(w/2,257,'67.3%   /   78.5%',26,sea)
        if j==5:
            for k,(s,v) in enumerate([('Astra   $4.40',48),('Fable   $49.98',276)]):
                txt(142,87+k*88,s,27);box(37,108+k*88,37+v,136+k*88,sea if k==0 else red)
            txt(184,281,'Terminal-Bench 4.1',24)
        if j==7:
            pic(im,'wave',l+60,t+43,w-129)
            txt(180,216,'Mahjong?   28s',34,sea);txt(494,216,'30 tools   7:41',33,red)
            txt(330,255,'Speech  /  sharp impacts',19)
        if j==8:
            for k,col in enumerate([gold,mint,'#edb4bb']):
                x=33+k*110
                d.polygon([(l+x,t+102),(l+x+80,t+102),(l+x+68,t+199),(l+x+14,t+199)],fill=col,outline=ink,width=3)
                line([(x+44,129),(x+55,69)],red)
                for a in range(4):dot(x+22+13*a,181,5,ink)
            txt(182,238,'25:37   /   timeout',26,red)
        if j==9:
            for k in range(10):box(27+k*33,74,60+k*33,176,gold if k==9 else white,2)
            for k in [0,1,3,4,5,7,8]:box(51+k*33,74,67+k*33,130,ink,2)
            line([(41,211),(344,211)],sea,3);dot(214,211,9,red);txt(193,245,'-40 cents',28,red)
        if j==11:
            for k,(amount,count) in enumerate([('$24.01','54 tries'),('$24.14','10 tries')]):
                x=21+189*k;box(x,63,x+178,207,white)
                txt(x+89,111,amount,38,sea if not k else red);txt(x+89,165,count,29)
            txt(205,237,'Per attempt    5.4×',24)
    d.rectangle(boxes[-1],fill=gold);say(d,928,722,'LISTEN   /   MEASURE',24)
    return im
def window(j):
    x1,y1,x2,y2=boxes[j]
    if j==12:return 962,823,1150
    return (x1+x2)/2,(y1+y2)/2,max(1.23*(x2-x1),2.25*(y2-y1))
def portrait(index):
    # 原创示意头像，身份只靠署名，不暗示照片授权。
    from desk import Pic,F,shadow,INK,CARD,sea as turquoise,blue,red as coral,cream,gold as yellow,arc
    p=Pic(375,125,seed=index)
    p.shape([(5,9),(368,5),(370,117),(8,120)],CARD,2)
    p.circle(65,60,48,yellow if index==3 else turquoise,2)
    p.shape([(31,93),(50,76),(82,76),(99,93),(83,104),(52,104)],coral if index==3 else blue,2)
    p.circle(65,54,31,cream,2)
    p.ink([(34,47),(39,27),(52,26),(66,16),(77,23),(90,23),(96,42),(83,31),(69,37),(54,32),(43,41)],6,blue)
    for x in (54,76):
        p.dot(x,51,2.7,INK)
        if index==3:p.circle(x,51,9,None,2)
    if index==3:p.ink([(63,51),(67,51)],2)
    else:p.ink([(36,62),(46,76),(61,83),(82,78),(94,61)],5,blue)
    p.ink(arc(65,58,12,25,155,24,ry=10),2)
    for y,s,n in [(35,'Dan Shipper' if index==3 else 'Matt Lee',25),(66,'Every' if index==3 else 'Datadog',21),(95,'Illustration  /  OpenAI',15)]:
        p.text((128,y),s,F('inter7' if y==35 else 'inter5',n),blue,anchor='lm')
    im=shadow(p);im.save(OUT/('dan.png' if index==3 else 'matt.png'))
    return im.resize((300,123),Image.Resampling.LANCZOS)
def animatic():
    (G/'keyframes').mkdir(parents=True,exist_ok=True)
    portraits={i:portrait(i) for i in (3,8)}
    full=sheet();full.save(G/'keyframes/08-panorama-sketch.png')
    if '--still' in sys.argv:return
    # 逐段移动构图草图，另叠真实动作库姿势，不生成整片底座画面。
    zdir=EP.parents[1]/'stage/.work/zig'
    route=read(EP/'sample/data/route.json')
    expected=[(a['start'],a['action'],a['facing']) for a in route['zig']['actions']]
    for cache in sorted(zdir.iterdir(),key=lambda a:a.stat().st_mtime,reverse=True):
        if not all((cache/name).exists() for name in ('zig.json','track.json')):
            continue
        track_info=read(cache/'track.json')
        moves=[(a['at'],a['action'],a['facing']) for a in track_info['actions']]
        if track_info['end']==route['duration'] and moves==expected:
            break
    else:
        raise RuntimeError('请先用底座渲染本期定调小样，生成相应的小炸动作缓存')
    frames=read(cache/'zig.json')['frames']
    poses=[]
    for action in ['point','think','present','push','cheer']:
        frame=[f for f in frames if f['action']==action]
        src=Image.open(cache/frame[len(frame)//2]['file']).convert('RGBA')
        src.thumbnail((190,259),Image.Resampling.LANCZOS);poses.append(src)
    subtitle=font(23,'Inter-700.ttf');marker=font(20,'PermanentMarker-Regular.ttf')
    previous=None
    p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','960x540','-framerate','10','-i','-','-i',str(track),'-c:v','libx264','-preset','veryfast','-crf','23','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(G/(EP.name+'-sketch-previz.mp4'))],stdin=subprocess.PIPE)
    for k in range(math.ceil(length*10)):
        t=k/10;idx=sum(v<=t for v in starts)-1;u=sum(i<=idx+1 for i in units)-1
        prev=window(u-1) if u else window(0)
        goal=window(u)
        entry=starts[units[u]-1];travel=min(1,(t-entry)/1.5)
        if t>=length-16:
            prev=window(12);goal=(960,540,1920);travel=min(1,(t-length+16)/2.36)
        travel=travel**2*(3-2*travel)
        x,y,w=[a+(b-a)*travel for a,b in zip(prev,goal)]
        if t<length-16:
            # 每个短段沿当前物件小幅移焦
            dt=(t-starts[idx])/((starts+[length])[idx+1]-starts[idx])
            w*=1-.055*math.sin(dt*math.pi)**2
            x+=w*.035*math.sin(2*math.pi*dt)*math.sin(math.pi*dt)
        key=(round(x),round(y),round(w),idx,t>=length-13.635)
        if key!=previous:
            previous=key
            canvas=full.transform((960,540),Image.Transform.EXTENT,(x-w*.5,y-w*9/32,x+w*.5,y+w*9/32),Image.Resampling.BILINEAR,fillcolor=paper)
            d=ImageDraw.Draw(canvas)
            if t<length-13.635:
                pose=poses[idx%5];canvas.paste(pose,(-3,204),pose)
                d.rounded_rectangle((14,11,443,47),6,ink)
                d.text((25,29),f'SKETCH  /  P{idx+1:02}    {names[u]}',font=marker,fill=paper,anchor='lm')
                if idx in portraits:
                    avatar=portraits[idx];canvas.paste(avatar,(638,337),avatar)
                d.rounded_rectangle((83,473,877,525),8,white,ink,2)
                d.text((480,499),labels[idx],font=subtitle,fill=ink,anchor='mm')
            else:
                pose=poses[-1].resize((348,471),Image.Resampling.LANCZOS);canvas.paste(pose,(306,10),pose)
                d.rounded_rectangle((134,471,826,526),9,ink)
                d.text((480,499),'FIXED OUTRO   /   LIKE   SHARE   SAVE   SUBSCRIBE',font=marker,fill=white,anchor='mm')
            pixels=canvas.tobytes()
        p.stdin.write(pixels)
    p.stdin.close();assert p.wait()==0
if __name__=='__main__':animatic()
