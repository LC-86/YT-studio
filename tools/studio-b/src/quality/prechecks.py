"""B6 前检。文本输入用 {来源名: 全文}，位置从 1 开始，offset 从 0 开始。"""
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

import yaml

BASE = Path(__file__).resolve().parents[2]
from src.paths import REPO, RUNTIME, writable

CHANNEL = REPO / 'channels/raychui'
WORK = RUNTIME / 'checks-work'
WRITING = yaml.safe_load((BASE / "playbooks/writing.yaml").read_text())
BASELINE = WRITING["channel_baseline"]
FILLERS = WRITING["spoken_english_rules"]["banned_filler"]


def result(code=None, **details):
    status = {None: 0, "E_SCHEMA_INVALID": 2, "E_DISK_UNMOUNTED": 3}.get(code, 13)
    return dict(verdict="reject" if code else "pass", error_code=code, exit_code=status, **details)


def location(source, text, i):
    return dict(source=source, offset=i, line=text.count("\n", 0, i) + 1,
                column=i - text.rfind("\n", 0, i))


def _normalize_texts(texts, default_source="captions.json"):
    if isinstance(texts, dict) and isinstance(texts.get("sentences"), list):
        lines = (line for sentence in texts["sentences"] for line in sentence.get("lines", []))
        return {default_source: "\n".join(" ".join(w["text"] for w in line) for line in lines)}
    return texts


def check_glyphs(texts):
    texts = _normalize_texts(texts)
    widths = json.loads((CHANNEL / "stage/src/caption-glyphs.json").read_text())["widths"]
    replacements = {"→": "->", "←": "<-", "✓": "OK", "✗": "X", "™": "(TM)", "€": "EUR"}
    issues = []
    for source, text in texts.items():
        for i, char in enumerate(text):
            if char in widths or char in "\r\n":
                continue
            alt = replacements.get(char)
            if not alt or not all(c in widths for c in alt):
                alt = "手绘"
            issues.append(dict(**location(source, text, i), glyph=char, suggestion=alt))
    return result("E_PRECHECK_MISSING_GLYPH" if issues else None, issues=issues)


# 口播允许读音拼法，字幕须还原标准名。可通过 extra 添加当期映射。
BRANDS = {"ChatGTP": "ChatGPT", "ChatGTPs": "ChatGPTs", "OpenAl": "OpenAI",
          "Cluade": "Claude", "Anthorpic": "Anthropic", "Codecks": "Codex",
          "Coddex": "Codex", "Mossmire": "Mossmere"}
SPOKEN = {"Clawd": "Claude", "Sah-way": "Sawe", "Open AI": "OpenAI",
          "Chat GPT": "ChatGPT", "L V Bench": "LVBench", "Pre Tool Use": "PreToolUse",
          "dot M D": ".md", "E N V": "env", "A P I": "API", "E D U": "Edu",
          "GPT six point three": "GPT-6.3", "GPT six point two": "GPT-6.2"}
PLACEHOLDER = re.compile(r"\b(?:TODO|TBD|FIXME|XXX|PLACEHOLDER)\b|\{\{.+?\}\}|"
                         r"\[[A-Z_][A-Z_ 0-9:-]*\]|<[^<>\n]+>|待核实数据位")


def caption_mapping(path):
    """读取当期口播拼写映射表，跳过表头、分隔线及无需还原的行。"""
    mapping = {}
    for row in Path(path).read_text().splitlines():
        if not row.strip().startswith("|"):
            continue
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        spoken, display = cells[:2]
        if spoken and display and spoken != "口播拼写" and spoken.casefold() != display.casefold():
            mapping[spoken] = display
    return mapping


def check_spelling(scripts, captions, *, voiceover_path=None, extra=None, mapping_path=None):
    scripts = dict(scripts)
    captions = _normalize_texts(captions)
    if voiceover_path is not None:
        scripts[str(voiceover_path)] = Path(voiceover_path).read_text()
    issues = []
    display = {**SPOKEN, **(caption_mapping(mapping_path) if mapping_path else {})}
    for texts, aliases in ((scripts, {}), (captions, display)):
        rules = {**dict.fromkeys(FILLERS, "删除填充词"), **BRANDS, **aliases, **(extra or {})}
        for source, text in texts.items():
            normalized = text.replace("’", "'").replace("‑", "-")
            patterns = [(PLACEHOLDER, "替换占位符")]
            for word, fix in sorted(rules.items(), key=lambda item: -len(item[0])):
                phrase = r"\s+".join(map(re.escape, word.split()))
                patterns.append((re.compile(r"(?<!\w)" + phrase + r"(?!\w)", re.I), fix))
            covered = set()
            for pattern, fix in patterns:
                for m in pattern.finditer(normalized):
                    span = range(m.start(), m.end())
                    if not covered.isdisjoint(span):
                        continue
                    covered.update(span)
                    issues.append(dict(**location(source, text, m.start()),
                                       residue=text[m.start():m.end()], suggestion=fix))
    return result("E_PRECHECK_SPELLING_RESIDUE" if issues else None, issues=issues)


def check_script_length(script, category):
    count = len(re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", script))
    if category not in WRITING["categories"]:
        return result("E_SCHEMA_INVALID")
    ranges = (BASELINE["hard_word_range"], WRITING["categories"][category]["word_range"])
    ok = all(lo <= count <= hi for lo, hi in ranges)
    return result(None if ok else "E_PRECHECK_DURATION_OUT_OF_RANGE", words=count,
                  estimated_sec=count * 60 / BASELINE["wpm_measured"], word_range=ranges[1])


def check_audio_length(audio):
    """接受音轨路径或已实测的秒数。"""
    if isinstance(audio, (str, Path)):
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "csv=p=0", str(Path(audio).resolve())],
                               text=True, capture_output=True, check=True, timeout=30)
        audio = float(probe.stdout)
    if type(audio) not in (float, int) or not math.isfinite(audio):
        return result("E_SCHEMA_INVALID")
    return result(None if 540 <= audio <= 900 else "E_PRECHECK_DURATION_OUT_OF_RANGE",
                  duration_sec=audio)


def _directory(slug, work_root, revision):
    if not isinstance(slug, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", slug):
        raise ValueError("只接受单期目录名")
    if revision is not None and (type(revision) is not int or revision <= 0):
        raise ValueError("revision")
    writable(slug)
    disk = Path("/Volumes/MySSD")
    if disk.stat().st_dev == disk.parent.stat().st_dev:
        raise OSError("E_DISK_UNMOUNTED")
    base = Path(work_root) if work_root is not None else WORK
    folder = base / slug
    if revision is not None:
        folder /= f"v{revision}"
    if not base.is_relative_to(disk) or folder.resolve() != folder or base.resolve() != base:
        raise ValueError("拒绝链接或目录越界")
    return folder


def _owned(folder, slug, revision):
    marker = folder / ".studio_b_work"
    if marker.is_symlink() or not marker.is_file():
        return False
    try:
        owner = json.loads(marker.read_text())
    except (ValueError, OSError):
        return False
    return (owner == {"episode_slug": slug, "revision": revision}
            and type(owner["revision"]) is type(revision))


def checks_work_dir(episode_slug, *, work_root=None, revision=None):
    folder = _directory(episode_slug, work_root, revision)
    try:
        folder.mkdir(parents=True)
    except FileExistsError:
        if not _owned(folder, episode_slug, revision):
            raise ValueError("拒绝接管无归属或归属不符的工作目录")
    else:
        with (folder / ".studio_b_work").open("x") as marker:
            json.dump(dict(episode_slug=episode_slug, revision=revision), marker)
    return folder


def cleanup_checks_work(episode_slug, *, final_review, references, work_root=None, revision=None):
    folder = _directory(episode_slug, work_root, revision)
    if final_review is not True or references is None or list(references):
        return False
    if not folder.is_dir() or not _owned(folder, episode_slug, revision):
        return False
    # 同一期可能先用无版本目录，后续又有独立修订，禁止连带删除。
    if revision is None and any(re.fullmatch(r"v[1-9][0-9]*", p.name) for p in folder.iterdir()):
        return False
    shutil.rmtree(folder)
    return True


def _silence_data(data, audio, report):
    if all((data / name).is_file() for name in ("layout.json", "route.json")):
        return data
    # 分镜尚未生成时，仅在本次报告目录里补齐 look 所需的时间轴。
    fixture = CHANNEL / "stage/fixtures/minimal"
    stub = report / "stub_data"
    stub.mkdir()
    shutil.copyfile(fixture / "layout.json", stub / "layout.json")
    words = data / "words.json"
    shutil.copyfile(words if words.is_file() else fixture / "words.json", stub / "words.json")
    route = json.loads((fixture / "route.json").read_text())
    duration = check_audio_length(audio)["duration_sec"]
    original = route["duration"]
    route["duration"] = duration
    zig = route["zig"]
    for key in route["camera"]["keys"] + zig["path"]:
        key["t"] = key["t"] / original * duration
    for action in zig["actions"] + zig["holds"]:
        for field in ("start", "end"):
            action[field] = action[field] / original * duration
    (stub / "route.json").write_text(json.dumps(route))
    return stub


def check_silence(episode_slug, audio, data_dir, *, work_root=None, revision=None, is_paced=False):
    """仅检查未加读图停顿的 voiceover.wav 母带（audio_track_role="unpaced_master"），上限 0.8 秒。"""
    role = "unpaced_master"
    if is_paced or re.search(r"(?:^|[._ -])paced(?:$|[._ -])", Path(audio).stem, re.I):
        return result("E_SCHEMA_INVALID", audio_track_role=role,
                      reason="必须传未加读图停顿的 voiceover.wav 母带，不能使用 paced 节奏轨")
    work = checks_work_dir(episode_slug, work_root=work_root, revision=revision)
    # uv 依赖和报告都不能写回现役目录。每次独立报告，避免误读旧结果。
    env = dict(os.environ, RAYCHUI_CHECKS_WORK=str(work), RAYCHUI_TMP=str(work), UV_NO_SYNC="1", UV_OFFLINE="1", npm_config_cache=str(work / "npm-cache"),
               UV_CACHE_DIR=str(work / "uv-cache"), TMPDIR=str(work), PYTHONDONTWRITEBYTECODE="1")
    with TemporaryDirectory(dir=work) as report:
        data_dir = _silence_data(Path(data_dir), audio, Path(report))
        proc = subprocess.run([str(CHANNEL / "checks/check"), "look", "--video", str(audio),
                               "--data", str(data_dir), "--report", report],
                              env=env, text=True, capture_output=True, timeout=300)
        path = Path(report) / "look.json"
        if proc.returncode not in (0, 1) or not path.is_file():
            raise RuntimeError(proc.stderr or "check look 未产生报告")
        metrics = json.loads(path.read_text())["metrics"]
        silence, = [m for m in metrics if m["id"] == "mid-silence"]
        if silence["maximum"] != 0.8 or silence["value"] is None:
            raise ValueError("原生静音指标缺失或阈值变化")
        issues = [dict(start_sec=m["start"], end_sec=m["end"]) for m in silence["moments"]]
        if not silence["passed"] and not issues:
            raise ValueError("缺少静音时间码")
        return result("E_PRECHECK_AUDIO_SILENCE" if issues else None, issues=issues,
                      audio_track_role=role, longest_sec=silence["value"])
