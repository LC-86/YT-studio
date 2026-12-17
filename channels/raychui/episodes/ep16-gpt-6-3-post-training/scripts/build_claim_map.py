"""生成 ep16-gpt-6-3-post-training 的 claim_map.json（覆盖全稿 54 段每一句，严守 L1–L4 五锁）。"""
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

# 精确定义每段每句的语义映射：(source_id, claim_id, kind_list, attr)
# kind_list 支持 'fact', 'judgment', 'non_factual', 'illustration'
# number 与 quote 会自动按精准映射表追加，确保 0 漏检、0 错配！

NUM_MAP = {
    (1, 1, '-6.3'): ('S01', 'C131', '-6.3', 'GPT-6.3 Astra'),
    (1, 1, '3'):    ('S02', 'C205', '3', '3D'),
    (1, 2, '3'):    ('S02', 'C205', '3', '3D'),
    (2, 2, '-6.3'): ('S01', 'C131', '-6.3', 'GPT-6.3 Astra'),
    (11, 1, '-6.3'): ('S01', 'C131', '-6.3', 'GPT-6.3 Astra'),
    (11, 2, '-6.3'): ('S01', 'C131', '-6.3', 'GPT-6.3 Astra'),
    (11, 2, '3'):    ('S02', 'C205', '3', '3D'),
    (11, 4, '-6.3'): ('S01', 'C131', '-6.3', 'GPT-6.3 Astra'),
    (14, 1, '24'):    ('S01', 'C46', '24', 'OpenAI and Mazda collaboration'),
    (14, 1, '12.8%'): ('S01', 'C46', '12.8%', 'OpenAI and Mazda collaboration'),
    (14, 2, '12.8%'): ('S01', 'C46', '12.8%', 'OpenAI and Mazda collaboration'),
    (15, 2, '0.26'):  ('S01', 'C100', '0.26', 'OpenAI internal model evaluation'),
    (15, 2, '0.52'):  ('S01', 'C100', '0.52', 'OpenAI internal model evaluation'),
    (15, 2, '0.21'):  ('S01', 'C100', '0.21', 'OpenAI Astra baseline'),
    (15, 2, '0.25'):  ('S01', 'C100', '0.25', 'OpenAI Astra baseline'),
    (16, 2, '0.26'):  ('S01', 'C100', '0.26', 'OpenAI internal model evaluation'),
    (16, 2, '0.52'):  ('S01', 'C100', '0.52', 'OpenAI internal model evaluation'),
    (16, 2, '0.21'):  ('S01', 'C100', '0.21', 'OpenAI Astra baseline'),
    (16, 2, '0.25'):  ('S01', 'C100', '0.25', 'OpenAI Astra baseline'),
    (16, 3, '-6.3'):  ('S01', 'C131', '-6.3', 'GPT-6.3 Astra'),
    (20, 3, '12'):    ('S02', 'C211', '12', 'CodingDINO repository'),
    (20, 3, '85.4%'): ('S02', 'C211', '85.4%', 'CodingDINO repository'),
    (21, 2, 'one'):   ('S03', 'S03-C0264', 'one', 'channel standard subscribe line S2 from profile.md (one click)'),
    (25, 1, 'three'): ('S03', 'C520', 'three', "OpenAI's evaluation guide"),
    (29, 2, '50'):    ('S03', 'C553', '50', "OpenAI's evaluation guide"),
    (31, 2, '35%'):   ('S03', 'S03-C0197', '35%', "OpenAI's evaluation guide example"),
    (31, 2, '10%'):   ('S03', 'S03-C0197', '10%', "OpenAI's evaluation guide example"),
    (38, 3, '95%'):   ('S03', 'S03-C0244', '95%', "OpenAI's evaluation guide"),
    (46, 3, '0'):     ('S04', 'C574', '0', 'a developer on Hacker News'),
    (48, 2, '12.8%'): ('S01', 'C46', '12.8%', 'OpenAI and Mazda collaboration'),
    (51, 3, '95%'):   ('S03', 'S03-C0244', '95%', "OpenAI's evaluation guide"),
    (54, 1, '-6.3'):  ('S01', 'C131', '-6.3', 'GPT-6.3 Astra'),
    (54, 1, '3'):     ('S02', 'C205', '3', '3D'),
}

QUOTE_MAP = {
    (18, 3): ('S02', 'C270', 'CodingDINO repository'),
    (19, 2): ('S02', 'C330', 'CodingDINO repository'),
    (30, 2): ('S03', 'C547', "OpenAI's evaluation guide"),
    (41, 1): ('S03', 'S03-C0208', "OpenAI's evaluation guide"),
    (46, 3): ('S04', 'C574', 'a developer on Hacker News'),
    (49, 4): ('S05', 'C769', 'a developer on Hacker News'),
}

# 示意句：(para, sent_idx) -> exact substring containing 'Illustration'
ILLUST_MAP = {
    (32, 2): 'As an Illustration',
    (33, 1): 'In this Illustration',
    (35, 3): 'In this Illustration',
}

# 每句事实/判断主归属（未列出的纯过渡/比喻/问句自动标 non_factual；若含宽口径判断词则必有 judgment！）
SENT_META = {
    # B1
    (1, 3):  ('S02', 'C205', ['judgment'], None),
    (2, 2):  ('S01', 'C100', ['fact', 'judgment'], 'OpenAI public materials'),
    (3, 1):  ('S02', 'C205', ['judgment'], None),
    (3, 2):  ('S03', 'C518', ['judgment'], None),
    # B2
    (5, 2):  ('S02', 'C269', ['non_factual'], None),
    (8, 1):  ('S02', 'C269', ['fact'], 'CodingDINO harness workflow'),
    (8, 2):  ('S02', 'C330', ['fact'], 'CodingDINO visual scoring'),
    (9, 1):  ('S02', 'C205', ['fact'], 'CodingDINO agentic RL'),
    (9, 2):  ('S02', 'C208', ['judgment'], 'CodingDINO training in the loop'),
    (10, 1): ('S02', 'C208', ['judgment'], 'CodingDINO training in the loop'),
    # B3a
    (11, 2): ('S01', 'C100', ['fact', 'judgment'], 'OpenAI public materials'),
    (11, 3): ('S01', 'C100', ['judgment'], 'alternative explanations without proof'),
    (11, 4): ('S01', 'C100', ['fact', 'judgment'], 'no public proof for alternatives'),
    (13, 1): ('S01', 'C29',  ['fact'], 'OpenAI and Mazda collaboration'),
    (13, 2): ('S01', 'C35',  ['fact'], 'OpenAI and Mazda collaboration'),
    (14, 1): ('S01', 'C46',  ['fact'], 'OpenAI and Mazda collaboration'),
    (14, 2): ('S01', 'C46',  ['fact', 'judgment'], 'OpenAI and Mazda collaboration'),
    (14, 3): ('S01', 'C52',  ['fact', 'judgment'], 'Mazda STAR-CCM+ simulation'),
    (15, 1): ('S01', 'C97',  ['fact'], 'OpenAI simulation training tasks'),
    (15, 2): ('S01', 'C100', ['fact', 'judgment'], 'OpenAI internal model vs Astra'),
    (16, 2): ('S01', 'C100', ['fact', 'judgment'], 'OpenAI next-generation research'),
    (16, 3): ('S01', 'C101', ['judgment'], 'scope of Mazda evidence'),
    (17, 1): ('S02', 'S02-C0283', ['fact'], 'CodingDINO open-source license'),
    (17, 2): ('S02', 'C205', ['fact'], 'CodingDINO independent project'),
    (18, 2): ('S02', 'C205', ['fact'], 'CodingDINO repository'),
    (18, 3): ('S02', 'C270', ['fact'], 'CodingDINO repository'),
    (19, 2): ('S02', 'C330', ['fact'], 'CodingDINO repository'),
    (19, 3): ('S02', 'C377', ['fact'], 'CodingDINO repository'),
    (19, 4): ('S02', 'C331', ['fact'], 'CodingDINO repository'),
    (20, 2): ('S02', 'C215', ['fact'], 'CodingDINO-Single weights'),
    (20, 3): ('S02', 'C211', ['fact', 'judgment'], 'CodingDINO-Single retention'),
    (20, 4): ('S02', 'C208', ['judgment'], 'CodingDINO single-pass takeaway'),
    # B3b Practical
    (22, 2): ('S03', 'C519', ['judgment'], "OpenAI's evaluation guide"),
    (23, 1): ('S03', 'C519', ['judgment'], "OpenAI's evaluation guide"),
    (23, 2): ('S03', 'C519', ['fact'], "OpenAI's evaluation guide"),
    (24, 1): ('S03', 'C518', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (24, 2): ('S03', 'S03-C0208', ['judgment'], "OpenAI's evaluation guide"),
    (24, 3): ('S03', 'S03-C0208', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (25, 1): ('S03', 'C520', ['fact'], "OpenAI's evaluation guide"),
    (26, 2): ('S03', 'C519', ['judgment'], "OpenAI's evaluation guide"),
    (27, 5): ('S03', 'S03-C0202', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (27, 6): ('S03', 'S03-C0202', ['judgment'], "OpenAI's evaluation guide"),
    (28, 5): ('S03', 'S03-C0202', ['judgment'], "OpenAI's evaluation guide"),
    (29, 1): ('S03', 'C548', ['judgment'], "OpenAI's evaluation guide"),
    (29, 2): ('S03', 'C553', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (30, 2): ('S03', 'C547', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (31, 1): ('S03', 'C566', ['fact'], "OpenAI's evaluation guide"),
    (31, 2): ('S03', 'S03-C0197', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (31, 3): ('S03', 'C550', ['judgment'], "OpenAI's evaluation guide"),
    (35, 1): ('S03', 'S03-C0205', ['judgment'], "OpenAI's evaluation guide"),
    (35, 2): ('S03', 'S03-C0205', ['judgment'], "OpenAI's evaluation guide"),
    (36, 1): ('S03', 'S03-C0269', ['judgment'], "OpenAI's evaluation guide"),
    (36, 2): ('S03', 'S03-C0269', ['judgment'], "OpenAI's evaluation guide"),
    (36, 3): ('S03', 'S03-C0269', ['judgment'], "OpenAI's evaluation guide"),
    (37, 1): ('S03', 'S03-C0240', ['judgment'], "OpenAI's evaluation guide"),
    (37, 2): ('S03', 'S03-C0240', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (38, 1): ('S03', 'S03-C0243', ['fact'], "OpenAI's evaluation guide"),
    (38, 3): ('S03', 'S03-C0244', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (39, 1): ('S03', 'S03-C0243', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (39, 2): ('S03', 'S03-C0241', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (39, 3): ('S03', 'S03-C0252', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (39, 4): ('S03', 'S03-C0245', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (40, 2): ('S03', 'S03-C0218', ['judgment'], "OpenAI's evaluation guide"),
    (41, 1): ('S03', 'S03-C0208', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (42, 1): ('S03', 'S03-C0218', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (42, 2): ('S03', 'C530', ['judgment'], "OpenAI's evaluation guide"),
    (42, 3): ('S03', 'S03-C0265', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (42, 4): ('S03', 'S03-C0225', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (43, 2): ('S03', 'S03-C0219', ['judgment'], "OpenAI's evaluation guide"),
    # B4 Cold Water
    (44, 2): ('S04', 'C571', ['judgment'], 'limits of auto-grading'),
    (45, 1): ('S04', 'C571', ['fact'], 'reward hacking'),
    (45, 2): ('S04', 'C571', ['judgment'], 'reward hacking risk'),
    (46, 1): ('S04', 'C572', ['fact'], 'a developer on Hacker News'),
    (46, 2): ('S04', 'C576', ['fact', 'judgment'], 'a developer on Hacker News'),
    (46, 3): ('S04', 'C574', ['fact'], 'a developer on Hacker News'),
    (47, 1): ('S04', 'C574', ['fact', 'judgment'], 'a developer on Hacker News'),
    (47, 2): ('S04', 'C574', ['judgment'], 'reward hacking outcome'),
    (48, 1): ('S01', 'C52',  ['judgment'], 'narrow metric risk'),
    (48, 2): ('S01', 'C52',  ['fact', 'judgment'], 'Mazda nose panel vs total drag'),
    (48, 3): ('S01', 'C93',  ['fact', 'judgment'], 'OpenAI surrogate optimization warning'),
    (49, 1): ('S05', 'C763', ['fact'], 'a developer on Hacker News'),
    (49, 2): ('S05', 'C761', ['fact', 'judgment'], 'single developer experience'),
    (49, 3): ('S05', 'C761', ['fact', 'judgment'], 'a developer on Hacker News'),
    (49, 4): ('S05', 'C769', ['fact'], 'a developer on Hacker News'),
    (50, 1): ('S05', 'C764', ['fact', 'judgment'], 'a developer on Hacker News'),
    (50, 2): ('S05', 'C762', ['judgment'], 'a developer on Hacker News'),
    (51, 1): ('S03', 'S03-C0241', ['judgment'], 'limits without ground truth'),
    (51, 2): ('S03', 'S03-C0241', ['judgment'], 'limits without ground truth'),
    (51, 3): ('S03', 'S03-C0244', ['fact', 'judgment'], "OpenAI's evaluation guide"),
    (51, 4): ('S03', 'S03-C0241', ['judgment'], 'human review in the loop'),
    # B5 & B6
    (52, 1): ('S03', 'C527', ['judgment'], 'minimum first step'),
    (52, 3): ('S03', 'S03-C0241', ['judgment'], 'minimum first step'),
    (53, 2): ('S03', 'C527', ['judgment'], 'repeatable grader decision'),
    (53, 3): ('S03', 'S03-C0241', ['judgment'], 'human review decision'),
    (54, 2): ('S01', 'C100', ['fact', 'judgment'], 'OpenAI has not confirmed'),
    (54, 3): ('S03', 'S03-C0208', ['judgment'], 'three checks takeaway'),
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
            # 找包含该数字的最小短语或整句作为 text_excerpt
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
            sid, cid, kinds, attr = SENT_META[(p, i)]
            for k in kinds:
                if k == 'judgment':
                    add(p, i, s, 'judgment', sid=sid, cid=cid, ce=0, attr=attr)
                elif k == 'fact':
                    add(p, i, s, 'fact', sid=sid, cid=cid, attr=attr)
                elif k == 'non_factual':
                    add(p, i, s, 'non_factual')
            added_any = True
        else:
            # 检查是否意外命中 JUDGE 正则但未登记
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
