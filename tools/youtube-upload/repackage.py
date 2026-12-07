#!/usr/bin/env python3
"""历史视频换标题、描述、标签和缩略图：存档旧值、按频道规范核对新材料、生成对比页。用法见同目录 README.md。"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import struct
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "workdir")]

import manifest as mf  # noqa: E402
import upload  # noqa: E402
import youtube_api as yt  # noqa: E402
from workroot import WorkDirError, require_disk  # noqa: E402

SNIPPET_FIELDS = ("title", "description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage")
EXPRESSIONS = ("震惊", "怀疑", "坏笑", "焦虑", "得意")
# 频道档案「发布包」的订阅引导固定段落
SUBSCRIBE = ("If you enjoyed this video, please like, share, save, and subscribe. "
             "If there's something you'd like me to cover, leave it in the comments.")
THUMB_SIZE = (1280, 720)
THUMB_MAX_BYTES = 2_000_000  # 和 channels/raychui/thumbnail/template.json 的 max_bytes 一致
URL_RE = re.compile(r"https?://[^\s<>\"'（）]+")
CHAPTER_RE = re.compile(r"^[ \t]*((?:\d{1,2}:)?\d{1,2}:\d\d)(?![\d:])", re.M)


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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
            "publishedAt": snippet.get("publishedAt"),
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
    for name, kind in (("videoId", str), ("mainKeyword", str), ("title", str), ("titleZh", str),
                       ("titleUnchanged", bool), ("alternates", list), ("description", str), ("tags", list),
                       ("thumbnail", dict)):
        if not isinstance(package.get(name), kind):
            errors.append(f"缺字段或类型不对：{name}")
    for name in ("alternates", "tags"):
        if isinstance(package.get(name), list) and not all(isinstance(x, str) for x in package[name]):
            errors.append(f"{name} 里要全是字符串")
    if isinstance(package.get("thumbnail"), dict):
        errors += [f"缺字段或类型不对：thumbnail.{name}" for name in ("line1", "line2", "textZh", "expression", "prop")
                   if not isinstance(package["thumbnail"].get(name), str)]
    if isinstance(package.get("mainKeyword"), str) and not package["mainKeyword"].strip():
        errors.append("mainKeyword 是空的")
    return errors


def rule_errors(package: dict, old: dict, config: dict) -> list[str]:
    """单条视频的频道规范。old 是 snapshot.json 里这条的存档。"""
    errors = []
    keyword, title, description = package["mainKeyword"].lower(), package["title"], package["description"]
    old_title, old_description = old["snippet"]["title"], old["snippet"].get("description", "")
    thumb = package["thumbnail"]

    if len(title) > 70:
        errors.append(f"标题超长：{len(title)} 个字符（上限 70）")
    at = title.lower().find(keyword)
    if at < 0:
        errors.append("标题里没有 mainKeyword")
    elif at + len(keyword) > 40:
        errors.append(f"标题里 mainKeyword 结束在第 {at + len(keyword)} 个字符（要在 40 以内）")
    if set("#<>") & set(title):
        errors.append("标题里有 # < >")
    if old["viewCount"] >= config["protectedViews"]:
        old_at = old_title.lower().find(keyword)
        if old_at < 0:
            errors.append(f"保护档（播放 {old['viewCount']}）：mainKeyword 不在旧标题里")
        elif at != old_at:
            errors.append(f"保护档（播放 {old['viewCount']}）：mainKeyword 在标题里的位置变了（旧标题第 {old_at + 1} 个字符起）")
    if package["titleUnchanged"] and title != old_title:
        errors.append("titleUnchanged 为真，但标题和旧标题不一样")
    if not package["titleUnchanged"] and title == old_title:
        errors.append("titleUnchanged 为假，但标题和旧标题一样")

    if len(description) > 5000:
        errors.append(f"描述超长：{len(description)} 个字符（上限 5000）")
    if set("<>") & set(description):
        errors.append("描述里有 < >")
    if keyword not in description[:200].lower():
        errors.append("描述前 200 个字符里没有 mainKeyword")
    urls = lambda text: [u.rstrip(".,;:!?)]") for u in URL_RE.findall(text)]  # noqa: E731
    kept = set(urls(description))
    errors += [f"描述里少了旧网址：{u}" for u in urls(old_description) if u not in kept]
    old_times, new_times = CHAPTER_RE.findall(old_description), CHAPTER_RE.findall(description)
    if new_times != old_times:
        errors.append(f"章节时间和旧描述不一致：旧 {old_times}，新 {new_times}")
    if SUBSCRIBE not in description.replace("’", "'"):
        errors.append("描述里没有订阅引导固定段落")
    lines = description.strip().splitlines()
    words = lines[-1].split() if lines else []
    if not (3 <= len(words) <= 5 and all(re.fullmatch(r"#[^#\s]+", w) for w in words)):
        errors.append("描述最末一行要是 3–5 个话题标签")

    if mf.tag_length(package["tags"]) > 500:
        errors.append(f"标签超长：按 YouTube 算法 {mf.tag_length(package['tags'])}（上限 500）")
    if keyword not in [t.lower() for t in package["tags"]]:
        errors.append("标签里没有 mainKeyword")

    line1, line2 = thumb["line1"], thumb["line2"]
    if len(line1) > 11:
        errors.append(f"缩略图第 1 行超长：{len(line1)} 个字符（上限 11）")
    if not re.fullmatch(r"[^\[\]]*\[[^\[\]]+\][^\[\]]*", line2):
        errors.append("缩略图第 2 行要有且只有一对方括号")
    bare = line2.replace("[", "").replace("]", "")
    if len(bare) > 7:
        errors.append(f"缩略图第 2 行超长：{len(bare)} 个字符（上限 7，方括号不算）")
    if thumb["expression"] not in EXPRESSIONS:
        errors.append(f"表情要是 {'、'.join(EXPRESSIONS)} 之一")

    texts = {"标题": "\n".join([title, *package["alternates"]]), "描述": description,
             "标签": "\n".join(package["tags"]), "缩略图文案": f"{line1} {bare}\n{thumb['textZh']}"}
    for banned in config["forbiddenNames"]:
        errors += [f"{where}里出现禁用名 {banned}" for where, text in texts.items() if banned.lower() in text.lower()]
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


def final_errors(package: dict, root: Path) -> list[str]:
    thumb = package["thumbnail"]
    name = thumb.get("file")
    if not name:
        return ["thumbnail.file 还没填"]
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
        if not problems[video_id]:
            users.setdefault(package["mainKeyword"].strip().lower(), []).append(video_id)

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
            others = [i for i in users[package["mainKeyword"].strip().lower()] if i != video_id]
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


def new_thumb(package: dict | None, root: Path) -> tuple[str | None, str]:
    """（新缩略图的 file:// 地址, 没有地址时写什么）。"""
    if not package:
        return None, "待做"
    name = (package.get("thumbnail") or {}).get("file")
    if not name:
        return None, "缩略图未生成"
    path = (root / name).resolve()
    return (path.as_uri(), "") if path.is_file() else (None, "缩略图文件不存在")


def serp_block(root: Path, batch: Path, video_id: str) -> str:
    # 文件名是 research.mjs mock 的“图名-主题.png”，旧图名 old、新图名 thumb
    folder = (root / "repackage" / batch.name / "work" / video_id / "serp").resolve()
    shots = [(f"{label} · {tone}", folder / f"{stem}-{theme}.png")
             for theme, tone in (("light", "浅色"), ("dark", "深色"))
             for stem, label in (("old", "旧"), ("thumb", "新"))]
    if not any(p.is_file() for _, p in shots):
        return '<p class="muted">搜索页模拟：未生成</p>'
    figures = "".join(
        f"<figure><figcaption>{e(label)}</figcaption>"
        + (f'<a href="{e(p.as_uri())}"><img src="{e(p.as_uri())}" alt=""></a>' if p.is_file() else '<p class="muted">未生成</p>')
        + "</figure>"
        for label, p in shots)
    return f'<h3>放进搜索结果页</h3><div class="two serp">{figures}</div>'


def pair(old_html: str, new_html: str) -> str:
    return f'<div class="two"><div><h4>旧</h4>{old_html}</div><div><h4>新</h4>{new_html}</div></div>'


def video_section(number: int, video: dict, package: dict | None, error: str, batch: Path, root: Path,
                  protected: bool) -> str:
    video_id, snippet = video["videoId"], video["snippet"]
    old_src = urllib.parse.quote(video["thumbnail"]["file"])
    duration = clock(video["durationSeconds"])
    new_src, empty = new_thumb(package, root)
    pending = f'<p class="todo">{e(error or "待做")}</p>'
    data = package or {}
    doc = batch / "videos" / video_id / "改版说明.md"
    why = why_section(doc)
    doc_link = (f'<a href="{e(urllib.parse.quote(f"videos/{video_id}/改版说明.md"))}">《改版说明.md》</a>'
                if doc.is_file() else "《改版说明.md》（还没有）")

    thumbs = pair(*(thumb_box(src, 360, duration, note) + thumb_box(src, 168, duration, note)
                    for src, note in ((old_src, ""), (new_src, empty))))

    old_title = f'<p class="title">{e(snippet["title"])}</p><p class="muted">{len(snippet["title"])} 个字符</p>'
    new_title, banner = pending, ""
    if package:
        title = data.get("title", "")
        alternates = "".join(f"<li>备选 {i}：{e(t)}</li>" for i, t in enumerate(data.get("alternates", []), 1))
        new_title = (f'<p class="title">{e(title)}</p><p class="muted">{len(title)} 个字符 · {e(data.get("titleZh", ""))}</p>'
                     f"<ul>{alternates}</ul>")
        if data.get("titleUnchanged"):
            banner = (f'<div class="same"><strong>标题不变</strong>'
                      f'<p class="pre">{e(why or "理由见《改版说明.md》")}</p></div>')

    description = lambda text: f'<p class="pre">{e(text)}</p>'  # noqa: E731
    tags = lambda items: "".join(f"<span class=\"tag\">{e(t)}</span>" for t in items) or '<p class="muted">无</p>'  # noqa: E731
    reason = ""
    if package:
        thumb = data.get("thumbnail") or {}
        words = " / ".join(str(thumb.get(k, "")) for k in ("line1", "line2"))
        reason = (f"<h3>为什么这么改</h3><p>主关键词：<strong>{e(data.get('mainKeyword', ''))}</strong></p>"
                  f"<p>缩略图文案：{e(words)}（{e(thumb.get('textZh', ''))}）</p>"
                  + (f'<p class="pre">{e(why)}</p>' if why else "") + f"<p>详细说明：{doc_link}</p>")

    badge = '<span class="protected">保护档</span>' if protected else ""
    return f"""<section id="v{number}">
<h2>{number}. {e(snippet["title"])} {badge}</h2>
<p class="muted">{e(video_id)} · {duration} · 播放 {video["viewCount"]} ·
<a href="https://www.youtube.com/watch?v={e(video_id)}">观看页</a></p>
{banner}
<h3>缩略图</h3>{thumbs}
<h3>标题</h3>{pair(old_title, new_title)}
{serp_block(root, batch, video_id)}
<details><summary>描述（旧 / 新）</summary>{pair(description(snippet.get("description", "")),
                                          description(data.get("description", "")) if package else pending)}</details>
<h3>标签</h3>{pair(tags(snippet.get("tags", [])), tags(data.get("tags", [])) if package else pending)}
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
.protected { background: #7a1fa2; color: #fff; font-size: 13px; padding: 2px 8px; border-radius: 10px; }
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
<p>看完回一句话就行，例如「都可以」，或「第 3 条标题用备选 2」。有要改的，说第几条、改哪里。</p>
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
    summary = f"共 {len(entries)} 条：{len(done) - unchanged} 条改了标题，{unchanged} 条标题不变"
    summary += f"，{len(entries) - len(done)} 条待做。" if len(done) < len(entries) else "。"

    grid, sections = [], []
    for number, (video, package, error) in enumerate(entries, 1):
        duration = clock(video["durationSeconds"])
        old_title = video["snippet"]["title"]
        new_src, empty = new_thumb(package, root)
        old_src = urllib.parse.quote(video["thumbnail"]["file"])
        grid.append(
            f'<a href="#v{number}">'
            f'<div class="new">{thumb_box(new_src, 220, duration, empty)}<p>{e(package["title"] if package else old_title)}</p></div>'
            f'<div class="old">{thumb_box(old_src, 220, duration, "")}<p>{e(old_title)}</p></div></a>')
        sections.append(video_section(number, video, package, error, batch, root,
                                      video["viewCount"] >= config["protectedViews"]))
    parts = {"SUMMARY": e(summary), "GRID": "".join(grid), "SECTIONS": "\n".join(sections)}
    out = batch / "compare.html"
    # 一次替换完：描述里恰好出现占位符也不会被再替换
    out.write_text(re.sub(r"__(SUMMARY|GRID|SECTIONS)__", lambda m: parts[m[1]], PAGE), encoding="utf-8")
    print(summary)
    print(f"已写出 {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = {}
    for name, text in (("snapshot", "存档线上旧值（只用只读接口）"), ("check", "按频道规范核对新材料，不联网"),
                       ("page", "生成对比页 compare.html，不联网")):
        sub[name] = commands.add_parser(name, help=text, description=text)
        sub[name].add_argument("batch", type=Path, help="批次目录（里面有 config.json）")
    sub["snapshot"].add_argument("--refresh-stats", action="store_true", help="已有存档时只更新播放数和取数时间")
    for name in ("check", "page"):
        sub[name].add_argument("--only", metavar="ID,…", help="只处理这些视频；ID 以连字符开头时写成 --only=-abc")
    sub["check"].add_argument("--final", action="store_true", help="另外要求每条都有材料和合格的缩略图成品")
    args = parser.parse_args(argv)
    try:
        if args.command == "snapshot":
            return snapshot(args.batch, args.refresh_stats)
        if args.command == "check":
            return check(args.batch, args.only, args.final)
        return page(args.batch, args.only)
    except (mf.ManifestError, yt.ApiError, WorkDirError) as ex:
        print(f"错误：{ex}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
