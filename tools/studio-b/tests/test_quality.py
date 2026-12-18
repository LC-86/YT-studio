import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4
import shutil
import tempfile

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.quality import motion_gate as gate
from src.quality import prechecks as pre


@pytest.fixture(scope="module")
def tmp_path():
    root = Path(tempfile.mkdtemp(prefix="b6-", dir=pre.RUNTIME / 'tmp'))
    try:
        yield root
    finally:
        shutil.rmtree(root)


@pytest.fixture(autouse=True)
def forbid_default_root(monkeypatch):
    monkeypatch.setattr(pre, "WORK", Path("/invalid-b6-root"))


@pytest.fixture
def work(tmp_path):
    return pre.checks_work_dir("b6-test-" + uuid4().hex, work_root=tmp_path / "checks-work")


@pytest.mark.parametrize('word,expected', [('ChatGPT', None), ('→', 'glyph'), ('ChatGTP', 'residue')])
def test_raychui_captions(word, expected):
    captions = {'version': 1, 'sentences': [{'lines': [[{'text': 'First'}]]},
                {'lines': [[{'text': 'Try'}, {'text': word, 'start': 1, 'end': 2}]]}]}
    for key, check in [('glyph', pre.check_glyphs(captions)),
                       ('residue', pre.check_spelling({'script': 'Try ChatGPT'}, captions))]:
        if key == expected:
            issue, = check['issues']
            assert check['verdict'] == 'reject' and issue[key] == word
            assert (issue['source'], issue['line'], issue['column']) == ('captions.json', 2, 5)
        else:
            assert check['verdict'] == 'pass'


@pytest.mark.parametrize('has_words', [True, False])
def test_silence_before_storyboard(work, monkeypatch, has_words):
    data = work / 'data'
    data.mkdir()
    fixture = pre.CHANNEL / 'stage/fixtures/minimal'
    if has_words:
        (data / 'words.json').write_text('[]')
    before = {p.name: p.read_bytes() for p in data.iterdir()}
    monkeypatch.setattr(pre, 'check_audio_length', lambda audio: {'duration_sec': 600.5})
    reports = []
    def run(cmd, **kwargs):
        report = Path(cmd[-1])
        reports.append(report)
        stub = Path(cmd[cmd.index('--data') + 1])
        assert stub == report / 'stub_data'
        assert (stub / 'layout.json').read_bytes() == (fixture / 'layout.json').read_bytes()
        assert (stub / 'words.json').read_bytes() == ((data if has_words else fixture) / 'words.json').read_bytes()
        route = json.loads((stub / 'route.json').read_text())
        assert route['duration'] == route['camera']['keys'][-1]['t'] == 600.5
        assert route['zig']['path'][-1]['t'] == route['zig']['actions'][-1]['end'] == 600.5
        metric = dict(id='mid-silence', maximum=.8, value=.4, passed=True, moments=[])
        (report / 'look.json').write_text(json.dumps({'metrics': [metric]}))
        return subprocess.CompletedProcess(cmd, 0)
    monkeypatch.setattr(subprocess, 'run', run)
    assert pre.check_silence(work.name, 'a.wav', data, work_root=work.parent)['longest_sec'] == .4
    assert not reports[0].exists()
    assert {p.name: p.read_bytes() for p in data.iterdir()} == before


def test_live_glyphs():
    issues = pre.check_glyphs({"subtitle": "X\na→←✓", "canvas": "✗™€🙂"})["issues"]
    assert "".join(i["glyph"] for i in issues) == "→←✓✗™€🙂"
    assert (issues[0]["line"], issues[0]["column"], issues[0]["offset"]) == (2, 2, 3)
    assert issues[-1]["source"] == "canvas" and issues[-1]["suggestion"] == "手绘"
    assert not pre.check_glyphs({"safe": "".join(i["suggestion"] for i in issues[:-1])})["issues"]


@pytest.mark.parametrize("value", [0.8, 1.25])
def test_silence(tmp_path, monkeypatch, value):
    root = tmp_path / "checks-work"
    work = root / "silence" / "v2"
    data = pre.CHANNEL / 'stage/fixtures/minimal'
    def run(cmd, **kwargs):
        assert cmd[0].endswith("/checks/check")
        assert cmd[1:6] == ["look", "--video", "a.wav", "--data", str(data)]
        assert kwargs["env"]["RAYCHUI_CHECKS_WORK"] == str(work)
        for key in ("RAYCHUI_TMP", "TMPDIR", "UV_CACHE_DIR", "npm_config_cache"):
            assert Path(kwargs["env"][key]).is_relative_to(work)
        report = Path(cmd[-1])
        assert report.parent == work
        metric = dict(id="mid-silence", maximum=.8, value=value, passed=value <= .8,
                      moments=[] if value <= .8 else [dict(start=7, end=7+value)])
        (report / "look.json").write_text(json.dumps({"metrics": [dict(id="camera"), metric]}))
        return subprocess.CompletedProcess(cmd, 1)
    monkeypatch.setattr(subprocess, "run", run)
    checked = pre.check_silence("silence", "a.wav", data, work_root=root, revision=2)
    assert checked["audio_track_role"] == "unpaced_master"
    assert checked["exit_code"] == (13 if value > .8 else 0)
    if value > .8:
        assert checked["issues"] == [dict(start_sec=7, end_sec=8.25)]
    assert [p.name for p in work.iterdir()] == [".studio_b_work"]


def test_failed_check_never_passes(work, monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess([], 2, stderr="bad"))
    with pytest.raises(RuntimeError):
        pre.check_silence(work.name, "a.wav", pre.CHANNEL / 'stage/fixtures/minimal', work_root=work.parent)


def test_voice_and_subtitles(work):
    path = work / "voiceover.en.txt"
    path.write_text("Let’s dive in. {{price}}")
    issues = pre.check_spelling({"script": "Clawd ChatGTP"}, {"sub": "Clawd [NAME]"},
                                voiceover_path=path)["issues"]
    assert sorted(i["residue"] for i in issues) == sorted(["ChatGTP", "Clawd", "[NAME]", "Let’s dive in", "{{price}}"])
    assert not pre.check_spelling({"vo": "Clawd and Sah-way"}, {"sub": "Claude and Sawe"})["issues"]


@pytest.mark.parametrize("category,lo,hi", [("hot",1584,1936), ("principle",1760,2288), ("tool",1936,2640)])
def test_script(category, lo, hi):
    for count in (lo-1, lo, hi, hi+1):
        r = pre.check_script_length("don't " * count, category)
        assert r["estimated_sec"] == count * 60 / 176
        assert r["exit_code"] == (0 if lo <= count <= hi else 13)


@pytest.mark.parametrize("seconds,code", [(539.99,13), (540,0), (900,0), (900.01,13)])
def test_runtime(seconds, code):
    assert pre.check_audio_length(seconds)["exit_code"] == code


def test_cleanup(work):
    (work / "proxy").touch()
    for done, refs in [(False, []), (True, ["proxy"]), (True, None)]:
        assert not pre.cleanup_checks_work(work.name, work_root=work.parent, final_review=done, references=refs)
        assert work.exists()
    assert pre.cleanup_checks_work(work.name, work_root=work.parent, final_review=True, references=[])
    assert not work.exists()


def test_traversal_and_link(work):
    link = work.with_name(work.name+"-link")
    link.symlink_to(work)
    try:
        for slug in ["..", ".", "../other", str(work), link.name, ""]:
            with pytest.raises(ValueError):
                pre.cleanup_checks_work(slug, work_root=work.parent, final_review=True, references=[])
        assert work.exists()
    finally:
        link.unlink()


def board(kind="C_pan"):
    return [dict(trigger="point", target="box", before_state="left", after_state="right",
                 start_sec=t, end_sec=t+10, change_class_expected=kind) for t in [0,10]]


def test_storyboard():
    d = dict(variant="maze")
    assert gate.check_storyboard(board(), 20, d)["error_code"] == gate.CD
    good = board("B_spatial")
    assert gate.check_storyboard(good, 20, d, d)["verdict"] == "reject"
    r = gate.check_storyboard(good, 20, d, dict(variant="map"))
    assert r["pacing"] == "advisory_only" and r["verdict"] == "pass"
    for field in ("trigger","target","before_state","after_state","change_class_expected"):
        bad = board("A_state")
        del bad[0][field]
        assert gate.check_storyboard(bad, 20, d)["verdict"] == "reject"


def beat(t, kind="A_state", **kwargs):
    return dict(dict(start_sec=t, end_sec=t+1, change_class=kind, note="arrow drawn",
                     grouped_elements=1, mute_comprehensible=True), **kwargs)


def log(role="primary"):
    return dict(schema="studio_b.review_log.v1", episode_slug="ep13", stage="sample",
                reviewer_role=role, reviewer_model="gemini" if role=="primary" else "codex/gpt",
                review_mode="native_full_av", reviewed_at="2026-12-14T15:45:00+08:00",
                media_meta=dict(source_path="sample.mp4", duration_sec=30, size_bytes=1234),
                beats=[beat(0),beat(10,"B_spatial"),beat(20)], verdict="pass", max_consecutive_cd_sec=0)


def test_dual_json(work):
    paths = []
    for role in ("primary", "secondary"):
        path = work / (role+".json")
        path.write_text(json.dumps(log(role)))
        paths.append(path)
    assert gate.score_reviews(*paths, ["writer","director"], duration_sec=30)["verdict"] == "pass"


def test_merge_across_boundary():
    r = gate.measure([beat(9.5), beat(9.7), beat(10), beat(10.01,"D_swap",grouped_elements=3)], 30)
    assert r["change_count"] == 2 and r["groups"][0]["grouped_elements"] == 3
    assert r["cd_runs"] == [[10,30]]


def test_cd_and_empty_tail():
    s = log("secondary")
    s.update(beats=[beat(0), beat(10,"C_pan"), beat(19,"D_swap")], verdict="reject",
             max_consecutive_cd_sec=20, rework_orders=[gate.order(10,30,gate.CD,"补画")])
    r = gate.score_reviews(log(), s, "writer", duration_sec=30)
    assert r["error_code"] == gate.CD and r["max_consecutive_cd_sec"] == 20
    o = r["rework_orders"][0]
    assert (o["start_sec"], o["end_sec"], o["reviewer_role"]) == (10,30,"secondary")
    assert gate.measure([beat(0)], 29.99)["max_consecutive_cd_sec"] == 10


def test_exemption():
    assert gate.measure([beat(0,"D_swap"),beat(10,note="EXEMPT: outro",end_sec=30)],30)["cd_runs"] == [[0,10]]
    assert gate.measure([beat(1,note="EXEMPT: sticker")],20)["max_consecutive_cd_sec"] == 20


def test_mute_even_if_grouped():
    p = log()
    p["beats"].insert(1,beat(.2,mute_comprehensible=False))
    r = gate.score_reviews(p, log("secondary"), "writer")
    assert r["error_code"] == gate.MUTE and r["rework_orders"][0]["start_sec"] == .2


@pytest.mark.parametrize("model", ["CODEX/GPT","provider/gpt","writer","director"])
def test_independence(model):
    p = log()
    p["reviewer_model"] = model
    assert gate.score_reviews(p, log("secondary"), ["writer","director"])["error_code"] == "E_REVIEW_SAME_MODEL"


@pytest.mark.parametrize("field,value", [("verdict","reject"),("max_consecutive_cd_sec",10),
    ("stage","full"),("reviewer_role","secondary"),("reviewed_at","2026-01-01T00:00:00Z"),
    ("schema","old"),("beats",[]),("beats",[beat(1),beat(0)]),("beats",[beat(0,grouped_elements=0)])])
def test_invalid_log(field,value):
    p = log()
    p[field] = value
    assert gate.score_reviews(p, log("secondary"), "writer")["exit_code"] == 2


def test_proxy():
    assert gate.plan_review(95_000_000,900)["primary"]["review_mode"] == "native_full_av"
    p = gate.plan_review(250_000_000,900)
    assert p["primary"]["resolution"] == "1280x720"
    assert p["secondary"]["review_mode"] == "windowed_native_av"
    assert gate.plan_review(250_000_001,900)["secondary"]["target_mb"] == 80
    for opts in (dict(duration_sec=901), dict(duration_sec=800,codex_available=False),
                 dict(duration_sec=800,proxy_size_bytes=95_000_001)):
        assert gate.plan_review(300_000_000,**opts)["secondary"]["contact_sheet"] == "4x4"


def test_episode_mapping_longest_caption_only(work):
    path = work / "口播拼写映射表.md"
    path.write_text("|口播拼写|标准显示词|段号|\n|---|---|---|\n"
                    "|GPT six point three Astra|GPT-6.3 Astra|P01|\n|Claude Code|Claude Code|P18|")
    text = "GPT six point three Astra and Claude Code"
    issues = pre.check_spelling({"vo":text}, {"sub":text}, mapping_path=path)["issues"]
    assert len(issues) == 1 and issues[0]["suggestion"] == "GPT-6.3 Astra"
    assert issues[0]["source"] == "sub"


def test_single_cd_window_and_correct_reject():
    p = log()
    p["beats"] = [beat(0),beat(10,"C_pan"),beat(20)]
    p["max_consecutive_cd_sec"] = 10
    assert gate.score_reviews(p, log("secondary"), "maker", duration_sec=30)["verdict"] == "pass"
    p.update(beats=[beat(0),beat(10,"C_pan"),beat(20,"D_swap")], verdict="reject",
             max_consecutive_cd_sec=20, rework_orders=[gate.order(10,30,gate.CD,"补画")])
    r = gate.score_reviews(p, log("secondary"), "maker", duration_sec=30)
    assert r["exit_code"] == 13 and len(r["rework_orders"]) == 1


def test_declared_reject_disagrees_with_good_beats():
    p = log()
    p.update(verdict="reject", rework_orders=[gate.order(0,10,gate.MUTE,"补画")])
    r = gate.score_reviews(p, log("secondary"), "maker", duration_sec=30)
    assert r["verdict"] == "reject" and "自报" in r["rework_orders"][0]["action"]


@pytest.mark.parametrize("audio,flag", [("paced.wav", False), ("voiceover-paced.WAV", False),
                                        ("voiceover.wav", True)])
def test_paced(tmp_path, audio, flag):
    root = tmp_path / "paced"
    r = pre.check_silence("ep", audio, "data", work_root=root, is_paced=flag)
    assert (r["error_code"], r["exit_code"]) == (gate.INVALID, 2)
    assert "voiceover.wav" in r["reason"] and not root.exists()


def test_isolation(tmp_path):
    root = tmp_path / "checks-work"
    legacy = pre.checks_work_dir("ep", work_root=root)
    first = pre.checks_work_dir("ep", work_root=root, revision=1)
    second = pre.checks_work_dir("ep", work_root=root, revision=2)
    other = pre.checks_work_dir("ep", work_root=tmp_path / "other", revision=1)
    assert first == legacy / "v1" and second == legacy / "v2"
    opts = dict(work_root=root, final_review=True, references=[])
    assert not pre.cleanup_checks_work("ep", **opts)
    assert pre.cleanup_checks_work("ep", revision=1, **opts)
    assert not first.exists() and second.exists() and other.exists()
    marker = second / ".studio_b_work"
    for owner in [dict(episode_slug="foreign", revision=2), dict(episode_slug="ep", revision=1)]:
        marker.write_text(json.dumps(owner))
        assert not pre.cleanup_checks_work("ep", revision=2, **opts)
    marker.unlink()
    assert not pre.cleanup_checks_work("ep", revision=2, **opts)
    with pytest.raises(ValueError):
        pre.checks_work_dir("ep", work_root=root, revision=2)
    assert second.exists()


def test_root_and_revision(work):
    link = work / "link"
    link.symlink_to(work.parent)
    for root in [link, link / "nested", Path("/tmp")]:
        with pytest.raises(ValueError):
            pre.checks_work_dir("ep", work_root=root)
    for rev in [0, -1, True, 1.5, "1"]:
        with pytest.raises(ValueError):
            pre.checks_work_dir("ep", work_root=work.parent, revision=rev)


@pytest.mark.parametrize("meta", [None, [], {}, {"duration_sec": 30}, {"source_path": "x"},
    {"source_path": " ", "duration_sec": 30}] + [
    dict(source_path="x", duration_sec=t) for t in (True, 0, -1, 901, "30", float("nan"), float("inf"))])
def test_media_required(meta):
    p = log()
    if meta is None:
        del p["media_meta"]
    else:
        p["media_meta"] = meta
    with pytest.raises(ValueError, match="^media_meta$"):
        gate.load_log(p, "primary")
    r = gate.score_reviews(p, log("secondary"), "maker", duration_sec=30)
    assert (r["error_code"], r["exit_code"]) == (gate.INVALID, 2)


@pytest.mark.parametrize("size", ["missing", None, 0, -1, True, 12.5, "1234"])
def test_invalid_media_size(size):
    p = log()
    if size == "missing":
        del p["media_meta"]["size_bytes"]
    else:
        p["media_meta"]["size_bytes"] = size
    with pytest.raises(ValueError, match=r"^media_meta\.size_bytes$"):
        gate.load_log(p, "primary")
    r = gate.score_reviews(p, log("secondary"), "maker")
    assert (r["error_code"], r["exit_code"]) == ("E_SCHEMA_INVALID", 2)


@pytest.mark.parametrize("secondary_size,measured", [(1235, None), (1234, 1235), (1234, 1234.0)])
def test_media_size_mismatch(secondary_size, measured):
    s = log("secondary")
    s["media_meta"]["size_bytes"] = secondary_size
    r = gate.score_reviews(log(), s, "maker", size_bytes=measured)
    assert (r["error_code"], r["exit_code"]) == ("E_SCHEMA_INVALID", 2)


def test_media_duration_tolerance():
    s = log("secondary")
    s["media_meta"]["duration_sec"] = 30.0009
    assert gate.score_reviews(log(), s, "maker", size_bytes=1234)["exit_code"] == 0
    s["media_meta"]["duration_sec"] = 30.002
    r = gate.score_reviews(log(), s, "maker")
    assert (r["error_code"], r["exit_code"]) == ("E_SCHEMA_INVALID", 2)


def test_same_media():
    s = log("secondary")
    s["media_meta"]["duration_sec"] = 30.001
    assert gate.score_reviews(log(), s, "maker", duration_sec=30)["exit_code"] == 0
    assert gate.score_reviews(log(), s, "maker", duration_sec=30.016)["exit_code"] == 2
    s["media_meta"]["duration_sec"] = 30.016
    assert gate.score_reviews(log(), s, "maker")["exit_code"] == 2
    s["media_meta"].update(duration_sec=30, source_path="other.mp4")
    assert gate.score_reviews(log(), s, "maker")["exit_code"] == 2


@pytest.mark.parametrize("duration,full", [(29.999, 20), (30.0, 30), (30.016, 30)])
def test_complete_windows(duration, full):
    p, s = log(), log("secondary")
    for review in (p, s):
        review["media_meta"]["duration_sec"] = duration
        assert gate.compute_max_consecutive_cd_sec(review["beats"], duration) == 0
    assert gate.score_reviews(p, s, "maker")["exit_code"] == 0
    p["max_consecutive_cd_sec"] = 10
    assert gate.score_reviews(p, s, "maker")["exit_code"] == 2
    p.update(beats=[beat(0, "C_pan")], verdict="reject", max_consecutive_cd_sec=full,
             rework_orders=[gate.order(0, full, gate.CD, "补画")])
    assert gate.compute_max_consecutive_cd_sec(p["beats"], duration) == full
    r = gate.score_reviews(p, s, "maker")
    assert r["error_code"] == gate.CD and len(r["rework_orders"]) == 1
    p["max_consecutive_cd_sec"] += 10
    r = gate.score_reviews(p, s, "maker")
    assert (r["error_code"], r["exit_code"]) == (gate.INVALID, 2)
