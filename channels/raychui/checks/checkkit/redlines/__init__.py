"""check redlines：七条红线合并成一个可供上游直接消费的失败报告。"""
from pathlib import Path


def arguments(parser):
    parser.add_argument('--data', required=True, type=Path, help='本期三份数据所在目录')
    parser.add_argument('--assets', type=Path, help='素材根，默认 <data>/assets')
    parser.add_argument('--episode', type=Path, help='含 scripts/ 的期目录，默认从数据目录向上找')
    parser.add_argument('--provenance', type=Path, help='默认读素材根或数据目录的 assets.provenance.json')
    parser.add_argument('--video', '--frame', type=Path, help='成片或第 0 帧 PNG')
    parser.add_argument('--legacy', action='store_true', help='历史成片只查数据和像素，不要求制作脚本和出生证')
    parser.add_argument('--json', '--report', type=Path, help='另写 JSON 文件，默认只输出到 stdout')


def inspect(args):
    from PIL import Image
    from ..baseline import frame0, opening_hero
    from ..episode import Episode
    from ..stage import validated_layout
    from .assets import check_assets, check_scripts, check_text
    from .pixels import cool_boxes, dashed_boxes
    from .timeline import placements, zig_stops

    rules = {f'RL{i}': dict(rule_id=f'RL{i}', passed=True, layer=layer, evidence=[]) for i, layer in enumerate(
        ('dom+pixel', 'data+dom', 'data+dom+pixel', 'data+pixel', 'data', 'ast+provenance', 'registry+screen'), 1)}

    def fail(code, detail, fix, asset=None, bbox=None, t=None):
        rule = rules[code.split('_')[0]]
        rule['passed'] = False
        rule['evidence'].append(dict(code=code, t=t, asset=asset, bbox=bbox, detail=detail, fix_hint=fix))

    data = args.data.resolve()
    ep = Episode.load(data)
    if any(p.el['type'] == 'part' for p in placements(ep.layout)):
        ep.layout = validated_layout(data)
    if ep.n_frames < 1 or min(ep.frame_w, ep.frame_h) <= 0 or any(k['scale'] <= 0 for k in ep.route['camera']['keys']):
        raise ValueError('时长、画幅和镜头缩放须为正')
    layers = list(placements(ep.layout))
    for item in layers:
        el = item.el
        if el['type'] == 'placeholder':
            fail('RL3_PLACEHOLDER', '正片含预演占位元素', '替换为实际内容', el.get('id', el.get('label')))
        if el['type'] == 'text':
            check_text(el, fail)
    hero = opening_hero(ep)
    if hero:
        code, box, detail = hero
        fail(code, detail, '让首帧主角宽 ≥17.7%、中心距 ≤0.5、面积 ≥ 次大块的 1.5 倍', 'layout.json', box, 0)
    stops, pinned = zig_stops(ep)
    rules['RL5']['stations'] = stops
    if pinned:
        fail('RL5_ZIG_PINNED_RIGHT', f"{pinned['station']} 停留 {pinned['duration']:.2f}s，中位 u_x={pinned['u_x']:.3f}，详见 stations",
             '穿插左、中站位，避免长时间停在屏宽 78% 以右', 'route.json', t=pinned['t'])
    if not args.legacy:
        episode = args.episode or next((p for p in (data, *data.parents[:2]) if (p/'scripts').is_dir()), data)
        check_scripts(episode/'scripts', fail)
    coverage = check_assets(ep, args, layers, fail)
    if args.video:
        image = Image.fromarray(frame0(args.video))
        for bbox in cool_boxes(image):
            fail('RL4_COOL_EMPTY_BOX', '首帧大块冷色区域内墨迹不足 6%', '改用纸色或先放有内容的主图', str(args.video), bbox, 0)
        for bbox in dashed_boxes(image):
            fail('RL3_DASHED_EMPTY_SLOT', '首帧发现闭合空虚线框', '移除预留框', str(args.video), bbox, 0)
    return dict(schema='raychui.redlines.v1', passed=all(r['passed'] for r in rules.values()), legacy=args.legacy,
                coverage={**coverage, 'frame0': bool(args.video)}, rules=list(rules.values()))


def run(args, parser):
    import json
    import subprocess
    from xml.etree.ElementTree import ParseError
    try:
        result = inspect(args)
        text = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
        if args.json:
            args.json.write_text(text + '\n', encoding='utf-8')
        print(text)
        return int(not result['passed'])
    except subprocess.CalledProcessError as err:
        parser.error(f'取首帧失败：{err.stderr.decode(errors="replace").strip()}')
    except (ValueError, KeyError, IndexError, AttributeError, TypeError, ArithmeticError, OSError, SyntaxError, ParseError) as err:
        parser.error(f'红线检查输入有误：{err}')
