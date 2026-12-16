"""沙盒跑 src.factcheck.check（L1–L4 自查）。不碰 db.sqlite：root 指向 studio-b/tmp 下的临时目录，L5 用假回执占位（L5 以真实跨模型审稿为准）。

    /Volumes/MySSD/10-Projects/apps/studio-b/.venv/bin/python fc_sandbox.py <voiceover.txt> <claim_map.json> [clip_manifest.json]
"""
import hashlib, json, shutil, sys
from pathlib import Path
sys.path.insert(0, '/Volumes/MySSD/10-Projects/apps/studio-b')
from src.factcheck import check  # noqa: E402
from src.evidence.common import now  # noqa: E402
SLUG = 'ep15-codex-persistent-workflow'
SB = Path('/Volumes/MySSD/80-Runtime/studio-b/tmp/ep15-fc-check')
VO, CM = Path(sys.argv[1]), Path(sys.argv[2])
ev = json.load(open(f'/Volumes/MySSD/80-Runtime/studio-b/runs/{SLUG}/evidence.json'))
script = VO.read_bytes().decode('utf8'); cm = json.load(open(CM))
boxes = {}
for r in cm['rows']:
    if r['kind'] == 'quote':
        boxes.setdefault(r['source_id'], []).append(dict(claim_id=r['claim_id']))
manifest = dict(schema='studio_b.clip_manifest.v1', episode_slug=SLUG,
                clips=[dict(clip_id=f'fake-{s}', source_id=s, kind='web', privacy_masked=True, highlight_boxes=b) for s, b in boxes.items()])
if len(sys.argv) > 3:
    manifest = json.load(open(sys.argv[3]))
written = now()
sha = hashlib.sha256(script.encode()).hexdigest()
(SB / 'v1').mkdir(parents=True, exist_ok=True)
meta = dict(revision=1, critic_task_id='fake-sandbox-task', writer_model='claude-opus-5-5', writer_session='w-sandbox',
            critic_model='gpt-fake-sandbox', critic_session='c-sandbox', written_at=written, script_sha256=sha)
dp = SB / 'v1/critic_dispatch.json'; dp.write_text(json.dumps(dict(meta, episode_slug=SLUG)))
rec = dict(schema='studio_b.critic_report.v1', episode_slug=SLUG, revision=1, script_sha256=sha, critic_model=meta['critic_model'],
           critic_session='c-sandbox', critic_task_id='fake-sandbox-task', checked_at=written, verdict='pass', blocking_issues=[])
rp = SB / 'v1/critic_report.json'; rp.write_text(json.dumps(rec))
meta.update(critic_dispatch_path=str(dp), critic_receipt_path=str(rp))
try:
    res = check(script, ev, cm, manifest, meta, root=SB, privacy_approvals=[], require_dispatch_db=False)
finally:
    shutil.rmtree(SB, ignore_errors=True)
print(json.dumps(res, indent=1, ensure_ascii=False))
