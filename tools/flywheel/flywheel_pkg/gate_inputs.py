"""自动关口的文件契约。只核验能否开检，不代替检查器给产出打分。"""
from contextlib import contextmanager
import json
import math
from pathlib import Path
import re
import sys
import tempfile

from .store import CHANNEL, input_path, safe_path

TOOLS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(TOOLS / 'workdir'), str(CHANNEL.engine)]
from workroot import WorkDirError, work_root

REQUIRED = {
    'G_REDLINE_DATA': ('data',),
    'G_SOUND_MASTER': ('narration',),
    'G_FILM': ('data', 'narration', 'video'),
    'G_AESTHETIC': ('video', 'primary', 'secondary'),
    'G_TOKEN': ('video',),
}


class InvalidInput(ValueError):
    def __init__(self, detail, *missing, hint='请核对 inputs.json 和对应输入文件，修正后重跑本关'):
        detail = re.sub(r'(?i)((?:bearer|token|password|secret|api_key)["\s:=]+)[^\s,"&]+', r'\1***', str(detail))
        super().__init__(detail)
        self.details = dict(error_code='E_GATE_INPUT_INVALID', missing_inputs=list(missing), detail=detail, hint=hint)


def read_json(path, field=None):
    try:
        return json.loads(input_path(safe_path(path)).read_text(encoding='utf8'))
    except (OSError, ValueError) as exc:
        raise InvalidInput(f'{field or path.name}（{path}）：{exc}', field or path.name) from exc


def inputs(root, slug):
    data = read_json(root / 'episodes' / slug / 'inputs.json')
    if not isinstance(data, dict):
        raise InvalidInput('inputs.json 必须是 JSON 对象', 'inputs.json')
    if CHANNEL.source:
        data.setdefault('data', str(Path(CHANNEL.data['paths']['episodes_dir']) / slug / 'data'))
        data.setdefault('media_root', CHANNEL.data['paths']['media_root'])
    for key, value in data.items():
        if key != 'ticket':
            try:
                data[key] = safe_path(value)
            except (TypeError, ValueError, OSError) as exc:
                raise InvalidInput(f'inputs.json 的 {key} 路径无效：{exc}', key) from exc
    return data


def first(folder, *names):
    return next((safe_path(folder / name) for name in names if (folder / name).is_file()), None)


def split_time(route):
    from voice.kit.master import outro_time
    try:
        split = outro_time(route)
        if not isinstance(split, bool) and 0 < float(split) < math.inf:
            return float(split)
    except (ValueError, TypeError, AttributeError, KeyError, OverflowError):
        pass
    raise InvalidInput('route.json 缺少有效片尾起点（outro_start 或 audio 中的 outro.at）', 'route.json')


def validate(gate, paths):
    missing = [key for key in REQUIRED[gate] if key not in paths]
    if missing:
        raise InvalidInput('inputs.json 缺少字段：' + '、'.join(missing), *missing)

    def require(test, *keys):
        for key in keys:
            if key in paths and not test(paths[key]):
                raise InvalidInput(f'{key} 路径不存在或类型不符：{paths[key]}', key)

    if 'video' in REQUIRED[gate]:
        require(Path.is_file, 'video')
    if gate == 'G_AESTHETIC':
        for key in ('primary', 'secondary'):
            read_json(paths[key], key)  # 内容、证据、模型族和封印都交给双审裁决。
    if 'data' in REQUIRED[gate]:
        require(Path.is_dir, 'data', 'assets', 'episode')
        data = paths['data']
        for name in ('layout.json', 'route.json', 'words.json'):
            read_json(data / name)
        provenance = (paths.get('provenance') or first(paths.get('assets', data / 'assets'), 'assets.provenance.json')
                      or first(data, 'assets.provenance.json'))
        if provenance:  # 没交出生证是 RL6 质量问题，不豁免。
            read_json(provenance)
    if 'narration' in REQUIRED[gate]:
        require(Path.is_dir, 'narration', 'scripts', 'takes')
        require(Path.is_file, 'script', 'mapping')
        if gate == 'G_SOUND_MASTER':
            require(Path.is_file, 'film')
        folder = paths['narration']
        if 'script' not in paths and not first(folder, 'voiceover.txt', '英文配音稿.txt', 'script.txt'):
            raise InvalidInput('缺少 --script 英文稿件或配音目录下的 voiceover.txt', 'script')
        read_json(folder / 'picks.json')
        words = paths.get('words', folder / 'words.json')
        read_json(words, 'words' if 'words' in paths else None)
        route = paths.get('route', words.with_name('route.json'))
        return route, read_json(route, 'route' if 'route' in paths else None)


def outro_track(paths, route_path, route):
    folder = paths['narration']
    if matched := first(folder, 'outro-matched.wav'):
        return matched
    for track in route.get('audio', []):
        src = track.get('src', '')
        if not src or not ('outro' in src.lower() or track.get('kind') == 'outro'):
            continue
        if '..' in Path(src).parts:
            raise InvalidInput('route.json 片尾音轨路径越界', 'audio.src')
        assets = paths.get('assets', paths.get('data', route_path.parent) / 'assets')
        for base in (assets, route_path.parent, folder):
            path = safe_path(base / src)
            if path.is_file():
                return path
        break


@contextmanager
def master_film(paths, route_path, route):
    folder = paths['narration']
    film = paths.get('film') or first(folder, 'final.wav', 'final.mp4')
    if film:
        yield film, False
        return
    from voice.kit.master import ffmpeg

    body = first(folder, 'voice-master.wav', 'master.wav', 'full.wav', 'voiceover.wav')
    split = split_time(route)
    outro = outro_track(paths, route_path, route)
    missing = {}
    if not body:
        missing['voice-master.wav'] = '正文母带 voice-master.wav 或 full.wav'
    if not outro:
        missing['outro-matched.wav'] = '片尾母带 outro-matched.wav 或 route.json 引用的片尾音轨'
    if missing:
        raise InvalidInput('缺少 final.wav，且配音目录缺少' + '、'.join(missing.values()) + '，无法自动拼装正文+片尾音频',
                           'final.wav', *missing, hint='提供含正文和片尾的 film、final.wav、final.mp4 之一，或补齐两段母带')
    # 只对齐时间，不做归一化、增益或限幅，避免掩盖 S5 超线。
    with tempfile.TemporaryDirectory(dir=work_root(), prefix='flywheel-sound-') as tmp:
        film = Path(tmp) / 'final.wav'
        filters = (f'[0:a:0]apad=whole_dur={split},atrim=end={split},asetpts=PTS-STARTPTS[body];'
                   '[body][1:a:0]concat=n=2:v=0:a=1[mix]')
        ffmpeg('-v', 'error', '-protocol_whitelist', 'file', '-i', body, '-protocol_whitelist', 'file', '-i', outro,
               '-filter_complex', filters, '-map', '[mix]', '-c:a', 'pcm_f32le', film)
        yield film, True
