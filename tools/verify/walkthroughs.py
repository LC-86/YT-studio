"""Small offline walkthroughs and media-library-backed walkthroughs."""
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/channel'))
from channel_config import active

CHANNEL = active()
RAY = CHANNEL.engine
STAGE = RAY / 'stage'
V11 = STAGE / 'fixtures/v11'
EPISODES = Path(CHANNEL.data['paths']['episodes_dir'])
THEME = Path(CHANNEL.data['paths']['theme_dir'])
THUMBNAIL = THEME / 'thumbnail/template.json'


class Walkthrough:
    def __init__(self, output, scratch):
        self.output = output
        self.scratch = scratch
        self.commands = []

    def run(self, *args, cwd=ROOT, env=None, log="output.txt"):
        args = [str(arg) for arg in args]
        overrides = {"UV_OFFLINE": "1", **(env or {})}
        command = shlex.join(["env", *(f"{key}={value}" for key, value in overrides.items()), *args])
        if cwd != ROOT:
            command = f"(cd {shlex.quote(str(cwd.relative_to(ROOT)))} && {command})"
        with (self.output / log).open("a") as stream:
            print(f"$ {command}", file=stream, flush=True)
            try:
                code = subprocess.run(
                    args, cwd=cwd, env={**os.environ, **overrides},
                    stdout=stream, stderr=subprocess.STDOUT,
                ).returncode
            except OSError as error:
                print(error, file=stream)
                code = 1
            print(f"rc={code}", file=stream)
        self.commands.append(f"- `{command}` → {code}")
        if code:
            raise subprocess.CalledProcessError(code, args)

    def paint(self, name, drawing, *args):
        path = self.scratch / name
        self.run("uv", "run", "--offline", "--with", "pillow==13.0.0",
                 "python", "-B", "-c", drawing, path, *args)
        return path

    def browser(self):
        host = ROOT / 'tools/browser'
        tsx = host / 'node_modules/.bin/tsx'
        if not tsx.is_file():
            raise ValueError('缺少浏览器依赖，请先运行 npm ci --prefix tools/browser')
        self.run(tsx, 'smoke.ts', cwd=host, env={'TMPDIR': str(self.scratch)})

    def thumbnail(self):
        base = self.paint("paper.png", """
from PIL import Image, ImageDraw
import sys
image = Image.new("RGB", (1280, 720), "#FEF8EF")
ImageDraw.Draw(image).rounded_rectangle((960, 390, 1210, 650), 40, fill="#D97757")
image.save(sys.argv[1])
""")
        self.run("uv", "run", "--offline", "tools/thumbnail/compose.py", "text",
                 "--template", THUMBNAIL, "--base", base, "--line1", "5 SECONDS?",
                 "--line2", "TRY [0.2s]", "--out-dir", self.output, "--name", "thumbnail")

    def shorts_cover(self):
        sticker = self.paint("sticker.png", """
from PIL import Image, ImageDraw
import sys
image = Image.new("RGB", (600, 600), "#00FF00")
draw = ImageDraw.Draw(image)
draw.ellipse((60, 180, 540, 660), fill="white")
draw.ellipse((80, 200, 520, 640), fill="#FE8059")
draw.ellipse((210, 325, 250, 380), fill="#141414")
draw.ellipse((350, 325, 390, 380), fill="#141414")
draw.ellipse((268, 398, 332, 477), fill="#141414")
image.save(sys.argv[1])
""")
        spec = self.scratch / "sample.cover.json"
        spec.write_text(json.dumps({
            "template": str(THEME / "shorts-cover/template.json"),
            "lines": ["WHY DID IT", "DROP [−19%]?"],
            "zig": {"src": "sticker.png", "manifest": "media.sha256",
                    "w": 900, "cx": 540, "bottom": 1900},
            "title": "Why did it drop?", "keyword": "example",
        }))
        self.run("node", "tools/shorts-cover/cover.mjs", "render", spec,
                 "--zig", sticker, "--out", self.output / "shorts-cover.png",
                 "--check-dir", self.output)

    def youtube_analytics(self):
        self.run(sys.executable, "-B", "-m", "unittest", "discover", "-s", "tools/youtube-analytics", "-v")

    def youtube_upload(self):
        self.run(sys.executable, "-B", Path(__file__).resolve(), "upload", self.output,
                 log="requests.txt")

    def storyboard(self):
        episode = EPISODES / "02-impeccable"
        self.run("tools/storyboard/storyboard", "lint", episode / "storyboard/storyboard.json",
                 "--words", episode / "data/words.json", "--script", episode / "英文配音稿.txt")

    def check_prompts(self):
        self.run(sys.executable, "-B", "tools/check-prompts/check_prompts.py")

    def words_to_srt(self):
        srt = self.scratch / "sample.srt"
        self.run(sys.executable, "-B", "tools/words-to-srt/words_to_srt.py",
                 EPISODES / "01-page-three/data/words.json", "-o", srt)
        self.run("head", "-n", 20, srt, log="first-20-lines.txt")

    def youtube_research(self):
        page = self.scratch / "search.html"
        card = """<ytd-video-renderer style="display:block;padding:20px">
<ytd-thumbnail><img width="360" height="202" alt="示例封面"
src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='360' height='202'%3E%3Crect width='360' height='202' fill='salmon'/%3E%3C/svg%3E"></ytd-thumbnail>
<a id="video-title">离线样例结果</a><div id="metadata-line"><span>1M views</span></div>
</ytd-video-renderer>"""
        page.write_text('<!doctype html><meta charset="utf-8">' + card * 3)
        image = self.paint("mock.png", """
from PIL import Image, ImageDraw
import sys
image = Image.new("RGB", (360, 202), "#224c81")
ImageDraw.Draw(image).text((35, 80), "LOCAL SAMPLE", fill="white", font_size=36)
image.save(sys.argv[1])
""")
        self.run("node", "tools/youtube-research/research.mjs", "mock", "示例",
                 "--thumb", image, "--title", "本地封面示例", "--out", self.output / "search.png",
                 env={"YT_RESEARCH_SEARCH_URL": page.as_uri()})

    def check_rules_data(self):
        self.run(CHANNEL.checks, "rules", "--data", V11, "--report", self.output)

    def captions(self):
        for data in sorted((ROOT / EPISODES).glob("*/data")):
            if (data / "words.json").is_file() and (data / "route.json").is_file():
                self.run("npm", "run", "--silent", "captions", "--", "--data", data,
                         cwd=ROOT / STAGE)

    def extract_frames(self, video, fps):
        self.run("ffmpeg", "-nostdin", "-v", "error", "-i", video, "-vf", f"fps={fps}",
                 "-frames:v", 3, self.output / "frame-%02d.png")
        if len(list(self.output.glob("frame-*.png"))) != 3:
            raise ValueError("抽帧结果少于 3 张")

    def stage_render(self):
        video = self.output / "stage.mp4"
        self.run("npm", "run", "render", "--", "--data", ROOT / V11,
                 "--assets", Path(os.environ["RAYCHUI_MEDIA_ROOT"]) / "reference/v11/assets",
                 "--out", video, "--frames", "0-59", cwd=ROOT / STAGE)
        self.extract_frames(video, 3)

    def check_review(self):
        video = self.output / "review.mp4"
        original = Path(os.environ["RAYCHUI_MEDIA_ROOT"]) / "reference/v11/ray-artifacts-oneshot-opening-v11.mp4"
        self.run(CHANNEL.checks, "review", "--data", V11, "--video", original,
                 "--out", video)
        self.extract_frames(video, "1/10")

    def zig(self):
        frames = self.scratch / "zig"
        self.run(RAY / "zig/zig", "take", "--action", "point", "--duration", "1", "--out", frames)
        images = sorted(frames.rglob("*.png"))
        if not images:
            raise ValueError("取用结果里没有 PNG")
        shutil.copyfile(images[len(images) // 2], self.output / "point.png")

    def parts(self):
        self.run(RAY / "parts/parts", "make", "plane", "--out", self.scratch)
        shutil.copyfile(self.scratch / "preview.png", self.output / "plane.png")

    def githooks(self):
        self.run(sys.executable, "-B", "-m", "unittest", "discover", "-v", "-s", "tools/githooks")

    def repo_rules(self):
        self.run("tools/repo-rules/check")

    def render_queue(self):
        self.run(sys.executable, "-IB", "tools/render-queue/test_queue.py")

    def render_dispatch(self):
        self.run(sys.executable, "-IB", "tools/render-dispatch/tests/test_dispatch.py", "-v", "OfflineTests")

    def verify(self):
        self.run("tools/verify/verify", "check-map")

    def channel(self):
        self.run(sys.executable, '-B', '-m', 'unittest', 'discover', '-v', '-s', 'tools/channel')

    def workdir(self):
        self.run(sys.executable, "-B", "-c",
                 "from workroot import use_work_tmp; print(use_work_tmp('walkthrough-'))",
                 cwd=ROOT / "tools/workdir")
        lines = (self.output / "output.txt").read_text().splitlines()
        directory = Path(lines[-2])
        if directory.exists():
            raise ValueError(f"退出后临时目录仍存在：{directory}")
        with (self.output / "output.txt").open("a") as stream:
            print("退出后临时目录已自动清理", file=stream)


def upload_sample(output):
    # Drive the existing loopback fixture through upload.main with fake credentials.
    from unittest.mock import patch

    sys.path.insert(0, str(ROOT / "tools/youtube-upload"))
    import test_cli

    requests = sys.stdout

    class RecordingHandler(test_cli.Handler):
        def log_request(self, code="-", size="-"):
            byte_range = self.headers.get("Content-Range", "")
            print(f"{self.command} {self.path} {byte_range} → {code}", file=requests, flush=True)

    sample = test_cli.CliCase()
    try:
        with patch.object(test_cli, "Handler", RecordingHandler):
            sample.setUp()
        code, message = sample.run_cli()
        (output / "upload.txt").write_text(message)
        if code == 0:
            sample.assert_uploaded_once()
        return code
    finally:
        sample.doCleanups()


if __name__ == "__main__" and len(sys.argv) == 3 and sys.argv[1] == "upload":
    sys.exit(upload_sample(Path(sys.argv[2])))
