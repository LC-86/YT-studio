"""独立无头实测：本地 Playwright、频道字体 → 两帧 PNG → CDP 出生证 → 红线 CLI。"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile

from html_kit import flush, job, work_root

CHECKS = Path(__file__).resolve().parents[1] / 'checks'
FIX = CHECKS / 'fixtures/redlines'


def smoke(data):
    assets = data / 'assets'
    mark = FIX / 'github.png'
    job('panel', 480, 300, f'''
      <div style="display:flex;gap:6px;padding:10px">
        <i style="background:#ff5f56"></i><i style="background:#ffbd2e"></i><i style="background:#27c93f"></i>
      </div>
      <div data-zone="ui" class="ui">System <span class="mono">$ ready</span></div>
      <div data-zone="demo" class="kalam">Notes</div>
      <img data-brand="github" src="{mark.as_uri()}" width="80" height="80">
      <div id="slot"></div>
    ''', assets, 'i{width:12px;height:12px;border-radius:50%}', frames=2, script='''
      window.setU = u => {
        if (!u) return;
        document.querySelector('.mono').textContent = 'English 中文';
        document.querySelector('#slot').innerHTML = '<div style="outline:dashed;height:64px"></div>unmarked';
      };
    ''')
    assert flush() == 1
    rows = json.loads((assets/'assets.provenance.json').read_text())['assets']
    assert len(rows) == 2
    route = json.loads((FIX/'RL5.json').read_text())
    route['duration'] = 2
    (data/'route.json').write_text(json.dumps(route))
    (data/'words.json').write_text('{"sentences":[]}')
    for i, row in enumerate(rows):
        assert row['asset_path'] == f'panel/f-{i:03d}.png'
        assert row['sha256'] == sha256((assets/row['asset_path']).read_bytes()).hexdigest()
        audit = row['dom_audit']
        assert audit['brand_imgs'][0]['sha256'] == sha256(mark.read_bytes()).hexdigest()
        assert audit['fonts_by_zone']['demo'][0]['families'] == ['Kalam']
        assert len(audit['fonts_by_zone']['ui']) == 2
        assert bool(audit['fonts_by_zone']['unmarked']) == bool(i)
        assert bool(audit['empty_dashed_boxes']) == bool(i)
        assert len(audit['window_dots']) == 3
        if i:
            assert len(audit['fonts_by_zone']['ui'][1]['families']) >= 2, audit
        print(row['asset_path'], audit['fonts_by_zone']['ui'][1]['families'])
    layout = dict(stations=[dict(id='A', region=dict(x=0,y=0,width=1280,height=720), elements=[
        dict(type='frames', x=400, y=210, width=480, height=300, count=2, src='panel/f-%03d.png')])])
    (data/'layout.json').write_text(json.dumps(layout))
    r = subprocess.run([CHECKS/'check', 'redlines', '--data', data], capture_output=True, text=True)
    assert r.returncode == 1, r.stderr + r.stdout
    errors = [e for rule in json.loads(r.stdout)['rules'] for e in rule['evidence']]
    assert all(e['asset'] == 'panel/f-001.png' for e in errors), errors
    assert {e['code'] for e in errors} == {'RL2_FONT_ZONE', 'RL2_UNMARKED_ZONE', 'RL3_DASHED_EMPTY_SLOT'}, errors
    print('通过：首帧干净，第二帧准确拦截回退字体、未分区文字、空虚线框')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(dir=work_root(), prefix='matkit-smoke-') as tmp:
        smoke(Path(tmp))
