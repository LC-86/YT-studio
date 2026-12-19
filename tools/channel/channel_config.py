"""频道数据只来自 JSON；可执行引擎始终从当前工具仓选取。标准库即可运行。"""
from dataclasses import dataclass
from functools import cache
import hashlib
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SCHEMA = json.loads((HERE / 'channel.schema.json').read_text())
LEGACY_MEDIA = Path('samples/raychui/channel-media')


class InvalidConfig(ValueError):
    def __init__(self, detail):
        super().__init__(f'E_CHANNEL_CONFIG_INVALID: {detail}')


def legacy():
    upload = HERE.parent / 'youtube-upload'
    lock = json.loads((upload / 'channel_lock.json').read_text())
    rows = json.loads((upload / 'protected.json').read_text())
    ray = REPO / 'channels/raychui'
    runtime = Path('/Volumes/MySSD/80-Runtime')
    return dict(schema='yt-studio.channel.v1', id='raychui', tool=dict(contract='yt-studio.channel.v1'),
                youtube=dict(channel_id=lock['channelId'], handle=lock['handle'], title=lock['title'],
                             forbidden_titles=lock['forbiddenTitles'], secret_dir=str(runtime / 'secrets/youtube')),
                paths=dict(profile_path=str(ray / 'profile.md'), episodes_dir=str(ray / 'episodes'),
                           media_root=str(Path('/Volumes/MySSD/10-Projects/apps/YT-studio/YT-studio') / LEGACY_MEDIA),
                           guide_dir=str(ray / 'guide'), theme_dir=str(ray),
                           aesthetic_refs=str(ray / 'guide/aesthetic-refs.json')),
                episodes=dict(min_managed_episode=17, protected_episodes=[
                    dict(episode=r['episode'], slug=r['slug'], aliases=r['aliases'], video_id=r['videoId']) for r in rows]),
                schedule=dict(timezone='Asia/Shanghai', veto_deadline_hhmm='13:00', publish_hhmm='23:00', max_long_per_day=1),
                postpublish=dict(allow=str(upload / 'postpublish_allow.json'), comments=str(upload / 'postpublish_comments.json')),
                workflow=dict(level_default='L3', review=dict(mode='item-reply', approver='Leo', single_confirmation_schedules=True)),
                engine=dict(stage='raychui', checks_profile='raychui', theme='raychui'),
                runtime=dict(flywheel_root=str(runtime / 'flywheel'), tmp=str(runtime / 'tmp')),
                ops=dict(notify_target='RayChui@YouTuber'))


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise InvalidConfig('JSON 有重复键')
    return obj


def _validate(value, rule=SCHEMA, field='channel'):
    """仅实现随仓 schema 使用的关键字，避免引入网络/第三方依赖。"""
    if '$ref' in rule:
        rule = SCHEMA['$defs'][rule['$ref'].split('/')[-1]]
    kind = rule.get('type')
    if 'const' in rule:
        ok = value == rule['const']
    elif 'enum' in rule:
        ok = any(type(value) is type(option) and value == option for option in rule['enum'])
    elif kind == 'boolean':
        ok = type(value) is bool
    elif kind == 'object':
        if (not isinstance(value, dict) or not set(rule['required']) <= value.keys() <= rule['properties'].keys()
                or ('oneOf' in rule and sum(set(o['required']) <= value.keys() for o in rule['oneOf']) != 1)):
            raise InvalidConfig(f'{field} 字段缺失或多余')
        for key, child in value.items():
            _validate(child, rule['properties'][key], f'{field}.{key}')
        return
    elif kind == 'array':
        if not isinstance(value, list):
            raise InvalidConfig(field)
        for i, item in enumerate(value):
            _validate(item, rule['items'], f'{field}[{i}]')
        ok = not rule.get('uniqueItems') or len(set(value)) == len(value)
    elif kind == 'string':
        ok = isinstance(value, str) and not re.search(r'[\x00-\x1f\ud800-\udfff]', value) and re.fullmatch(rule['pattern'], value)
    elif kind == 'integer':
        ok = type(value) is int and rule['minimum'] <= value <= rule.get('maximum', value)
    else:
        raise InvalidConfig('不支持的契约')
    if not ok:
        raise InvalidConfig(field)


@dataclass(frozen=True)
class Channel:
    data: dict
    source: Path | None
    sha256: str

    @property
    def engine(self):
        # 两个契约名称都映射到工具仓的同一套受信任代码，不执行配置指定的路径。
        return REPO / 'channels/raychui'

    @property
    def checks(self):
        return self.engine / 'checks/check'

    @property
    def protected(self):
        return self.data['episodes']['protected_episodes']

    @property
    def root(self):
        return Path(os.environ.get('FLYWHEEL_ROOT') or self.data['runtime']['flywheel_root'])

    def protects(self, part):
        part = str(part).casefold()
        for row in self.protected:
            if any(key.casefold() in part for key in (row['slug'], row['video_id'], *row['aliases'])):
                return True
            if re.search(r'(?:^|^state-|(?:^|[-_])ep(?:isode)?[-_]?)0*' + str(row['episode']) + r'(?:[-_.]|$)', part):
                return True
        return False

    def episode_location(self, trees, slug):
        """显式频道用普通目录；旧版仍按独立期工作区定位。绝不根据内容仓加载代码。"""
        episodes = Path(self.data['paths']['episodes_dir'])
        if self.source:
            tree = episodes / slug
            data = tree / 'data'
        else:
            tree = trees / slug
            data = tree / episodes.relative_to(REPO) / slug / 'data'
        if (Path(slug).name != slug or slug in ('', '.', '..') or self.protects(slug)
                or not tree.is_absolute() or '..' in tree.parts):
            raise ValueError('期目录越界或受保护')
        return tree, data

    def episode_paths(self, trees, slug):
        tree, data = self.episode_location(trees, slug)
        if data.resolve() != data:
            raise ValueError('期目录含链接')
        return tree, data


def resolve(path=None):
    name = os.environ.get('YT_CHANNEL_CONFIG') if path is None else path
    source = None if name is None else Path(name).absolute()
    try:
        if source is None:
            print('弃用提示：正在使用内置频道配置，请改用 YT_CHANNEL_CONFIG。', file=sys.stderr)
            data = legacy()
            raw = json.dumps(data, sort_keys=True).encode()
        else:
            raw = source.read_bytes()
            data = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique)
        _validate(data)
        rows = data['episodes']['protected_episodes']
        for row in rows:
            if 'videoId' in row:
                row['video_id'] = row.pop('videoId')
        if (any(len({r[k] for r in rows}) != len(rows) for k in ('episode', 'video_id'))
                or any(int(r['slug'].split('-')[0][2:]) != r['episode'] for r in rows)):
            raise InvalidConfig('protected_episodes 身份重复或期号不符')
        base = source.parent if source else REPO
        for group in ('paths', 'postpublish', 'runtime', 'youtube'):
            for key in (('secret_dir',) if group == 'youtube' else data[group]):
                # 保留链接本身让调用方逐层 lstat；不能用 resolve 隐掉链接。
                path_value = base / data[group][key]
                if '..' in path_value.parts and any(p.is_symlink() for p in path_value.parents):
                    raise InvalidConfig(f'{group}.{key} 路径混用链接和上级目录')
                data[group][key] = os.path.abspath(path_value)
        if os.getenv('RAYCHUI_MEDIA_ROOT'):
            data['paths']['media_root'] = os.path.abspath(os.environ['RAYCHUI_MEDIA_ROOT'])
        return Channel(data, source, hashlib.sha256(raw).hexdigest())
    except InvalidConfig:
        raise
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        detail = exc.strerror if isinstance(exc, OSError) else '不能解析频道 JSON'
        raise InvalidConfig(detail) from exc


def load_channel(path=None):
    return resolve(path).data


@cache
def active():
    """CLI 进程只读一次，锁、路径和待审 SHA 必须来自同一份字节。"""
    try:
        channel = resolve()
    except InvalidConfig as exc:
        print(exc, file=sys.stderr)
        raise SystemExit(2) from None
    if channel.source:
        os.environ['YT_CHANNEL_CONFIG'] = str(channel.source)
        os.environ.setdefault('RAYCHUI_TMP', channel.data['runtime']['tmp'])
    return channel
