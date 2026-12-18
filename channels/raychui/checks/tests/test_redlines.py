"""从 CLI 验证：每组故障只能打红自己的规则，防止用无效输入冒充红灯。"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

from tests.support import V11_DATA
from tests.test_cli import check

FIX = Path(__file__).resolve().parents[1] / 'fixtures/redlines'


def fixture(name):
    return json.loads((FIX / f'{name}.json').read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Redlines(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name) / 'data'
        self.assets = self.data / 'assets'
        self.assets.mkdir(parents=True)
        self.card = self.assets/'card.png'
        Image.new('RGB', (400, 300), 'white').save(self.card)
        self.route = fixture('RL5')
        self.route['zig']['path'][-1]['x'] = 3200
        self.items = [dict(type='image', src='card.png', x=440, y=210, width=400, height=300)]
        self.audit = dict(window_dots=[], fonts_by_zone={}, empty_dashed_boxes=[], brand_imgs=[])
        self.record = dict(kind='paper', maker='html-playwright', html_sha256='1'*64,
                           width=400, height=300, dom_audit=self.audit)

    def verify(self, expected=None, *args, manifest=True):
        stations = [dict(id=str(i), region=dict(x=i*1280, y=0, width=1280, height=720), elements=self.items if not i else [])
                    for i in range(3)]
        for file, doc in [('layout', dict(stations=stations)), ('route', self.route), ('words', dict(sentences=[]))]:
            (self.data/f'{file}.json').write_text(json.dumps(doc))
        provenance = self.assets/'assets.provenance.json'
        if manifest:
            row = dict(asset_path=self.card.name, sha256=sha(self.card)) | self.record
            provenance.write_text(json.dumps(dict(schema='raychui.assets.provenance.v1', assets=[row])))
        else:
            provenance.unlink(missing_ok=True)
        result = check('redlines', '--data', str(self.data), *map(str, args))
        self.assertEqual(result.returncode, int(bool(expected)), result.stderr + result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual(report['schema'], 'raychui.redlines.v1')
        self.assertEqual(report['passed'], not expected)
        self.assertEqual(len(report['rules']), 7)
        failed = [r for r in report['rules'] if not r['passed']]
        self.assertEqual([r['rule_id'] for r in failed], [expected[:3]] if expected else [])
        if expected:
            errors = failed[0]['evidence']
            self.assertEqual({e['code'] for e in errors}, {expected})
            self.assertTrue(all({'t', 'asset', 'bbox', 'detail', 'fix_hint'} <= e.keys() for e in errors))
        return report

    def window(self, pixels, dom):
        image = Image.new('RGBA', (400, 300), 'white')
        for n, color in enumerate(pixels):
            x = 10 + 20*n
            ImageDraw.Draw(image).ellipse((x, 8, x+12, 20), fill=tuple(color))
        image.save(self.card)
        self.record['kind'] = 'terminal'
        self.audit['window_dots'] = [dict(bbox=[10+20*i, 8, 12, 12], rgb=c) for i, c in enumerate(dom)]

    def test_window_dom_and_png_independently(self):
        cases = fixture('RL1')
        good = cases.pop('good')
        self.window(good, good)
        self.verify()
        for code, dots in cases.items():
            with self.subTest(code=code):
                self.window(dots, good)
                self.verify(code)
                self.window(good, dots)
                self.verify(code)

    def test_font_zones_and_actual_fallbacks(self):
        for fonts in fixture('RL2'):
            with self.subTest(fonts=fonts):
                self.audit['fonts_by_zone'] = fonts
                self.verify('RL2_UNMARKED_ZONE' if 'unmarked' in fonts else 'RL2_FONT_ZONE')
        self.audit['fonts_by_zone'] = {'ui': [dict(families=['Menlo'], weight=400)], 'demo': [dict(families=['Kalam'], weight=700)]}
        self.verify()
        self.items.append(dict(type='text', text='body', font={'family':'caption', 'size':25}))
        self.verify('RL2_CAPTION_IN_BODY')

    def test_placeholder_and_empty_dashes(self):
        self.items.append(dict(type='placeholder', label='TODO', width=100, height=65))
        self.verify('RL3_PLACEHOLDER')
        self.items.pop()
        self.audit['empty_dashed_boxes'] = [[5, 5, 130, 65]]
        self.verify('RL3_DASHED_EMPTY_SLOT')
        good = fixture('RL1')['good']
        self.window(good, good)
        self.record.update(kind='clip', maker='b5-clip')
        self.verify()

    def test_svg_table_and_arrow(self):
        self.card = self.assets/'slot.svg'
        self.items[0]['src'] = self.card.name
        self.record = dict(kind='paper', maker='library')
        shutil.copy(FIX/'RL3.svg', self.card)
        self.verify('RL3_DASHED_EMPTY_SLOT')
        shutil.copy(FIX/'clean.svg', self.card)
        self.verify()

    def test_first_frame_closed_dashes_not_solid_or_open(self):
        image = Image.new('RGB', (400, 300), 'white')
        draw = ImageDraw.Draw(image)
        frame = self.data/'frame.png'
        for x in range(60, 261, 16):
            for y in (50, 250):
                draw.line((x,y,x+8,y), fill='black', width=3)
        image.save(frame)
        self.verify(None, '--frame', frame)
        for y in range(50, 251, 16):
            for x in (60, 260):
                draw.line((x,y,x,y+8), fill='black', width=3)
        image.save(frame)
        self.verify('RL3_DASHED_EMPTY_SLOT', '--video', frame)
        draw.text((120, 100), 'Content', fill='black')
        image.save(frame)
        self.verify(None, '--frame', frame)

    def test_hero_area_and_position(self):
        self.items = fixture('RL4')
        self.verify('RL4_TWIN_HERO')
        self.items.pop()
        self.items[0]['x'] = 0
        self.verify('RL4_NO_HERO')
        self.items[0].update(x=505, width=150)
        self.verify('RL4_NO_HERO')

    def test_cool_empty_region(self):
        frame = self.data/'frame.png'
        image = Image.new('RGB', (640, 360), 'white')
        draw = ImageDraw.Draw(image)
        draw.rectangle((150, 70, 490, 290), fill='#aaccee')
        image.save(frame)
        self.verify('RL4_COOL_EMPTY_BOX', '--video', frame)
        draw.rectangle((180, 100, 430, 150), fill='black')
        image.save(frame)
        self.verify(None, '--video', frame)

    def test_zig_stops_and_outro(self):
        self.route = fixture('RL5')
        report = self.verify('RL5_ZIG_PINNED_RIGHT')
        self.assertEqual([round(s['u_x'], 2) for s in report['rules'][4]['stations']], [.5, .82, .82])
        self.route['front'] = dict(actions=[dict(start=6)])
        self.verify()
        del self.route['front']
        self.route['duration'] = 15
        self.route['zig']['path'][2]['x'] = 1920
        self.route['zig']['path'][3]['x'] = 1920
        self.verify('RL5_ZIG_PINNED_RIGHT')

    def test_ast_and_redaction(self):
        scripts = self.data.parent/'scripts'
        scripts.mkdir()
        (scripts/'clip_redact.py').write_text('from PIL import ImageDraw\n')
        self.verify()
        nested = scripts/'cards'
        nested.mkdir()
        file = nested/'make.py'
        shutil.copy(FIX/'RL6.py', file)
        self.verify('RL6_PIL_FAKE_UI')
        file.write_text('import cv2 as cv\ncv.rectangle(frame, xy, wh, colour)')
        self.verify('RL6_PIL_FAKE_UI')

    def test_closed_provenance_and_legacy(self):
        self.verify('RL6_UNPROVENANCED_ASSET', manifest=False)
        self.verify(None, '--legacy', manifest=False)
        self.record['maker'] = 'PIL'
        self.verify('RL6_UNPROVENANCED_ASSET')
        self.record.update(maker='library', sha256='0'*64)
        self.verify('RL6_UNPROVENANCED_ASSET')

    def test_official_mark_and_letter_imitation(self):
        logo = fixture('RL7')
        self.record = dict(brand_id=logo['brand_id'], kind='brand', maker='official-brand')
        image = Image.new('RGBA', (100, 100))
        draw = ImageDraw.Draw(image)
        draw.ellipse(logo['circle'], fill=logo['fill'])
        draw.text((35, 30), logo['letter'], fill='white', font_size=36)
        image.save(self.card)
        self.verify('RL7_UNVERIFIED_BRAND')
        shutil.copy(FIX/'github.png', self.card)
        self.verify()
        self.items[0]['opacity'] = .2
        self.verify('RL7_BRAND_TOO_SMALL')
        self.items[0]['opacity'] = 1
        self.items.append(dict(type='group', background='ink', x=440, y=210, width=400, height=300))
        self.verify('RL7_BRAND_TOO_SMALL')

    def test_scaled_mark_requires_verified_reference_and_silhouette(self):
        from checkkit.redlines.assets import REGISTRY
        self.record = dict(brand_id='github', kind='brand', maker='official-brand')
        original = self.data / REGISTRY['github']['media_path']
        original.parent.mkdir(parents=True)
        shutil.copy(FIX/'github.png', original)
        with Image.open(original) as image:
            image.resize((128, 128)).save(self.card)
        with patch.dict(os.environ, RAYCHUI_MEDIA_ROOT=str(self.data)):
            self.verify()
            original.write_bytes(b'bad source')
            self.verify('RL7_UNVERIFIED_BRAND')

    def test_embedded_brand_scaled_to_screen(self):
        logo = dict(brand_id='github', bbox=[10, 10, 40, 40], sha256=sha(FIX/'github.png'))
        self.audit['brand_imgs'] = [logo]
        self.verify()
        logo['bbox'] = [10, 10, 32, 32]
        self.verify('RL7_BRAND_TOO_SMALL')
        logo['sha256'] = '1'*64
        self.verify('RL7_UNVERIFIED_BRAND')

    def test_v11_and_bad_input(self):
        result = check('redlines', '--data', str(V11_DATA))
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(check('redlines', '--data', str(self.data)).returncode, 2)
