"""Capture clips from specs containing clip_id, source_id, kind, url/text and claims {C01: quote}."""
import base64
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile
import time
from datetime import datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

from src.paths import RUNTIME, check_root
BLOCKED = 'E_CLIP_TRUNCATED_OR_BLOCKED'
METHODS = dict(article='playwright_public', github='playwright_public',
               x_post='playwright_embed', terminal_illustration='synthetic_terminal')


class ClipError(Exception):
    exit_code = 12


def _disabled(root):
    if not os.path.ismount('/Volumes/MySSD'):
        raise ClipError('E_CLIP_DISK_UNMOUNTED')
    check_root(root or RUNTIME)
    return (Path(root or RUNTIME)/'DISABLED').exists()


def _kill_capture(proc):
    # Playwright launches Chromium in its own session. Include detached descendants.
    groups = {proc.pid}
    try:
        rows = subprocess.check_output(['ps', '-axo', 'pid=,ppid=,pgid='], text=True, timeout=2)
        children = {}
        for row in rows.splitlines():
            pid, parent, group = map(int, row.split())
            children.setdefault(parent, []).append((pid, group))
        pending = [proc.pid]
        while pending:
            for pid, group in children.get(pending.pop(), []):
                pending.append(pid)
                if pid == group:
                    groups.add(group)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    def terminate(sig):
        for group in groups:
            try:
                os.killpg(group, sig)
            except ProcessLookupError:
                pass

    terminate(signal.SIGTERM)
    try:
        proc.wait(timeout=.2)
    except subprocess.TimeoutExpired:
        pass
    # The leader may exit before a child that ignored TERM.
    terminate(signal.SIGKILL)
    proc.wait()


class _Stopped(Exception):
    pass


def _public(spec, directory, *, timeout=60, root=None):
    with (
        tempfile.TemporaryDirectory(dir=directory) as tmp,
        tempfile.TemporaryFile(dir=tmp) as stdin,
        tempfile.TemporaryFile(dir=tmp) as stdout,
        tempfile.TemporaryFile(dir=tmp) as stderr,
    ):
        env = dict(os.environ, TMPDIR=tmp,
                   PLAYWRIGHT_BROWSERS_PATH='/Volumes/MySSD/80-Runtime/dev-cache/playwright')
        stdin.write(json.dumps(spec).encode())
        stdin.seek(0)
        deadline = time.monotonic() + timeout
        with subprocess.Popen(['node', str(Path(__file__).with_name('capture.cjs'))],
                              stdin=stdin, stdout=stdout, stderr=stderr,
                              env=env, start_new_session=True) as proc:
            try:
                while proc.poll() is None:
                    if _disabled(root):
                        raise _Stopped
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise ClipError('E_CLIP_TIMEOUT')
                    time.sleep(min(.05, remaining))
            except BaseException:
                _kill_capture(proc)
                # A stopped Node group cannot run the ego CLI's second (close)
                # round. Only touch a space created in this private invocation.
                for marker in Path(tmp).glob('clip-*/space'):
                    name = marker.read_text()
                    if re.fullmatch(r'studio-b-[0-9a-f-]{36}', name):
                        script = f'const t=await useTaskSpace("{name}"); await t.finish({{keep:[]}});'
                        try:
                            subprocess.run(['ego-browser', 'nodejs'], input=script.encode(), env=env,
                                           capture_output=True, timeout=8, check=True)
                        except (OSError, subprocess.SubprocessError) as exc:
                            raise ClipError(f'E_CLIP_EGO_CLEANUP: {name}') from exc
                raise
            if proc.returncode:
                stderr.seek(0)
                raise ClipError(stderr.read().decode(errors='replace').strip())
            stdout.seek(0)
            return json.load(stdout)


def _matches_approval(record, slug, clip_id, revision):
    if (not isinstance(record, dict) or record.get('episode_slug') != slug
            or record.get('clip_id') != clip_id):
        return False
    version = record.get('revision')
    if 'revision' in record and (type(version) is not int or version < 1):
        return False
    if revision is not None and (type(revision) is not int or version != revision):
        return False
    reviewer = record.get('reviewer')
    stamp = record.get('approved_at')
    if not isinstance(reviewer, str) or not reviewer.strip():
        return False
    if not isinstance(stamp, str) or not stamp.endswith('+08:00'):
        return False
    try:
        offset = datetime.fromisoformat(stamp).utcoffset()
    except ValueError:
        return False
    return offset is not None and offset.total_seconds() == 28800


def _approved(clip, slug, approvals, revision):
    clip_id = clip.get('clip_id')
    if not slug or not clip_id or not isinstance(approvals, list):
        return False
    digests = {r['png_sha256'] for r in approvals
               if _matches_approval(r, slug, clip_id, revision)
               and isinstance(r.get('png_sha256'), str)
               and re.fullmatch('[0-9a-f]{64}', r['png_sha256'])}
    if not digests:
        return False
    try:
        path = Path(clip.get('png_path')).resolve(strict=True)
        if not path.is_relative_to('/Volumes/MySSD') or not path.is_file():
            return False
        with path.open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest() in digests
    except (OSError, TypeError, ValueError, RuntimeError):
        return False


def validate_manifest_privacy(manifest, *, approvals=None, revision=None):
    for clip in manifest.get('clips', []):
        if (clip.get('privacy_masked') is not True or
                clip.get('needs_manual_privacy_review') is True or clip.get('unmasked_suspects')):
            if not _approved(clip, manifest.get('episode_slug'), approvals, revision):
                raise ClipError('E_CLIP_PRIVACY_UNMASKED')


def _pixels(rect, scale, dx, dy, size, mask=False):
    x, y, w, h = (rect[k] for k in ('x','y','w','h'))
    a, b = math.floor(x*scale), math.floor(y*scale)
    c, d = math.ceil((x+w)*scale), math.ceil((y+h)*scale)
    if not mask and (a < -1 or b < -1 or c > size[0]+1 or d > size[1]+1):
        raise ClipError('E_CLIP_BOX_NOT_FOUND')
    a, b, c, d = max(a,0), max(b,0), min(c,size[0]), min(d,size[1])
    if a < c and b < d:
        return dict(rect, x=a+dx, y=b+dy, w=c-a, h=d-b)
    if not mask:
        raise ClipError('E_CLIP_BOX_NOT_FOUND')


def preview(clip):
    path = Path(clip['png_path'])
    image = Image.open(path).convert('RGB')
    draw = ImageDraw.Draw(image)
    for box in clip['highlight_boxes']:
        x,y,w,h = (box[k] for k in ('x','y','w','h'))
        draw.rounded_rectangle((x-2,y-2,x+w+1,y+h+1), radius=5, outline='#dc302b', width=3)
    dest = path.with_name('preview-' + path.name)
    image.save(dest)
    return dest


def _local_capture(spec, directory):
    """Import an operator's unframed PNG. Input coordinates are physical pixels."""
    local = spec['local_capture']
    try:
        url = urlsplit(spec['url'])
        if (spec['kind'] == 'terminal_illustration' or url.scheme not in ('http','https')
                or not url.hostname or url.username or url.password):
            raise ValueError('expected a public web source')
        name = local['png']
        if not re.fullmatch(r'[\w.-]+\.png', name) or name.startswith(('browser-', 'preview-')):
            raise ValueError('expected a source PNG filename')
        path = directory / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 32 * 1024**2:
            raise ValueError('invalid PNG source')
        raw = path.read_bytes()
        with Image.open(io.BytesIO(raw), formats=['PNG']) as image:
            if image.width * image.height > 32_000_000 or image.is_animated:
                raise ValueError('invalid PNG dimensions or animation')
            image.load()

        def rect(r):
            x, y, w, h = (r[k] for k in ('x','y','w','h'))
            if (any(type(v) is not int for v in (x,y,w,h)) or x < 0 or y < 0 or w <= 0 or h <= 0
                    or x+w > image.width or y+h > image.height):
                raise ValueError('invalid pixel rectangle')
            return {k: r[k] / spec['scale'] for k in ('x','y','w','h')}

        boxes = [dict(rect(r), claim_id=r['claim_id'], quote_text=spec['claims'][r['claim_id']])
                 for r in local.get('boxes', [])]
        masks = [dict(rect(r), reason='manual_mask') for r in local.get('masks', [])]
    except (KeyError, OSError, TypeError, ValueError, Image.DecompressionBombError) as exc:
        raise ClipError('E_CLIP_LOCAL_IMAGE_INVALID') from exc
    # No DOM scan is possible. Only an independent approval of the framed, masked
    # PNG can release it; never accept a privacy verdict from clips.json.
    return dict(png=base64.b64encode(raw), boxes=boxes, masks=masks,
                unmasked_suspects=['manual_image'])


def _frame(spec, data, path, method):
    terminal = spec['kind'] == 'terminal_illustration'
    scale = spec['scale']
    content = Image.open(io.BytesIO(base64.b64decode(data['png']))).convert('RGB')
    pad = 0 if terminal else 20*scale
    top = 42*scale + pad
    width = max(320*scale, content.width+2*pad)
    image = Image.new('RGB',(width,content.height+top+pad),'#17191f' if terminal else 'white')
    image.paste(content,(pad,top))
    draw = ImageDraw.Draw(image)
    draw.rectangle((0,0,width,42*scale-1),fill='#303239' if terminal else '#edf0f3')
    for i,color in enumerate(('#ff5f56','#ffbd2e','#27c93f')):
        x = (20+20*i)*scale
        draw.ellipse((x-6*scale,15*scale,x+6*scale,27*scale),fill=color)
    font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',16*scale)
    title = 'Illustration' if terminal else urlsplit(spec['url']).hostname
    draw.text((width-16*scale,21*scale),title,font=font,anchor='rm',
              fill='#ffe398' if terminal else '#394555')
    args = scale,pad,top,content.size
    boxes = [_pixels(r,*args) for r in data['boxes']]
    if {b['claim_id'] for b in boxes} != set(spec['claims']):
        raise ClipError('E_CLIP_BOX_NOT_FOUND')
    masks = []
    suspects = list(data.get('unmasked_suspects') or [])
    if not isinstance(data.get('unmasked_suspects'), list) or not isinstance(data.get('masks'), list):
        suspects.append('scan_incomplete')
    for rect in data.get('masks') or []:
        try:
            region = _pixels(rect,*args,mask=True) if rect['w'] > 0 and rect['h'] > 0 else None
        except (KeyError, TypeError, ValueError, OverflowError):
            region = None
        if not region:
            suspects.append('invalid_mask')
        if region:
            masks.append(region)
            x,y,w,h = (region[k] for k in ('x','y','w','h'))
            draw.rectangle((x,y,x+w-1,y+h-1),fill='#8996a5')
    image.save(path)
    return dict(clip_id=spec['clip_id'],source_id=spec['source_id'],kind=spec['kind'],
                capture_method=method,png_path=str(path),width=width,height=image.height,
                device_scale_factor=scale,privacy_masked=not suspects,masked_regions=masks,
                needs_manual_privacy_review=bool(suspects),unmasked_suspects=suspects,
                highlight_boxes=boxes,illustration_labeled=terminal,
                truncation_detected=data.get('truncated',False))


def generate(directory, specs, *, allow_logged_in_ego_fallback=False, ego_adapter=None,
             previews=False, scale=2, root=None, strict_privacy=True, approvals=None, revision=None):
    """strict_privacy=False is for manual inspection only.

    ego_adapter is an owner-supplied read-only context manager returning PNG and DOM metrics."""
    directory = Path(directory).resolve()
    if _disabled(root):
        return None
    directory.mkdir(parents=True,exist_ok=True)
    enabled = allow_logged_in_ego_fallback is True and not os.getenv('CI')
    if type(scale) is not int or scale < 1:
        raise ValueError('scale must be a positive integer')
    clips, seen = [], set()
    for item in specs:
        if _disabled(root):
            return None
        if any(key.startswith('_') for key in item):
            raise ClipError('E_CLIP_INTERNAL_KEY')
        spec = {'claims':{}, **item, 'scale':scale}
        cid, kind = spec['clip_id'], spec['kind']
        if not re.fullmatch(r'CL[0-9]{2,3}',cid) or cid in seen or kind not in METHODS:
            raise ClipError('E_CLIP_NAMING_INVALID')
        seen.add(cid)
        method = METHODS[kind]
        prefix = 'terminal' if kind == 'terminal_illustration' else 'browser'
        try:
            if _disabled(root):
                return None
            if 'local_capture' in spec:
                data = _local_capture(spec, directory)
                method = 'local_capture'
            else:
                data = _public(spec, directory, root=root)
                if data.get('capture_method') == 'ego_browser_public':
                    method = 'ego_browser_public'
        except _Stopped:
            return None
        except ClipError as exc:
            if not (str(exc).partition(':')[0] == BLOCKED and kind == 'x_post' and enabled and ego_adapter):
                raise
            if _disabled(root):
                return None
            with ego_adapter(spec) as data:
                method = 'ego_logged_in_fallback'
        if _disabled(root):
            return None
        clip = _frame(spec,data,directory/f'{prefix}-{cid}.png',method)
        clips.append(clip)
        if previews:
            if _disabled(root):
                return None
            preview(clip)
    manifest = dict(schema='studio_b.clip_manifest.v1',episode_slug=directory.name,
                    generated_at=datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(),
                    allow_logged_in_ego_fallback=enabled,clips=clips)
    if _disabled(root):
        return None
    if strict_privacy is not False:
        validate_manifest_privacy(manifest, approvals=approvals, revision=revision)
    (directory/'clip_manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    return manifest
