"""整片的只读输入检查。与 stage 的 media.ts / listAssets / pictureFiles 同步；SHA 仍由底座验。"""
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import subprocess
import sys

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'tools/channel'))
from channel_config import LEGACY_MEDIA, active

CONFIG = active()
CHANNEL = CONFIG.engine
STAGE = CHANNEL / 'stage'
DEFAULT = LEGACY_MEDIA
DISK = Path('/Volumes/MySSD')


def media_path(repo=REPO):
    explicit = os.getenv('RAYCHUI_MEDIA_ROOT')
    if explicit:
        return Path(explicit).absolute()
    if CONFIG.source:
        return Path(CONFIG.data['paths']['media_root'])
    # 覆盖整个默认查找链，隔离测试不读取主检出的素材。
    override = os.getenv('RAYCHUI_MEDIA_DEFAULT')
    if override:
        return Path(override).absolute()
    local = repo / DEFAULT
    if local.exists() or local.is_symlink() or not (repo / '.git').is_file():
        return local
    if not DISK.is_mount():
        return local
    git = subprocess.run(['git', '-C', repo, 'rev-parse', '--path-format=absolute', '--git-common-dir'],
                         text=True, capture_output=True)
    common = Path(git.stdout.strip())
    if not git.returncode and common.name == '.git' and common.is_relative_to(DISK):
        main = common.parent / DEFAULT
        if main.is_dir():
            return main
    return local


class RenderError(ValueError):
    def __init__(self, message, **details):
        self.details = details
        super().__init__(message)


class RenderInputError(RenderError):
    def __init__(self, root, problems):
        first = next(iter(problems))
        super().__init__(f'渲染预检失败：{problems[first]}：{first}', error_code='E_RENDER_PREFLIGHT',
                         media_root=str(root), missing_files=list(problems), problems=problems,
                         hint='补齐素材，使用根目录内的实体文件；核对 RAYCHUI_MEDIA_ROOT 后重试。')


def summary(text):
    text = re.sub(r'(?i)(token|key|password|authorization)\s*[:=]\s*(?:bearer\s+)?\S+', r'\1=***', text)
    text = text.strip()
    return text if len(text) <= 1400 else text[:900] + '\n…\n' + text[-490:]


def check_stage(stage, root):
    modules = stage / 'node_modules'
    problems = {cmd: 'PATH 下找不到可执行文件' for cmd in ('node', 'ffmpeg', 'ffprobe') if not shutil.which(cmd)}
    for name in ('scripts/render.ts', 'scripts/finish-job.ts'):
        if not (stage / name).is_file():
            problems[str(stage / name)] = '缺少底座脚本'
    try:
        if not modules.is_dir() or not any(modules.iterdir()):
            problems[str(modules)] = '底座依赖目录不存在或为空'
        elif 'node' not in problems:
            probe = subprocess.run(['node', '--input-type=module'], cwd=stage, text=True, capture_output=True,
                                   input=Path(__file__).with_name('check-stage.mjs').read_text(), timeout=20)
            if probe.returncode:
                problems['node'] = summary(probe.stderr) or f'依赖检查退出 {probe.returncode}'
            else:
                report = json.loads(probe.stdout)
                if not isinstance(report, dict) or not all(isinstance(v, str) for v in report.values()):
                    raise ValueError('Node 依赖检查未返回有效清单')
                problems.update({k: summary(v) for k, v in report.items()})
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        problems[str(modules)] = summary(str(exc))
    if problems:
        error = RenderInputError(root, problems)
        hint = ('检查 node、ffmpeg、ffprobe 和 REMOTION_BROWSER_EXECUTABLE；'
                f'缺包时执行 cd {shlex.quote(str(stage))} && npm ci')
        error.details.update(stage_dir=str(stage), hint=hint)
        raise error


class Inputs:
    def __init__(self, root):
        self.root = root
        self.problems = {}
        self.directories = set()

    def check(self, path, *, directory=False, optional=False):
        # 逐层 lstat，不能先 resolve() 抹掉链接，也不能沿越界的父目录继续读。
        if path in self.directories and directory:
            return True
        if path.name == '..':
            self.problems[str(path)] = '目录越界'
            return False
        if path.parent != path and not self.check(path.parent, directory=True, optional=optional):
            return False
        try:
            mode = path.lstat().st_mode
        except FileNotFoundError:
            if not optional:
                self.problems[str(path)] = '目录不存在' if directory else '缺文件'
            return False
        except OSError as exc:
            self.problems[str(path)] = exc.strerror
            return False
        if stat.S_ISLNK(mode):
            self.problems[str(path)] = '含符号链接（symlink）'
        elif directory and stat.S_ISDIR(mode):
            self.directories.add(path)
            return True
        elif not directory and stat.S_ISREG(mode):
            return True
        else:
            self.problems[str(path)] = '不是目录' if directory else '不是普通文件'
        return False

    def asset_root(self, path):
        # copyPicture 先 realpath 素材根。只对 --assets 入口放行，父目录和根内引用仍逐层 lstat。
        if not self.check(path.parent, directory=True):
            return None
        if path.is_symlink():
            try:
                target = path.resolve(strict=True)
            except (OSError, RuntimeError) as exc:
                self.problems[str(path)] = f'素材根链接（symlink）无法解析：{exc}'
                return None
            if not (target.is_relative_to(REPO) or (DISK in target.parents and DISK.is_mount())):
                self.problems[str(path)] = '素材根链接（symlink）越界：目标必须在仓库或已挂载的数据盘内'
                return None
            if not target.is_dir():
                self.problems[str(path)] = '素材根链接（symlink）目标不是目录'
                return None
            path = target
        return path if self.check(path, directory=True) else None

    def read(self, path):
        if not self.check(path):
            self.problems.setdefault(str(path), '文件缺失或父目录不可用')
            return {}
        try:
            obj = json.loads(path.read_text(encoding='utf-8'))
            if isinstance(obj, dict):
                return obj
            self.problems[str(path)] = '需要 JSON 对象'
        except (OSError, ValueError) as exc:
            self.problems[str(path)] = str(exc)
        return {}

    def asset(self, base, name, field, *, picture=False):
        if not isinstance(name, str) or not name.strip():
            self.problems[field] = '素材路径为空或不是字符串'
            return
        if name.startswith('@paper/'):
            base, name = self.root / 'paper', name[len('@paper/'):]
        parts = name.split('/')
        if any(not p or p.startswith('.') or re.search(r'[:\\\x00-\x1f]', p) for p in parts):
            self.problems[f'{field}: {name}'] = '素材路径越界或非法'
            return
        if picture and (not re.search(r'\.(png|webp|jpe?g|gif|ttf)$', name, re.I) or any(
                re.fullmatch(r'evidence|proof|secrets?|voice|audio|raw|证据|原声', p, re.I) for p in parts)):
            self.problems[f'{field}: {name}'] = '非画面白名单素材'
            return
        path = base / name
        if not self.check(path):
            self.problems.setdefault(str(path), '素材缺失或父目录不可用')
            return None
        return path

    def references(self, obj, assets, field, *, audio=False):
        if isinstance(obj, list):
            for i, item in enumerate(obj):
                where = f'{field}[{i}]'
                if audio and isinstance(item, str):
                    self.asset(assets, item, where)
                else:
                    self.references(item, assets, where, audio=audio)
        elif isinstance(obj, dict):
            if (audio or obj.get('type') in ('image', 'frames') or obj.get('kind') == 'sequence') and 'src' not in obj:
                self.problems[field + '.src'] = '缺少素材路径'
            for key, value in obj.items():
                where = f'{field}.{key}'
                if field == 'route.json.zig.source.items':
                    # 道具名是自由键，即使名为 src、frame、on 等，也只查道具自身的引用。
                    self.references(value, assets, where)
                elif key == 'frame' and field in ('route.json', 'route.json.front') and isinstance(value, dict):
                    # 路线和前景的 frame 是画面尺寸；layout 的 live-sticker.frame 仍是贴图路径。
                    self.references(value, assets, where)
                elif key == 'src' and isinstance(value, dict) and field.startswith('layout.json'):
                    steps = value.get('steps')
                    if not isinstance(steps, list) or not steps:
                        self.problems[where] = '图片序列为空'
                        continue
                    for i, step in enumerate(steps):
                        self.asset(assets, step.get('v') if isinstance(step, dict) else None,
                                   f'{where}.steps[{i}].v', picture=True)
                elif key == 'src' and 'count' in obj:
                    count = obj['count']
                    pattern = re.search(r'%0(\d{1,2})d', value) if isinstance(value, str) else None
                    if not pattern or type(count) is not int or not 1 <= count <= 1_000_000:
                        self.problems[where] = '序列帧路径或数量无效'
                        continue
                    for i in range(count):
                        name = value.replace(pattern[0], str(i).zfill(int(pattern[1])), 1)
                        self.asset(assets, name, where, picture=True)
                elif key in ('src', 'frame', 'off', 'on'):
                    self.asset(assets, value, where, picture=not audio)
                else:
                    self.references(value, assets, where, audio=audio or key in ('audio', 'sfx', 'sound'))

    def manifest(self, library, prefix, assets):
        path = CHANNEL / library / 'media.sha256'
        if not self.check(path):
            return
        found = False
        for line in path.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            row = re.fullmatch(r'[0-9a-f]{64} [ *](.+)', line)
            if not row:
                self.problems[str(path)] = '清单格式错误'
                return
            name = row[1]
            shared = name.startswith(prefix)
            found |= shared
            if shared or (library == 'stage' and (self.root / name).is_relative_to(assets)):
                self.asset(self.root, name, str(path), picture=shared and library != 'sfx')
        if not found:
            self.problems[str(path)] = f'清单缺少 {prefix}'

    def cached_zig(self, cache):
        if not self.check(cache, directory=True, optional=True):
            return
        # runTake 只认 20 位指纹目录，不把其他缓存文件当成素材。
        for folder in cache.iterdir():
            if not re.fullmatch('[0-9a-f]{20}', folder.name) or not self.check(folder, directory=True):
                continue
            index = folder / 'zig.json'
            if self.check(index, optional=True):
                frames = self.read(index).get('frames', [])
                if not isinstance(frames, list) or not all(isinstance(f, dict) and isinstance(f.get('file'), str) for f in frames):
                    self.problems[str(index)] = '动作缓存帧清单无效'
                    continue
                for name in sorted({f['file'] for f in frames}):
                    self.asset(folder, name, str(index), picture=True)


def audio_precheck(data, assets=None, *, media_root=None, audio=None):
    """独立自查只读音轨，不要求画面、Node、浏览器或制作库。"""
    root = media_path() if media_root is None else Path(media_root).absolute()
    data = Path(data).absolute()
    inputs = Inputs(root)
    route = inputs.read(data / 'route.json')
    if assets is None:
        local = data / 'assets'
        assets = local if local.exists() or local.is_symlink() else root
    base = inputs.asset_root(Path(assets).absolute())
    if audio is not None:
        audio = Path(audio).absolute()
        inputs.check(audio)
    if inputs.problems:
        raise RenderInputError(root, inputs.problems)
    from audio_mix_precheck import simulate
    return simulate(route, inputs, base, audio=audio)


def preflight(data, assets, *, media_root=None, audio=None, zig_cache=None, stage=STAGE, verify_mix=False):
    root = media_path() if media_root is None else Path(media_root).absolute()
    data, assets = Path(data).absolute(), Path(assets).absolute()
    inputs = Inputs(root)
    if not inputs.check(root, directory=True):
        label = '显式指定的 RAYCHUI_MEDIA_ROOT' if os.getenv('RAYCHUI_MEDIA_ROOT') else '默认媒体库'
        reason = inputs.problems.pop(str(root), '目录不存在或父目录不可用')
        raise RenderInputError(root, {str(root): f'{label}：{reason}', **inputs.problems})
    if audio is not None:
        inputs.check(Path(audio).absolute())
    asset_root = inputs.asset_root(assets)
    layout = inputs.read(data / 'layout.json')
    route = inputs.read(data / 'route.json')
    inputs.read(data / 'words.json')
    if asset_root is not None:
        inputs.references(layout, asset_root, 'layout.json')
        inputs.references(route, asset_root, 'route.json')
    for library, prefix in [('stage', 'stage/'), ('parts', 'paper/'), ('sfx', 'sfx/')]:
        inputs.manifest(library, prefix, assets)
    zig = route.get('zig') or {}
    source = zig.get('source') if isinstance(zig, dict) else None
    uses_zig = route.get('front') or (isinstance(source, dict) and source.get('kind') == 'library')
    if uses_zig:
        inputs.manifest('zig', 'zig/', assets)
        inputs.check(CHANNEL / 'zig/library/clips.json')
    if zig_cache is not None:
        cache = Path(zig_cache).absolute()
        if uses_zig:
            inputs.cached_zig(cache)
        else:
            inputs.check(cache, directory=True, optional=True)
    if inputs.problems:
        raise RenderInputError(root, inputs.problems)
    # 仅在飞轮领租前做一次；后续制作线占号、调度器打包仍各自核对文件。
    # audio 是制作线留档的未加停顿配音，不是底座实际播放的 route.audio。
    if verify_mix and route.get('audio'):
        reference = root / 'reference/v11/assets'
        if not (asset_root == reference and route == inputs.read(stage / 'fixtures/v11/route.json')):
            from audio_mix_precheck import simulate
            report = simulate(route, inputs, asset_root)
            if not report['passed']:
                raise RenderError('混音预检超线，未领租、未占号；请核对 violations 和 offenders 后重测',
                                  error_code='E_AUDIO_PRECHECK', **report)
    check_stage(stage, root)
    return root
