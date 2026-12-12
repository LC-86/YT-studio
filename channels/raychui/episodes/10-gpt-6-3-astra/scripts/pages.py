"""复写卷上的实验过程。坐标原点随人物左右手改变，不随镜头漂移。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from plates import *
from film import *
from PIL import Image
def page(i):
    global els,L,I
    I=i;els=st[i]['elements'];L=128 if right[i] else 442
def drop(k,x,y,t=None,r=0,mode='lay',until=None,**kw):
    w,h=Image.open(OUT/(k+'.png')).size
    el=dict(type='image',id=f'{k}-{I}-{len(els)}',src=A+'assets/'+k+'.png',
            x=x+L-24,y=y-24,width=w/2,height=h/2,rotate=r,**kw)
    if k in ('tea0','tea1','tea2','tea3','tea4'):
        el['id']=('neighbors' if I==8 else 'orders' if t<380 else 'crowd')+'-'+k
    if t!=None:
        el['show']=[{'from':round(t,4)}]
        if mode=='lay':
            el.setdefault('translateY',K((t,-82),(t+.43,6),(t+.66,0)))
            el['rotate']=K((t,r-12),(t+.44,r+1.5),(t+.66,r))
            el['opacity']=K((t,0),(t+.24,1))
        elif mode=='write':el['wipe']=K((t,0),(t+.82,1))
        elif mode=='stamp':
            el['scale']=K((t,1.48),(t+.23,.93),(t+.42,1.05),(t+.56,1))
            el['opacity']=K((t,0),(t+.2,1))
    if until:
        el.setdefault('show',[{'from':0}])[0]['to']=until
        el['opacity']=K((until-.42,1),(until,0)) if 'opacity' not in el else {'keys':el['opacity']['keys']+K((until-.42,1),(until,0))['keys']}
    els.append(el);return el
captions={}
def tag(t,x,y,w,s,col=gold,r=-2,h=79,n=41,mode='write',until=None,font='hand',**kw):
    name=f'leaf{I}_{len(els)}'
    if name in captions:name+=f"_at{round(t*60)}"
    assert name not in captions
    captions[name]=s
    # 图层重排后同一槽位可能换词，每次重画避免读到旧标签。
    p=paper(w,h,col,51+len(els)) if col else Pic(w,h)
    fit(p,w/2,h*.53,w-29,s,n,CARD if col in (red,sea,blue) else blue,font)
    save(p,name)
    return drop(name,x,y,t,r,mode,until,**kw)
def pen(t,d,dur=.76,col='#CA4333',w=6,until=None):
    v=list(map(float,re.findall(r'-?[\d.]+',d)))
    x=min(v[::2])-12;y=min(v[1::2])-12
    a=max(v[::2])+12-x;b=max(v[1::2])+12-y
    el=dict(type='path',id=f'ink{I}_{len(els)}',x=L+x,y=y,width=a,height=b,viewBox=f'{x} {y} {a} {b}',
            paths=[dict(d=d,draw=K((t,0),(t+dur,1)),stroke=col,strokeWidth=w,linecap='round',linejoin='round')])
    if until:el['opacity']=K((until-.5,1),(until,0))
    els.append(el);return el
def rule(t,x,y,w,until=None):pen(t,hand_d([(x,y),(x+w*.4,y+5),(x+w,y-4)]),.76,until=until)
def circle(t,x,y,w,h=55,until=None):pen(t,ell(x,y,w,h),1.04,until=until)
def check(t,x,y,until=None):pen(t,f'M{x-23} {y} L{x-7} {y+17} L{x+28} {y-22}',.44,'#16765D',8,until)
def pin(x,y,a):els.append(tape(L+x,y,103,a))
def angle(*keys):return K(*keys)
def tilt(e,t,d=6):
    r=e['rotate'];r=r if type(r)!=dict else r['keys'][-1]['v']
    e['rotate']={'keys':(e['rotate']['keys'] if type(e['rotate'])==dict else [])+K((t,r),(t+.57,r+d),(t+.93,r+d-.8))['keys']}
def open_page():
    page(1)
    els[3]['opacity']=K((21.08,1),(21.62,0))
    drop('recall',509,159,21.06,-2)
    tag(20.6,81,111,448,'Same recording',gold,3,88,46,'lay')
    pen(22.45,arrow_d(389,209,544,304,24,-39))
    tag(23.86,525,255,510,'A different room?',gold,-3,98,51,'lay')
    circle(25.7,942,302,97,54)
    tag(27.61,65,510,281,'Codex',blue,4,92,48,'stamp')
    tag(29.38,383,509,582,'Leave the code alone?',ice,-1,93,46)
    rule(31.87,481,582,398)
    page(2)
    drop('court',12,125,r=-3);pin(-43,204,-59)
    # 将丹的四个判断融入对打，纸上球路随判断逐次落点。
    drop('serve',0,0,35.7,mode='move',until=52,
         translateX=K((35.7,228),(37.93,435),(39.21,472),(41.57,125),(43,199),(45.16,444),(47.53,280),(49.64,208),(51.5,363)),
         translateY=K((35.7,233),(37.93,478),(39.21,411),(41.57,259),(43,309),(45.16,480),(47.53,297),(49.64,223),(51.5,366)),
         scale=K((35.7,.38),(36.72,1.25),(37.93,.54),(39.75,1.45),(41.57,.48),(43.65,1.42),(45.16,.6),(47,1.4),(49.64,.52),(51,1)))
    pen(35.8,'M258 263 Q357 392 465 508 Q559 431 155 289 Q237 381 474 510 Q293 345 238 253',13.88,'#FFF5AE',4,52)
    tag(35,666,145,389,'GPT-6.3 Astra',gold,3,89,45,'lay')
    tag(37.4,686,251,351,'after GPT-6.2',cream,1,66,35,until=53)
    dan=drop('dan',659,342,40.42,-3)
    tag(43,654,475,391,'Speed + reliability',ice,2,76,39,until=53)
    tag(45.35,686,558,370,'Cost + initiative',cream,-3,77,38,until=53)
    rule(47.4,689,533,307,53);tilt(dan,49.15,5)
    circle(50.31,854,599,187,60,53)
    t=T(5)
    tag(t+1,657,475,398,'Frames',CARD,4,76,43,'lay',67)
    tag(t+3.24,673,553,358,'+ transcript',ice,-2,75,39,until=67)
    wavepath='M 715 300 '+' '.join(f'L{715+j*8} {300+(-1)**j*(7+41*math.exp(-((j-18)/4)**2))}' for j in range(38))
    pen(t+5.27,wavepath,1.8,'#137E76',5,67)
    pen(t+7.42,ell(280,255,51,53),.61,until=71)
    pen(t+9.22,arrow_d(821,283,323,242,24,-123),1.55,until=68)
    tag(t+11.16,139,395,421,'At that instant?',gold,5,90,48,'lay',67)
    t=T(6)
    tag(t+.12,643,477,407,'One view + sound',mint,2,78,39)
    path=[(t+1.75,276,255),(t+3.55,419,357),(t+4.9,546,492),(t+6.57,436,439),(t+8.4,222,321),(t+9.74,123,229)]
    drop('serve',-30,-30,path[0][0],mode='move',translateX=K(*[(a,x) for a,x,y in path]),translateY=K(*[(a,y) for a,x,y in path]),
         scale=K(*[(a,v) for (a,_,_),v in zip(path,[.6,1.7,1,1.8,1.46,.86])]))
    pen(t+1.82,'M276 255 Q394 316 546 492 Q327 412 123 229',7.85,'#FFE89B',5)
    tag(t+6,712,560,311,'3D replay',gold,-4,73,45,'stamp')
    drop('keys',16,437,t+10.5,-2)
    pen(t+12.44,arrow_d(122,467,526,468,24,-140),1.22)
    tag(t+13.87,112,292,364,'Wrist first?',cream,-6,83,48,'lay')
    rule(t+16,170,364,261)
def rewind():
    page(3)
    drop('lining0',-33,128,r=-5)
    drop('replay',0,137,r=-1)
    for j in range(2):
        drop('reel',43+249*j,240,r=angle((86,0),(90,141),(92,110),(94,-153),(95,-169),(100,103),(101,107),(108,360),(111,201),(114,95),(118,60)))
    tag(87,571,189,445,'Which frames?',ice,4,102,52,'lay',103)
    pen(89.2,arrow_d(666,334,423,399,21,57),1.28,until=103)
    circle(91.4,149,343,108,111,96)
    tag(93.94,575,405,454,'20 min / audio clip',cream,1,105,46,'lay',103)
    for i in range(3):tag(96.4+i*.94,23+i*164,541,151,'20 min',gold if i==1 else mint,i*4-4,71,34,'lay')
    tag(100,601,529,427,'~$0.58 / hour',gold,-3,98,51,'stamp',103)
    drop('lv',568,109,102.87,0)
    tag(104,620,190,369,'1 hour / question',None,0,95,37)
    tag(106.74,618,318,195,'$5.11',None,0,82,54)
    pen(108.85,arrow_d(792,358,855,358,16,-13),.63)
    tag(109.89,851,317,187,'$0.26',None,0,80,51,'stamp')
    circle(111.91,944,355,95,49)
    tag(113.66,628,441,382,'89.5% to 90.6%',None,0,79,44)
    rule(115.55,657,509,322)
    tag(117.44,604,533,409,'More follow-ups',rose,3,77,41,'lay')
def coding():
    page(4)
    drop('lining1',648,130,r=5)
    drop('board',663,144,r=2)
    drop('needle',707,169,r=angle((122,51),(124,23),(127,43),(132,32),(137,51),(140,-12),(143,22),(146,-36),(150,3),(156,-42)))
    drop('codeWin',7,135,121.65)
    rule(124.1,148,275,378,142.9)
    circle(126.52,342,382,204,45,142.9)
    pen(129.4,'M560 442 L576 458 L609 421',.54,'#FCD870',7,142.9)
    drop('matt',36,500,132.1,-3)
    pen(134.26,arrow_d(411,542,710,399,21,-49),1.26,until=142.9)
    tag(136.67,715,384,320,'~1/2 tokens',gold,3,98,45,'lay')
    tag(139.47,446,525,427,'Same or better',cream,2,81,47,until=148.2)
    rule(141,749,473,268)
    drop('reset',13,211,142.38,mode='write')
    tag(143,21,291,603,'Token = a unit of input or output',ice,-2,86,38,'lay',151)
    circle(146,872,262,166,108,151)
    tag(148.13,561,521,428,'Check the rate',rose,-3,98,46,'stamp',151)
    drop('blueprint',40,211,151.02,-3,scale=.82)
    pen(153.4,arrow_d(418,384,638,513,24,-31))
    tag(155.32,488,515,515,'Part to circuit board',mint,1,90,47,'lay')
    rule(157.47,553,595,338)
    tag(159,403,265,249,'Video visuals',gold,3,91,33,'lay')
    check(161,552,412)
    page(5)
    drop('lining2',-12,147,r=4)
    drop('dial',10,137,r=0)
    drop('infinity',-63,324,163.54,mode='move',translateX=K((163.54,93),(166,185),(168,218),(169.4,245),(172,508),(172.2,486),(173,512),(181,502),(186,108),(189,486),(192,514)))
    tag(164.5,618,134,399,'Try again',rose,2,104,56,'lay',181)
    pen(166.4,arrow_d(723,266,551,333,21,-51),1.24,until=180.9)
    tag(168,649,359,376,'Responses API',mint,-4,98,41,until=181)
    circle(171.98,518,387,79,81,181)
    tag(174.3,78,499,487,'Rollout varies',gold,-3,87,48,'lay',181)
    tag(176.44,623,491,413,'Watch your limit',cream,4,96,45,'stamp',181)
    rule(178.55,685,575,298,181)
    tag(181,609,138,432,'Research math',ice,1,99,49,'lay')
    tag(183.55,61,521,474,'Up to 24 h / problem',gold,-2,89,43)
    circle(185.65,300,383,179,127,189)
    tag(187.59,645,258,355,'Max   67.3%',cream,2,90,46)
    pen(189.85,arrow_d(829,361,829,429,18,-20))
    tag(190.76,604,442,448,'Persistent   78.5%',mint,-2,96,47,'stamp')
    circle(192.74,960,488,90,59)
    tag(194.61,625,555,399,'Budget, not a cap',rose,2,80,41,'lay')
    rule(196.72,664,619,320)
def price():
    page(6)
    drop('lining3',-23,114,r=-6)
    drop('punch',0,120)
    for j in range(9):
        x=103+(j%3)*114;y=254+j//3*111
        if j<7:check(200.2+j*.47,x,y)
        else:pen(204+(j-7)*1.19,ell(x,y,32,29),.82)
    tag(203.6,25,572,378,'Astra    7 / 9',gold,-2,74,45,'stamp')
    tag(205.7,462,138,581,'Command line  /  task',cream,-2,88,45,'lay')
    tag(208.15,459,245,568,'Astra       $4.40',mint,2,96,56,'lay')
    rule(210.4,768,327,194)
    tag(212.44,480,364,560,'Fable     $49.98',rose,-2,99,55,'lay')
    circle(214.21,900,412,131,58)
    tag(216.5,486,482,524,'Same posted rates',ice,2,105,46,'stamp',219)
    tag(219.23,468,483,578,'$8 in   /   $40 out',ice,0,87,49)
    tag(221.7,553,569,415,'per million tokens',cream,-1,73,37)
    pen(223.22,arrow_d(490,519,417,473,18,-26),1.2,until=228)
    tag(225.45,45,298,372,'Check the mix',cream,-7,98,44,'lay',228)
    tag(227.75,49,297,369,'~1/10 cost',gold,-6,112,53,'stamp',232)
    rule(229.8,109,391,205,232)
    tag(232,30,213,374,'Low reasoning',cream,4,91,43,'lay',239)
    tag(234,32,318,389,'vs GPT-6.2',mint,3,86,43,until=239)
    tag(236,33,411,377,'-2.1 points',rose,-4,104,51,'stamp',239)
    pen(237.16,arrow_d(309,513,152,525,16,-22),.81,until=239)
    tag(242.32,1173,115,205,'Subscribe',red,4,61,31,'stamp',244.53,'inter7')
    # 成绩先随打孔显现，报价沿用中心位置，标签在第一张报价前退场。
    tag(199.48,470,233,520,'Launch chart',cream,-3,110,64,'lay',205.74)
    tag(201.19,496,365,484,'Astra leads in 7',mint,2,99,52,'write',205.74)
    pen(202.62,arrow_d(502,420,386,365,17,16),.79,until=205.74)
    tag(204.02,476,493,535,'Fable leads in 2',rose,-2,97,51,'lay',206.98)
    page(7)
    drop('folder',3,126,r=-3)
    tag(246.22,54,220,604,'API    +25% speed',ice,-2,99,50,'lay',266)
    tag(248.72,109,328,562,'Same prices',cream,1,82,45,until=266)
    tag(251,737,146,296,'3x limit',gold,4,103,50,'stamp',266)
    tag(252.6,37,420,643,'Plus  /  Pro  /  Business',mint,-2,89,41,until=266)
    tag(254.97,100,518,547,'Edu + Enterprise',CARD,1,75,40,until=266)
    check(256.35,613,554,266)
    tag(258.62,718,291,346,'Free  /  Go',rose,-4,97,43,'lay',266)
    pen(260,'M738 372 L1031 301',.85,until=266)
    tag(261.74,723,422,321,'ChatGPT',mint,2,85,44,'lay',266)
    tag(263.52,752,515,274,'Codex',cream,-4,78,41,until=266)
    drop('scope',45,230,266,until=284.4)
    tag(268,720,133,340,'Warnings',gold,2,91,43,'lay',284)
    pen(270,arrow_d(850,230,699,354,19,24),1.26,until=284)
    tag(272.14,738,374,305,'Set limits',rose,3,87,45,'stamp',284)
    circle(274,365,475,231,95,278)
    rule(276.6,173,368,364,284.3)
    rule(279.6,122,433,489,284.3)
    tag(281.4,724,504,324,'Ask first',mint,-4,90,46,'lay',284)
    drop('terms',37,189,283.87,0)
    tag(284.18,44,259,651,'4 tests  /  independent tester',gold,0,76,42,'lay')
    tag(286.48,101,337,511,'Codex  /  Astra',mint,1,79,46)
    tag(288.44,64,422,625,'Listen + watch directly',cream,-1,81,44)
    tag(290.64,90,506,571,'No scripts or transcriber',ice,2,83,40)
    tag(292.54,719,152,334,'Claude Code',rose,-3,96,42,'lay')
    tag(294.8,727,278,312,'Fable 5.2',cream,3,82,44)
    tag(296.84,725,381,327,'Local tools',mint,-2,82,41)
    tag(298.7,770,493,281,'Offline',gold,3,85,47,'stamp')
    rule(300.1,792,562,214)
def listening():
    page(8)
    drop('lining4',-16,123,r=4)
    ear=drop('ear',10,135,r=-3)
    for j in range(3):
        pen(304+j*1.61, 'M412 374 Q455 414 420 454' if j==0 else f'M{428+j*27} 353 Q{469+j*27} 408 {423+j*27} 470',.95,'#1B7870',6,319)
    tag(302.86,567,134,479,'Same reasoning',cream,2,88,47,'lay',321)
    tag(305,585,242,453,'Astra    3 tries',mint,-2,93,47,until=321)
    tag(307.53,571,348,486,'Fable    1 on some',rose,3,83,43,until=321)
    tilt(ear,309,4)
    tag(310.69,583,455,451,'Mahjong   3 / 3',gold,-1,91,44,'stamp',321)
    circle(312.7,452,480,84,96,320)
    tag(314.83,526,559,515,'28 sec   /   ~$0.11',ice,-2,89,49,'lay')
    rule(317.7,865,636,128,344.87)
    check(319.5,558,594,344.87)
    drop('spectra',544,116,321.2,0)
    tag(323.21,40,422,464,'Whisper: words',cream,4,106,51,'lay',329)
    pen(325.16,arrow_d(446,397,663,228,21,43),1.3,until=334)
    circle(327.6,687,263,39,70,344.87)
    tag(329.43,55,418,478,'Sound classifier',mint,-5,91,47,'lay',338)
    tag(331.59,53,523,397,'30 tool calls',gold,2,86,42,'stamp',338)
    tag(333.53,566,465,469,'7:41    /    ~$2.04',rose,1,83,44,'lay')
    rule(336.2,806,534,184,344.87)
    for j,s in enumerate(['Mahjong?','Ping-pong?','Pool?']):
        tag(338.55+j*1.38,64+j*43,254+j*94,334,s,[gold,ice,cream][j],j*4-4,89,43,'lay',345)
    tag(343.52,38,218,464,'Bubble tea',lav,-5,93,47,'lay')
    for el in els:
        if el['id'].startswith(('spectra-','leaf')) and el['x']>L+420 and not el.get('show',[{}])[0].get('to'):
            el['opacity']=dict(keys=el.get('opacity',{}).get('keys',[])+K((344,1),(345,0))['keys'])
    drop('tear',554,190,345,1)
    for j in range(3):drop('tea'+str(j),6+155*j,346,345.21+.47*j,j*6-6,until=355)
    tag(347.42,522,279,537,'Drink  /  size  /  sugar',cream,2,103,43,'lay')
    tag(349.94,575,387,467,'Ice  /  toppings',ice,1,87,41)
    tag(352.19,512,470,547,'3 people x 5 = 15',gold,-3,102,55,'stamp')
    rule(353.59,857,546,163)
def orders():
    page(9)
    drop('tray',-7,447,r=-1)
    drop('lining4',499,113,r=-5)
    drop('slip',526,112,until=405.95)
    for j in range(3):drop('tea'+str(j),10+159*j,218,355.94+.31*j,j*5-5,until=396)
    for j,s in enumerate(['Mango green tea','Large','Full','Regular','Pudding']):
        tag(356.5+j*.78,686,195+82*j,346,s,None,0,65,38,until=405.95)
    drop('pudding',14,500,360.25,mode='write',translateX=K((361.56,34),(363.06,190),(364.83,26)),
         translateY=K((361.56,0),(362.15,-77),(363.06,0),(364,-46),(364.83,0)),until=366)
    pen(362.42,arrow_d(671,572,251,585,22,-40),1.02,until=366)
    circle(364.24,284,409,75,102,366)
    for j,num in enumerate([15,14,15]):tag(366.12+.85*j,12+166*j,526,148,str(num),gold if j!=1 else rose,j*3-4,95,63,'stamp',372)
    tag(369.17,84,127,349,'Under 40 sec',ice,-4,82,42,'lay',372)
    tag(371.78,31,129,417,'1.7 sec apart',cream,-2,83,46,'write',390)
    for j in range(3):pen(373.2+j*1.7,f'M{55+j*160} 555 Q{89+j*160} 482 {116+j*160} 553 T{181+j*160} 555',1.43,'#107268',7,389)
    check(378.67,945,479,389)
    drop('checkOrder',526,112,379.6,until=396.78)
    tag(380.3,533,260,509,'Fable   25:37',gold,4,109,55,'lay',389.6)
    tag(382.63,571,386,455,'~$9.30',rose,-3,98,62,'stamp',389.6)
    tag(385.44,58,534,408,'Astra   ~$0.12',mint,2,95,48,'lay',389.6)
    circle(387.39,359,583,112,54,389.6)
    tag(389.64,9,138,474,'All at once',ice,2,86,51,'lay',417.56)
    tag(391.85,506,264,534,'30 min   /   timeout',rose,-5,119,48,'stamp',397)
    pen(394.13,'M577 393 L991 261',.77,until=397)
    for j in range(5):
        drop('tea'+str(j),j*91+7,270,396+j*.24,j*5-9,scale=.73,translateY=K((396+j*.24,58),(396.5+j*.24,-12),(396.72+j*.24,0)))
    tag(398.17,1,531,498,'11, 16, 17  /  25',gold,-2,95,51,'stamp')
    check(401,952,311,407);check(402.52,952,397,407)
    circle(404.2,851,226,171,41,407)
    drop('checkOrder',526,112,405.61)
    tag(405.89,568,185,457,'Mango green tea',None,0,67,38)
    tag(406.58,566,247,454,'Maybe taro boba?',lav,1,78,42,'lay')
    tag(408.17,566,325,454,'Lemon black tea',None,0,68,37)
    tag(409.11,555,398,479,'Matcha latte?',mint,-3,81,46,'lay')
    pen(411.45,'M592 315 L993 259 M586 470 L978 411',1.07)
    tag(413.62,560,508,479,'Both guesses',rose,3,103,52,'stamp')
    pen(415.92,arrow_d(495,444,591,526,19,23))
    tag(417.72,11,183,495,'Ask them again',cream,-4,99,51,'lay')
    rule(419.8,105,269,298)
def tuning():
    page(10)
    drop('lining2',-4,124,r=-5)
    drop('tuner',18,128)
    drop('keys',9,505,r=1)
    drop('needle',165,315,r=angle((423,2),(425,-71),(426,-68),(429,-75),(433,-64),(436,0),(441,-1),(444,-30.2),(448,-28),(452,-30.2),(456,-29),(458,-30.2)))
    tag(423.45,656,133,388,'Note 11',gold,3,101,58,'lay',442)
    pen(425.81,arrow_d(483,628,440,627,15,-42),.84,until=442)
    tag(427.29,644,261,412,'One key left',cream,-2,90,47,until=442)
    circle(429.1,440,598,36,62,442)
    tag(431,662,365,372,'Astra   8 / 9',mint,3,86,46,'stamp',442)
    tag(433.5,642,467,405,'Fable   3 / 3',ice,0,86,46,'lay',442)
    tag(436.54,654,568,371,'30 sec or less',gold,-2,78,43,until=442)
    rule(439,709,635,269,442)
    tag(441.72,659,133,390,'Right key',cream,-3,87,51,'lay',453)
    tag(443.73,651,235,389,'-40 cents',rose,2,110,61,'stamp')
    tag(445.59,620,372,429,'100 = 1 semitone',ice,-2,91,42,until=454)
    tag(447.73,663,488,379,'Astra   0 / 3',cream,2,85,44,until=454)
    tag(450.03,626,575,430,'One try > 7 min',gold,-2,75,43,until=454)
    tag(452.79,650,131,397,'Fable   /   25 sec',mint,-2,91,44,'lay')
    circle(454,440,598,32,59)
    tag(455.62,653,369,388,'Note 10   /   341.3 Hz',gold,-2,97,43,'lay')
    tag(457.64,631,483,417,'Target  349.2 Hz',cream,2,97,44)
    circle(459.6,845,291,201,62)
    page(11)
    # 白带追踪单独开一张纸，旧打卡表和印章一起退场。
    ledger=els[11:]
    for item in ledger:
        item['opacity']=dict(keys=item.get('opacity',{}).get('keys',[])+K((482.78,1),(483.26,0))['keys'])
    drop('tracking',826,154,482.9,1)
    tag(483.44,851,222,641,'Fable   /   232 stills',cream,-1,94,49,'lay')
    tag(485.1,858,321,611,'Track the white bands',ice,1,80,45)
    pen(487,arrow_d(891,340,701,246,22,-33),.83)
    tag(489,851,408,611,'Hardest 3:   3/3',mint,-3,96,45,'stamp')
    rule(491,1184,483,159)
    tag(492.4,861,521,353,'5 to 6.5 min',gold,2,83,41,'lay')
    tag(494.5,1232,522,280,'~$2 each',rose,-3,85,45)
    # 右边账页压到下一联前先将右半页收回，保证全景有间隙。
    block=els[11:]
    for e in block:
        e['x']-=971;e['y']-=58
    del els[11:]
    els.append(dict(type='group',id='foldback',x=971,y=58,width=1100,height=651,children=block,
        translateX=K((496.74,0),(497.94,-232))))
def receipts():
    page(12)
    for i in range(2):drop('lining'+str(5+i),-4+i*543,129,r=-6+11*i)
    for i in range(2):drop('bill'+str(i),20+i*536,122,r=-1 if not i else 1)
    # 两联同夹滑出，单独的票据内容稍后再逐笔写入。
    bundle=els[:]
    els[:]=[dict(type='group',id='perforated',x=0,y=0,width=1400,height=720,children=bundle,
                 opacity=K((497.22,0),(497.68,1)),translateY=K((497.22,67),(497.77,-4),(497.92,0)))]
    tag(498.29,254,100,512,'18 questions',gold,1,67,42,'lay',517)
    for j,(t,s) in enumerate([(500,'3 people    89 / 90'),(503.5,'5 people    44 / 75'),(506.48,'-40 cents    0 / 3'),(509.2,'9 of 10 credited'),(511.61,'One timeout'),(514,'Call: no mahjong')]):
        tag(t,32+(j//3)*534,253+j%3*106,448,s,None,0,83,44)
    circle(504.67,377,399,100,45,517)
    rule(507.98,277,546,142,517)
    check(515.68,996,510,517)
    for e in els[2:8]:
        e['opacity']=K((516.78,1),(517.28,0))
    tag(517.29,240,101,564,'Estimated  /  API rates',ice,-1,67,41,'lay')
    tag(520.29,54,256,405,'$24.01',None,0,81,67,'stamp')
    tag(522.71,589,254,407,'$24.14',None,0,81,67,'stamp')
    tag(524.72,382,325,280,'13 cents',gold,-5,77,44,'lay',528)
    pen(526.21,'M185 332 Q519 375 910 332',1.1,until=528)
    tag(527.83,43,367,427,'54 tries   /   100 min',None,0,77,40)
    tag(530.24,582,367,427,'10 tries   /   82 min',None,0,77,40)
    circle(532.15,191,406,122,48,535)
    tag(534.71,44,470,421,'$0.44 / try',gold,-3,79,47,'lay')
    tag(537,580,470,430,'$2.41 / try',rose,1,79,47,'lay')
    pen(539,arrow_d(458,514,590,519,17,-64),1.17)
    tag(541.05,364,563,313,'~5.4x',mint,-3,82,50,'stamp')
    # 临时折叠均次票面，再复原留作全景。不能让已经擦去的题号圈重新显形。
    els[11:]=[dict(type='group',id='charges',x=0,y=0,width=1350,height=730,children=els[11:],
        opacity=K((542.91,1),(543.46,0),(551.4,0),(551.99,1)))]
    tag(543.36,126,273,805,'Different mix of questions',cream,3,127,57,'lay',551.63)
    tag(545.5,277,382,493,'Different tools',ice,-4,92,45,'lay',551.63)
    rule(547.8,376,462,346,551.63)
    tag(549,249,519,567,'Not a price forecast',rose,-1,91,48,'stamp',551.63)
def verdict():
    page(13)
    drop('lining2',-9,142,r=3)
    drop('python',14,137,r=0,until=573.15)
    tag(553.35,710,123,348,'Free choice',gold,3,97,44,'lay',576)
    tag(555.6,708,241,349,'Code   3 / 3',mint,-4,87,44,'stamp',576)
    rule(557.2,743,312,286,576)
    drop('keys',24,489,559,-3,until=576)
    pen(561.18,arrow_d(536,561,568,449,21,28),1,until=576)
    circle(563.18,489,450,113,45,576)
    tag(565.14,715,357,337,'Cups   /   4',ice,3,86,43,'lay',576)
    tag(567.19,710,456,346,'Watch   94s+',cream,-2,76,40,until=576)
    tag(569.6,698,548,361,'Code   44 sec',mint,1,81,41,'stamp',576)
    rule(571.4,853,620,169,576)
    drop('direct',3,148,572.89,until=591.87)
    tag(573,86,265,435,'~$0.21',gold,-5,119,65,'lay',576)
    check(575,489,352,576)
    drop('receiver',62,180,576.24,-7,until=583)
    tag(577.65,389,152,615,'33 commands',cream,3,111,56,'lay',584)
    tag(579.19,348,282,639,'Slow down  /  filter',mint,-2,92,48,until=584)
    tag(581.51,421,396,610,'Remove the voice',rose,1,93,48,until=584)
    drop('pool',508,161,583.95,3,until=592)
    tag(584.2,21,272,468,'4:58   /   $1.16',gold,-3,110,51,'lay',592)
    tag(586.29,39,393,439,'Same recording',cream,1,100,49,'lay',592)
    circle(587.81,657,208,149,56,592)
    tag(589.5,73,522,650,'Different evidence',rose,-3,104,58,'stamp',592)
    tag(591.67,22,140,695,'Ask the question first',gold,1,103,52,'lay')
    tag(594,30,250,667,'Background: listen directly',cream,-2,94,45,'lay')
    tag(596.17,202,370,350,'No code',rose,2,91,48,'stamp')
    tag(598,14,488,609,'Heard   vs   guessed',mint,-3,102,53,'lay')
    rule(600.24,312,565,139)
    tag(601.95,616,354,432,'Pitch: measure Hz',ice,1,93,45,'lay')
    tag(604.01,651,437,408,'Reference note',cream,-2,93,41)
    tag(606.18,505,552,534,'Location:  ______',gold,2,92,47,'lay')
    pen(608.24,arrow_d(365,609,550,614,20,20))
    drop('ivory0',57,351,610.12,-8)
    circle(611.16,895,603,134,56)
def spine():
    # 空的一格做装订页，装订环只在拉远时可见。
    def image(k,x,y):
        w,h=Image.open(OUT/(k+'.png')).size
        return dict(type='image',id=k+str(x),src=A+'assets/'+k+'.png',x=x,y=y,width=w/2,height=h/2,rotate=-2 if k=='spine' else 0)
    pads=[]
    for i,(x,y) in enumerate(origins):
        left=[-57,172,0,155,0,0,0,179,0,176,0,183,0,172][i]
        pads.append(dict(type='image',id='backing'+str(i),src=A+'assets/folio'+str(i)+'.png',
            x=x+left-81,y=y-112,width=1720,height=1173,rotate=(-2,1,-1,2)[i%4]))
    decor.insert(0,dict(id='album',elements=[dict(type='group',id='archive',x=0,y=0,width=10000,height=5700,
        children=pads,opacity=K((612.57,0),(613.89,1)),show=[{'from':612.57}])]))
    decor.append(dict(id='binding',z=0,elements=[image('spine',6100,2380)]+[image('binding',490+i*1810,490) for i in range(5)]))
def manifest():
    import hashlib
    files=[p for p in OUT.parent.rglob('*') if p.suffix in ['.png','.wav']
           and (not p.stem.startswith('leaf') or p.suffix=='.wav' or p.stem in captions)]
    (EP/'media.sha256').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(root()))+'\n' for p in sorted(files)))
if __name__=='__main__':
    open_page();rewind();coding();price();listening();orders();tuning();receipts();verdict();spine()
    write(H/"labels.json",captions)
    publish();manifest()
