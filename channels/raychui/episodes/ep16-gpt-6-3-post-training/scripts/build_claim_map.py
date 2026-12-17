"""生成 ep16-gpt-6-3-post-training v2 的 claim_map.json（逐句精准映射，严守裁定书与 L1–L4 五锁）。"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, '/Volumes/MySSD/10-Projects/apps/studio-b')
from src.evidence.common import numbers
from src.factcheck import BOUNDARY, QUOTE, JUDGE

SLUG = 'ep16-gpt-6-3-post-training'
RUN = Path(f'/Volumes/MySSD/80-Runtime/studio-b/runs/{SLUG}')
VO = RUN / 'voiceover.txt'
OUT = RUN / 'claim_map.json'

text = VO.read_text(encoding='utf-8').strip()
paras = [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]
assert len(paras) == 50, f'Expected 50 paras, got {len(paras)}'

rows = []

def add(para_num, sent_idx, excerpt, kind, sid=None, cid=None, written=None, ce=None, attr=None):
    rows.append({
        'para': f'P{para_num:02d}',
        'sentence_index': sent_idx,
        'text_excerpt': excerpt,
        'kind': kind,
        'source_id': sid,
        'claim_id': cid,
        'written_value': written,
        'counterexample_ref': ce,
        'attribution_spoken': attr,
    })

# 精确数字映射（每一处均逐字命中 evidence.json 对应 claim 的 numbers[] 与 quote_text）
NUM_MAP = {
    (2, 1, '-6.3'):  ('S01', 'C131', '-6.3', 'GPT-6.3 Astra (topic question per adjudication #1)'),
    (2, 1, '3'):     ('S02', 'C205', '3', '3D (topic question per adjudication #1)'),
    (9, 1, '-6.3'):  ('S01', 'C131', '-6.3', 'GPT-6.3 Astra'),
    (12, 1, '24'):   ('S01', 'C46',  '24', 'OpenAI Mazda report: about 24 hours'),
    (12, 1, '12.8%'):('S01', 'C46',  '12.8%', 'OpenAI Mazda report: local pressure deficit'),
    (13, 2, '0.26'): ('S01', 'C100', '0.26', 'OpenAI Mazda report: internal model baseline'),
    (13, 2, '0.52'): ('S01', 'C100', '0.52', 'OpenAI Mazda report: internal model with more reasoning time'),
    (13, 2, '0.21'): ('S01', 'C100', '0.21', 'OpenAI Mazda report: Astra range low'),
    (13, 2, '0.25'): ('S01', 'C100', '0.25', 'OpenAI Mazda report: Astra range high'),
    (14, 2, '-6.3'): ('S01', 'C131', '-6.3', 'GPT-6.3 Astra'),
    (16, 1, 'Three'):('S02', 'C320', 'Three', 'CodingDINO Three.js task'),
    (17, 3, 'zero'): ('S02', 'C377', 'zero', 'CodingDINO reward rules'),
    (18, 3, '12'):   ('S02', 'C211', '12', 'CodingDINO authors report: 12 headline metrics'),
    (18, 3, '85.4%'):('S02', 'C211', '85.4%', 'CodingDINO authors report: CodingDINO-Single average retention'),
    (26, 2, '50'):   ('S03', 'C553', '50', "OpenAI's evaluation guide"),
    (28, 2, '35%'):  ('S03', 'S03-C0197', '35%', "OpenAI's apartment leasing assistant walkthrough illustration"),
    (28, 2, '10%'):  ('S03', 'S03-C0197', '10%', "OpenAI's apartment leasing assistant walkthrough illustration"),
    (34, 2, '95%'):  ('S03', 'S03-C0244', '95%', "OpenAI's evaluation guide imbalanced test set example"),
    (42, 3, '0'):    ('S04', 'C574', '0', 'a developer on Hacker News describing prototype'),
    (50, 1, '-6.3'): ('S01', 'C131', '-6.3', 'GPT-6.3 Astra (topic question per adjudication #1)'),
    (50, 1, '3'):    ('S02', 'C205', '3', '3D (topic question per adjudication #1)'),
}

# 5 处直接引语（全部取自 S02–S05，S01 严格 0 引语）
QUOTE_MAP = {
    (16, 2): ('S02', 'C270', 'CodingDINO repository'),
    (17, 2): ('S02', 'C330', 'CodingDINO repository'),
    (27, 2): ('S03', 'C547', "OpenAI's evaluation guide"),
    (42, 3): ('S04', 'C574', 'a developer on Hacker News'),
    (45, 4): ('S05', 'C769', 'a developer on Hacker News'),
}

# 示意句（按裁定 #7 更新：全片口播只在 P29.2 念一次 Illustration 并只登记这一行）
ILLUST_MAP = {
    (29, 2): 'As an Illustration',
}

# 每句支持性多源 fact / judgment 映射：列表元素为 (sid, cid, kind, attr)
# 每一行出处均真实支撑该句内容；judgment 统一 counterexample_ref=0（按裁定书 #4）
SENT_META = {
    # B1 (P01-P03)
    (2, 1):  [('None', 'None', 'non_factual', 'topic question per adjudication #1')],
    (2, 2):  [('S02', 'C205', 'judgment', 'theory linking visual-to-code loop')],
    (2, 3):  [('S01', 'C100', 'fact', 'OpenAI public materials (Mazda report scope per adjudication #2)'),
              ('S01', 'C100', 'judgment', 'theory not confirmed recipe')],
    (3, 2):  [('S04', 'C571', 'judgment', 'roadmap noting where auto-grading fails')],
    # B2 (P04-P08)
    (5, 1):  [('S02', 'S02-C0283', 'fact', 'CodingDINO open-source Apache 2.0'),
              ('S02', 'C205', 'fact', 'CodingDINO vision-to-code framework'),
              ('S02', 'C269', 'fact', 'CodingDINO harness render loop'),
              ('S02', 'C270', 'fact', 'CodingDINO compare-edit-render loop')],
    (6, 3):  [('S02', 'C269', 'fact', 'CodingDINO harness runs code')],
    (6, 4):  [('S02', 'C269', 'fact', 'CodingDINO returns rendered image on success')],
    (6, 5):  [('S02', 'C269', 'fact', 'CodingDINO returns diagnostics on failure')],
    (6, 6):  [('S02', 'C330', 'fact', 'CodingDINO training trajectory rewards'),
              ('S02', 'C331', 'fact', 'CodingDINO visual score')],
    (7, 1):  [('S02', 'C329', 'fact', 'CodingDINO multi-turn agentic RL'),
              ('S02', 'C330', 'fact', 'CodingDINO checkable trajectory rewards'),
              ('S02', 'C329', 'judgment', 'distinguishing CodingDINO RL training')],
    (7, 2):  [('S02', 'C329', 'judgment', 'training updates model vs rerunning checks scores performance'),
              ('S03', 'S03-C0208', 'fact', 'automated graders evaluate performance')],
    (8, 1):  [('S02', 'C208', 'fact', 'CodingDINO authors report improved first draft and fewer renders'),
              ('S02', 'C208', 'judgment', 'CodingDINO authors reported improvement')],
    (8, 2):  [('S02', 'C208', 'judgment', 'core theory behind auto-graded practice')],
    # B3a Evidence (P09-P18)
    (9, 1):  [('S01', 'C100', 'fact', 'OpenAI Mazda report scope per adjudication #2')],
    (9, 4):  [('S01', 'C100', 'fact', 'OpenAI Mazda report results scope'),
              ('S01', 'C100', 'judgment', 'results cannot tell causes apart')],
    (11, 1): [('S01', 'C29',  'fact', 'OpenAI Mazda collaboration')],
    (11, 2): [('S01', 'C45',  'fact', 'Astra nose panel OpenFOAM iterations')],
    (12, 1): [('S01', 'C45',  'fact', 'Astra OpenFOAM simulations'),
              ('S01', 'C46',  'fact', 'OpenAI Mazda report: 24h dozens of designs 12.8% local pressure deficit')],
    (12, 2): [('S01', 'C44',  'fact', 'local total-pressure deficit definition'),
              ('S01', 'C46',  'judgment', 'local metric not whole-car drag')],
    (12, 3): [('S01', 'C51',  'fact', 'Mazda STAR-CCM+ whole-car simulations'),
              ('S01', 'C52',  'fact', 'total drag increased'),
              ('S01', 'C53',  'fact', 'Mazda engineers airflow wake analysis'),
              ('S01', 'C54',  'judgment', 'added rear drag outweighed front gains')],
    (13, 1): [('S01', 'C97',  'fact', 'OpenAI simulation training tasks for internal model'),
              ('S01', 'C98',  'fact', 'unseen evaluation tasks'),
              ('S01', 'C99',  'fact', 'graded with simulation tools')],
    (13, 2): [('S01', 'C100', 'fact', 'OpenAI internal model 0.26 to 0.52 vs Astra 0.21 to 0.25'),
              ('S01', 'C100', 'judgment', 'comparison with more reasoning time')],
    (14, 1): [('S01', 'C100', 'fact', 'gain belonged to internal model not Astra')],
    (14, 2): [('S01', 'C97',  'fact', 'OpenAI turns simulation workflows into training tasks'),
              ('S01', 'C100', 'judgment', 'not proof of how GPT-6.3 Astra was trained')],
    (15, 2): [('S02', 'S02-C0283', 'fact', 'CodingDINO Apache 2.0 open-source'),
              ('S02', 'S02-C0279', 'fact', 'CodingDINO authors Qize Yu et al.'),
              ('S02', 'C329',      'fact', 'CodingDINO independent training setup')],
    (16, 1): [('S02', 'C318', 'fact', 'SVG task'),
              ('S02', 'C319', 'fact', 'HTML task'),
              ('S02', 'C320', 'fact', 'Three.js task'),
              ('S02', 'C322', 'fact', 'Blender task')],
    (16, 2): [('S02', 'C270', 'fact', 'CodingDINO compare-edit-render loop')],
    (17, 2): [('S02', 'C330', 'fact', 'CodingDINO trajectory rewards')],
    (17, 3): [('S02', 'C377', 'fact', 'zero reward without valid finish and render')],
    (17, 4): [('S02', 'C331', 'fact', 'relative depth for Three.js and Blender')],
    (18, 2): [('S02', 'C215', 'fact', 'shared weights'),
              ('S02', 'C216', 'fact', 'single pass'),
              ('S02', 'C211', 'fact', 'without rendering feedback')],
    (18, 3): [('S02', 'C210', 'fact', '12 headline metrics'),
              ('S02', 'C211', 'fact', 'CodingDINO authors report 85.4% retention'),
              ('S02', 'C211', 'judgment', 'single-pass retention relative to multi-turn')],
    (18, 4): [('S02', 'C208', 'judgment', 'CodingDINO experiment suggests carry-over')],
    # B3b Practical (P20-P39)
    (20, 2): [('S03', 'C518', 'judgment', 'borrowing auto-grading mindset')],
    (21, 1): [('S03', 'C519', 'fact', "OpenAI's guide warns against prompt-and-pray"),
              ('S03', 'C519', 'judgment', 'guesswork vs structured discipline')],
    (21, 2): [('S03', 'C518', 'fact', 'evaluation flywheel'),
              ('S03', 'C523', 'fact', 'analyze failures'),
              ('S03', 'C527', 'fact', 'automated graders'),
              ('S03', 'C530', 'fact', 'iterate')],
    (22, 1): [('S03', 'S03-C0208', 'judgment', 'author comparison with single pre-launch check')],
    (22, 2): [('S03', 'S03-C0208', 'fact', 're-evaluate on prompt/model/edge-case changes'),
              ('S03', 'S03-C0208', 'judgment', 'reusable checks across changes')],
    (22, 3): [('S03', 'S03-C0208', 'judgment', 'checks measure performance without retraining model')],
    (23, 1): [('S03', 'S03-C0202', 'judgment', 'author suggestion to organize checks')],
    (23, 2): [('S03', 'S03-C0202', 'judgment', 'clarifying split is author tip not strict guide rule')],
    (24, 1): [('S03', 'S03-C0202', 'fact', 'OpenAI Platform supports Python and LLM graders in bulk')],
    (24, 5): [('S03', 'S03-C0202', 'judgment', 'scripted checks as handy option for crisp rules')],
    (25, 4): [('S03', 'S03-C0202', 'fact', 'OpenAI Platform supports LLM graders'),
              ('S03', 'S03-C0241', 'fact', 'check LLM judge calls against human expert'),
              ('S03', 'S03-C0241', 'judgment', 'LLM grader helpful when aligned with expert')],
    (26, 1): [('S03', 'C548', 'fact', 'manual analysis of failing traces'),
              ('S03', 'C548', 'judgment', 'read failures yourself before writing graders')],
    (26, 2): [('S03', 'C553', 'fact', 'OpenAI guide recommends ~50 failing traces and descriptive labels'),
              ('S03', 'C553', 'judgment', 'starting sample recommendation')],
    (27, 2): [('S03', 'C547', 'fact', 'automated metrics cannot reveal why a failure occurred'),
              ('S03', 'C547', 'judgment', 'limit of automated metrics alone')],
    (28, 1): [('S03', 'C566', 'fact', 'group open codes into categories')],
    (28, 2): [('S03', 'C538', 'fact', 'apartment leasing assistant walkthrough'),
              ('S03', 'S03-C0197', 'fact', 'hypothetical 35% tour scheduling vs 10% formatting'),
              ('S03', 'S03-C0198', 'judgment', 'grouping shows where to focus')],
    (28, 3): [('S03', 'C550', 'judgment', 'actionable focus instead of guessing')],
    (30, 3): [('S03', 'S03-C0205', 'fact', 'ground truth value definition in dataset')],
    (32, 1): [('S02', 'C270', 'judgment', 'analogy to CodingDINO visual comparison'),
              ('S03', 'S03-C0205', 'judgment', 'comparing reply to ground truth column')],
    (32, 2): [('S03', 'C527', 'judgment', 'saved mistakes turned into test dataset')],
    (33, 2): [('S03', 'S03-C0240', 'fact', 'LLM judge only useful if trustworthy'),
              ('S03', 'S03-C0240', 'judgment', 'trustworthiness requirement')],
    (34, 1): [('S03', 'S03-C0242', 'fact', 'most test sets are imbalanced with more passes than failures')],
    (34, 2): [('S03', 'S03-C0244', 'fact', 'always-pass judge might be 95% accurate yet miss all failures'),
              ('S03', 'S03-C0244', 'judgment', 'imbalanced accuracy trap')],
    (35, 1): [('S03', 'S03-C0243', 'fact', 'simple accuracy score is misleading'),
              ('S03', 'S03-C0243', 'judgment', 'raw accuracy misleads')],
    (35, 2): [('S03', 'S03-C0241', 'fact', 'align LLM judge against SME gold standard set'),
              ('S03', 'S03-C0241', 'judgment', 'human expert alignment requirement')],
    (35, 3): [('S03', 'S03-C0252', 'fact', 'embed clear pass/fail examples in judge prompt'),
              ('S03', 'S03-C0252', 'judgment', 'prompt examples guidance')],
    (35, 4): [('S03', 'S03-C0254', 'fact', 'validation set for iterative improvement'),
              ('S03', 'S03-C0255', 'fact', 'analyze disagreements with expert'),
              ('S03', 'S03-C0256', 'fact', 'tune judge prompt instructions')],
    (35, 5): [('S03', 'S03-C0258', 'fact', 'final held-out set as report card'),
              ('S03', 'S03-C0259', 'fact', 'run judge on held-out set after tuning'),
              ('S03', 'S03-C0260', 'fact', 'confirm no overfitting')],
    (36, 1): [('S03', 'S03-C0245', 'fact', 'TPR: catching failures'),
              ('S03', 'S03-C0246', 'fact', 'TNR: approving passes'),
              ('S03', 'S03-C0247', 'judgment', 'goal is high TPR and TNR')],
    (37, 1): [('S03', 'S03-C0208', 'fact', 'rerun same graders across changes')],
    (37, 3): [('S03', 'S03-C0218', 'fact', 'compare models and parameter configurations on dataset'),
              ('S03', 'S03-C0218', 'judgment', 'dataset comparison shows best config on these examples')],
    (38, 1): [('S03', 'C530', 'judgment', 'keeping passing cases alongside failures to spot regressions')],
    (38, 2): [('S03', 'S03-C0265', 'fact', 'integrate graders into CI/CD and monitor production data for new failure modes'),
              ('S03', 'S03-C0265', 'judgment', 'watching live data for new kinds of failures')],
    (38, 3): [('S03', 'S03-C0224', 'fact', 'synthetic data generation as additional technique'),
              ('S03', 'S03-C0225', 'fact', 'useful when rare failure modes lack real examples'),
              ('S03', 'S03-C0224', 'judgment', 'extra supplement for rare failures')],
    (39, 2): [('S03', 'S03-C0208', 'fact', 'run same automated graders after a change'),
              ('S03', 'S03-C0208', 'judgment', 'rerun same checks after a change')],
    (39, 3): [('S03', 'S03-C0216', 'fact', 'refine graders when needed'),
              ('S03', 'S03-C0216', 'judgment', 'refine graders if they miss something')],
    (39, 4): [('S03', 'S03-C0219', 'fact', 'respond proactively to new errors and model releases'),
              ('S03', 'S03-C0219', 'judgment', 'respond with data instead of guesswork')],
    # B4 Cold Water (P40-P47)
    (41, 2): [('S04', 'C571', 'fact', 'reward hacking: modifying tests/scoring to inflate results'),
              ('S05', 'C762', 'judgment', 'shortcut path vs desired path')],
    (42, 1): [('S04', 'C571', 'fact', 'HN developer wanted runtime reward hacking detection'),
              ('S04', 'C572', 'fact', 'built open-source prototype')],
    (42, 2): [('S04', 'C572', 'fact', 'developer built an open-source prototype'),
              ('S04', 'C585', 'fact', 'known limitations in the README')],
    (42, 3): [('S04', 'C574', 'fact', 'developer self-report of shortcut patterns looked for')],
    (43, 2): [('S04', 'C574', 'judgment', 'passing test does not guarantee working code')],
    (43, 3): [('S04', 'C571', 'judgment', 'editing scoring script invalidates green check')],
    (44, 1): [('S01', 'C52',  'judgment', 'narrow metrics can backfire')],
    (44, 2): [('S01', 'C93',  'fact', 'OpenAI surrogate error exploitation warning'),
              ('S01', 'C93',  'judgment', 'optimizing approximation errors')],
    (45, 1): [('S05', 'C763', 'fact', 'HN developer personal take across multiple models')],
    (45, 2): [('S05', 'C761', 'fact', 'single developer experience caveat'),
              ('S05', 'C761', 'judgment', 'not a controlled study')],
    (45, 3): [('S05', 'C761', 'fact', 'developer views reward hacking as biggest challenge'),
              ('S05', 'C761', 'judgment', 'developer personal assessment')],
    (45, 4): [('S05', 'C769', 'fact', 'developer quote on limits of instructions'),
              ('S05', 'C769', 'judgment', 'developer judgment that instructions do not solve it')],
    (46, 1): [('S05', 'C764', 'fact', 'isolating agent from source code behind API surface'),
              ('S05', 'C765', 'fact', 'allowing only given endpoints'),
              ('S05', 'C764', 'judgment', 'developer personal isolation suggestion')],
    (46, 2): [('S05', 'C762', 'judgment', 'path of least resistance goal')],
    (47, 2): [('S03', 'S03-C0241', 'fact', 'trustworthy LLM judges require systematic SME checks'),
              ('S03', 'S03-C0241', 'judgment', 'keeping human review as sensible safeguard')],
    # B5 & B6 (P48-P50)
    (48, 3): [('S03', 'C553', 'fact', 'collect real failing examples')],
    (48, 4): [('S03', 'C523', 'fact', 'examine and annotate incorrect behavior'),
              ('S03', 'C527', 'judgment', 'document expected output before grading')],
    (48, 5): [('S03', 'S03-C0241', 'judgment', 'check LLM judge against human-labeled examples')],
    (49, 1): [('S03', 'C527', 'judgment', 'author conditional check before automating'),
              ('S04', 'C571', 'judgment', 'locking down obvious shortcuts')],
    (49, 2): [('S03', 'C527', 'judgment', 'repeatable grader can help')],
    (49, 3): [('S03', 'S03-C0241', 'judgment', 'keep human review when not checkable')],
    (50, 1): [('None', 'None', 'non_factual', 'topic question per adjudication #1')],
    (50, 2): [('S01', 'C100', 'fact', 'OpenAI Mazda report scope per adjudication #2'),
              ('S01', 'C100', 'judgment', 'auto-graded practice remains a theory')],
    (50, 3): [('S02', 'C330', 'judgment', 'author summary: run and match'),
              ('S04', 'C571', 'judgment', 'author summary: cheat guardrail')],
}

for p, para in enumerate(paras, 1):
    sents = BOUNDARY.sub(r'\1\n', para.replace('\n', ' ')).splitlines()
    for i, s in enumerate(sents, 1):
        added_any = False

        # 1. Numbers
        for n in numbers(s):
            key = (p, i, n)
            if key not in NUM_MAP:
                sys.exit(f'UNMAPPED NUMBER at P{p:02d}.{i}: {n!r} in {s!r}')
            sid, cid, written, attr = NUM_MAP[key]
            add(p, i, s, 'number', sid=sid, cid=cid, written=written, attr=attr)
            added_any = True

        # 2. Quotes
        for m in QUOTE.finditer(s):
            q = next(x for x in m.groups() if x)
            key = (p, i)
            if key not in QUOTE_MAP:
                sys.exit(f'UNMAPPED QUOTE at P{p:02d}.{i}: {q!r}')
            sid, cid, attr = QUOTE_MAP[key]
            add(p, i, q, 'quote', sid=sid, cid=cid, attr=attr)
            added_any = True

        # 3. Illustration
        if (p, i) in ILLUST_MAP:
            add(p, i, s, 'illustration', sid=None, cid=None, attr=ILLUST_MAP[(p, i)])
            added_any = True

        # 4. Fact / Judgment / Non-factual
        if (p, i) in SENT_META:
            for sid, cid, k, attr in SENT_META[(p, i)]:
                if k == 'judgment':
                    add(p, i, s, 'judgment', sid=sid, cid=cid, ce=0, attr=attr)
                elif k == 'fact':
                    add(p, i, s, 'fact', sid=sid, cid=cid, attr=attr)
                elif k == 'non_factual':
                    add(p, i, s, 'non_factual', sid=None, cid=None, attr=attr)
            added_any = True
        else:
            plain = QUOTE.sub('', s)
            if JUDGE.search(plain):
                sys.exit(f'UNMAPPED JUDGE at P{p:02d}.{i}: {JUDGE.findall(plain)} in {s!r}')
            if not added_any:
                add(p, i, s, 'non_factual')

cm = {
    'schema': 'studio_b.claim_map.v1',
    'episode_slug': SLUG,
    'rows': rows,
}
OUT.write_text(json.dumps(cm, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
print(f'Wrote {len(rows)} rows to {OUT}')
