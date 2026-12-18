"""Choose a fresh root *before* the production modules bind their defaults."""
import os
from pathlib import Path
import tempfile

if not Path('/Volumes/MySSD').is_mount():
    raise RuntimeError('MySSD is not mounted')
_workspace = tempfile.TemporaryDirectory(dir=os.getenv('RAYCHUI_TMP') or '/Volumes/MySSD/80-Runtime/tmp')
root = Path(_workspace.name)
os.environ.update(STUDIO_B_ROOT=str(root), FLYWHEEL_ROOT=str(root / 'flywheel'),
                  STUDIO_B_TREES=str(root / 'trees'), TMPDIR=str(root), PYTHONDONTWRITEBYTECODE='1')
(root / 'tmp').mkdir()


def pytest_unconfigure(config):
    _workspace.cleanup()
