"""照 src/orchestrator/pipeline.py script_voice 阶段的五项前检逐项调用，写 studio_b.prechecks.v1 回执。"""
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, '/Volumes/MySSD/10-Projects/apps/studio-b')
from src.quality import prechecks
from src.evidence.common import guard, save
ROOT = Path('/Volumes/MySSD/80-Runtime/studio-b'); slug = 'ep15-codex-persistent-workflow'; rev = int(sys.argv[1]) if len(sys.argv) > 1 else 1
run = ROOT / 'runs' / slug
data = Path('/Volumes/MySSD/10-Projects/apps/YT-studio/worktrees/ep15-codex-persistent-workflow/channels/raychui/episodes/ep15-codex-persistent-workflow/data')
guard(ROOT)
def hashes(raw):
    return dict(script_sha256=hashlib.sha256(raw).hexdigest(),
                audio_sha256=hashlib.sha256((run / 'voiceover.wav').read_bytes()).hexdigest(),
                captions_sha256=hashlib.sha256((run / 'captions.json').read_bytes()).hexdigest())
raw = (run / 'voiceover.txt').read_bytes(); script = raw.decode('utf8'); h = hashes(raw)
brief = json.loads((run / 'brief.json').read_text())
captions = json.loads((run / 'captions.json').read_text())
checks = [prechecks.check_script_length(script, brief['category']),
          prechecks.check_audio_length(run / 'voiceover.wav'), prechecks.check_glyphs(captions),
          prechecks.check_spelling({'script': script}, captions),
          prechecks.check_silence(slug, run / 'voiceover.wav', data, work_root=ROOT / 'checks-work', revision=rev)]
guard(ROOT)
print(json.dumps(checks, ensure_ascii=False, indent=1))
ok = all(c['verdict'] == 'pass' for c in checks) and h == hashes((run / 'voiceover.txt').read_bytes())
if not ok:
    sys.exit('前检未全绿，不写回执')
record = dict(schema='studio_b.prechecks.v1', episode_slug=slug, revision=rev, passed=True, checks=checks, **h)
(run / f'v{rev}').mkdir(exist_ok=True)
save(run / f'v{rev}' / 'prechecks.json', record)
save(run / 'prechecks.json', record)
print('写入', run / f'v{rev}' / 'prechecks.json')
