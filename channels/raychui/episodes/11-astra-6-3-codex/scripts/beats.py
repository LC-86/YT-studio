"""用同步的 41 段声音、原画关键帧和动作轨写逐拍执行谱与分层草图。"""
import sys,bisect,html
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from film import *
import numpy as np
sys.path.insert(0,str(EP.parents[3]/'tools/storyboard'))
from verify import layout_events,visible,value
SB=EP/'storyboard';sk=SB/'sheets';sk.mkdir(exist_ok=True)
layout=read(D/'layout.json');route=read(D/'route.json')
labels=read(H/'labels.json')
topics='同一条原帖的两个景别|6.2 舆情和 Codex 悬念|跳过检查的客服|简略回复和社区反应|能否一起工作|64 和 64.8 的成本差|真实环境任务|每次解题花费|Theo 同一批问题|减少全量重跑|单价与任务总价|三维实验|重建浴场的两条要求|Blender 建模|剖开纽约街区|首版静态|订阅角标|巴黎地铁线路和录音|干净得不真实|三行提示|自动接路和切视角|拒绝生图|代码里的小镇与鲸鱼|音视频理解|进球复盘与配乐|风暴中不倒的灯|赛车用时用量|轮胎和驾照|限时任务|数学题成绩与用时|用量警告|从轨道到雨夜商铺|导演给的标准|代码逐帧自查与局限|日常协作|更容易指导|做完才交差|遇阻再试|解释得清楚|回岗三项复查|试一件日常工作'.split('|')
units=[(1,11,'回岗成本','能否一起工作，要看完成同一件任务的时间和成本。','从开发者的反应到解题发票，再核对真实项目。'),
       (12,23,'有规则的三维场景','模型可以移动，场景也能对操作作出反应。','从建筑和交通到模型铁路与代码生成的小镇。'),
       (24,34,'回放、计时与逐帧复核','长任务要考虑预算和验收。','音视频、赛车、限时运行与太空俯冲逐项拆解。'),
       (35,41,'回岗清单','拿自己的日常任务验收。','逐项复查旧毛病，拉远到全景。')]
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
board=dict(version=1,episode=EP.name,window={'from':0,'to':OUTRO,'paras':numbered(1,41)},canvas=dict(note='25站，工位沿桌面向内排列。概念草图用金色标当拍重点。全景在正文末尾，随后固定结束语由底座追加。'),units=[])
beats=[];times=[]
for a,b,title,take,logic in units:
    group=[];board['units'].append(dict(id=f'U{a}',title=title,takeaway=take,logic=logic,paras=numbered(a,b),beats=group))
    for n in range(a,b+1):
        start=S[n] if n!=1 else 0;stop=S.get(n+1,OUTRO)
        count=round((stop-start)/4.8)
        for j in range(count):
            t=start+(stop-start)*j/count
            i=bisect.bisect_right(starts,n)-1;row=[titles[i],topics[n-1],take]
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
    heavy=key in ('clack','tap','tick')
    b['sfx'].append(dict(at=at,kind=key,tier='重音' if heavy else '轻声',src=s['src'],relDb={'air':-23,'leaf':-22,'turn':-22,'fold':-22,'clack':-16,'tick':-16,'tap':-16}.get(key,-21)))
bundles=read(H/'bundles.json')
events=sorted(layout_events(layout,set(bundles))[0],key=lambda a:a.time)
seen={}
for e in events:
    if not 0<=e.time<OUTRO:continue
    owner_id=e.name
    if seen.get((owner_id,e.kind),-10)>=e.time:continue
    elem=elements[e.name];how,dur=mode(elem,e.kind,e.time)
    if owner_id in bundles or owner_id in ('pen-cord','pen-progress'):
        timespan=[q.time for q in events if q.name==owner_id and q.kind==e.kind and 0<=q.time-e.time<=4.7]
        dur=round(max(dur,max(timespan)-e.time+.72),3)
    seen[owner_id,e.kind]=e.time+dur+.3
    b,at=owner(e.time);name=label(elem)
    if elem['type']=='path':name=b['says']+'的笔迹'
    trigger=min(b['zig'],key=lambda z:abs(float(z['at'].split('^')[1] or 0)+S[int(b['para'][1:])]-e.time))
    b['visuals'].append(dict(id=owner_id,what=name,change=e.kind,how=how,at=at,dur=dur,trigger=trigger['id'],asset=('现有：' if name.startswith('x-') else '新做：')+name,note=b['viewer']))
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
