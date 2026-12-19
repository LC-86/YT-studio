import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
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


EMBED = '''<article style="width:400px;height:1100px">
    <a href="https://twitter.com/guest">Guest Name</a>
    <a href="https://twitter.com/guest">@guest</a>
    <div data-testid="tweetText">Exact <b>words</b></div>
    <time datetime="2026-01-01">Jan 1</time>
    <div data-testid="tweetPhoto"></div></article>
    <script>setTimeout(()=>document.querySelector('[data-testid=tweetPhoto]').innerHTML=
      '<img src="/media.svg">',180)</script>'''
GATE = '<title>Just a moment...</title><main><p>Verify you are human</p></main>'


def test_embed_and_web_offline(tmp_path):
    # Only the test transport can access loopback. Neither specs nor production
    # code have a test URL switch that could defeat the network policy.
    before = processes()
    fixtures = {
        'embed': (200, EMBED), 'deleted': (200, 'This post is unavailable.'),
        'forbidden': (403, 'Forbidden'), 'broken': (200, EMBED.replace('/media.svg', '/bad')),
        'short': (200, EMBED.replace('Exact', 'Other')),
        'long': (200, EMBED.replace('Exact', 'Other').replace('</time>', '</time>Show more')),
        'quote': (200, EMBED.replace('Exact', 'Other').replace('</time>', '</time><blockquote>Show more</blockquote>')),
        'gate': (403, GATE), 'captcha': (200, '<main><p class="cf-turnstile">Exact words</p></main>'),
        'header': (403, 'Forbidden'), 'article': (200, ARTICLE),
        'heading': (200, '<main><h1 style="font:48px/38px sans-serif">Exact words</h1></main>'),
        'hn': (200, '<table><tr class="athing"><td>Exact words</td></tr></table>'),
    }

    class Mock(BaseHTTPRequestHandler):
        def do_GET(self):
            key = self.path[1:]
            status, body = fixtures.get(key, (404, ''))
            if key == 'media.svg':
                status, body = 200, '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="16"/>'
            self.send_response(status)
            self.send_header('Content-Type', 'image/svg+xml' if key == 'media.svg' else 'text/html')
            if key == 'header':
                self.send_header('cf-mitigated', 'challenge')
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *args):
            pass

    script = '''
    const {capture} = require('./src/clipping/capture.cjs');
    const {chromium} = require('../review-desk/node_modules/playwright');
    const {base,cases} = JSON.parse(require('fs').readFileSync(0,'utf8'));
    (async()=>{
      const browser = await chromium.launch({headless:true,args:['--use-mock-keychain']});
      try {
        const out={};
        for (const [key,spec] of Object.entries(cases)) {
          const page = await browser.newPage({deviceScaleFactor:2});
          const seen=[];
          const request = page.request;
          Object.defineProperty(page,'request',{value:{get(url){seen.push(url);throw Error('unexpected API')}}});
          await page.route('**/*', async route=>{
            const url = route.request().url();
            seen.push(url);
            const path = route.request().isNavigationRequest() ? '/'+key : new URL(url).pathname;
            await route.fulfill({response:await request.get(base+path)});
          });
          try {out[key]={seen,data:await capture(page,spec)}}
          catch(e){out[key]={seen,error:e.message}}
          finally {await page.close()}
        }
        console.log(JSON.stringify(out));
      } finally {await browser.close()}
    })()
    '''
    web = dict(kind='article',url='https://example.invalid/story?secret=hide',claims={'C01':'Exact words'})
    cases = {k: dict(POST, claims=web['claims']) for k in ('embed','deleted','broken','short','long','quote')}
    cases.update({k:web for k in ('gate','captcha','forbidden','header','article','heading')})
    cases['hn'] = dict(web,url='https://news.ycombinator.com/')
    fixtures['thread'] = fixtures['embed']
    cases['thread'] = dict(cases['embed'],thread_depth=2)
    with ThreadingHTTPServer(('127.0.0.1',0),Mock) as server:
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            output = subprocess.check_output(['node','-e',script],cwd=ROOT,text=True,
                input=json.dumps(dict(base=f'http://127.0.0.1:{server.server_port}',cases=cases)),
                env=dict(os.environ,TMPDIR=str(tmp_path),
                         PLAYWRIGHT_BROWSERS_PATH='/Volumes/MySSD/80-Runtime/dev-cache/playwright'))
        finally:
            server.shutdown()
            thread.join()
    out = json.loads(output)
    assert not processes()-before
    assert 'cdn.syndication.twimg.com' not in output
    assert out['embed']['seen'] == [
        'https://platform.twitter.com/embed/Tweet.html?id=123&lang=en&theme=light&dnt=true',
        'https://platform.twitter.com/media.svg']
    post = out['embed']['data']
    assert (post['author'],post['text'],post['created_at']) == ('guest','Exact words','2026-01-01')
    assert post['masks'] and not post['truncated']
    with Image.open(io.BytesIO(base64.b64decode(post['png']))) as image:
        assert image.size == (800,2200)
    assert 'unavailable' in out['deleted']['error']
    assert 'image failed' in out['broken']['error']
    assert out['short']['error'] == 'E_CLIP_BOX_NOT_FOUND'
    for key in ('long','quote','thread','forbidden'):
        assert out[key]['error'] == clipping.BLOCKED
    for key in ('article','hn','embed','heading'):
        assert out[key]['data']['boxes'][0]['claim_id'] == 'C01'
    heading = out['heading']['data']
    assert heading['text'] == 'Exact words'
    assert all(0 <= b['y'] < b['y']+b['h'] <= 38 for b in heading['boxes'])
    for key in ('gate','captcha','header'):
        assert out[key]['seen'] == [web['url']]
        error = out[key]['error']
        assert error.startswith('E_CLIP_ANTIBOT_CHALLENGE: https://example.invalid/story ')
        assert 'local_capture' in error and 'secret' not in error


def test_ego_cli_contract(tmp_path,monkeypatch):
    # Fake only the ego executable/transport. The script sent over stdin still
    # runs the real capturePage, DOM measurement and cleanup rounds offline.
    cli = tmp_path/'ego-browser'
    cli.write_text('''#!/usr/bin/env node
    const fs = require('node:fs');
    const {chromium} = require(process.cwd()+'/../review-desk/node_modules/playwright');
    const log = event=>fs.appendFileSync(process.env.CLIP_LOG,event+'\\n');
    const AsyncFunction = (async()=>{}).constructor;
    let browser;
    async function createTaskSpace(name) {
      log('start '+name);
      browser = await chromium.launch({headless:true,args:['--use-mock-keychain']});
      const page = await browser.newPage({deviceScaleFactor:1});
      const cdp = await page.context().newCDPSession(page);
      let started = false;
      return {page(label){
        log(label);
        return {
          async events(){
            if (!started) return [];
            started = false;
            return [{method:'Page.frameNavigated',params:{frame:{}}}];
          },
          async evaluate(fn,arg){
            if (typeof arg !== 'string') return page.evaluate(fn,arg);
            started = true;
            log('navigate');
            await page.setContent(process.env.CLIP_BODY);
          },
          async cdp(method,args){
            if (method==='Page.captureScreenshot') {log('screenshot');return cdp.send(method,args)}
          }
        }
      }};
    }
    async function useTaskSpace(name) {
      return {finish:async({keep})=>log('close '+name+' '+JSON.stringify(keep))};
    }
    if (process.argv[2] !== 'nodejs') process.exit(2);
    const run = new AsyncFunction('createTaskSpace','useTaskSpace',fs.readFileSync(0,'utf8'));
    run(createTaskSpace,useTaskSpace).finally(async()=>{if(browser)await browser.close()});
    ''')
    cli.chmod(0o700)
    log = tmp_path/'events'
    monkeypatch.setenv('PATH',str(tmp_path)+os.pathsep+os.environ['PATH'])
    monkeypatch.setenv('CLIP_LOG',str(log))
    monkeypatch.delenv('CI',raising=False)
    spec = dict(POST,kind='article',url='https://example.invalid/story',selector='article',
                claims={'C01':'Exact words'})
    def check_closed(expected):
        events = log.read_text().splitlines()
        name = events[0].removeprefix('start ')
        assert events == ['start '+name,'p1','navigate',*expected,'close '+name+' []']
        log.unlink()

    monkeypatch.setenv('CLIP_BODY',ARTICLE)
    clip = clipping.generate(tmp_path,[spec])['clips'][0]
    assert clip['capture_method'] == 'ego_browser_public'
    assert clip['width'] == 800 and clip['masked_regions'] and clip['highlight_boxes']
    check_closed(['screenshot'])
    monkeypatch.setenv('CLIP_BODY',GATE)
    with pytest.raises(clipping.ClipError,match='^E_CLIP_ANTIBOT_CHALLENGE:'):
        clipping.generate(tmp_path,[spec])
    check_closed([])
    monkeypatch.setenv('CI','1')
    with pytest.raises(clipping.ClipError,match='E_CLIP_EGO_UNAVAILABLE'):
        clipping.generate(tmp_path,[dict(spec,web_backend='ego-browser')])
    assert not log.exists()


def test_local_capture(tmp_path,monkeypatch):
    monkeypatch.setattr(clipping,'_public',lambda *a,**kw:pytest.fail('manual capture used network'))
    Image.new('RGB',(480,320),'white').save(tmp_path/'source.png')
    rect = dict(x=4,y=10,w=32,h=70)
    local = dict(png='source.png',boxes=[dict(rect,claim_id='C01')],masks=[rect],privacy_masked=True)
    spec = dict(POST,kind='article',claims={'C01':'Exact words'},local_capture=local)
    with pytest.raises(clipping.ClipError,match='E_CLIP_PRIVACY_UNMASKED'):
        clipping.generate(tmp_path,[spec])
    assert not (tmp_path/'clip_manifest.json').exists()
    png = tmp_path/'browser-CL03.png'
    approval = dict(episode_slug=tmp_path.name,clip_id='CL03',revision=1,reviewer='Leo',
                    approved_at='2026-12-14T09:00:00+08:00',png_sha256=hashlib.sha256(png.read_bytes()).hexdigest())
    clip = clipping.generate(tmp_path,[spec],approvals=[approval],revision=1)['clips'][0]
    assert clip['capture_method'] == 'local_capture' and clip['needs_manual_privacy_review']
    box = clip['highlight_boxes'][0]
    assert (box['x'],box['y'],box['w'],box['h']) == (44,134,32,70)
    with Image.open(png) as image:
        assert image.getpixel((44,134)) == (137,150,165)
    (tmp_path/'fake.png').write_bytes(b'not png')
    (tmp_path/'link.png').symlink_to(tmp_path/'source.png')
    for update in (dict(png='../source.png'),dict(png='fake.png'),dict(png='link.png'),
                   dict(masks=[dict(rect,x=-1)]),dict(boxes=[dict(rect,w=999,claim_id='C01')])):
        with pytest.raises(clipping.ClipError,match='E_CLIP_LOCAL_IMAGE_INVALID'):
            clipping.generate(tmp_path,[dict(spec,local_capture=dict(local,**update))])
    with pytest.raises(clipping.ClipError,match='E_CLIP_BOX_NOT_FOUND'):
        clipping.generate(tmp_path,[dict(spec,local_capture=dict(local,boxes=[]))])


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
    for kind,error in [('article',clipping.BLOCKED),('x_post','E_CLIP_BOX_NOT_FOUND'),
                       ('x_post','E_CLIP_ANTIBOT_CHALLENGE: https://x.com/a/status/123 HTTP 403')]:
        with pytest.raises(clipping.ClipError):
            clipping.generate(tmp_path,[dict(POST,kind=kind,error=error)],
                              allow_logged_in_ego_fallback=True,ego_adapter=adapter)
    assert not events
    with pytest.raises(RuntimeError,match='capture failed'):
        clipping.generate(tmp_path,[dict(POST,error=clipping.BLOCKED)],
                          allow_logged_in_ego_fallback=True,ego_adapter=adapter)
    assert events == ['open','close']


def cli_diagnostics(result):
    lines = result.stderr.splitlines()
    if 'YT_CHANNEL_CONFIG' not in os.environ:
        assert lines.pop(0).startswith('弃用提示：')
    return lines


def test_cli_exit(tmp_path):
    result = subprocess.run([sys.executable,'-m','src.clipping',str(tmp_path)],cwd=ROOT,
                            input=json.dumps([dict(TERMINAL,claims={'C01':'absent'})]),
                            text=True,capture_output=True)
    assert result.returncode == 12
    assert cli_diagnostics(result) == ['E_CLIP_BOX_NOT_FOUND']


def test_stop(tmp_path, monkeypatch):
    out = tmp_path/'out'
    switch = tmp_path/'DISABLED'
    switch.touch()
    monkeypatch.setattr(clipping, '_public', lambda *_: pytest.fail('browser started'))
    assert clipping.generate(out, [POST], root=tmp_path) is None
    result = subprocess.run([sys.executable, '-m', 'src.clipping', str(out), '--root', str(tmp_path)],
                            cwd=ROOT, input='', text=True, capture_output=True)
    assert result.returncode == 0 and not result.stdout
    assert cli_diagnostics(result) == []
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
    assert result.returncode == 12
    assert cli_diagnostics(result) == [str(exc.value)]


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
