"""七站草图，录音后逐段按时间表推移纸窗。仅预演，不能当整片渲染入口。"""
import json,math,subprocess,sys,os,textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parent))
from desk import OUT,EP,root
G=Path(os.environ['RAYCHUI_TMP'])/'ep11-gate'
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
units=[1,6,12,20,24,32,35]
names=['The apology','Three receipts','Paper city','Sandbox','Tape & timer','One take','Back at work']
centers=[(349,863),(310,530),(462,192),(1090,186),(1621,416),(1571,838),(932,610)]
labels="""Astra / Please forgive us
6.2 → Codex?
Support / hung up
VentureBeat · Matt Shumer
Can you stand working with it?
Artificial Analysis · 64 vs 64.8
Terminal-Bench / solve it
$4.4   /   ~$14   /   ~$50
Theo · 1h 27m vs 2h 59m
Wait to test
$8 in · $40 out per million
3D / fold up
Sutro Baths · two prompts
Photos → Blender → 4K
New York / cross section
Static → wet reflections
Subscribe
Paris / 16 lines
Too clean!
Three-line train prompt
Roads connect
Mossmere / code only
A whale in the rain
Video + audio
Football · 30 min
Canoe / 18 min
Linea GT / 24 hours
Career · license · tires
Persistent Mode
44m · 67% → 13h · 78.5%
Watch your usage
Earth → Taipei 101 → store
100,000 viewers
C++ · check frames
Daily work
Ethan Mollick / easier to steer
Finish the task
Find another way
Clear answers
Codex / back at work
Try your own task""".splitlines()
def font(n,face='Kalam-Bold.ttf'):return ImageFont.truetype(str(F/face),n)
def say(d,x,y,s,n,col=ink,face='Kalam-Bold.ttf',anchor='mm'):
    d.text((x,y),s,fill=col,font=font(n,face),anchor=anchor)
def pic(im,key,x,y,w):
    o=Image.open(OUT/(key+'.png')).convert('RGBA')
    o=o.resize((w,round(w*o.height/o.width)),Image.Resampling.LANCZOS)
    im.paste(o,(x,y),o)
def sheet():
    im=Image.new('RGB',(1920,1080),kraft);d=ImageDraw.Draw(im)
    for y in range(0,1080,14):d.line([(0,y),(1920,y+7)],'#dab688',2)
    for width,col in [(106,ink),(101,white),(2,kraft)]:d.line(centers,fill=col,width=width,joint='curve')
    say(d,55,35,'BACK TO WORK   /   ILLUSTRATION     •     PANORAMA STUDY',27,ink,'PermanentMarker-Regular.ttf','lm')
    for j,(x,y) in enumerate(centers):
        def line(pts,c=ink,w=5):d.line([(x+a,y+b) for a,b in pts],c,w)
        def box(a,b,w,h,c):d.rounded_rectangle((x+a,y+b,x+a+w,y+b+h),7,c,ink,4)
        def dot(a,b,r,c):d.ellipse((x+a-r,y+b-r,x+a+r,y+b+r),c,ink,5)
        if j==0:
            pic(im,'memo',x-240,y-128,440);pic(im,'sorry',x-210,y-73,395);pic(im,'phone',x-8,y+8,251)
        elif j==1:
            for i in range(3):
                pic(im,'bill'+str(i),x-242+148*i,y-100+i*9,169)
                pic(im,'price'+str(i),x-231+148*i,y-32+i*9,150)
        elif j==2:
            for i,h in enumerate([93,125,83,151,99,131]):
                a=i*75-220;box(a,30-h,71,h,[mint,white,gold][i%3])
                for b in range(45-h,20,23):line([(a+11,b),(a+55,b)],sea,8)
            box(-230,33,470,76,ink);box(-180,44,316,47,red)
            for a in range(-170,100,45):box(a,52,34,26,white)
        elif j==3:
            box(-230,-94,460,193,mint)
            line([(-211,71),(171,66),(170,-55),(-182,-57),(-185,56)],ink,12)
            for a in [-134,-42,53]:
                box(a,-17,69,61,white);line([(a-7,-17),(a+31,-49),(a+74,-17)],red,12)
            box(56,50,91,33,gold)
        elif j==4:
            box(-234,-105,329,210,sea)
            for a in [-156,9]:dot(a,-18,55,white);dot(a,-18,21,ink)
            dot(128,29,105,gold);line([(128,29),(155,-38)],red,11);say(d,x+128,y+70,'24h',42)
        elif j==5:
            box(-243,-106,486,221,white)
            for i in range(5):
                a=-232+i*94;box(a,-83,84,157,[mint,paper,gold,sea,red][i])
                line([(a+41,57),(a+41,-59+i*24)],ink,15)
            line([(-214,-63),(195,43)],red,6)
        else:
            box(-254,-162,515,354,paper);pic(im,'badge',x-188,y-155,376)
            for i,l in enumerate(['Finish','Persist','Explain']):
                a=i*61-3;line([(-165,a),(-149,a+11),(-120,a-22)],sea,9);say(d,x+10,y+a,l,41)
            dot(221,-106,23,gold)
        say(d,x,y-(201 if j==6 else 131),names[j],34,ink,'PermanentMarker-Regular.ttf')
    return im
def window(j):return (*centers[j],810 if j!=6 else 1030)
def animatic():
    (G/'keyframes').mkdir(parents=True,exist_ok=True)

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
    walking=[]
    for f in [a for a in frames if a['action']=='walk'][::6][:13]:
        pose=Image.open(cache/f['file']).convert('RGBA')
        pose.thumbnail((190,259),Image.Resampling.LANCZOS)
        walking.append(pose)
    subtitle=font(23,'Inter-700.ttf');marker=font(20,'PermanentMarker-Regular.ttf')
    previous=None
    p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','960x540','-framerate','10','-i','-','-i',str(track),'-c:v','libx264','-preset','veryfast','-crf','23','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(G/(EP.name+'-sketch-previz.mp4'))],stdin=subprocess.PIPE)
    for k in range(math.ceil(length*10)):
        t=k/10;idx=sum(v<=t for v in starts)-1;u=sum(i<=idx+1 for i in units)-1
        prev=window(u-1) if u else window(0)
        goal=window(u)
        entry=starts[units[u]-1];travel=min(1,(t-entry)/1.5)
        if t>=length-16:
            prev=window(6);goal=(960,540,1920);travel=min(1,(t-length+16)/2.36)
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
                pose=walking[k%len(walking)] if u and travel<1 else poses[idx%5]
                canvas.paste(pose,(int(35*math.sin(math.pi*travel))-3,204),pose)
                d.rounded_rectangle((14,11,443,47),6,ink)
                d.text((25,29),f'SKETCH  /  P{idx+1:02}    {names[u]}',font=marker,fill=paper,anchor='lm')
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
