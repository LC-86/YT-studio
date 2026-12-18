import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading


import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import clipping

TERMINAL = dict(clip_id='CL01', source_id='ILLUSTRATION', kind='terminal_illustration',
                text='$ echo hello', claims={'C01':'hello'})
POST = dict(clip_id='CL03', source_id='S03', kind='x_post', url='https://x.com/a/status/123')


@pytest.fixture
def tmp_path():
    """Keep clipping artifacts on the same data drive as production PNGs."""
    if not os.path.ismount('/Volumes/MySSD'):
        pytest.fail('MySSD is not mounted')
    root = clipping.RUNTIME / 'tmp'
    root.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='b5-', dir=root))
    try:
        yield directory
    finally:
        shutil.rmtree(directory)


def processes():
    # Playwright puts its --user-data-dir under the per-run TMPDIR. Other
    # worktrees can launch their own browsers during this test.
    pattern = r'(chrome[-_]headless[-_]shell|playwright.*chromium).*' + re.escape(str(clipping.RUNTIME)) + '/'
    result = subprocess.run(['pgrep', '-f', pattern], text=True, capture_output=True)
    assert result.returncode in (0, 1), result.stderr
    return set(result.stdout.splitlines())


ARTICLE = '''<style>
        article{width:360px;height:150px;background:white;position:relative}
        .avatar,.author{display:block;width:36px;height:36px;background:blue}
        p{position:absolute;left:50px;top:80px;margin:0;font:20px/24px monospace}
        #cookie-banner{position:fixed;inset:0;background:red;z-index:99}
        </style><article><div class="avatar" data-clip-public></div>
        <span class="author">Bob</span><p>Exact <b>words</b></p>
        <div id="cookie-banner">Cookies</div></article>'''


@pytest.mark.parametrize('scale',[1,2])
def test_dom(scale,tmp_path,monkeypatch):
    before = processes()
    original = clipping._public

    def offline(spec, directory, **kwargs):
        if spec['kind'] != 'article':
            return original(spec, directory, **kwargs)
        script = '''
        const {capture}=require('./src/clipping/capture.cjs');
        const {chromium}=require('../review-desk/node_modules/playwright');
        const {spec,body}=JSON.parse(require('fs').readFileSync(0,'utf8'));
        (async()=>{
          const browser=await chromium.launch({headless:true,args:['--use-mock-keychain']});
          try {
            const page=await browser.newPage({deviceScaleFactor:spec.scale});
            await page.route('**/*',r=>r.fulfill({contentType:'text/html',body}));
            console.log(JSON.stringify(await capture(page,spec)));
          } finally {await browser.close()}
        })()
        '''
        return json.loads(subprocess.check_output(['node','-e',script],cwd=ROOT,
            input=json.dumps(dict(spec=spec,body=ARTICLE)),text=True,
            env=dict(os.environ,TMPDIR=str(directory),
                     PLAYWRIGHT_BROWSERS_PATH='/Volumes/MySSD/80-Runtime/dev-cache/playwright')))

    monkeypatch.setattr(clipping, '_public', offline)
    article = dict(clip_id='CL02',source_id='S02',kind='article',selector='article',
                   claims={'C02':'Exact words'},url='https://example.invalid/')
    manifest = clipping.generate(tmp_path,[TERMINAL,article],scale=scale,previews=True)
    assert not processes()-before
    assert not manifest['allow_logged_in_ego_fallback']
    terminal,clip = manifest['clips']
    assert terminal['illustration_labeled'] and not clip['illustration_labeled']
    assert clip['privacy_masked'] and len(clip['masked_regions']) == 2
    for entry,name in [(terminal,'terminal-CL01.png'),(clip,'browser-CL02.png')]:
        assert Path(entry['png_path']) == tmp_path/name
        with Image.open(tmp_path/name) as im:
            assert im.size == (entry['width'],entry['height'])
            assert [im.getpixel((x*scale,21*scale)) for x in (20,40,60)] == [
                (255,95,86),(255,189,46),(39,201,63)]
    with Image.open(clip['png_path']) as im:
        assert im.getpixel((30*scale,70*scale)) == (137,150,165)
        assert im.getpixel((250*scale,70*scale)) == (255,255,255)
        box = clip['highlight_boxes'][0]
        assert box['x'] == 70*scale and abs(box['y']-142*scale) <= 4*scale
        assert im.crop((box['x'],box['y'],box['x']+box['w'],box['y']+box['h'])).getextrema()[0][0] < 50
    assert (tmp_path/'preview-browser-CL02.png').exists()


def test_invalid_name(tmp_path):
    with pytest.raises(clipping.ClipError,match='NAMING'):
        clipping.generate(tmp_path,[dict(TERMINAL,clip_id='../CL01')])


def test_disabled(tmp_path,monkeypatch):
    def blocked(*args, **kwargs):
        raise clipping.ClipError(clipping.BLOCKED)
    monkeypatch.setattr(clipping,'_public',blocked)
    for options in [{},{'allow_logged_in_ego_fallback':True}]:
        if options:
            monkeypatch.setenv('CI','true')
        with pytest.raises(clipping.ClipError,match=clipping.BLOCKED) as exc:
            clipping.generate(tmp_path,[POST],ego_adapter=lambda _:pytest.fail(),**options)
        assert exc.value.exit_code == 12


def test_syndication(tmp_path):
    # Replace only the public HTTP response. Exercise actual rendering and Range in Chromium.
    before = processes()
    script = """
    const {capture} = require('./src/clipping/capture.cjs');
    const {chromium} = require('../review-desk/node_modules/playwright');
    (async()=>{
      const browser = await chromium.launch({headless:true,args:['--use-mock-keychain']});
      try {
        const page = await browser.newPage();
        const output=[];
        for (const post of [{status:403},{text:''},{tombstone:true},{note_tweet:{}},
          {quoted_tweet:{text:'short',note_tweet:{}}},{photos:[{url:'data:image/png,bad'}]},
          {thread_depth:2},{},{text:'needle',note_tweet:{},user:{screen_name:'guest'}}]) {
          Object.defineProperty(page,'request',{configurable:true,value:{get:async()=>({
            status:()=>post.status||200,json:async()=>({text:'short',...post})})}});
          try {
            const result=await capture(page,{kind:'x_post',url:'https://x.com/a/status/123',
                claims:{C01:'needle'},thread_depth:post.thread_depth});
            output.push(result.masks.length>0);
          } catch(e){output.push(e.message)}
        }
        console.log(JSON.stringify(output));
      } finally {await browser.close()}
    })()
    """
    result = subprocess.check_output(['node','-e',script],cwd=ROOT,text=True,
        env=dict(os.environ,TMPDIR=str(tmp_path),
                 PLAYWRIGHT_BROWSERS_PATH='/Volumes/MySSD/80-Runtime/dev-cache/playwright'))
    assert json.loads(result) == [clipping.BLOCKED]*7+['E_CLIP_BOX_NOT_FOUND',True]
    assert not processes()-before


def test_adapter_gate_and_cleanup(monkeypatch,tmp_path):
    # A fake context only. No browser or logged-in profile is involved.
    from contextlib import contextmanager
    events = []
    monkeypatch.delenv('CI',raising=False)

    @contextmanager
    def adapter(spec):
        events.append('open')
        try:
            raise RuntimeError('capture failed')
            yield
        finally:
            events.append('close')

    def fake(spec,directory, **kwargs):
        raise clipping.ClipError(spec['error'])

    monkeypatch.setattr(clipping,'_public',fake)
    for kind,error in [('article',clipping.BLOCKED),('x_post','E_CLIP_BOX_NOT_FOUND')]:
        with pytest.raises(clipping.ClipError):
            clipping.generate(tmp_path,[dict(POST,kind=kind,error=error)],
                              allow_logged_in_ego_fallback=True,ego_adapter=adapter)
    assert not events
    with pytest.raises(RuntimeError,match='capture failed'):
        clipping.generate(tmp_path,[dict(POST,error=clipping.BLOCKED)],
                          allow_logged_in_ego_fallback=True,ego_adapter=adapter)
    assert events == ['open','close']


def test_cli_exit(tmp_path):
    result = subprocess.run([sys.executable,'-m','src.clipping',str(tmp_path)],cwd=ROOT,
                            input=json.dumps([dict(TERMINAL,claims={'C01':'absent'})]),
                            text=True,capture_output=True)
    assert result.returncode == 12
    assert result.stderr.strip() == 'E_CLIP_BOX_NOT_FOUND'


def test_stop(tmp_path, monkeypatch):
    out = tmp_path/'out'
    switch = tmp_path/'DISABLED'
    switch.touch()
    monkeypatch.setattr(clipping, '_public', lambda *_: pytest.fail('browser started'))
    assert clipping.generate(out, [POST], root=tmp_path) is None
    result = subprocess.run([sys.executable, '-m', 'src.clipping', str(out), '--root', str(tmp_path)],
                            cwd=ROOT, input='', text=True, capture_output=True)
    assert result.returncode == 0 and not result.stdout and not result.stderr
    assert not out.exists()
    switch.unlink()

    def items():
        switch.touch()
        yield POST

    assert clipping.generate(out, items(), root=tmp_path) is None
    switch.unlink()

    class StopBeforeManifest:
        def __iter__(self):
            switch.touch()
            return iter(())

    assert clipping.generate(out, StopBeforeManifest(), root=tmp_path) is None
    assert not (out/'clip_manifest.json').exists()


def test_timeout(tmp_path, monkeypatch):
    import time
    before = processes()
    real = subprocess.Popen
    started = []

    def launch(cmd, **kwargs):
        if cmd[0] == 'node':
            cmd = [sys.executable, '-c', """
import subprocess, sys, time
child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(15)'])
print(child.pid, file=open(sys.argv[1], 'w'))
time.sleep(15)
""", str(tmp_path/'child')]
            proc = real(cmd, **kwargs)
            started.append(proc)
            return proc
        return real(cmd, **kwargs)

    monkeypatch.setattr(subprocess, 'Popen', launch)
    with pytest.raises(clipping.ClipError, match='E_CLIP_TIMEOUT'):
        clipping._public(TERMINAL, tmp_path, timeout=0.5)
    assert started[0].poll() is not None
    pid = int((tmp_path/'child').read_text())
    for _ in range(50):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            break
        time.sleep(.02)
    else:
        pytest.fail('child survived timeout')
    assert not processes()-before


def test_network_policy():
    script = """
    const {allowed} = require('./src/clipping/capture.cjs');
    const urls = ['file:///tmp/x','ftp://example.org','data:text/plain,test','http://localhost.',
      'http://a.local','http://a.internal','http://127.2.3.4','http://[::1]','http://10.1.2.3',
      'http://172.20.1.1','http://192.168.0.1','http://169.254.169.254','http://[fe90::1]',
      'http://[::ffff:127.0.0.1]','http://198.19.1.1','http://198.18.0.1'];
    console.log(JSON.stringify([urls.filter(u=>allowed(u)), allowed('https://example.org'),
      allowed('http://127.0.0.1','127.0.0.1'),allowed('http://127.0.0.2','127.0.0.1')]));
    """
    assert json.loads(subprocess.check_output(['node','-e',script],cwd=ROOT)) == [[],True,False,False]


def test_text_masks(tmp_path):
    script = """
    const {capture}=require('./src/clipping/capture.cjs')
    const {chromium}=require('../review-desk/node_modules/playwright')
    ;(async()=>{const b=await chromium.launch({headless:true,args:['--use-mock-keychain']});try{
      const page=await b.newPage()
      await page.route('**/*',r=>r.fulfill({contentType:'text/html',body:'<article><p>hello</p><span class="author">owner</span><div>RT @guest</div><div class="reply">@reply</div><blockquote>@quote</blockquote><aside>@side</aside></article>'}))
      const results=[]
      for(const selector of ['article','div','div.reply','blockquote','aside'])
        results.push(await capture(page,{url:'https://example.invalid/',selector,claims:{}}))
      results.push(await capture(page,{url:'https://example.invalid/',selector:'article',claims:{},
        public_accounts:['guest'],public_selector:'aside'}))
      console.log(JSON.stringify(results))
    }finally{await b.close()}})()
    """
    results = json.loads(subprocess.check_output(['node','-e',script], cwd=ROOT,
        env=dict(os.environ,TMPDIR=str(tmp_path),
                 PLAYWRIGHT_BROWSERS_PATH='/Volumes/MySSD/80-Runtime/dev-cache/playwright')))
    def frame(data):
        return clipping._frame(dict(POST,scale=1,claims={}),data,tmp_path/'test.png','test')
    for data,count in zip(results,[4,1,1,1,1,2],strict=True):
        clip = frame(data)
        assert clip['privacy_masked']
        masks = [m for m in clip['masked_regions'] if m['reason']=='text_handle']
        assert len(masks) == count
        with Image.open(clip['png_path']) as im:
            for m in masks:
                assert m['w'] > 0 and m['h'] > 0
                assert im.getpixel((m['x'],m['y'])) == (137,150,165)
    for update in [dict(unmasked_suspects=['unknown']),dict(masks=[dict(x=-99,y=0,w=2,h=1)])]:
        clip = frame({**data,**update})
        assert not clip['privacy_masked'] and clip['needs_manual_privacy_review']
        assert clip['unmasked_suspects']


def test_browser_timeout(tmp_path):
    import time
    before = processes()
    with pytest.raises(clipping.ClipError, match='E_CLIP_TIMEOUT'):
        clipping._public(dict(TERMINAL,scale=1,selector='.missing'),tmp_path,timeout=1.5)
    for _ in range(50):
        if not processes()-before:
            break
        time.sleep(.02)
    assert not processes()-before


def test_blocked_browser_requests(tmp_path):
    # The fallback route fulfills every request locally, even if the guard regresses.
    script = """
    const {capture}=require('./src/clipping/capture.cjs')
    const {chromium}=require('../review-desk/node_modules/playwright')
    ;(async()=>{
      const browser=await chromium.launch({headless:true,args:['--use-mock-keychain']})
      try {
        const page=await browser.newPage()
        const seen=[]
        await page.route('**/*',r=>{
          seen.push(r.request().url())
          return r.fulfill({contentType:'text/html',body:'<article>hello<img src="http://169.254.169.254/a"></article>'})
        })
        const errors=[]
        for(const url of ['http://127.0.0.1/','http://example.invalid/']){
          try {await capture(page,{url,selector:'article',claims:{}})}
          catch(e){errors.push(e.message)}
        }
        console.log(JSON.stringify({seen,errors}))
      }finally{await browser.close()}
    })()
    """
    result = subprocess.check_output(['node','-e',script], cwd=ROOT,
        env=dict(os.environ,TMPDIR=str(tmp_path),
                 PLAYWRIGHT_BROWSERS_PATH='/Volumes/MySSD/80-Runtime/dev-cache/playwright'))
    assert json.loads(result) == dict(seen=['http://example.invalid/'],errors=['Invalid URL',clipping.BLOCKED])


def test_stop_during_capture(tmp_path, monkeypatch):
    import time
    real = subprocess.Popen
    started = []
    timer = threading.Timer(.2, (tmp_path/'DISABLED').touch)

    def launch(cmd, **kwargs):
        if cmd[0] != 'node':
            return real(cmd, **kwargs)
        proc = real(['sleep', '2'], **kwargs)
        started.append(proc)
        timer.start()
        return proc

    monkeypatch.setattr(subprocess, 'Popen', launch)
    out = tmp_path/'out'
    start = time.monotonic()
    try:
        assert clipping.generate(out, [POST], root=tmp_path) is None
        elapsed = time.monotonic() - start
        print(f'stop {elapsed:.3f}s, rc={started[0].returncode}')
        assert elapsed < .8 and started[0].returncode != 0
        with pytest.raises(ProcessLookupError):
            os.killpg(started[0].pid, 0)
        assert not list(out.iterdir())
    finally:
        timer.cancel()


def test_privacy(tmp_path, monkeypatch):
    monkeypatch.setattr(clipping, '_public', lambda *a, **kw: {})
    monkeypatch.setattr(clipping, '_frame', lambda *a: dict(privacy_masked=False))
    with pytest.raises(clipping.ClipError, match='E_CLIP_PRIVACY_UNMASKED') as exc:
        clipping.generate(tmp_path, [POST])
    assert exc.value.exit_code == 12
    manifest = clipping.generate(tmp_path, [POST], strict_privacy=False)
    for clip in [{}, dict(privacy_masked=False), dict(privacy_masked=True, needs_manual_privacy_review=True),
                 dict(privacy_masked=True, unmasked_suspects=['guest'])]:
        manifest['clips'] = [dict(privacy_masked=True), clip]
        with pytest.raises(clipping.ClipError, match='E_CLIP_PRIVACY_UNMASKED'):
            clipping.validate_manifest_privacy(manifest)
        clip['manual_privacy_approved'] = True
        path = tmp_path / 'clip_manifest.json'
        path.write_text(json.dumps(manifest))
        with pytest.raises(clipping.ClipError, match='E_CLIP_PRIVACY_UNMASKED') as exc:
            clipping.validate_manifest_privacy(json.loads(path.read_text()))
        assert exc.value.exit_code == 12


def test_no_mock_host(tmp_path, monkeypatch):
    spec = dict(POST, kind='article', url='http://127.0.0.1:12345/', _allow_test_mock_host='127.0.0.1')
    monkeypatch.setattr(clipping, '_public', lambda *a, **kw: pytest.fail('reached capture'))
    with pytest.raises(clipping.ClipError) as exc:
        clipping.generate(tmp_path, [spec])
    assert exc.value.exit_code == 12
    result = subprocess.run([sys.executable, '-m', 'src.clipping', str(tmp_path)], cwd=ROOT,
                            input=json.dumps([spec]), text=True, capture_output=True)
    assert result.returncode == 12 and result.stderr.strip() == str(exc.value)


def test_fake_ip():
    script = """
    const {allowedResolution} = require('./src/clipping/capture.cjs');
    const keys=['HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','STUDIO_B_ALLOW_PROXY_FAKE_IP'];
    for(const key of keys) delete process.env[key];
    const check=(url='https://github.com', ips=['198.18.1.1']) =>
      allowedResolution(url,ips.map(address=>({address})));
    const results=[check()];
    for(const key of keys){
      process.env[key]='1';
      results.push(check(),check('http://198.18.1.1/'),check(undefined,['198.18.1.1','127.0.0.1']),
        check('https://a.internal'),check('https://printer'));
      delete process.env[key];
    }
    console.log(JSON.stringify(results));
    """
    assert json.loads(subprocess.check_output(['node','-e',script],cwd=ROOT)) == [
        False, *([True,False,False,False,False]*4)]


def test_privacy_approval(tmp_path):
    png = tmp_path / 'CL01.png'
    Image.new('RGB', (2, 2)).save(png)
    data = png.read_bytes()
    clip = dict(clip_id='CL01', png_path=str(png), privacy_masked=False)
    manifest = dict(episode_slug='episode', clips=[clip])
    record = dict(episode_slug='episode', clip_id='CL01', revision=2, reviewer='Leo',
                  approved_at='2026-12-14T09:00:00+08:00', png_sha256=hashlib.sha256(data).hexdigest())

    def reject(candidate, revision=2):
        with pytest.raises(clipping.ClipError, match='^E_CLIP_PRIVACY_UNMASKED$') as exc:
            clipping.validate_manifest_privacy(manifest, approvals=[candidate], revision=revision)
        assert exc.value.exit_code == 12

    clipping.validate_manifest_privacy(manifest, approvals=[record], revision=2)
    clipping.validate_manifest_privacy(manifest, approvals=[record])
    for change in [dict(episode_slug='other'), dict(clip_id='CL02'), dict(revision=1),
                   dict(revision=2.0), dict(reviewer=' '), dict(approved_at='bad+08:00'),
                   dict(approved_at='2026-12-14T01:00:00+00:00')]:
        reject(dict(record, **change))
    for version in [0, True, None]:
        reject(dict(record, revision=version), revision=None)
    png.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
    reject(record)
    png.unlink()
    reject(record)
