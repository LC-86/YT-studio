#!/usr/bin/env python3
"""历史视频换标题、描述、标签和缩略图：存档旧值、核对新材料、生成对比页、上线、回读、回滚。用法见同目录 README.md。"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import struct
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "workdir")]

import guard  # noqa: E402
import manifest as mf  # noqa: E402
import upload  # noqa: E402
import youtube_api as yt  # noqa: E402
from workroot import WorkDirError, require_disk  # noqa: E402

SNIPPET_FIELDS = ("title", "description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage")
EXPRESSIONS = ("震惊", "怀疑", "坏笑", "焦虑", "得意")
MAX_SETS = 3  # 「测试和比较」最多 3 套；第 1 套是默认，apply 换上的就是它
SET_LETTERS = "abc"
# 构图骨架（channels/raychui/thumbnail/README.md 第三节）；值是大字行数，和叠字模板的 layouts 一致
SKELETONS = {"K1": 2, "K2": 2, "K3": 1, "K4": 1, "K5": 2, "K6": 1}
# 频道档案「发布包」的订阅引导固定段落
SUBSCRIBE = ("If you enjoyed this video, please like, share, save, and subscribe. "
             "If there's something you'd like me to cover, leave it in the comments.")
THUMB_SIZE = (1280, 720)
THUMB_MAX_BYTES = 2_000_000  # 和 channels/raychui/thumbnail/template.json 的 max_bytes 一致
PAUSE = 3.0  # 秒；两条写操作之间停一下
URL_RE = re.compile(r"https?://[^\s<>\"'（）]+")
CHAPTER_RE = re.compile(r"^[ \t]*((?:\d{1,2}:)?\d{1,2}:\d\d)(?![\d:])", re.M)


def now() -> str:
    return datetime.now(mf.BJ).isoformat(timespec="seconds")


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise mf.ManifestError(f"读不了 {path}：{e}") from e


def write_json(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def load_snapshot(batch: Path) -> dict:
    path = batch / "snapshot.json"
    if not path.is_file():
        raise mf.ManifestError(f"还没有 {path}，先运行 snapshot")
    return read_json(path)


def selected(snapshot: dict, only: str | None) -> list[dict]:
    """--only 里写了存档以外的 ID（多半是打错了）就停。"""
    videos = snapshot["videos"]
    if only is None:
        return videos
    wanted = [i for i in only.split(",") if i]
    unknown = [i for i in wanted if i not in {v["videoId"] for v in videos}]
    if unknown or not wanted:
        raise mf.ManifestError(f"存档里没有这些视频 ID：{', '.join(unknown) or '（--only 是空的）'}")
    return [v for v in videos if v["videoId"] in wanted]


def package_path(batch: Path, video_id: str) -> Path:
    return batch / "videos" / video_id / "package.json"


def plain(text: str) -> str:
    """比对关键词用：转小写，字母数字以外的字符都换成空格，长度不变。/grill-me 算 grill me，5.5 算 5 5。"""
    return "".join(c.lower()[:1] if c.isalnum() else " " for c in text)


def words(text: str) -> list[str]:
    return plain(text).split()


def keyword_end(text: str, keyword: str) -> int | None:
    """keyword 在 text 里结束于第几个字符（按 plain 比对），没有返回 None。"""
    key = " ".join(words(keyword))
    at = plain(text).find(key) if key else -1
    return None if at < 0 else at + len(key)


def forbidden_words(config: dict) -> dict:
    """{不许再出现的词: 对比页上的说明}。"""
    return config.get("forbiddenWords") or {}


THUMBNAIL_ONLY = "thumbnailOnly"


def thumbnail_only(package: dict | None) -> bool:
    """「只换封面」：标题、标签不动，描述只删含禁用词的行，换的只有缩略图。"""
    return bool(package) and package.get("scope") == THUMBNAIL_ONLY


def is_forbidden_line(line: str, config: dict) -> bool:
    return any(word.lower() in line.lower() for word in forbidden_words(config))


def without_forbidden_lines(text: str, config: dict) -> str:
    """旧描述去掉含 forbiddenWords 的整行，其余逐字不动。"""
    return "".join(line for line in text.splitlines(keepends=True) if not is_forbidden_line(line, config))


def media_root() -> Path:
    return require_disk(os.environ.get("RAYCHUI_MEDIA_ROOT") or upload.MEDIA_ROOT)


# ---------- snapshot ----------

def duration_seconds(value: str) -> int:
    match = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", value)
    if not match:
        raise mf.ManifestError(f"时长看不懂：{value}")
    d, h, m, s = (int(x or 0) for x in match.groups())
    return ((d * 24 + h) * 60 + m) * 60 + s


def list_videos(api: yt.YouTube, ids: list[str], part: str) -> list[dict]:
    items = []
    for start in range(0, len(ids), 50):
        items += api.get("videos", part=part, id=",".join(ids[start:start + 50])).get("items", [])
    return items


def upload_ids(api: yt.YouTube) -> list[str]:
    channel = api.get("channels", part="contentDetails", mine="true")["items"][0]
    query = {"part": "contentDetails", "maxResults": "50",
             "playlistId": channel["contentDetails"]["relatedPlaylists"]["uploads"]}
    ids = []
    while True:
        page = api.get("playlistItems", **query)
        ids += [i["contentDetails"]["videoId"] for i in page.get("items", [])]
        if not page.get("nextPageToken"):
            return ids
        query["pageToken"] = page["nextPageToken"]


def download_jpeg(url: str) -> bytes:
    """缩略图地址是公开的，不带令牌。"""
    status, _, raw = yt._send(urllib.request.Request(url))
    if status != 200 or not raw.startswith(b"\xff\xd8"):
        raise mf.ManifestError(f"缩略图下载失败（HTTP {status}）或不是 JPG：{url}")
    return raw


def connect(config: dict) -> yt.YouTube:
    api = yt.YouTube(upload.secret_dir())
    print("频道：" + upload.check_channel(api, config["channelHandle"]))
    return api


def snapshot(batch: Path, refresh_stats: bool) -> int:
    """旧值写出后不再改：上线之后误跑一次，不能把新值当成旧值存进去。"""
    config = read_json(batch / "config.json")
    path = batch / "snapshot.json"
    if path.is_file():
        data = read_json(path)
        if refresh_stats:
            api = connect(config)
            views = {i["id"]: int(i["statistics"].get("viewCount", 0))
                     for i in list_videos(api, [v["videoId"] for v in data["videos"]], "statistics")}
            for video in data["videos"]:
                if video["videoId"] in views:
                    video["viewCount"], video["fetchedAt"] = views[video["videoId"]], now()
                else:
                    print(f"{video['videoId']}：读不到，播放数没更新")
            write_json(path, data)
            print(f"已更新 {len(views)} 条的播放数和取数时间")
        print(f"已存档 {len(data['videos'])} 条，旧值和旧缩略图没有改动")
        return 0
    api = connect(config)
    fetched = now()
    videos = []
    (batch / "old-thumbs").mkdir(parents=True, exist_ok=True)
    for item in list_videos(api, upload_ids(api), "snippet,contentDetails,statistics,localizations"):
        video_id, snippet = item["id"], item["snippet"]
        seconds = duration_seconds(item["contentDetails"].get("duration", "P0D"))
        if video_id in config["exclude"] or seconds < config["minDurationSeconds"]:
            continue
        largest = max(snippet["thumbnails"].values(), key=lambda t: t.get("width", 0) * t.get("height", 0))
        thumb = batch / "old-thumbs" / f"{video_id}.jpg"
        thumb.write_bytes(download_jpeg(largest["url"]))
        videos.append({
            "videoId": video_id,
            "fetchedAt": fetched,
            "publishedAt": mf.bj_time(snippet.get("publishedAt")),
            "durationSeconds": seconds,
            "viewCount": int(item["statistics"].get("viewCount", 0)),
            "snippet": {k: snippet[k] for k in SNIPPET_FIELDS if k in snippet},
            "localizations": item.get("localizations", {}),
            "thumbnail": {"file": f"old-thumbs/{video_id}.jpg", "sha256": mf.sha256_of(thumb)},
        })
        print(f"{video_id}  {seconds}s  {snippet['title']}")
    if not videos:
        raise mf.ManifestError("没有符合条件的视频，不写 snapshot.json")
    videos.sort(key=lambda v: (v["publishedAt"] or "", v["videoId"]))
    write_json(path, {"channelHandle": config["channelHandle"], "videos": videos})
    print(f"已存档 {len(videos)} 条 → {path}")
    return 0


# ---------- check ----------

def shape_errors(package) -> list[str]:
    """缺字段或类型不对。"""
    if not isinstance(package, dict):
        return ["package.json 顶层不是对象"]
    errors = []
    for name, kind in (("videoId", str), ("mainKeyword", str), ("titleUnchanged", bool), ("sets", list),
                       ("description", str), ("tags", list)):
        if not isinstance(package.get(name), kind):
            errors.append(f"缺字段或类型不对：{name}")
    if isinstance(package.get("tags"), list) and not all(isinstance(x, str) for x in package["tags"]):
        errors.append("tags 里要全是字符串")
    sets = package.get("sets")
    if isinstance(sets, list):
        if not 1 <= len(sets) <= MAX_SETS:
            errors.append(f"sets 要有 1–{MAX_SETS} 套，现在 {len(sets)} 套")
        for number, item in enumerate(sets, 1):
            if not isinstance(item, dict):
                errors.append(f"sets 第 {number} 套不是对象")
                continue
            errors += [f"缺字段或类型不对：sets 第 {number} 套 {name}" for name in ("title", "titleZh")
                       if not isinstance(item.get(name), str)]
            thumb = item.get("thumbnail")
            if not isinstance(thumb, dict):
                errors.append(f"缺字段或类型不对：sets 第 {number} 套 thumbnail")
                continue
            card = uses_design_cards(sets)
            names = ("line1", "line2", "textZh", "expression", *(("skeleton", "action") if card else ("prop",)))
            errors += [f"缺字段或类型不对：sets 第 {number} 套 thumbnail.{name}" for name in names
                       if not isinstance(thumb.get(name), str)]
            symbols = thumb.get("symbols")
            if card and not (isinstance(symbols, list) and symbols and all(isinstance(x, str) and x.strip() for x in symbols)):
                errors.append(f"缺字段或类型不对：sets 第 {number} 套 thumbnail.symbols（标志物，非空的字符串列表）")
    if isinstance(package.get("mainKeyword"), str) and not words(package["mainKeyword"]):
        errors.append("mainKeyword 是空的")
    if "scope" in package and package["scope"] != THUMBNAIL_ONLY:
        errors.append(f"scope 只能是 {THUMBNAIL_ONLY}（只换封面）或不写")
    return errors


def uses_design_cards(sets: list) -> bool:
    """任一套写了 skeleton，整条就按设计卡查；全都没写的是新规范之前的材料，仍按表情和主题物查。"""
    return any(isinstance(i, dict) and isinstance(i.get("thumbnail"), dict) and "skeleton" in i["thumbnail"]
               for i in sets)


def default_set(package: dict) -> dict:
    """第 1 套：上线时的默认标题和缩略图。"""
    return package["sets"][0]


def title_errors(title: str, keyword: str) -> list[str]:
    errors = []
    if len(title) > 55:  # 频道档案「标题」，主编 2026-12-09 定
        errors.append(f"超长：{len(title)} 个字符（上限 55）")
    end = keyword_end(title, keyword)
    if end is None:
        errors.append("里没有 mainKeyword")
    elif end > 40:
        errors.append(f"里 mainKeyword 结束在第 {end} 个字符（要在 40 以内）")
    if set("#<>") & set(title):
        errors.append("里有 # < >")
    return errors


def thumb_errors(thumb: dict) -> list[str]:
    errors = []
    line1, line2 = thumb["line1"], thumb["line2"]
    skeleton = thumb.get("skeleton", "K1")
    one_badge = r"[^\[\]]*\[[^\[\]]+\][^\[\]]*"
    if skeleton not in SKELETONS:
        errors.append(f"骨架要是 {'、'.join(SKELETONS)} 之一")
    elif SKELETONS[skeleton] == 1:
        # 一行版式：放不放得下由叠字工具判断，这里只查框
        if line2:
            errors.append(f"{skeleton} 是一行版式，line2 要留空")
        if not re.fullmatch(one_badge, line1):
            errors.append("第 1 行要有且只有一对方括号")
    else:
        if not re.fullmatch(one_badge, line2):
            errors.append("第 2 行要有且只有一对方括号")
        if skeleton == "K1":  # 字符预算只为 K1 定过
            if len(line1) > 11:
                errors.append(f"第 1 行超长：{len(line1)} 个字符（上限 11）")
            bare = line2.replace("[", "").replace("]", "")
            if len(bare) > 7:
                errors.append(f"第 2 行超长：{len(bare)} 个字符（上限 7，方括号不算）")
    if thumb["expression"] not in EXPRESSIONS:
        errors.append(f"表情要是 {'、'.join(EXPRESSIONS)} 之一")
    return errors


def thumb_text(thumb: dict) -> str:
    return f"{thumb['line1']} {thumb['line2']}".replace("[", "").replace("]", "").strip()


def thumb_rule_errors(sets: list[dict], config: dict) -> list[str]:
    """缩略图的规则：每套的文案和表情；几套的文案和设计卡（动作、标志物）互不相同，3 套至少两种骨架；
    文案里没有禁用名和禁用词。没写设计卡的旧材料改按表情、主题物查互不相同。"""
    errors = []
    for number, item in enumerate(sets, 1):
        errors += [f"第 {number} 套缩略图{e}" for e in thumb_errors(item["thumbnail"])]
    same_as = [("缩略图文案", lambda t: " ".join(words(thumb_text(t))))]
    if uses_design_cards(sets):
        same_as += [("小炸动作", lambda t: " ".join(words(t["action"]))),
                    ("标志物", lambda t: tuple(sorted(x.strip().lower() for x in t["symbols"])))]
        if len(sets) == MAX_SETS and len({i["thumbnail"]["skeleton"] for i in sets}) < 2:
            errors.append("3 套用了同一种骨架（同一期至少两种）")
    else:
        same_as += [("表情", lambda t: t["expression"]), ("主题物", lambda t: t["prop"].strip().lower())]
    for label, value in same_as:
        seen: dict = {}
        for number, item in enumerate(sets, 1):
            key = value(item["thumbnail"])
            if key in seen:
                errors.append(f"第 {seen[key]} 套和第 {number} 套的{label}一样")
            seen.setdefault(key, number)
    text = "\n".join(f"{thumb_text(i['thumbnail'])}\n{i['thumbnail']['textZh']}" for i in sets)
    for kind, banned_list in (("禁用名", config["forbiddenNames"]), ("禁用词", forbidden_words(config))):
        errors += [f"缩略图文案里出现{kind} {banned}" for banned in banned_list if banned.lower() in text.lower()]
    return errors


def thumbnail_only_errors(package: dict, old: dict, config: dict) -> list[str]:
    """只换封面：标题（每套）、标签和旧值一样，描述是旧描述去掉含禁用词的行；缩略图规则照旧。"""
    snippet = old["snippet"]
    errors = [f"只换封面：第 {number} 套标题要和旧标题一样" for number, item in enumerate(package["sets"], 1)
              if item["title"] != snippet["title"]]
    if not package["titleUnchanged"]:
        errors.append("只换封面：titleUnchanged 要为真")
    if package["description"] != without_forbidden_lines(snippet.get("description", ""), config):
        errors.append("只换封面：描述要是旧描述去掉含禁用词的行，其余逐字不变")
    if package["tags"] != snippet.get("tags", []):
        errors.append("只换封面：标签要和旧标签一样")
    return errors + thumb_rule_errors(package["sets"], config)


def rule_errors(package: dict, old: dict, config: dict) -> list[str]:
    """单条视频的频道规范。old 是 snapshot.json 里这条的存档。"""
    if thumbnail_only(package):
        return thumbnail_only_errors(package, old, config)
    errors = []
    keyword, description, sets = package["mainKeyword"], package["description"], package["sets"]
    old_title, old_description = old["snippet"]["title"], old["snippet"].get("description", "")
    dropped = [w.lower() for w in (*config["forbiddenNames"], *forbidden_words(config))]

    for number, item in enumerate(sets, 1):
        errors += [f"第 {number} 套标题{e}" for e in title_errors(item["title"], keyword)]
    # 三套都进「测试和比较」：标题、缩略图文案、表情、主题物都要不一样
    seen: dict[str, int] = {}
    for number, item in enumerate(sets, 1):
        value = " ".join(words(item["title"]))
        if value in seen:
            errors.append(f"第 {seen[value]} 套和第 {number} 套的标题一样")
        seen.setdefault(value, number)
    errors += thumb_rule_errors(sets, config)
    title = default_set(package)["title"]
    if package["titleUnchanged"] and title != old_title:
        errors.append("titleUnchanged 为真，但第 1 套标题和旧标题不一样")
    if not package["titleUnchanged"] and title == old_title:
        errors.append("titleUnchanged 为假，但第 1 套标题和旧标题一样")

    if len(description) > 5000:
        errors.append(f"描述超长：{len(description)} 个字符（上限 5000）")
    if set("<>") & set(description):
        errors.append("描述里有 < >")
    if keyword_end(description[:200], keyword) is None:
        errors.append("描述前 200 个字符里没有 mainKeyword")
    urls = lambda text: [u.rstrip(".,;:!?)]") for u in URL_RE.findall(text)]  # noqa: E731
    kept = set(urls(description))
    errors += [f"描述里少了旧网址：{u}" for u in urls(old_description)
               if u not in kept and not any(w in u.lower() for w in dropped)]
    old_times, new_times = CHAPTER_RE.findall(old_description), CHAPTER_RE.findall(description)
    if new_times != old_times:
        errors.append(f"章节时间和旧描述不一致：旧 {old_times}，新 {new_times}")
    if SUBSCRIBE not in description.replace("’", "'"):
        errors.append("描述里没有订阅引导固定段落")
    lines = description.strip().splitlines()
    tags_line = lines[-1].split() if lines else []
    if not (3 <= len(tags_line) <= 5 and all(re.fullmatch(r"#[^#\s]+", w) for w in tags_line)):
        errors.append("描述最末一行要是 3–5 个话题标签")

    if mf.tag_length(package["tags"]) > 500:
        errors.append(f"标签超长：按 YouTube 算法 {mf.tag_length(package['tags'])}（上限 500）")
    if words(keyword) not in [words(t) for t in package["tags"]]:
        errors.append("标签里没有 mainKeyword")

    texts = {"标题": "\n".join(i["title"] for i in sets), "描述": description, "标签": "\n".join(package["tags"])}
    for kind, banned_list in (("禁用名", config["forbiddenNames"]), ("禁用词", forbidden_words(config))):
        for banned in banned_list:
            errors += [f"{where}里出现{kind} {banned}" for where, text in texts.items() if banned.lower() in text.lower()]
    return errors


def image_size(data: bytes) -> tuple[int, int] | None:
    """PNG 或 JPG（缩略图工具在 PNG 超过 2 MB 时改存 JPG）的宽高，认不出返回 None。"""
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    if not data.startswith(b"\xff\xd8"):
        return None
    at = 2
    while at + 9 <= len(data) and data[at] == 0xFF:
        marker = data[at + 1]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[at + 5:at + 9])
            return width, height
        at += 2 + struct.unpack(">H", data[at + 2:at + 4])[0]
    return None


def thumb_file_errors(thumb: dict, root: Path) -> list[str]:
    name = thumb.get("file")
    if not name:
        return ["缩略图 thumbnail.file 还没填"]
    path = root / name
    if not path.is_file():
        return [f"缩略图文件不存在：{path}"]
    errors = []
    if mf.sha256_of(path) != thumb.get("sha256"):
        errors.append("缩略图校验值和 thumbnail.sha256 不一致")
    data = path.read_bytes()
    size = image_size(data)
    if size != THUMB_SIZE:
        errors.append(f"缩略图要是 1280×720，实际 {'认不出' if not size else f'{size[0]}×{size[1]}'}")
    if len(data) > THUMB_MAX_BYTES:
        errors.append(f"缩略图超过 2 MB：{len(data)} 字节")
    return errors


def final_errors(package: dict, root: Path) -> list[str]:
    errors, seen = [], {}
    for number, item in enumerate(package["sets"], 1):
        thumb = item["thumbnail"]
        errors += [f"第 {number} 套{e}" for e in thumb_file_errors(thumb, root)]
        sha = thumb.get("sha256")
        if sha and sha in seen:
            errors.append(f"第 {seen[sha]} 套和第 {number} 套是同一张缩略图")
        seen.setdefault(sha, number)
    return errors


def check(batch: Path, only: str | None, final: bool) -> int:
    config = read_json(batch / "config.json")
    snap = load_snapshot(batch)
    scope = selected(snap, only)
    known = {v["videoId"] for v in snap["videos"]}
    root = media_root() if final else None

    packages, problems = {}, {}
    for path in sorted((batch / "videos").glob("*/package.json")):
        video_id = path.parent.name
        try:
            package = read_json(path)
            errors = shape_errors(package)
        except mf.ManifestError as e:
            package, errors = None, [str(e)]
        if not errors and package["videoId"] != video_id:
            errors = [f"videoId 和目录名不一致：{package['videoId']}"]
        if video_id not in known:
            errors = ["这个视频 ID 不在存档里"]
        packages[video_id], problems[video_id] = package, errors

    # 批次级：主关键词互不相同（--only 时也和其余各条比）
    users: dict[str, list[str]] = {}
    for video_id, package in packages.items():
        if not problems[video_id] and not thumbnail_only(package):
            users.setdefault(" ".join(words(package["mainKeyword"])), []).append(video_id)

    failed = passed = pending = 0
    for video in scope:
        video_id = video["videoId"]
        if video_id not in packages:
            if final:
                print(f"{video_id}  不通过：没有 package.json")
                failed += 1
            else:
                pending += 1
            continue
        package, errors = packages[video_id], list(problems[video_id])
        if not errors:
            errors = rule_errors(package, video, config)
            others = [i for i in users.get(" ".join(words(package["mainKeyword"])), []) if i != video_id]
            if others:
                errors.append(f"mainKeyword 和别的视频重复：{', '.join(others)}")
            if final:
                errors += final_errors(package, root)
        failed += bool(errors)
        passed += not errors
        print(f"{video_id}  " + ("不通过：" + "；".join(errors) if errors else "通过"))
    if only is None:  # 目录名打错的 package.json 不能悄悄漏掉
        for video_id in sorted(set(packages) - known):
            print(f"{video_id}  不通过：{problems[video_id][0]}")
            failed += 1
    print(f"通过 {passed} 条，不通过 {failed} 条，还没有 package.json {pending} 条")
    return 1 if failed else 0


# ---------- page ----------

def e(value) -> str:
    return html.escape(str(value))


def why_section(path: Path) -> str:
    """《改版说明.md》里「和旧版差在哪」那一节的正文。"""
    if not path.is_file():
        return ""
    body, level = [], 0
    for line in path.read_text(encoding="utf-8").splitlines():
        heading = re.match(r"(#+)\s*(.*)", line)
        if level:
            if heading and len(heading[1]) <= level:
                break
            body.append(line)
        elif heading and "和旧版差在哪" in heading[2]:
            level = len(heading[1])
    return "\n".join(body).strip()


def clock(seconds: int) -> str:
    h, rest = divmod(seconds, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"


def thumb_box(src: str | None, width: int, duration: str, empty: str) -> str:
    inner = (f'<img src="{e(src)}" alt=""><span class="dur">{e(duration)}</span>' if src
             else f'<span class="none">{e(empty)}</span>')
    return f'<div class="th" style="width:{width}px">{inner}</div>'


def set_thumb(item: dict, root: Path) -> tuple[str | None, str]:
    """一套缩略图的（file:// 地址, 没有地址时写什么）。"""
    name = (item.get("thumbnail") or {}).get("file")
    if not name:
        return None, "缩略图未生成"
    path = (root / name).resolve()
    return (path.as_uri(), "") if path.is_file() else (None, "缩略图文件不存在")


def new_thumb(package: dict | None, root: Path) -> tuple[str | None, str]:
    """第 1 套（默认）缩略图。"""
    return set_thumb(default_set(package), root) if package else (None, "待做")


def set_label(number: int) -> str:
    return f"第 {number} 套" + ("（默认）" if number == 1 else "（测试和比较）")


def serp_stem(item: dict, index: int) -> str:
    """搜索页截图的图名：research.mjs mock 用 --thumb 的文件名（去扩展名），没填 file 时按 thumb-a、thumb-b…"""
    name = (item.get("thumbnail") or {}).get("file")
    return Path(name).stem if name else f"thumb-{SET_LETTERS[index]}"


def serp_block(root: Path, batch: Path, video_id: str, package: dict | None) -> str:
    # 文件名是 research.mjs mock 的“图名-主题.png”：旧图名 old，新图名取各套缩略图的文件名
    folder = (root / "repackage" / batch.name / "work" / video_id / "serp").resolve()
    stems = [("old", "旧")] + [(serp_stem(item, i), set_label(i + 1))
                               for i, item in enumerate((package or {}).get("sets", []))]
    rows = []
    for theme, tone in (("light", "浅色"), ("dark", "深色")):
        shots = [(f"{label} · {tone}", folder / f"{stem}-{theme}.png") for stem, label in stems]
        rows.append(shots)
    if not any(p.is_file() for shots in rows for _, p in shots):
        return '<p class="muted">搜索页模拟：未生成</p>'
    figures = "".join(
        f"<figure><figcaption>{e(label)}</figcaption>"
        + (f'<a href="{e(p.as_uri())}"><img src="{e(p.as_uri())}" alt=""></a>' if p.is_file() else '<p class="muted">未生成</p>')
        + "</figure>"
        for shots in rows for label, p in shots)
    return f'<h3>放进搜索结果页</h3><div class="two serp">{figures}</div>'


def pair(old_html: str, new_html: str) -> str:
    return f'<div class="two"><div><h4>旧</h4>{old_html}</div><div><h4>新</h4>{new_html}</div></div>'


def set_card(number: int, item: dict, keyword: str, root: Path, duration: str) -> str:
    src, empty = set_thumb(item, root)
    thumb, title = item.get("thumbnail") or {}, item.get("title", "")
    end = keyword_end(title, keyword)
    text = " / ".join(str(thumb[k]) for k in ("line1", "line2") if thumb.get(k))
    design = (f' · 骨架：{e(thumb["skeleton"])} · 标志物：{e("、".join(thumb.get("symbols", [])))}'
              if thumb.get("skeleton") else "")
    angle = f'<p class="muted">角度：{e(item["angle"])}</p>' if item.get("angle") else ""
    return (f'<div class="set"><h4>{e(set_label(number))}</h4>'
            f"{thumb_box(src, 360, duration, empty)}{thumb_box(src, 168, duration, empty)}"
            f'<p class="title">{e(title)}</p>'
            f'<p class="muted">{len(title)} 个字符 · 主关键词到第 {end or "？"} 个字符 · {e(item.get("titleZh", ""))}</p>'
            f'<p>缩略图文案：<strong>{e(text)}</strong>（{e(thumb.get("textZh", ""))}）· 表情：{e(thumb.get("expression", ""))}{design}</p>'
            f"{angle}</div>")


def dropped_notes(old_description: str, package: dict | None, config: dict) -> str:
    """旧描述里有、新描述里去掉了的禁用词（如 Patreon 链接），写一句说明。"""
    if not package:
        return ""
    notes = [note for word, note in forbidden_words(config).items()
             if word.lower() in old_description.lower() and word.lower() not in package["description"].lower()]
    return "".join(f'<p class="note">描述：{e(note)}</p>' for note in notes)


def video_section(number: int, video: dict, package: dict | None, error: str, batch: Path, root: Path,
                  config: dict) -> str:
    video_id, snippet = video["videoId"], video["snippet"]
    old_src = urllib.parse.quote(video["thumbnail"]["file"])
    duration = clock(video["durationSeconds"])
    pending = f'<p class="todo">{e(error or "待做")}</p>'
    data = package or {}
    doc = batch / "videos" / video_id / "改版说明.md"
    why = why_section(doc)
    doc_link = (f'<a href="{e(urllib.parse.quote(f"videos/{video_id}/改版说明.md"))}">《改版说明.md》</a>'
                if doc.is_file() else "《改版说明.md》（还没有）")

    old_card = (f'<div class="set old"><h4>旧</h4>{thumb_box(old_src, 360, duration, "")}'
                f'{thumb_box(old_src, 168, duration, "")}<p class="title">{e(snippet["title"])}</p>'
                f'<p class="muted">{len(snippet["title"])} 个字符</p></div>')
    new_cards, banner = f'<div class="set">{pending}</div>', ""
    if package:
        new_cards = "".join(set_card(i, item, data["mainKeyword"], root, duration)
                            for i, item in enumerate(data["sets"], 1))
        if thumbnail_only(data):
            banner = (f'<div class="same"><strong>只换封面</strong><p>标题不变（三套都用旧标题）、标签不变、'
                      f'描述不变（只删掉含禁用词的行），只换缩略图。</p>'
                      f'<p class="pre">{e(why or "理由见《改版说明.md》")}</p></div>')
        elif data.get("titleUnchanged"):
            banner = (f'<div class="same"><strong>第 1 套标题不变</strong>'
                      f'<p class="pre">{e(why or "理由见《改版说明.md》")}</p></div>')

    description = lambda text: f'<p class="pre">{e(text)}</p>'  # noqa: E731
    tags = lambda items: "".join(f"<span class=\"tag\">{e(t)}</span>" for t in items) or '<p class="muted">无</p>'  # noqa: E731
    old_description = snippet.get("description", "")
    if thumbnail_only(package):
        marked = "\n".join(f"<del>{e(line)}</del>" if is_forbidden_line(line, config) else e(line)
                            for line in old_description.splitlines())
        description_html = (f"<p>描述不变，只删掉含禁用词的行（划线的那行）。</p>{dropped_notes(old_description, package, config)}"
                            f'<details><summary>展开描述</summary><p class="pre">{marked}</p></details>')
        tags_html = f"<p>标签不变。</p>{tags(snippet.get('tags', []))}"
    else:
        description_html = (f"{dropped_notes(old_description, package, config)}"
                            f"<details><summary>展开旧 / 新描述</summary>{pair(description(old_description), description(data.get('description', '')) if package else pending)}</details>")
        tags_html = pair(tags(snippet.get("tags", [])), tags(data.get("tags", [])) if package else pending)
    reason = ""
    if package:
        reason = (f"<h3>为什么这么改</h3><p>主关键词：<strong>{e(data['mainKeyword'])}</strong></p>"
                  + (f'<p class="pre">{e(why)}</p>' if why else "") + f"<p>详细说明：{doc_link}</p>")

    return f"""<section id="v{number}">
<h2>{number}. {e(snippet["title"])}</h2>
<p class="muted">{e(video_id)} · {duration} · 播放 {video["viewCount"]} ·
<a href="https://www.youtube.com/watch?v={e(video_id)}">观看页</a></p>
{banner}
<h3>缩略图和标题</h3>
<p class="muted">第 1 套上线时作默认标题和缩略图，第 2、3 套在 Studio 的「测试和比较」里加。</p>
<div class="sets">{old_card}{new_cards}</div>
{serp_block(root, batch, video_id, package)}
<h3>描述</h3>{description_html}
<h3>标签</h3>{tags_html}
{reason}
</section>"""


PAGE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:,">
<title>历史视频改版对比</title>
<style>
body { margin: 0 auto; max-width: 1100px; padding: 16px; font: 15px/1.6 -apple-system, "PingFang SC", sans-serif; color: #111; background: #fff; }
.muted { color: #666; font-size: 13px; }
.lead { font-size: 20px; font-weight: 600; }
section { border-top: 2px solid #ddd; margin-top: 32px; padding-top: 8px; }
.two { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; align-items: start; }
.two h4 { margin: 4px 0; color: #666; }
.th { position: relative; max-width: 100%; aspect-ratio: 16 / 9; margin: 0 0 8px; background: #eee; border-radius: 8px; overflow: hidden; }
.th img { width: 100%; height: 100%; object-fit: cover; display: block; }
.dur { position: absolute; right: 4px; bottom: 4px; background: rgba(0,0,0,.8); color: #fff; font-size: 12px; padding: 0 4px; border-radius: 4px; }
.none { display: flex; height: 100%; align-items: center; justify-content: center; color: #666; }
.title { font-size: 17px; font-weight: 600; margin: 4px 0; }
.pre { white-space: pre-wrap; overflow-wrap: anywhere; }
.todo { color: #a15c00; font-weight: 600; }
.same { border: 2px solid #c47f00; background: #fff6df; border-radius: 8px; padding: 8px 12px; }
.same strong { font-size: 20px; }
.sets { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 16px; align-items: start; }
.sets h4 { margin: 4px 0; color: #666; }
.set.old { background: #f6f6f6; border-radius: 8px; padding: 0 8px 8px; }
del { color: #a00; }
.note { border-left: 4px solid #c47f00; background: #fff6df; padding: 4px 12px; }
.tag { display: inline-block; background: #eee; border-radius: 10px; padding: 0 8px; margin: 2px; font-size: 13px; }
.serp img { width: 100%; border: 1px solid #ddd; }
figure { margin: 0; }
button { font: inherit; padding: 4px 12px; margin-right: 8px; }
#grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 16px; padding: 16px; border-radius: 8px; background: #fff; color: #0f0f0f; }
#grid.dark { background: #0f0f0f; color: #f1f1f1; }
#grid a { color: inherit; text-decoration: none; }
#grid .th { width: 100% !important; }
#grid p { margin: 0; font-size: 14px; font-weight: 600; line-height: 1.4; }
#grid .old, #grid.show-old .new { display: none; }
#grid.show-old .old { display: block; }
@media (max-width: 700px) { .two { grid-template-columns: 1fr; } }
</style>
</head>
<body>
<h1>历史视频改版对比</h1>
<p class="muted">这个页面只在本机能用：图片直接读本机文件，发给别人或传到网上看不到。</p>
<p class="lead">__SUMMARY__</p>
<h2>频道页网格</h2>
<p><button type="button" id="which">看旧缩略图</button><button type="button" id="tone">切到深色</button></p>
<div id="grid">__GRID__</div>
__SECTIONS__
<section>
<h2>怎么确认</h2>
<p>看完回一句话就行，例如「都可以」，或「第 1 条去掉第 3 套」「第 2 条第 2 套排第一」。有要改的，说第几条、第几套、改哪里。</p>
</section>
<script>
const grid = document.getElementById('grid');
document.getElementById('which').onclick = (event) => {
  event.target.textContent = grid.classList.toggle('show-old') ? '看新缩略图' : '看旧缩略图';
};
document.getElementById('tone').onclick = (event) => {
  event.target.textContent = grid.classList.toggle('dark') ? '切到浅色' : '切到深色';
};
</script>
</body>
</html>
"""


def page(batch: Path, only: str | None) -> int:
    batch = batch.resolve()
    config = read_json(batch / "config.json")
    root = media_root()
    entries = []
    for video in selected(load_snapshot(batch), only):
        path, package, error = package_path(batch, video["videoId"]), None, ""
        if path.is_file():
            try:
                package = read_json(path)
                error = "；".join(shape_errors(package))
            except mf.ManifestError as ex:
                error = str(ex)
            if error:
                package, error = None, f"package.json 有问题：{error}"
        entries.append((video, package, error))
    # 做好的排前面（试点阶段打开就看得到），同组按播放数从高到低
    entries.sort(key=lambda x: (x[1] is None, -x[0]["viewCount"], x[0]["videoId"]))

    done = [(v, p) for v, p, _ in entries if p]
    unchanged = sum(p["titleUnchanged"] for _, p in done)
    covers = sum(thumbnail_only(p) for _, p in done)
    summary = f"共 {len(entries)} 条：{len(done) - unchanged} 条改了标题，{unchanged} 条标题不变"
    summary += f"（其中 {covers} 条只换封面）" if covers else ""
    summary += f"，{len(entries) - len(done)} 条待做。" if len(done) < len(entries) else "。"

    grid, sections = [], []
    for number, (video, package, error) in enumerate(entries, 1):
        duration = clock(video["durationSeconds"])
        old_title = video["snippet"]["title"]
        new_src, empty = new_thumb(package, root)
        old_src = urllib.parse.quote(video["thumbnail"]["file"])
        grid.append(
            f'<a href="#v{number}">'
            f'<div class="new">{thumb_box(new_src, 220, duration, empty)}<p>{e(default_set(package)["title"] if package else old_title)}</p></div>'
            f'<div class="old">{thumb_box(old_src, 220, duration, "")}<p>{e(old_title)}</p></div></a>')
        sections.append(video_section(number, video, package, error, batch, root, config))
    parts = {"SUMMARY": e(summary), "GRID": "".join(grid), "SECTIONS": "\n".join(sections)}
    out = batch / "compare.html"
    # 一次替换完：描述里恰好出现占位符也不会被再替换
    out.write_text(re.sub(r"__(SUMMARY|GRID|SECTIONS)__", lambda m: parts[m[1]], PAGE), encoding="utf-8")
    print(summary)
    print(f"已写出 {out}")
    return 0


# ---------- apply / verify / rollback ----------

TEXT_FIELDS = ("title", "description", "tags")
# videos.update part=snippet 会清掉没带的可写字段：这些照抄线上现值
KEPT_FIELDS = ("categoryId", "defaultLanguage", "defaultAudioLanguage")


def text_of(source: dict) -> dict:
    return {"title": source.get("title", ""), "description": source.get("description", ""),
            "tags": source.get("tags", [])}


def same(field: str, a, b) -> bool:
    """YouTube 回读的标签顺序和大小写不保证原样，首尾空白会去掉。"""
    if a is None or b is None:
        return a is b
    if field == "tags":
        return sorted(map(str.lower, a)) == sorted(map(str.lower, b))
    return a.strip() == b.strip()


def same_text(a: dict, b: dict) -> bool:
    return all(same(f, a[f], b[f]) for f in TEXT_FIELDS)


def snippet_body(text: dict, current: dict) -> dict:
    return {**text, **{k: current[k] for k in KEPT_FIELDS if current.get(k)}}


def retry(call):
    """网络错误、408、429、5xx 退避重试。这里的写请求重发同样的内容，结果不变。"""
    for attempt in range(1, yt.RETRIES + 1):
        try:
            return call()
        except yt.TransientError:
            time.sleep(yt.BACKOFF * 2 ** attempt)
    return call()


def read_live(api: yt.YouTube, video_id: str) -> dict | None:
    items = retry(lambda: list_videos(api, [video_id], "snippet,localizations"))
    return items[0] if items else None


def compare_live(old: dict, live: dict, want: dict, is_new: bool) -> list[tuple[str, object, object, bool]]:
    """（字段, 期望值, 线上值, 是否一致）。含 localizations 里默认语言那一条的标题和描述。"""
    have = text_of(live["snippet"])
    rows = [(f, want[f], have[f], same(f, want[f], have[f])) for f in TEXT_FIELDS]
    language = live["snippet"].get("defaultLanguage")
    archived = old.get("localizations", {}).get(language)
    if archived is not None:
        localized = live.get("localizations", {}).get(language, {})
        expected = want if is_new else archived
        rows += [(f"localizations.{language}.{f}", expected.get(f), localized.get(f),
                  same(f, expected.get(f), localized.get(f))) for f in ("title", "description")]
    return rows


def load_applied(batch: Path) -> dict:
    path = batch / "applied.json"
    return read_json(path) if path.is_file() else {"videos": {}}


def status_line(record: dict) -> str:
    words = []
    for key, name in (("text", "描述" if record.get("thumbnailOnly") else "标题"), ("thumbnail", "缩略图")):
        part = record.get(key)
        if not part:
            words.append(f"{name}未换")
        elif part["state"] == "unconfirmed":
            words.append(f"{name}{'未换' if part['target'] == 'new' else '未换回'}")
        else:
            words.append(f"{name}{'已换' if part['state'] == 'new' else '已换回'}")
    return "、".join(words)


def note(batch: Path, applied: dict, video_id: str, event: str = "", **changes) -> None:
    """改这一条的记录并立刻落盘。"""
    record = applied["videos"].setdefault(video_id, {"history": []})
    record.update(changes)
    if event:
        record["history"].append({"at": now(), "event": event})
    record["status"] = status_line(record)
    write_json(batch / "applied.json", applied)


def write_part(batch: Path, applied: dict, video_id: str, key: str, target: str, event: str, send, extra: dict) -> None:
    """发请求前先记“没确认”：中途断了，重跑和回滚都知道这一步可能已经生效。"""
    note(batch, applied, video_id, **{key: {"state": "unconfirmed", "target": target, "at": now(), **extra}})
    retry(send)
    note(batch, applied, video_id, event, **{key: {"state": target, "target": target, "at": now(), **extra}})


def new_text(package: dict) -> dict:
    """上线的是第 1 套标题；另外几套在 Studio 的「测试和比较」里加。"""
    return {"title": default_set(package)["title"], "description": package["description"], "tags": package["tags"]}


def old_thumb(batch: Path, video: dict) -> Path:
    path = batch / video["thumbnail"]["file"]
    if not path.is_file() or mf.sha256_of(path) != video["thumbnail"]["sha256"]:
        raise mf.ManifestError(f"旧缩略图存档不在或校验值不对：{path}")
    return path


def print_request(video_id: str, body: dict, thumb: Path) -> None:
    print(f"\n===== {video_id} =====\nvideos.update part=snippet")
    print(json.dumps({"id": video_id, "snippet": body}, ensure_ascii=False, indent=2))
    print(f"thumbnails.set：{thumb}")


def switch(batch: Path, only: str | None, dry: bool, target: str) -> int:
    """target 是 "new"（apply）或 "old"（rollback）。逐条做，不并发。"""
    if not dry:
        guard.assert_writable(batch, only)
    config = read_json(batch / "config.json")
    snapshot = load_snapshot(batch)
    videos = selected(snapshot, only)
    if not dry:
        # 整批先过保护名单，不能写了一半才发现后面混有受保护期。
        guard.assert_writable(videos)
        guard.assert_handle(config.get("channelHandle"))
        guard.assert_handle(snapshot.get("channelHandle"))
        for video in videos:
            path = package_path(batch, video["videoId"])
            guard.assert_writable(path, read_json(path) if path.is_file() else None)
    packages, thumbs = {}, {}
    if target == "new":
        if check(batch, only, final=True):
            raise mf.ManifestError("新材料没通过核对，什么都没做")
        videos = sorted(videos, key=lambda v: v["viewCount"])  # 播放多的排最后
        root = media_root()
        for video in videos:
            video_id = video["videoId"]
            packages[video_id] = read_json(package_path(batch, video_id))
            thumbs[video_id] = root / default_set(packages[video_id])["thumbnail"]["file"]
    else:
        thumbs = {v["videoId"]: old_thumb(batch, v) for v in videos}
    if dry:
        print("# 只打印，不联网。categoryId 和语言取自存档，实际执行时照抄线上现值")
        for video in videos:
            video_id = video["videoId"]
            text = new_text(packages[video_id]) if target == "new" else text_of(video["snippet"])
            print_request(video_id, snippet_body(text, video["snippet"]), thumbs[video_id])
        return 0

    guard.assert_writable(*thumbs.values())
    api = retry(lambda: connect(config))
    applied = load_applied(batch)
    failed, wrote = 0, False
    for video in videos:
        video_id, old = video["videoId"], text_of(video["snippet"])
        record = applied["videos"].get(video_id, {})
        if wrote:
            time.sleep(PAUSE)
            wrote = False
        live = read_live(api, video_id)
        if not live:
            print(f"{video_id}：读不到这条视频，没改")
            failed += 1
            continue
        current = text_of(live["snippet"])
        thumb = record.get("thumbnail") or {}
        if target == "new":
            new = new_text(packages[video_id])
            known_new, want = [new], new
        else:
            # 上线时实际发出的值优先；没有记录时用现在的 package.json
            known_new = [record["newText"]] if "newText" in record else []
            path = package_path(batch, video_id)
            if path.is_file():
                package = read_json(path)
                if not shape_errors(package):
                    known_new.append(new_text(package))
            new, want = None, old
        is_old = same_text(current, old)
        is_new = any(same_text(current, t) for t in known_new)
        if not is_old and not is_new:
            print(f"{video_id}：线上被改过（和存档旧值、新值都不一样），没改")
            failed += 1
            continue

        need_text = not same_text(current, want)
        if target == "new":
            sha = default_set(packages[video_id])["thumbnail"]["sha256"]
            need_thumb = thumb.get("state") != "new" or thumb.get("sha256") != sha
        else:
            sha = video["thumbnail"]["sha256"]
            need_thumb = need_text or thumb.get("state") in ("new", "unconfirmed")
        # 只换封面的记一笔：状态里的文字部分写“描述”，因为标题和标签不动
        extra_record = {"newText": new, "thumbnailOnly": thumbnail_only(packages[video_id])} if new else {}
        if need_text:
            if extra_record:
                note(batch, applied, video_id, **extra_record)
            body = snippet_body(want, live["snippet"])
            wrote = True
            write_part(batch, applied, video_id, "text", target,
                       ("换上去掉禁用行的描述（只换封面）" if extra_record.get("thumbnailOnly") else "换上新标题、描述、标签")
                       if target == "new" else "换回旧标题、描述、标签",
                       lambda: api.update_snippet(video_id, body), {})
        else:
            print(f"{video_id}：标题、描述、标签已是{'新' if target == 'new' else '旧'}值")
            done = record.get("text") or {}
            # 回应丢了、下次回读发现已经生效的，在这里认回来
            if (record or target == "new") and done.get("state") != target:
                note(batch, applied, video_id, "回读确认已是" + ("新值" if target == "new" else "旧值"),
                     text={"state": target, "target": target, "at": now()}, **extra_record)
        if need_thumb:
            wrote = True
            write_part(batch, applied, video_id, "thumbnail", target,
                       "换上新缩略图" if target == "new" else "换回旧缩略图",
                       lambda: api.set_thumbnail(video_id, thumbs[video_id]), {"sha256": sha})
        if video_id not in applied["videos"]:
            continue  # 从没换过，回滚时不留记录

        after = read_live(api, video_id) if wrote else live
        rows = compare_live(video, after, want, target == "new") if after else []
        bad = [name for name, _, _, matched in rows if not matched]
        matched = bool(rows) and not bad
        note(batch, applied, video_id, readback={"at": now(), "matched": matched, "mismatch": bad})
        failed += not matched
        print(f"{video_id}：{applied['videos'][video_id]['status']}；回读" +
              ("一致" if matched else f"不一致（{'、'.join(bad) or '读不到'}）"))
    print(f"处理 {len(videos)} 条，{failed} 条有问题")
    return 1 if failed else 0


def verify(batch: Path, only: str | None) -> int:
    config = read_json(batch / "config.json")
    videos = selected(load_snapshot(batch), only)
    applied = load_applied(batch)["videos"]
    api = retry(lambda: connect(config))
    ok = True
    for video in videos:
        video_id = video["videoId"]
        record = applied.get(video_id, {})
        is_new = (record.get("text") or {}).get("state") == "new"
        print(f"\n===== {video_id}（期望{'新' if is_new else '旧'}值） =====")
        live = read_live(api, video_id)
        if not live:
            print("读不到这条视频")
            ok = False
            continue
        want = record["newText"] if is_new else text_of(video["snippet"])
        for name, expected, have, matched in compare_live(video, live, want, is_new):
            ok &= matched
            print(f"{'一致' if matched else '不一致'}  {name}" + ("" if matched else f"（线上值 {have!r}，期望值 {expected!r}）"))
        thumb = record.get("thumbnail")
        if not thumb:
            print("缩略图：没换过")
        elif thumb["state"] == "unconfirmed":
            print(f"缩略图：{thumb['at']} 那次上传没有确认成功，重跑上一条命令补上")
        else:
            which = "新图" if thumb["state"] == "new" else "旧图"
            print(f"缩略图：{which}已于 {thumb['at']} 上传，请到观看页人工看 https://www.youtube.com/watch?v={video_id}")
    return 0 if ok else 1


def publish_hint(error: str) -> str:
    if "quotaExceeded" in error:
        return "\n今天的 API 配额用完了：明天重跑同一命令接着做"
    if "invalid_grant" in error or "HTTP 401" in error:
        return "\n授权失效：先运行 python3 tools/youtube-upload/upload.py --auth 重新授权，再重跑同一命令"
    return "\n已完成的记在 applied.json，稍后重跑同一命令接着做"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = {}
    for name, text in (("snapshot", "存档线上旧值（只用只读接口）"), ("check", "按频道规范核对新材料，不联网"),
                       ("page", "生成对比页 compare.html，不联网"), ("apply", "把新材料换上线并回读核对"),
                       ("verify", "回读线上值，和应有的值逐项比对"), ("rollback", "按存档换回旧值和旧缩略图")):
        sub[name] = commands.add_parser(name, help=text, description=text)
        sub[name].add_argument("batch", type=Path, help="批次目录（里面有 config.json）")
    sub["snapshot"].add_argument("--refresh-stats", action="store_true", help="已有存档时只更新播放数和取数时间")
    for name in ("check", "page", "apply", "verify", "rollback"):
        sub[name].add_argument("--only", metavar="ID,…", help="只处理这些视频；ID 以连字符开头时写成 --only=-abc")
    sub["check"].add_argument("--final", action="store_true", help="另外要求每条都有材料和合格的缩略图成品")
    for name in ("apply", "rollback"):
        sub[name].add_argument("--dry-run", action="store_true", help="只打印请求体，不联网")
    args = parser.parse_args(argv)
    try:
        if args.command == "snapshot":
            return snapshot(args.batch, args.refresh_stats)
        if args.command == "check":
            return check(args.batch, args.only, args.final)
        if args.command == "page":
            return page(args.batch, args.only)
        try:
            if args.command == "verify":
                return verify(args.batch, args.only)
            return switch(args.batch, args.only, args.dry_run, "new" if args.command == "apply" else "old")
        except yt.ApiError as ex:
            raise yt.ApiError(f"{ex}{publish_hint(str(ex))}") from ex
    except guard.GuardError as ex:
        print(f"错误：{ex}", file=sys.stderr)
        return ex.code
    except (mf.ManifestError, yt.ApiError, WorkDirError) as ex:
        print(f"错误：{ex}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
