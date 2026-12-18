"""repackage.py 命令行的对外表现：对着本机假 YouTube 跑，看退出码、打印和写出的文件。不联网。"""
import contextlib
import copy
import hashlib
import io
import json
import os
import struct
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import repackage  # noqa: E402
import youtube_api  # noqa: E402
from workroot import work_root  # noqa: E402

SUBSCRIBE = ("If you enjoyed this video, please like, share, save, and subscribe. "
             "If there's something you'd like me to cover, leave it in the comments.")
OLD_DESCRIPTION = ("Old opening about Claude Code.\nFull article: https://www.patreon.com/posts/123\n"
                   "Repo: https://github.com/example/skills\n\n"
                   "00:00 Start\n01:30 Middle\n12:05 End\n\n#ClaudeCode #AI #Coding")
NEW_DESCRIPTION = ("Claude Code tips for beginners.\nRepo: https://github.com/example/skills\n\n"
                   f"00:00 Why\n01:30 How\n12:05 Wrap-up\n\n{SUBSCRIBE}\n\n#ClaudeCode #AI #Coding")


def make_set(title, line1, line2, expression, prop):
    return {"title": title, "titleZh": "中文", "angle": "角度",
            "thumbnail": {"line1": line1, "line2": line2, "textZh": "中文", "expression": expression,
                          "prop": prop, "logo": None}}


PACKAGE = {
    "videoId": "aaa", "mainKeyword": "Claude Code", "titleUnchanged": False,
    "sets": [make_set("Claude Code: Three New Habits", "STOP DOING", "THIS [3x]", "震惊", "a notebook"),
             make_set("Claude Code: Stop Guessing", "NO MORE", "[GUESS]", "怀疑", "a magnifying glass"),
             make_set("Claude Code: Start Here", "START", "[HERE]", "得意", "a map")],
    "description": NEW_DESCRIPTION, "tags": ["claude code", "ai coding"],
}


# 只换封面：标题、标签不变，描述是旧描述去掉含禁用词（patreon）的整行
THUMB_ONLY = {
    **copy.deepcopy(PACKAGE), "scope": "thumbnailOnly", "titleUnchanged": True,
    "description": OLD_DESCRIPTION.replace("Full article: https://www.patreon.com/posts/123\n", ""),
    "tags": ["old tag"],
}
for _item in THUMB_ONLY["sets"]:
    _item["title"] = "Claude Code: Old Title aaa"


def png(width, height, size=100):
    head = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", width, height)
    return head.ljust(size, b"\0")


def with_title(package, title, number=0):
    """换掉第 number+1 套的标题，其余照旧。"""
    changed = copy.deepcopy(package)
    changed["sets"][number]["title"] = title
    return changed


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, body, raw=None):
        data = raw if raw is not None else json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if urlparse(self.path).path == "/token":
            self.reply({"access_token": "fake-access", "expires_in": 3600})
        else:
            self.server.writes.append(self.path)
            self.reply({})

    def do_PUT(self):
        self.server.writes.append(self.path)
        self.reply({})

    def do_GET(self):
        server, url = self.server, urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == "/channels":
            self.reply({"items": [{"id": "UCcOq1sHODAc4UTiGGc8_5hw",
                                   "snippet": {"title": "Ray Chui", "customUrl": server.handle},
                                   "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]})
        elif url.path == "/playlistItems":  # 两页
            ids = list(server.videos)
            page = ids[2:] if "pageToken" in query else ids[:2]
            more = {} if "pageToken" in query else {"nextPageToken": "next"}
            self.reply({"items": [{"contentDetails": {"videoId": i}} for i in page], **more})
        elif url.path == "/videos":
            self.reply({"items": [server.videos[i] for i in query["id"][0].split(",") if i in server.videos]})
        elif url.path.startswith("/thumb/"):
            self.reply(None, raw=b"\xff\xd8" + url.path.encode() + server.thumb_version)


class RepackageCase(unittest.TestCase):
    handler = Handler

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=work_root())
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.batch, self.media = self.root / "20261207", self.root / "media"
        server = self.server = ThreadingHTTPServer(("127.0.0.1", 0), self.handler)
        base = f"http://127.0.0.1:{server.server_port}"
        server.handle, server.thumb_version, server.writes = "@raychuiai", b"v1", []
        server.videos = {}
        for video_id, duration, views in (("aaa", "PT13M", 7), ("short", "PT46S", 9), ("ep1", "PT10M", 3),
                                          ("-top", "PT1H2M3S", 1310)):
            server.videos[video_id] = {
                "id": video_id,
                "snippet": {"title": f"Claude Code: Old Title {video_id}", "description": OLD_DESCRIPTION,
                            "tags": ["old tag"], "categoryId": "28", "defaultLanguage": "en",
                            "publishedAt": "2026-11-01T00:00:00Z", "channelTitle": "not archived",
                            "thumbnails": {"default": {"url": f"{base}/thumb/{video_id}/small", "width": 120, "height": 90},
                                           "maxres": {"url": f"{base}/thumb/{video_id}/max", "width": 1280, "height": 720}}},
                "contentDetails": {"duration": duration},
                "statistics": {"viewCount": str(views)},
                "localizations": {"en": {"title": f"Claude Code: Old Title {video_id}"}},
            }
        threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        send = youtube_api._send

        def local_only(request):  # 漏换了某个接口地址时当场失败，绝不连到真实 YouTube
            if not request.full_url.startswith(base):
                raise AssertionError(f"测试里要连外网：{request.full_url}")
            return send(request)

        for name, value in (("API", base), ("UPLOAD", base), ("BACKOFF", 0), ("_send", local_only)):
            patch = mock.patch.object(youtube_api, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        env = mock.patch.dict(os.environ, {"YOUTUBE_SECRET_DIR": str(self.root / "secrets"),
                                           "RAYCHUI_MEDIA_ROOT": str(self.media), "NO_PROXY": "127.0.0.1"})
        env.start()
        self.addCleanup(env.stop)
        self.write(self.root / "secrets/client_secret_x.json", json.dumps({"installed": {
            "client_id": "id", "client_secret": "s", "token_uri": base + "/token", "auth_uri": base}}))
        self.write(self.root / "secrets/token.json", json.dumps({"refresh_token": "r"}))
        self.write(self.batch / "config.json", json.dumps({
            "channelHandle": "@raychuiai", "exclude": ["ep1"], "minDurationSeconds": 181,
            "forbiddenNames": ["Gary Chen"], "forbiddenWords": {"patreon": "已去掉 Patreon 链接"}}))

    def write(self, path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        return path

    def run_cli(self, command, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = repackage.main([command, str(self.batch), *args])
            except SystemExit as ex:
                code = ex.code
        return code, out.getvalue()

    def snapshot(self, *args):
        code, out = self.run_cli("snapshot", *args)
        self.assertEqual(code, 0, out)
        return {v["videoId"]: v for v in json.loads((self.batch / "snapshot.json").read_text())["videos"]}

    def put_package(self, package, video_id="aaa"):
        self.write(self.batch / "videos" / video_id / "package.json", json.dumps(package))


class SnapshotTest(RepackageCase):
    def test_keeps_long_videos_that_are_not_excluded_with_old_values_and_thumbnails(self):
        videos = self.snapshot()
        self.assertEqual(sorted(videos), ["-top", "aaa"])
        old = videos["aaa"]
        self.assertEqual(old["durationSeconds"], 780)
        self.assertEqual(old["viewCount"], 7)
        self.assertEqual(old["snippet"], {"title": "Claude Code: Old Title aaa", "description": OLD_DESCRIPTION,
                                          "tags": ["old tag"], "categoryId": "28", "defaultLanguage": "en"})
        self.assertEqual(old["localizations"], {"en": {"title": "Claude Code: Old Title aaa"}})
        thumb = (self.batch / old["thumbnail"]["file"]).read_bytes()
        self.assertEqual(thumb, b"\xff\xd8/thumb/aaa/maxv1")
        self.assertEqual(old["thumbnail"]["sha256"], hashlib.sha256(thumb).hexdigest())
        self.assertEqual(self.server.writes, [])

    def test_rerun_never_overwrites_old_values(self):
        self.snapshot()
        before = {p: p.read_bytes() for p in self.batch.rglob("*") if p.is_file()}
        self.server.videos["aaa"]["snippet"]["title"] = "new title now live"
        self.server.videos["aaa"]["statistics"]["viewCount"] = "99"
        self.server.thumb_version = b"v2"
        code, out = self.run_cli("snapshot")
        self.assertEqual(code, 0, out)
        self.assertIn("已存档 2 条", out)
        self.assertEqual({p: p.read_bytes() for p in self.batch.rglob("*") if p.is_file()}, before)
        videos = self.snapshot("--refresh-stats")
        self.assertEqual(videos["aaa"]["viewCount"], 99)
        self.assertEqual(videos["aaa"]["snippet"]["title"], "Claude Code: Old Title aaa")
        self.assertEqual((self.batch / "old-thumbs/aaa.jpg").read_bytes(), b"\xff\xd8/thumb/aaa/maxv1")

    def test_wrong_channel_stops(self):
        self.server.handle = "@lc"
        code, out = self.run_cli("snapshot")
        self.assertEqual(code, 18, out)
        self.assertFalse((self.batch / "snapshot.json").exists())


class CheckTest(RepackageCase):
    def setUp(self):
        super().setUp()
        self.snapshot()

    def check(self, package, *args, video_id="aaa"):
        self.put_package(package, video_id)
        return self.run_cli("check", f"--only={video_id}", *args)

    def assert_rejected(self, reason, change, base=PACKAGE, video_id="aaa"):
        package = copy.deepcopy(base)
        change(package)
        code, out = self.check(package, video_id=video_id)
        self.assertEqual(code, 1, out)
        self.assertIn(reason, out)

    def test_compliant_package_passes(self):
        code, out = self.check(PACKAGE)
        self.assertEqual(code, 0, out)
        self.assertIn("aaa  通过", out)

    def test_each_violation_is_rejected(self):
        def description(old, new):
            return lambda p: p.update(description=p["description"].replace(old, new))

        def title(text, number=0):
            return lambda p: p["sets"][number].update(title=text)

        def thumb(number=0, **values):
            return lambda p: p["sets"][number]["thumbnail"].update(values)

        cases = {
            "第 1 套标题超长": title("Claude Code: " + "x" * 58),
            "第 3 套标题里没有 mainKeyword": title("Codex: Three Habits", 2),
            "要在 40 以内": title("The Three Habits I Wish I Had From Claude Code"),
            "第 2 套标题里有 # < >": title("Claude Code: Habits #ai", 1),
            "第 1 套和第 2 套的标题一样": title("Claude Code - Stop Guessing!"),
            "titleUnchanged 为真": lambda p: p.update(titleUnchanged=True),
            "titleUnchanged 为假": title("Claude Code: Old Title aaa"),
            "sets 要有 1–3 套": lambda p: p["sets"].append(copy.deepcopy(p["sets"][0])),
            "描述超长": description("Why", "x" * 5000),
            "描述里有 < >": description("Why", "<Why>"),
            "前 200 个字符": description("Claude Code tips", "x" * 200 + " Claude Code tips"),
            "少了旧网址": description("example/skills", "example/other"),
            "描述里出现禁用词 patreon": description("Repo:", "Patreon: https://www.patreon.com/posts/123\nRepo:"),
            "章节时间": description("01:30 How\n", ""),
            "订阅引导": description("please like", "like"),
            "话题标签": description("#AI #Coding", "#AI"),
            "标签超长": lambda p: p.update(tags=["claude code", "x" * 500]),
            "标签里没有 mainKeyword": lambda p: p.update(tags=["ai coding"]),
            "第 1 套缩略图第 1 行超长": thumb(line1="STOP DOING IT"),
            "第 2 套缩略图第 2 行超长": thumb(1, line2="THESE [30x]"),
            "一对方括号": thumb(line2="THIS 3x"),
            "表情": thumb(expression="开心"),
            "第 1 套和第 3 套的表情一样": thumb(2, expression="震惊"),
            "第 2 套和第 3 套的主题物一样": thumb(2, prop="A Magnifying Glass"),
            "第 1 套和第 2 套的缩略图文案一样": thumb(1, line1="STOP DOING", line2="[THIS] 3x"),
            "标题里出现禁用名": title("Claude Code: gary chen Way", 1),
            "缩略图文案里出现禁用词": thumb(2, line1="PATREON"),
            "缺字段": lambda p: p.pop("tags"),
            "sets 第 2 套 thumbnail": lambda p: p["sets"][1].pop("thumbnail"),
        }
        for reason, change in cases.items():
            with self.subTest(reason):
                self.assert_rejected(reason, change)

    def test_long_video_title_limit_is_55(self):
        """频道档案「标题」：全长不超过 55 个字符（主编 2026-12-09 定）。"""
        package = copy.deepcopy(PACKAGE)
        package["sets"][0]["title"] = "Claude Code: " + "x" * 42
        code, out = self.check(package)
        self.assertEqual(code, 0, out)
        self.assert_rejected("上限 55", lambda p: p["sets"][0].update(title="Claude Code: " + "x" * 43))

    def test_keyword_ignores_case_and_punctuation(self):
        package = {**copy.deepcopy(PACKAGE), "mainKeyword": "grill me skill", "tags": ["grill-me skill", "ai"]}
        package["description"] = "The /grill-me skill, explained." + package["description"][len("Claude Code tips for beginners."):]
        for number, item in enumerate(package["sets"]):
            item["title"] = item["title"].replace("Claude Code", "/grill-me Skill")
        code, out = self.check(package)
        self.assertEqual(code, 0, out)

    def test_one_set_is_enough_and_old_patreon_link_may_go(self):
        package = {**copy.deepcopy(PACKAGE), "sets": PACKAGE["sets"][:1]}
        self.assertNotIn("patreon", package["description"])
        code, out = self.check(package)
        self.assertEqual(code, 0, out)

    def test_high_view_video_may_change_its_keyword_and_title(self):
        package = {**with_title(PACKAGE, "Use Claude Code: Habits"), "videoId": "-top"}
        code, out = self.check(package, video_id="-top")
        self.assertEqual(code, 0, out)

    def test_keywords_must_differ_across_the_batch(self):
        self.put_package({**PACKAGE, "videoId": "-top", "mainKeyword": "claude code"}, "-top")
        code, out = self.check(PACKAGE)
        self.assertEqual(code, 1, out)
        self.assertIn("重复", out)

    def test_hyphen_id_without_a_package_is_pending_and_unknown_id_is_an_error(self):
        code, out = self.run_cli("check", "--only=-top")
        self.assertEqual(code, 0, out)
        self.assertIn("还没有 package.json 1 条", out)
        self.assertEqual(self.run_cli("check", "--only=nope")[0], 1)

    def test_final_needs_every_video_and_a_distinct_matching_thumbnail_for_each_set(self):
        code, out = self.run_cli("check", "--final")
        self.assertEqual(code, 1, out)
        self.assertIn("-top  不通过：没有 package.json", out)

        def finished(first, others=(png(1280, 720, 101), png(1280, 720, 102))):
            package = copy.deepcopy(PACKAGE)
            for number, data in enumerate((first, *others)):
                name = f"t{number}.png"
                self.write(self.media / name, data)
                package["sets"][number]["thumbnail"].update(file=name, sha256=hashlib.sha256(data).hexdigest())
            return package

        code, out = self.check(finished(png(1280, 720)), "--final")
        self.assertEqual(code, 0, out)
        for data, reason in ((png(1920, 1080), "第 1 套缩略图要是 1280×720"), (png(1280, 720, 2_000_001), "超过 2 MB"),
                             (png(1280, 720, 101), "第 1 套和第 2 套是同一张缩略图")):
            code, out = self.check(finished(data), "--final")
            self.assertEqual(code, 1, out)
            self.assertIn(reason, out)
        package = finished(png(1280, 720))
        package["sets"][2]["thumbnail"]["file"] = None
        code, out = self.check(package, "--final")
        self.assertIn("第 3 套缩略图 thumbnail.file 还没填", out)
        package = finished(png(1280, 720))
        self.write(self.media / "t0.png", png(1280, 720, 103))
        code, out = self.check(package, "--final")
        self.assertIn("校验值", out)
        self.assertEqual(code, 1, out)

    def finished_thumbs(self, package):
        package = copy.deepcopy(package)
        for number, item in enumerate(package["sets"]):
            data = png(1280, 720, 100 + number)
            self.write(self.media / f"t{number}.png", data)
            item["thumbnail"].update(file=f"t{number}.png", sha256=hashlib.sha256(data).hexdigest())
        return package

    def test_thumbnail_only_keeps_old_title_tags_and_description_minus_forbidden_lines(self):
        code, out = self.check(self.finished_thumbs(THUMB_ONLY), "--final")
        self.assertEqual(code, 0, out)
        self.assertIn("aaa  通过", out)

    def test_thumbnail_only_rejects_anything_but_the_thumbnail_changing(self):
        def description(text):
            return lambda p: p.update(description=text)

        cases = {
            "只换封面：第 2 套标题要和旧标题一样": lambda p: p["sets"][1].update(title="Claude Code: New"),
            "只换封面：标签要和旧标签一样": lambda p: p.update(tags=["old tag", "claude code"]),
            "只换封面：描述要是旧描述去掉含禁用词的行": description(NEW_DESCRIPTION),
            "只换封面：描述要是旧描述去掉含禁用词的行 ": description(OLD_DESCRIPTION),
            "只换封面：titleUnchanged 要为真": lambda p: p.update(titleUnchanged=False),
            "scope 只能是 thumbnailOnly": lambda p: p.update(scope="titlesToo"),
            "第 1 套和第 3 套的表情一样": lambda p: p["sets"][2]["thumbnail"].update(expression="震惊"),
            "第 1 套缩略图第 1 行超长": lambda p: p["sets"][0]["thumbnail"].update(line1="STOP DOING IT"),
            "缩略图文案里出现禁用词": lambda p: p["sets"][2]["thumbnail"].update(line1="PATREON"),
        }
        for reason, change in cases.items():
            with self.subTest(reason):
                self.assert_rejected(reason.strip(), change, base=THUMB_ONLY)

    def test_thumbnail_only_still_needs_finished_thumbnails_with_final(self):
        code, out = self.check(THUMB_ONLY, "--final")
        self.assertEqual(code, 1, out)
        self.assertIn("第 1 套缩略图 thumbnail.file 还没填", out)


def design(package, *cards):
    """给每套补上设计卡三项；一行版式把文案放到 line1。"""
    changed = copy.deepcopy(package)
    for item, (skeleton, action, symbol) in zip(changed["sets"], cards):
        thumb = item["thumbnail"]
        thumb.pop("prop")
        thumb.update(skeleton=skeleton, action=action, symbols=[symbol])
        if skeleton in ("K3", "K4", "K6"):
            thumb.update(line1=f"{thumb['line1']} {thumb['line2']}", line2="")
    return changed


CARDS = design(PACKAGE, ("K4", "pointing", "cards"), ("K5", "twisting", "knob"), ("K1", "holding", "map"))


class DesignCardTest(RepackageCase):
    def setUp(self):
        super().setUp()
        self.snapshot()

    def result(self, change):
        package = copy.deepcopy(CARDS)
        change(package["sets"])
        self.put_package(package)
        return self.run_cli("check", "--only=aaa")

    def test_three_different_designs_pass_even_with_a_shared_expression(self):
        code, out = self.result(lambda sets: sets[1]["thumbnail"].update(expression="震惊"))
        self.assertEqual(code, 0, out)

    def test_design_card_violations_are_rejected(self):
        def thumb(number, **values):
            return lambda sets: sets[number]["thumbnail"].update(values)

        def one_skeleton(sets):
            for item in sets:
                item["thumbnail"].update(skeleton="K5", line1="STOP", line2=f"[{item['thumbnail']['action'][:3]}]")

        cases = {
            "同一期至少两种": one_skeleton,
            "第 1 套和第 2 套的小炸动作一样": thumb(1, action="Pointing"),
            "第 2 套和第 3 套的标志物一样": thumb(2, symbols=["Knob"]),
            "骨架要是": thumb(0, skeleton="K9"),
            "K4 是一行版式": thumb(0, line2="[NEW]"),
            "第 1 行要有且只有一对方括号": thumb(0, line1="NO BOX"),
            "thumbnail.symbols": thumb(1, symbols=[]),
            "sets 第 3 套 thumbnail.action": lambda sets: sets[2]["thumbnail"].pop("action"),
            "sets 第 2 套 thumbnail.skeleton": lambda sets: sets[1]["thumbnail"].pop("skeleton"),
        }
        for reason, change in cases.items():
            with self.subTest(reason):
                code, out = self.result(change)
                self.assertEqual(code, 1, out)
                self.assertIn(reason, out)


class PageTest(RepackageCase):
    def test_page_shows_old_and_all_new_sets_and_marks_the_rest_as_todo(self):
        self.snapshot()
        self.put_package(PACKAGE)
        code, out = self.run_cli("page")
        self.assertEqual(code, 0, out)
        page = (self.batch / "compare.html").read_text()
        for text in ("Claude Code: Old Title aaa", "Claude Code: Three New Habits", "Claude Code: Stop Guessing",
                     "Claude Code: Start Here", "第 1 套（默认）", "第 3 套（测试和比较）", "THIS [3x]", "[GUESS]",
                     "主关键词到第 11 个字符", "Claude Code: Old Title -top", "old-thumbs/-top.jpg", "待做",
                     "搜索页模拟：未生成", "已去掉 Patreon 链接", "共 2 条：1 条改了标题，0 条标题不变，1 条待做"):
            self.assertIn(text, page)
        self.assertNotIn("保护档", page)

    def test_unchanged_title_reason_and_search_screenshots(self):
        self.snapshot()
        self.put_package({**with_title(PACKAGE, "Claude Code: Old Title aaa"), "titleUnchanged": True})
        self.write(self.batch / "videos/aaa/改版说明.md", "# 说明\n\n## 和旧版差在哪\n\n旧标题已经合规。\n\n## 其他\n\n别的\n")
        serp = self.media / "repackage/20261207/work/aaa/serp"
        shots = [self.write(serp / name, b"png") for name in ("old-light.png", "thumb-a-dark.png", "thumb-c-light.png")]
        code, out = self.run_cli("page", "--only=aaa")
        self.assertEqual(code, 0, out)
        page = (self.batch / "compare.html").read_text()
        for text in ("标题不变", "旧标题已经合规。", *(shot.as_uri() for shot in shots)):
            self.assertIn(text, page)
        self.assertNotIn("别的", page)
        self.assertNotIn("Old Title -top", page)

    def test_thumbnail_only_is_marked_and_shows_text_as_unchanged(self):
        self.snapshot()
        self.put_package(THUMB_ONLY)
        code, out = self.run_cli("page", "--only=aaa")
        self.assertEqual(code, 0, out)
        page = (self.batch / "compare.html").read_text()
        for text in ("只换封面", "标题不变", "标签不变", "描述不变，只删掉含禁用词的行",
                     "<del>Full article: https://www.patreon.com/posts/123</del>", "STOP DOING",
                     "共 1 条：0 条改了标题，1 条标题不变（其中 1 条只换封面）"):
            self.assertIn(text, page)


if __name__ == "__main__":
    unittest.main()
