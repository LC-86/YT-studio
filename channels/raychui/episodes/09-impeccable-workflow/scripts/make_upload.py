"""第九期上传清单：从 make_publish.py 的数据和 publish/description.txt 生成 publish/upload.json，不手抄。

    python3 -I scripts/make_upload.py
"""
import importlib.util
import json
import sys
from pathlib import Path

EP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EP.parents[2].parent / "tools/youtube-upload"))
import manifest  # noqa: E402

spec = importlib.util.spec_from_file_location("mp", EP / "scripts/make_publish.py")
mp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mp)

film = "episodes/09-impeccable-workflow/film/09-impeccable-workflow-full-v1.mp4"
sha = next(l.split()[0] for l in (EP / "media.sha256").read_text().splitlines() if l.endswith(film))
data = {
    "episode": "09-impeccable-workflow",
    "channelHandle": "@raychuiai",
    "checksums": ["media.sha256"],
    "settings": {"categoryId": "28", "defaultLanguage": "en", "defaultAudioLanguage": "en", "license": "youtube",
                 "embeddable": True, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": False,
                 "hasPaidProductPlacement": False, "notifySubscribers": True},
    "videos": [{
        "key": "long",
        "file": film,
        "sha256": sha,
        "title": mp.TITLES[0]["text"],
        "description": (EP / "publish/description.txt").read_text().rstrip("\n"),
        "tags": mp.TAGS,
        "publishAt": manifest.utc_time("2026-12-14T03:00:00+08:00"),
        "thumbnail": "episodes/09-impeccable-workflow/publish/thumb-a.png",
        "captions": {"file": "publish/09-impeccable-workflow.en.srt", "language": "en", "name": ""},
    }],
}
(EP / "publish/upload.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
print("写出 publish/upload.json", data["videos"][0]["publishAt"], sha[:12])
