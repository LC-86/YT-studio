"""最少量的 YouTube Data API v3 客户端：桌面应用 OAuth（回环地址 + PKCE）、可续传上传。只用标准库。"""
from __future__ import annotations

import base64
import hashlib
import http.client
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SCOPES = ("https://www.googleapis.com/auth/youtube.force-ssl",
          "https://www.googleapis.com/auth/yt-analytics.readonly")
API = "https://www.googleapis.com/youtube/v3"
ANALYTICS = "https://youtubeanalytics.googleapis.com/v2/reports"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3"
CHUNK = 8 * 1024 * 1024
BACKOFF = 1.0  # 秒；第 n 次连续失败等 BACKOFF * 2**n
RETRIES = 5


class ApiError(RuntimeError):
    pass


class TransientError(ApiError):
    """网络断了或服务器暂时不行：请求有没有生效不知道。"""


def _transient(status: int) -> bool:
    return status in (408, 429) or status >= 500


def write_private(path: Path, data: dict) -> None:
    """只有本人能读；先写临时文件再改名，中断不会留半份。"""
    tmp = path.with_suffix(".tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _send(request: urllib.request.Request) -> tuple[int, dict, bytes]:
    try:
        try:
            with urllib.request.urlopen(request, timeout=300) as r:
                return r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.headers, e.read()
    except (OSError, http.client.HTTPException) as e:
        raise TransientError(f"网络错误：{e}") from e


def _json(status: int, raw: bytes) -> dict:
    if _transient(status):
        raise TransientError(f"HTTP {status}：{raw.decode(errors='replace')}")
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


def authorize(secret_dir: Path, say=print, *, channel_id: str | None = None) -> None:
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
        "client_id": client["client_id"], "redirect_uri": redirect, "response_type": "code",
        "scope": " ".join(SCOPES),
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
    if not set(SCOPES).issubset(token.get("scope", "").split()):
        raise ApiError("请勾选 YouTube 和 YouTube Analytics 两项权限后重新授权")
    if channel_id:
        request = urllib.request.Request(f"{API}/channels?part=id&mine=true", headers={
            "Authorization": f"Bearer {token['access_token']}",
        })
        status, _, raw = _send(request)
        channels = [item["id"] for item in _json(status, raw).get("items", [])]
        if channels != [channel_id]:
            raise ApiError(f"授权频道 {channels} 与目标 {channel_id} 不符，请重新选频道")
    if not token.get("refresh_token"):
        raise ApiError("Google 没有返回刷新令牌，请重新授权")
    write_private(secret_dir / "token.json", {"refresh_token": token["refresh_token"]})


class YouTube:
    def __init__(self, secret_dir: Path):
        path = secret_dir / "token.json"
        if not path.is_file():
            raise ApiError("还没有授权，先运行 --auth")
        self._client = _client(secret_dir)
        self._refresh = json.loads(path.read_text())["refresh_token"]
        self._access, self._expires = "", 0.0
        self._scopes: list[str] = []

    def _headers(self, extra: dict | None = None) -> dict:
        if time.time() > self._expires:
            token = _token_request(self._client, grant_type="refresh_token", refresh_token=self._refresh)
            self._access, self._expires = token["access_token"], time.time() + token["expires_in"] - 120
            self._scopes = token.get("scope", "").split()
        return {"Authorization": f"Bearer {self._access}", **(extra or {})}

    def _call(self, method: str, url: str, data: bytes | None = None, headers: dict | None = None):
        send = lambda: _send(urllib.request.Request(url, data=data, headers=self._headers(headers), method=method))  # noqa: E731
        reply = send()
        if reply[0] == 401:  # 访问令牌失效：换一个，同一个请求（上传时是同一个会话）再发一次
            self._expires = 0.0
            reply = send()
        return reply

    def get(self, resource: str, **query: str) -> dict:
        status, _, raw = self._call("GET", f"{API}/{resource}?{urllib.parse.urlencode(query)}")
        return _json(status, raw)

    def granted_scopes(self) -> list[str]:
        self._headers()
        return sorted(self._scopes)

    def report(self, **query: str) -> list[dict]:
        status, _, raw = self._call("GET", f"{ANALYTICS}?{urllib.parse.urlencode(query)}")
        report = _json(status, raw)
        names = [column["name"] for column in report["columnHeaders"]]
        return [dict(zip(names, row, strict=True)) for row in report.get("rows", [])]

    def start_upload(self, query: dict, body: dict, size: int) -> str:
        """开一个可续传会话，返回会话地址。"""
        url = f"{UPLOAD}/videos?{urllib.parse.urlencode({'uploadType': 'resumable', **query})}"
        status, headers, raw = self._call("POST", url, json.dumps(body).encode(), {
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size),
        })
        _json(status, raw)
        return headers["Location"]

    def send_file(self, session: str, path: Path, say=print, before_send=lambda: None) -> dict:
        """按会话地址续传到完成，返回视频资源。

        先问服务器收到哪了，所以中断后重跑接着传；网络错误和 408/429/5xx 退避后同样先问再传。
        末块发出后没收到结果时只查询、不另开会话，不会传出第二个视频。
        before_send 只在真的还有数据要发时调一次。
        """
        size = path.stat().st_size
        offset = None  # None：下一步先问服务器收到哪了
        furthest, failures, last_sent, may_send = 0, 0, False, False
        with path.open("rb") as f:
            while True:
                sending = offset is not None
                if sending:
                    if not may_send:
                        before_send()
                        may_send = True
                    f.seek(offset)
                    chunk = f.read(CHUNK)
                    say(f"  已传 {offset * 100 // size}%")
                    data, extra = chunk, {"Content-Type": "video/mp4",
                                          "Content-Range": f"bytes {offset}-{offset + len(chunk) - 1}/{size}"}
                    last_sent = last_sent or offset + len(chunk) == size
                else:
                    data, extra = b"", {"Content-Range": f"bytes */{size}"}
                try:
                    status, headers, raw = self._call("PUT", session, data, extra)
                    if status in (200, 201):
                        return json.loads(raw)
                    if status in (404, 410):
                        raise ApiError("续传会话已失效：先到 Studio 看这条有没有传成。没传成才删掉上传状态里的 session 重传")
                    if status != 308:
                        _json(status, raw)
                        raise ApiError(f"上传返回了意外状态 {status}")
                    received = headers.get("Range")
                    got = int(received.rsplit("-", 1)[1]) + 1 if received else 0
                    if got > furthest:
                        furthest, failures = got, 0
                    elif sending or got >= size:
                        raise TransientError(f"服务器停在 {got} 字节没有前进")
                    offset = got if got < size else None
                except TransientError as e:
                    failures += 1
                    if failures > RETRIES:
                        note = ("最后一块已经发出，结果不明：不要删上传状态、不要另开上传，稍后重跑同一命令查结果，或到 Studio 看"
                                if last_sent else "上传状态已保存，稍后重跑同一命令接着传")
                        raise ApiError(f"连续失败 {failures} 次。{note}。最后一次：{e}") from e
                    time.sleep(BACKOFF * 2 ** failures)
                    offset = None

    def set_thumbnail(self, video_id: str, path: Path) -> dict:
        url = f"{UPLOAD}/thumbnails/set?{urllib.parse.urlencode({'videoId': video_id, 'uploadType': 'media'})}"
        kind = "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
        status, _, raw = self._call("POST", url, path.read_bytes(), {"Content-Type": kind})
        return _json(status, raw)

    def update_snippet(self, video_id: str, snippet: dict) -> dict:
        """videos.update part=snippet：没写上的可写字段会被清掉，调用方要给全。"""
        code, _, raw = self._call("PUT", f"{API}/videos?part=snippet", json.dumps({"id": video_id, "snippet": snippet}).encode(),
                                  {"Content-Type": "application/json; charset=UTF-8"})
        return _json(code, raw)

    def update_status(self, video_id: str, status: dict) -> dict:
        """videos.update part=status：没写上的可写字段会被清掉，调用方要给全。"""
        code, _, raw = self._call("PUT", f"{API}/videos?part=status", json.dumps({"id": video_id, "status": status}).encode(),
                                  {"Content-Type": "application/json; charset=UTF-8"})
        return _json(code, raw)

    def insert_caption(self, body: dict, path: Path) -> dict:
        boundary = secrets.token_hex(16)
        data = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps(body)}\r\n"
                f"--{boundary}\r\nContent-Type: application/octet-stream\r\n\r\n").encode()
        data += path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
        status, _, raw = self._call("POST", f"{UPLOAD}/captions?uploadType=multipart&part=snippet", data,
                                    {"Content-Type": f"multipart/related; boundary={boundary}"})
        return _json(status, raw)
