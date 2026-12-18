import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scoring import DIMS, HASHES, ROLES, adjudicate, task


def reports(digest):
    result = []
    for role, family in zip(ROLES, ('gpt', 'gemini')):
        report = task(role, '', digest)['report']
        report.update(model_family=family, has_audio_review=True, diffs=[])
        for value in report['dimensions'].values():
            value.update(score=8, comparison='与 v11 对比', evidence=[0, 2.5])
        result.append(report)
    return result


class ScoreTest(unittest.TestCase):
    def setUp(self):
        self.p, self.s = reports('f'*64)
        self.diff = dict(dimension=DIMS[0], t_start=0, t_end=2, observed='主体偏小', ref_episode='v11',
                         severity='S1', fix='放大主体')

    def test_real_refs(self):
        verified = json.loads(subprocess.check_output([HERE/'aesthetic', 'refs', '--verify']))
        self.assertTrue(verified['verified'])
        self.assertEqual(set(verified['references']), {'v11', 'ep02', 'ep09', 'ep12'})

    def test_invalid(self):
        for code, patch in [('E_SAME_MODEL_FAMILY', dict(model_family=' GPT ')),
                            ('E_NO_AUDIO_REVIEW', dict(has_audio_review=1)),
                            ('E_VIDEO_HASH_MISMATCH', dict(video_sha256='d'*64)),
                            ('E_REF_HASH_MISMATCH', dict(ref_hashes=dict(HASHES, ep09='e'*64)))]:
            with self.assertRaisesRegex(ValueError, code):
                adjudicate(self.p, dict(self.s, **patch))
        dim = self.p['dimensions'][DIMS[0]]
        dim.update(evidence=[1, 1])
        with self.assertRaisesRegex(ValueError, 'E_MISSING_EVIDENCE'):
            adjudicate(self.p, self.s)
        dim.update(evidence=[1, 2], score=5)
        with self.assertRaisesRegex(ValueError, 'E_MISSING_DIFFS'):
            adjudicate(self.p, self.s)

    def test_thresholds(self):
        self.assertEqual(adjudicate(self.p, self.s)['verdict'], 'PASS')
        self.p['dimensions'][DIMS[0]]['score'] = 9.5
        self.assertEqual(adjudicate(self.p, self.s)['dimensions'][DIMS[0]], 8.75)
        self.p['dimensions'][DIMS[0]]['score'] = 10
        self.assertTrue(adjudicate(self.p, self.s)['needs_human_spotcheck'])
        for report in (self.p, self.s):
            report['diffs'] = [dict(self.diff, severity='S2')]
            report['dimensions'][DIMS[0]]['score'] = 5.9
        self.assertEqual(adjudicate(self.p, self.s)['verdict'], 'FAIL')
        self.assertEqual(adjudicate(self.p, self.s, 7.5, 5.9)['verdict'], 'PASS')

    def test_confirm(self):
        self.p['diffs'] = [self.diff]
        self.s['diffs'] = [dict(self.diff, t_start=3, t_end=4)]
        self.assertFalse(adjudicate(self.p, self.s)['diffs'][0]['confirmed_by_both'])
        self.s['diffs'][0]['t_start'] = 1
        self.assertEqual(adjudicate(self.p, self.s)['rework_items'][0]['reason'], 'confirmed_S1')

    def test_prepare_blind(self):
        with tempfile.TemporaryDirectory(dir=os.getenv('RAYCHUI_TMP') or '/Volumes/MySSD/80-Runtime/tmp') as tmp:
            subprocess.check_output([HERE/'aesthetic', 'prepare', '--video', __file__, '--out', tmp])
            for role in ROLES:
                data = json.loads((Path(tmp)/role/'task.json').read_text())
                self.assertEqual(data['report']['reviewer_role'], role)
                self.assertIn('get_metadata', str(data))
                self.assertNotIn('primary', str(data))
