import json
from pathlib import Path
import re

from .store import timestamp

MACHINE = '3K-20261218RQCL'
MIN_SSIM = 0.97
FONTS = ('Anton-Regular.ttf', 'Caveat-Bold.ttf', 'Caveat-SemiBold.ttf',
         'Kalam-Bold.ttf', 'PermanentMarker-Regular.ttf')
WIN_FIELDS = ('schema', 'host_env', 'machine_name', 'tailscale_ip', 'data_root', 'browser_executable',
              'browser_version', 'font_hashes', 'benchmark_passed', 'benchmark_ssim_min',
              'checked_at_bj', 'expires_at_bj')
MAC_FIELDS = ('schema', 'myssd_mounted', 'myssd_free_gb', 'sleep_prevented', 'healthy', 'checked_at_bj')


def read_receipt(path):
    try:
        data = json.loads(path.read_text(encoding='utf8'))
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        return {}


def parity_reason(win, now):
    if win is None:
        return 'windows-parity.json missing'
    if win.get('machine_name') != MACHINE:
        return 'machine_name mismatch'
    if win.get('benchmark_passed') is not True:
        return 'benchmark_passed != true'
    minimum = win.get('benchmark_ssim_min')
    if type(minimum) not in (int, float) or not MIN_SSIM <= minimum <= 1:
        return f'benchmark_ssim_min must be in [{MIN_SSIM}, 1]'
    try:
        if timestamp(win.get('expires_at_bj')) <= now:
            return 'windows-parity expired'
        if timestamp(win.get('checked_at_bj')) > now:
            return 'checked_at_bj in future'
    except ValueError:
        return 'invalid parity timestamp'
    for field in WIN_FIELDS:
        if win.get(field) in (None, ''):
            return f'{field} missing'
    hashes = win['font_hashes']
    manifest = Path(__file__).resolve().parents[3] / 'channels/raychui/stage/media.sha256'
    try:
        expected = {Path(file).name: sha for sha, file in (line.split(maxsplit=1)
                    for line in manifest.read_text().splitlines() if ' stage/fonts/' in line and line.endswith('.ttf'))}
    except (OSError, ValueError):
        return 'font manifest unavailable'
    for name in FONTS:
        digest = hashes.get(name) if isinstance(hashes, dict) else None
        if not isinstance(digest, str) or not re.fullmatch('[a-fA-F0-9]{64}', digest) or digest.lower() != expected.get(name):
            return f'font_hashes mismatch: {name}'
    return None


def inspect(root, now):
    folder = root / 'infra'
    mac = read_receipt(folder / 'mac-health.json')
    reason = parity_reason(read_receipt(folder / 'windows-parity.json'), now)
    paused = mac is not None and (mac.get('healthy') is not True or mac.get('myssd_mounted') is False)
    public = {k: mac[k] for k in MAC_FIELDS if k in mac} if mac is not None else None
    return dict(mac_health=public, paused=paused, windows_allowed=not paused and reason is None,
                render_host=None if paused else ('mac' if reason else 'windows'),
                reason='mac-health unhealthy' if paused else reason)
