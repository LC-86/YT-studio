"""最少量的 YouTube Data API v3 客户端：桌面应用 OAuth（回环地址 + PKCE）、可续传上传。只用标准库。"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SCOPE = "https://www.googleapis.com/auth/youtube.force-ssl"
API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3"
CHUNK = 8 * 1024 * 1024


class ApiError(RuntimeError):
    pass


def write_private(path: Path, data: dict) -> None:
    """只有本人能读；先写临时文件再改名，中断不会留半份。"""
    tmp = path.with_suffix(".tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _send(request: urllib.request.Request) -> tuple[int, dict, bytes]:
    try:
        with urllib.request.urlopen(request, timeout=300) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def _json(status: int, raw: bytes) -> dict:
    if status >= 300:
        raise ApiError(f"HTTP {status}：{raw.decode(errors='replace')}")
    return json.loads(raw or b"{}")


def _client(secret_dir: Path) -> dict:
    files = sorted(secret_dir.glob("client_secret*.json"))
    if len(files) != 1:
        raise ApiError(f"{secret_dir} 里要有且只有一个 client_secret*.json（现在 {len(files)} 个）")
    return json.loads(files[0].read_text())["installed"]


def _token_request(client: dict, **fields: str) -> dict:
    data = urllib.parse.urlencode({"client_id": client["client_id"], "client_secret": client["client_secret"], **fields})
    status, _, raw = _send(urllib.request.Request(client["token_uri"], data=data.encode()))
    return _json(status, raw)


def authorize(secret_dir: Path, say=print) -> None:
    """打印授权链接，等本人在浏览器里选频道、同意；换到的令牌存进 secret_dir。"""
    client = _client(secret_dir)
    verifier = secrets.token_urlsafe(64)
    state = secrets.token_urlsafe(16)
    result: dict[str, str] = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            query = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
            if query.get("state") == state:
                result.update(query)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write("收到。可以关掉这个页面。".encode() if result else b"ignored")

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    redirect = f"http://127.0.0.1:{server.server_port}"
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    say(client["auth_uri"] + "?" + urllib.parse.urlencode({
        "client_id": client["client_id"], "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
        "access_type": "offline", "prompt": "consent select_account", "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256",
    }))
    while not result:
        server.handle_request()
    server.server_close()
    if "code" not in result:
        raise ApiError(f"授权没有完成：{result.get('error')}")
    token = _token_request(client, grant_type="authorization_code", code=result["code"],
                           redirect_uri=redirect, code_verifier=verifier)
    if SCOPE not in token.get("scope", "").split():
        raise ApiError("授权时没有勾选 YouTube 权限，重新授权")
    write_private(secret_dir / "token.json", {"refresh_token": token["refresh_token"]})


class YouTube:
    def __init__(self, secret_dir: Path):
        path = secret_dir / "token.json"
        if not path.is_file():
            raise ApiError("还没有授权，先运行 --auth")
        self._client = _client(secret_dir)
        self._refresh = json.loads(path.read_text())["refresh_token"]
        self._access, self._expires = "", 0.0

    def _headers(self, extra: dict | None = None) -> dict:
        if time.time() > self._expires:
            token = _token_request(self._client, grant_type="refresh_token", refresh_token=self._refresh)
            self._access, self._expires = token["access_token"], time.time() + token["expires_in"] - 120
        return {"Authorization": f"Bearer {self._access}", **(extra or {})}

    def _call(self, method: str, url: str, data: bytes | None = None, headers: dict | None = None):
        return _send(urllib.request.Request(url, data=data, headers=self._headers(headers), method=method))

    def get(self, resource: str, **query: str) -> dict:
        status, _, raw = self._call("GET", f"{API}/{resource}?{urllib.parse.urlencode(query)}")
        return _json(status, raw)

    def start_upload(self, query: dict, body: dict, size: int) -> str:
        """开一个可续传会话，返回会话地址。"""
        url = f"{UPLOAD}/videos?{urllib.parse.urlencode({'uploadType': 'resumable', **query})}"
        status, headers, raw = self._call("POST", url, json.dumps(body).encode(), {
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size),
        })
        _json(status, raw)
        return headers["Location"]

    def send_file(self, session: str, path: Path, say=print) -> dict:
        """按会话地址续传到完成，返回视频资源。先问服务器收到哪了，所以中断后重跑接着传。"""
        size = path.stat().st_size
        status, headers, raw = self._call("PUT", session, b"", {"Content-Range": f"bytes */{size}"})
        failures = 0
        with path.open("rb") as f:
            while True:
                if status in (200, 201):
                    return json.loads(raw)
                if status == 308:
                    received = headers.get("Range")
                    offset = int(received.rsplit("-", 1)[1]) + 1 if received else 0
                elif status >= 500 and failures < 5:
                    failures += 1
                    time.sleep(2 ** failures)
                    status, headers, raw = self._call("PUT", session, b"", {"Content-Range": f"bytes */{size}"})
                    continue
                else:
                    _json(status, raw)
                    raise ApiError(f"上传返回了意外状态 {status}")
                f.seek(offset)
                chunk = f.read(CHUNK)
                say(f"  已传 {offset * 100 // size}%")
                status, headers, raw = self._call("PUT", session, chunk, {
                    "Content-Type": "video/mp4",
                    "Content-Range": f"bytes {offset}-{offset + len(chunk) - 1}/{size}",
                })

    def set_thumbnail(self, video_id: str, path: Path) -> dict:
        url = f"{UPLOAD}/thumbnails/set?{urllib.parse.urlencode({'videoId': video_id, 'uploadType': 'media'})}"
        status, _, raw = self._call("POST", url, path.read_bytes(), {"Content-Type": "image/png"})
        return _json(status, raw)

    def insert_caption(self, body: dict, path: Path) -> dict:
        boundary = secrets.token_hex(16)
        data = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps(body)}\r\n"
                f"--{boundary}\r\nContent-Type: application/octet-stream\r\n\r\n").encode()
        data += path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
        status, _, raw = self._call("POST", f"{UPLOAD}/captions?uploadType=multipart&part=snippet", data,
                                    {"Content-Type": f"multipart/related; boundary={boundary}"})
        return _json(status, raw)
