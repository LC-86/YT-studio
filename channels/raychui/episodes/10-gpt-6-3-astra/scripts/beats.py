"""用同步的 36 段声音、原画关键帧和动作轨写逐拍执行谱与分层草图。"""
import sys,bisect,html
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from film import *
sys.path.insert(0,str(EP.parents[3]/'tools/storyboard'))
from verify import layout_events,visible,value
SB=EP/'storyboard';sk=SB/'sheets';sk.mkdir(exist_ok=True)
layout=read(D/'layout.json');route=read(D/'route.json')
labels=read(H/'labels.json')
plan=[s.split('|')[1:5] for s in (SB/'design-plan.md').read_text().splitlines() if re.match(r'^\|[^|]+ P\d',s)]
topics='加班来电|麻将声与转写空缺|同一录音两种结论|Dan 回忆主动性和成本|截图与击球声的时间差|从球场俯视到左手腕|选帧和每段二十分钟|每问价格与正确率|建站偏好和 Matt 的用量|信息计量与工程图|持续重试消耗额度|研究题二十四小时预算|七胜与两笔单题费用|相同费率和低档反例|订阅提示|速度和套餐范围|给文件访问划界|直接听与本机工具|三次听出麻将|转写频谱与分类器|场所存疑和三人点单|布丁归属影响得分|错开说话与程序分离|同时说话与五人点单|猜错的两杯茶|错一个键|同一音偏四十音分|三杯变五杯后交错|四帧和三十次打卡|程序跟白带|十八题分母不同|两张账单与尝试次数|不同题集不能外推|允许代码后的节省|同个电话改判台球厅|听感与测量各问一句'.split('|')
units=[(1,18,'先看证据从哪里来','声画、推理和调用预算都要分开看。','从电话入题，经官方演示、计价、权限，落到两套实测条件。'),
       (19,27,'耳朵听不出的界线','听见和测准是两件事。','从麻将高频，经过多人归属，到频率参照。'),
       (28,36,'眼睛、账单与复查','先决定要描述还是测量。','拆杯阵，核算每次尝试，放开代码再听电话。')]
elements={}
def index(x):
    if 'id' in x:elements[x['id']]=x
    for child in x.get('children',[]):index(child)
for station in layout['stations']+layout['decor']:
    for e in station['elements']:index(e)
def label(e):
    key=Path(e.get('src','')).stem or e['id']
    return labels.get(key,key)
def anchor(n,t):
    off=round(t-S[n],5)
    return f'P{n:02}:^'+(f'{off:+}' if off else '')
def mode(e,h,t):
    if h=='退场':return '淡出',.42
    if e['type']=='frames':return '序列帧',round(e['clock']['end']-e['clock']['start'],2)
    if e['type']=='path':
        paths=[p['draw']['keys'] for p in e['paths'] if 'draw' in p]
        if paths:
            k=min(paths,key=lambda k:abs(k[0]['t']-t))
            return ('画出' if h=='出场' else '圈出'),round(k[-1]['t']-k[0]['t'],3)
        return ('淡入' if h=='出场' else '移位'),.65
    if h=='变化':return ('移位' if 'scale' not in e else '长大'),.64
    if 'wipe' in e and t<e['wipe']['keys'][-1]['t']:return '擦出',round(e['wipe']['keys'][-1]['t']-t,3)
    if 'translateY' in e or 'translateX' in e:return '滑入',.66
    return ('弹出' if 'scale' in e else '淡入'),.56
def diagram(i,t,bid,focal):
    # 取本拍末端的局部几何，保留叠压次序、转角、标记路径和焦点。
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1810 830">','<rect width="1810" height="830" fill="#f5ebdb"/>']
    def draw(e):
        if not visible(e,t) or not e.get('id'):return
        x=e['x']+value(e.get('translateX',0),t);y=e['y']+value(e.get('translateY',0),t)
        w=e['width'];h=e.get('height',36);r=value(e.get('rotate',0),t)
        svg.append(f'<g transform="translate({x:.0f} {y:.0f}) rotate({r:.1f} {w/2:.0f} {h/2:.0f})">')
        if e['type']=='group':
            for ch in e['children']:draw(ch)
        elif e['type']=='path':
            svg.append(f'<svg width="{w}" height="{h}" viewBox="{e["viewBox"]}">')
            for p in e['paths']:
                if value(p.get('draw',1),t)>0:svg.append(f'<path d="{p["d"]}" fill="none" stroke="#cf4933" stroke-width="6"/>')
            svg.append('</svg>')
        else:
            c='#ffd477' if e['id'] in focal else '#c5e4d9' if w>430 else '#fffdf9'
            name=html.escape(label(e))
            svg.append(f'<rect x="18" y="18" width="{max(8,w-36)}" height="{max(6,h-36)}" fill="{c}" stroke="#245653" stroke-width="3"/><text x="{w/2}" y="{h/2}" font-size="{min(32,w*1.3/(len(name)+1))}" text-anchor="middle">{name}</text>')
        svg.append('</g>')
    for e in layout['stations'][i]['elements']:draw(e)
    x=np.interp(t,[q['t'] for q in Z['path']],[q['x'] for q in Z['path']])-origins[i][0]
    svg.append(f'<g transform="translate({x:.0f} 420)" stroke="#213d43" stroke-width="13" fill="#fff"><circle cy="-117" r="109"/><path d="M0 0 V154 L-80 257 M0 154 L80 257 M-100 84 L0 27 L100 84" fill="none"/></g><text x="60" y="792" font-size="35">{bid} / {titles[i]} / {t:.2f}s</text></svg>')
    (sk/(bid+'.svg')).write_text('\n'.join(svg)+'\n')
def numbered(a,b):return [f'P{i:02}' for i in range(a,b+1)]
board=dict(version=1,episode=EP.name,window={'from':0,'to':OUTRO,'paras':numbered(1,36)},canvas=dict(note='13站，入口跨两联。概念草图用金色标当拍重点。全景在正文末尾，随后固定结束语由底座追加。'),units=[])
beats=[];times=[]
for a,b,title,take,logic in units:
    group=[];board['units'].append(dict(id=f'U{a}',title=title,takeaway=take,logic=logic,paras=numbered(a,b),beats=group))
    for n in range(a,b+1):
        start=S[n] if n!=1 else 0;stop=S.get(n+1,OUTRO)
        count=round((stop-start)/4.8)
        for j in range(count):
            t=start+(stop-start)*j/count
            i=bisect.bisect_right(starts,n)-1;row=plan[max(i-1,0)]
            bid=f'F{len(beats)+1:03}'
            beat=dict(id=bid,para=f'P{n:02}',at=anchor(n,t),role='提问' if j==0 else '回扣' if j+1==count else '对比' if j%2 else '拆开',
                says=topics[n-1],viewer=row[1],leaves=row[2],sketch='sheets/'+bid+'.svg',
                frame=dict(station=row[0].split(' ')[0]),zig=[],visuals=[],sfx=[])
            times.append(t);group.append(beat);beats.append(beat)
def owner(t):
    b=beats[max(0,bisect.bisect_right(times,t)-1)]
    return b,anchor(int(b['para'][1:]),t)
for a in route['zig']['actions']:
    b,at=owner(a['start']);b['zig'].append(dict(id='z'+str(len(b['zig'])),action=a['action'],facing=a['facing'],at=at))
for s in sounds:
    b,at=owner(s['at']);key=Path(s['src']).stem
    heavy=key in ('clack','tap','tick','note')
    b['sfx'].append(dict(at=at,kind=key,tier='重音' if heavy else '轻声',src=s['src'],relDb=-16 if heavy else -22 if key=='turn' else -21))
# 一个托盘上的杯子按同一拍落下，分镜列成一组。动作仍以各自间隔执行。
cups={'neighbors':('柜台三杯',1.61),'orders':('三人点单',1.28),'crowd':('五人加单',1.65)}
seen={}
for e in sorted(layout_events(layout,set())[0],key=lambda a:a.time):
    if not 0<=e.time<OUTRO:continue
    key=e.name.split('-')[0];owner_id=key if key in cups else e.name
    if seen.get((owner_id,e.kind),-10)>=e.time:continue
    elem=elements[e.name];how,dur=mode(elem,e.kind,e.time)
    if key in cups:dur=cups[key][1]
    seen[owner_id,e.kind]=e.time+dur+.3
    b,at=owner(e.time);name=cups[key][0] if key in cups else label(elem)
    if elem['type']=='path':name=b['says']+'的笔迹'
    trigger=min(b['zig'],key=lambda z:abs(float(z['at'].split('^')[1] or 0)+S[int(b['para'][1:])]-e.time))
    b['visuals'].append(dict(id=owner_id,what=name,change=e.kind,how=how,at=at,dur=dur,trigger=trigger['id'],asset='新做：'+name,note=b['viewer']))
for b,t,z in zip(beats,times,times[1:]+[OUTRO]):
    n=int(b['para'][1:]);i=bisect.bisect_right(starts,n)-1
    ks=[q for q in cam if t<=q['t']<z]
    action=next((a for a in b['zig'] if a['action'] in ('walk','jump_in','cheer')),b['zig'][0])
    mode='停住' if len(ks)<2 else '跟走' if abs(ks[-1]['x']-ks[0]['x'])>170 else '推近' if ks[-1]['scale']>ks[0]['scale'] else '拉远'
    height=round(500*np.interp(t,[q['t'] for q in cam],[q['scale'] for q in cam]))
    b['frame'].update(camera=mode,movedBy=action['id'] if mode!='停住' else None,zigHeightPx=height)
    focus=[e for e in b['visuals'] if e['change']!='退场']
    if focus:b['leaves']='、'.join(e['what'] for e in focus)+'。'+b['leaves']
    words=' '.join(w['text'] for w in P[n] if t<=w['start']<z)
    if words:b['says']+=' · '+words
    diagram(i,min(E[n],z-.2),b['id'],[e['id'] for e in focus])
(SB/'storyboard.json').write_text(json.dumps(board,ensure_ascii=False,indent=1)+'\n')
print(len(beats),'beats')
sh=H/'spoken';sh.mkdir(exist_ok=True)
for k in ['route','layout']:shutil.copy(D/(k+'.json'),sh)
shutil.copy(H/'aligned.json',sh/'words.json')
