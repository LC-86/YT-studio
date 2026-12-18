"""由 layout 枚举引用，再核对每份出生证、PNG 和官方品牌原件，不能只遍历自报的清单。"""
import ast
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re

import numpy as np
from PIL import Image

from ..stage import STAGE
from .pixels import dashed_boxes, dashed_svg, lights, pixel_dots
from .timeline import brand_exposure

ZONES = json.loads((STAGE/'font-zones.json').read_text())
REGISTRY = {b['brand_id']: b for b in json.loads((STAGE.parent/'brand/registry.json').read_text())['brands']}
WINDOW = re.compile(r'browser|terminal|chrome|macos|window|终端|浏览器|窗口', re.I)
MAKERS = {'html-playwright', 'b5-clip', 'library', 'imagegen', 'official-brand'}
KINDS = {'ui', 'terminal', 'clip', 'brand', 'paper', 'hand'}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check_scripts(scripts, fail):
    for file in sorted(scripts.rglob('*.py')):
        tree = ast.parse(file.read_bytes(), filename=str(file))
        if file.relative_to(scripts).as_posix() in {'clip_redact.py', 'clip_crop.py'} and not any(
                isinstance(n, ast.Attribute) and n.attr in ('text', 'multiline_text', 'putText') for n in ast.walk(tree)):
            continue
        aliases = {}
        names = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                for item in node.names:
                    name = f'{node.module}.{item.name}' if isinstance(node, ast.ImportFrom) else item.name
                    local = item.asname or item.name.split('.')[0]
                    aliases[local] = name if item.asname or isinstance(node, ast.ImportFrom) else local
                    names.append((node.lineno, name))
            elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                names.append((node.lineno, aliases.get(node.value.id, node.value.id) + '.' + node.attr))
        for line, name in names:
            if name.split('.')[0] == 'matplotlib' or name in ('PIL.ImageDraw', 'PIL.ImageFont', 'cv2.rectangle', 'cv2.putText'):
                fail('RL6_PIL_FAKE_UI', f'第 {line} 行：{name}', '用 matkit 制作界面或数据卡；纯裁剪打码移到专用脚本', str(file))
                break


def check_text(el, fail):
    font = el['font']
    family = font['family'] if isinstance(font, dict) else font
    if family == 'caption' or family in ZONES['caption_tape']:
        fail('RL2_CAPTION_IN_BODY', f'{family} 仅用于字幕胶带', '正文使用 marker 或 hand', el.get('id', 'layout.json'))
    elif family not in ('marker', 'hand', *ZONES['demo_title'], *ZONES['demo_note']) or (
            family in ('hand', *ZONES['demo_note']) and isinstance(font, dict) and font.get('weight', ZONES['demo_note_weight']) != ZONES['demo_note_weight']):
        fail('RL2_FONT_ZONE', f'演示层字体不合规：{font}', '正文使用 marker 或 hand 700', el.get('id', 'layout.json'))


def check_dom(audit, asset, maker, fail):
    for zone, nodes in audit['fonts_by_zone'].items():
        allowed = {'demo': ZONES['demo_title'] + ZONES['demo_note'], 'ui': ZONES['ui_chrome']}.get(zone)
        for node in nodes:
            families = node['families']
            if not allowed:
                fail('RL2_UNMARKED_ZONE', f'未分区文字：{families}', '标注 data-zone="ui" 或 "demo"', asset, node.get('bbox'))
            elif not families or any(f not in allowed or (f in ZONES['demo_note'] and node['weight'] != ZONES['demo_note_weight']) for f in families):
                fail('RL2_FONT_ZONE', f'{zone} 实际字体 {families}，字重 {node.get("weight")}', '核对字体白名单、字重和缺字回退', asset, node.get('bbox'))
    boxes = audit['empty_dashed_boxes']
    if boxes and maker != 'b5-clip':
        fail('RL3_DASHED_EMPTY_SLOT', 'DOM 含空虚线框', '移除预留框', asset, boxes[0] if isinstance(boxes, list) else None)


def official(brand, actual, image):
    if not brand:
        return False
    if actual == brand['sha256']:
        return True
    if image is None or 'scaled' not in brand['allowed_variants'] or not os.environ.get('RAYCHUI_MEDIA_ROOT'):
        return False
    original = Path(os.environ['RAYCHUI_MEDIA_ROOT']) / brand['media_path']
    if not original.is_file() or digest(original) != brand['sha256']:
        return False
    with Image.open(original) as ref:
        if abs((image.width / image.height) / (ref.width / ref.height) - 1) > .03 or image.size == ref.size:
            return False
        def mask(im):
            return np.asarray(im.convert('RGBA').getchannel('A').resize((256, 256))) >= 128
        a, b = mask(image), mask(ref)
        return 0 < b.mean() < .99 and (a & b).sum() >= .9 * (a | b).sum()


def check_brand(ep, asset, image, info, uses, layers, fail, *, embedded=False, native=None):
    brand = REGISTRY.get(info.get('brand_id'))
    if not embedded and not info.get('brand_id'):
        brand = next((b for b in REGISTRY.values() if b['sha256'] == info['sha256']), None)
    box = info.get('bbox') if embedded else None
    if not official(brand, info['sha256'], None if embedded else image):
        fail('RL7_UNVERIFIED_BRAND', f'{info.get("brand_id")} 不是登记的官方图标（禁止字母占位和手绘贴纸）',
             '换用 registry.json 中的官方原件', asset, box)
        return
    inset = (0, 0, 1, 1)
    if embedded:
        x, y, w, h = info['bbox']
        inset = x/native[0], y/native[1], w/native[0], h/native[1]
    if info.get('opacity', 1) < .5 or info.get('visible_fraction', 1) < .5:
        fail('RL7_BRAND_TOO_SMALL', '品牌标低透明度或被遮挡过半', '提高不透明度并移开遮挡', asset, box)
        return
    for use in uses:
        size, _, t = brand_exposure(ep, use, asset, native, inset, layers)
        if size < brand['min_screen_height_px']:
            fail('RL7_BRAND_TOO_SMALL', f'可辨认屏高仅 {size:.1f}px（折算到 1080p，遮挡或低透明度计 0）',
                 '无遮挡展示官方标志，屏高至少 56px', asset, box, t)


def load_records(path):
    doc = json.loads(path.read_text())
    if doc.get('schema') != 'raychui.assets.provenance.v1':
        raise ValueError(f'{path} 出生证 schema 不匹配')
    records = {}
    for row in doc['assets']:
        name = row['asset_path']
        if name in records or not name or Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError(f'出生证路径重复或越界：{name}')
        records[name] = row
    return records


def check_window(image, name, audit, native, fail):
    # 先剔除透明画布和半透明投影。ROI 相对于窗口，不是相对于素材留白。
    chrome = image
    if 'A' in image.getbands():
        alpha = image.getchannel('A')
        bounds = alpha.point(lambda a: 255 if a >= 128 else 0).getbbox()
        if bounds and alpha.crop(bounds).resize((1, 1)).getpixel((0, 0)) >= 128:
            chrome = image.crop(bounds)
    samples = [('PNG', pixel_dots(chrome), chrome.size)]
    if audit:
        samples.append(('DOM', audit['window_dots'], native))
    for layer, dots, size in samples:
        code = lights(dots, *size)
        if code:
            fail(code, f'{layer} 左上角三灯不合规：{dots[:4]}', '标题栏左上横排红、黄、绿圆灯', name,
                 [0, 0, size[0]*.28, size[1]*.2])


def check_assets(ep, args, layers, fail):
    root = (args.assets or ep.data_dir/'assets').resolve()
    manifest = args.provenance or next((d/'assets.provenance.json' for d in (root, ep.data_dir) if (d/'assets.provenance.json').is_file()), None)
    records = load_records(manifest) if manifest and not args.legacy else {}
    refs = defaultdict(list)
    for layer in layers:
        for src in layer.sources():
            if not src.startswith('@paper/'):
                refs[src].append(layer)
    # 内置素材有独立的受信任 SHA 清单，不要求为素材库的老序列重制 HTML。
    library = {}
    for line in (STAGE/'media.sha256').read_text().splitlines():
        if '  reference/' in line and '/assets/' in line:
            library[line.split('/assets/', 1)[1]] = line.split()[0]
    checked = 0
    for name in sorted(refs.keys() | records.keys()):
        file = root/name
        # 素材根内部允许制作脚本挂接的大文件库软链接；引用本身仍须是无 .. 的相对路径。
        if Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError(f'越界素材：{name}')
        row = records.get(name, {})
        kind, maker = row.get('kind'), row.get('maker')
        window = kind in ('ui', 'terminal', 'clip') or WINDOW.search(file.stem)
        svg = file.suffix.lower() == '.svg'
        if args.legacy and not (window or svg):
            continue
        exists = file.is_file()
        actual = digest(file) if exists else None
        if not row and name in library and not window:
            if actual == library[name] or (not args.assets and not manifest and not exists and ep.data_dir.parent == STAGE/'fixtures'):
                continue
        audit = row.get('dom_audit')
        if not args.legacy:
            valid = exists and actual == row.get('sha256') and maker in MAKERS and kind in KINDS
            if maker == 'html-playwright':
                valid &= bool(re.fullmatch('[0-9a-f]{64}', row.get('html_sha256') or '') and isinstance(audit, dict)
                              and {'fonts_by_zone', 'window_dots', 'brand_imgs', 'empty_dashed_boxes'} <= audit.keys())
            if not valid:
                fail('RL6_UNPROVENANCED_ASSET', '缺出生证、原文件或 DOM 审计，或 SHA-256 / maker / kind 不符', '用受信工具重做并同步出生证', name)
                if not exists or maker == 'html-playwright' or not (window or kind == 'brand'):
                    continue
                audit = None
        elif not exists:
            if args.assets:
                raise FileNotFoundError(file)
            continue
        checked += 1
        if audit:
            check_dom(audit, name, maker, fail)
        if svg:
            if kind == 'brand' or maker == 'official-brand':
                fail('RL7_UNVERIFIED_BRAND', '注册表中没有对应的官方 SVG', '换用 registry.json 中的官方原件', name)
            if window:
                fail('RL1_MISSING_DOTS', '没有可核验三灯的窗口 PNG', '用 matkit 截图并审计三灯', name)
            if maker != 'b5-clip':
                for bbox in dashed_svg(file):
                    fail('RL3_DASHED_EMPTY_SLOT', '静态 SVG 含闭合空虚线框', '移除预留框', name, bbox)
            continue
        with Image.open(file) as image:
            native = row.get('width', image.width), row.get('height', image.height)
            if window:
                check_window(image, name, audit, native, fail)
            if maker != 'b5-clip' and not audit and not args.legacy:
                for bbox in dashed_boxes(image):
                    fail('RL3_DASHED_EMPTY_SLOT', '静态图含闭合空虚线框', '移除预留框', name, bbox)
            if kind == 'brand' or maker == 'official-brand':
                check_brand(ep, name, image, {**row, 'sha256': actual}, refs[name], layers, fail, native=native)
            for brand in (audit or {}).get('brand_imgs', []):
                check_brand(ep, name, image, brand, refs[name], layers, fail, embedded=True, native=native)
    return {'assets': checked, 'manifest': bool(manifest and not args.legacy), 'references': len(refs)}
