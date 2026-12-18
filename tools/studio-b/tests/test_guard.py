import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.orchestrator.cli import main
from src.orchestrator.state import State, brief, save
from src.paths import RUNTIME


@pytest.mark.parametrize('slug', ['ep14-agentic-engineering', 'ep15-codex-persistent-workflow',
                                  'ep16-gpt-6-3-post-training'])
def test_protected_before_db(slug, capsys):
    root = RUNTIME / 'protected'
    for action, extra in [('run', []), ('resume', []), ('gate', ['2', 'approve']), ('cleanup', []),
                          ('withdraw', ['sample']), ('init', ['--manual', '--topic', 'Hi', '--category', 'tool'])]:
        assert main([action, slug, *extra], root) == 2
        assert 'E_PROTECTED_EPISODE' in capsys.readouterr().err
    assert main(['status', slug], root) != 0  # No DB: status must not create one.
    assert not root.exists()


def test_machine_gate():
    root = RUNTIME / 'machine'
    slug = 'ep17-test'
    db = State(root)
    db.init(brief(slug, 'Test', 'tool'))
    with db.db:
        db.db.execute("UPDATE episodes SET stage='sample_gate'")
    db.db.close()
    folder = root / 'runs' / slug / 'v1'
    folder.mkdir()
    video = folder / 'sample.mp4'
    video.write_bytes(b'first')
    sha = hashlib.sha256(video.read_bytes()).hexdigest()
    report = dict(episode_slug=slug, revision=1, gate=2, verdict='pass', input_sha=sha)
    path = save(folder / 'gate2-report.json', report)
    args = ['gate', slug, '2', 'approve', '--policy', 'machine', '--input-sha', sha, '--report']
    assert main(args + [save(root / 'other.json', report)], root) == 2
    assert main(args + [save(Path(path), dict(report, input_sha='0' * 64))], root) == 20
    video.write_bytes(b'second')
    assert main(args + [save(Path(path), report)], root) == 20
    video.write_bytes(b'first')
    assert main(args + [path], root) == 0
    assert json.loads((folder / 'gate-2.json').read_text())['input_sha'] == sha
