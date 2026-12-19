"""最少量的 YouTube Data API v3 客户端：桌面应用 OAuth（回环地址 + PKCE）、可续传上传。只用标准库。"""
from __future__ import annotations

import base64
import hashlib
import http.client
import json
import os
import secrets
import stat
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import guard
import manifest as mf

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


class AlreadyPublic(ApiError):
    pass


class Expired(ApiError):
    """换票被拒绝或本地没有刷新凭据。"""


class TransientError(ApiError):
    """网络断了或服务器暂时不行：请求有没有生效不知道。"""


def _transient(status: int) -> bool:
    return status in (408, 429) or status >= 500


def write_private(path: Path, data: dict) -> None:
    """只有本人能读；先写临时文件再改名，中断不会留半份。"""
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def _send(request: urllib.request.Request) -> tuple[int, dict, bytes]:
    try:
        try:
            with urllib.request.urlopen(request, timeout=300) as r:
                return r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.headers, e.read()
    except (OSError, http.client.HTTPException) as e:
        raise TransientError(f"网络错误：{type(e).__name__}") from None


def _json(status: int, raw: bytes) -> dict:
    if _transient(status):
        raise TransientError(f"HTTP {status}")
    if status >= 300:
        # 代理或服务端可能在错误里回显整个请求（含凭据）。只传递已知原因，不打印响应体。
        reason = next((r for r in ("quotaExceeded", "invalid_grant", "invalid_client", "forbidden",
                                   "insufficientPermissions", "videoNotFound") if r.encode() in raw), "")
        raise ApiError(f"HTTP {status} {reason}".rstrip())
    try:
        result = json.loads(raw or b"{}")
    except ValueError:
        raise ApiError("服务端返回了无效 JSON") from None
    if not isinstance(result, dict):
        raise ApiError("服务端返回的不是 JSON 对象")
    return result


def _client(secret_dir: Path) -> dict:
    files = sorted(secret_dir.glob("client_secret*.json"))
    if len(files) != 1:
        raise ApiError(f"{secret_dir} 里要有且只有一个 client_secret*.json（现在 {len(files)} 个）")
    try:
        return json.loads(files[0].read_text())["installed"]
    except (TypeError, KeyError, ValueError):
        raise ApiError("OAuth 客户端配置无效") from None


def _token_request(client: dict, **fields: str) -> dict:
    data = urllib.parse.urlencode({"client_id": client["client_id"], "client_secret": client["client_secret"], **fields})
    status, _, raw = _send(urllib.request.Request(client["token_uri"], data=data.encode()))
    if fields["grant_type"] == "refresh_token" and (status in (400, 401) or (
            not _transient(status) and b'"invalid_grant"' in raw)):
        raise Expired(f"换票失败 HTTP {status}" + (" invalid_grant" if b"invalid_grant" in raw else ""))
    token = _json(status, raw)
    access = token.get("access_token")
    # 不让 http.client 校验失败时把带凭据的原始 header 塞进异常。
    if not isinstance(access, str) or not access or not access.isascii() or not access.isprintable():
        raise ApiError("换票响应中的访问凭据无效")
    if not isinstance(token.get("scope", ""), str):
        raise ApiError("换票响应中的授权范围无效")
    try:
        token["expires_in"] = int(token.get("expires_in", 3600))
    except (ValueError, TypeError, OverflowError):
        raise ApiError("换票响应中的有效期无效") from None
    return token


class _AuthorizationProbe:
    """首次授权必须用新票验频道，不读取或覆盖原有凭据。"""
    def __init__(self, access: str):
        self._access = access

    def get(self, resource: str, **query: str) -> dict:
        request = urllib.request.Request(f"{API}/{resource}?{urllib.parse.urlencode(query)}",
                                         headers={"Authorization": f"Bearer {self._access}"})
        status, _, raw = _send(request)
        return _json(status, raw)


def authorize(secret_dir: Path, say=print, *, channel_id: str | None = None) -> None:
    """打印授权链接，等本人在浏览器里选频道、同意；换到的令牌存进 secret_dir。"""
    if channel_id is not None and channel_id != guard.LOCK["channelId"]:
        raise guard.WrongChannel()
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
        raise ApiError("授权没有完成")
    token = _token_request(client, grant_type="authorization_code", code=result["code"],
                           redirect_uri=redirect, code_verifier=verifier)
    if not set(SCOPES).issubset(token.get("scope", "").split()):
        raise ApiError("请勾选 YouTube 和 YouTube Analytics 两项权限后重新授权")
    guard.assert_channel(_AuthorizationProbe(token["access_token"]))
    if not isinstance(token.get("refresh_token"), str) or not token["refresh_token"]:
        raise ApiError("Google 没有返回刷新令牌，请重新授权")
    from token_preflight import record_authorization
    record_authorization(secret_dir, token)


def _check_regular_write(permit: guard.WritePermit, method: str, url: str, data: bytes | None) -> None:
    # 旧许可不能挪给收尾或其他新增端点。原有普通写仅限上传服务和两种 videos.update。
    if method == "PUT" and url in (f"{API}/videos?part=snippet", f"{API}/videos?part=status"):
        permit.check_update(data, status=url == f"{API}/videos?part=status")
    elif method == "PUT" and url == permit.session and url.startswith(f"{UPLOAD}/"):
        guard.assert_writable(url)
    elif method == "POST" and url.startswith(f"{UPLOAD}/thumbnails/set?"):
        guard.assert_writable(url)
    elif method == "POST" and url.startswith((f"{UPLOAD}/videos?uploadType=resumable", f"{UPLOAD}/captions?")):
        guard.assert_writable(url)
        guard.check_upload_metadata(data, caption=url.startswith(f"{UPLOAD}/captions?"))
    else:
        raise guard.ProtectedEpisode()


class YouTube:
    def __init__(self, secret_dir: Path):
        path = secret_dir / "token.json"
        if not path.is_file():
            raise Expired("还没有授权，先运行 --auth")
        self._client = _client(secret_dir)
        if stat.S_IMODE(path.stat().st_mode) != 0o600:
            path.chmod(0o600)
        try:
            self._refresh = json.loads(path.read_text())["refresh_token"]
            if not isinstance(self._refresh, str) or not self._refresh:
                raise ValueError
        except (KeyError, ValueError, TypeError):
            raise Expired("刷新凭据无效，先运行 --auth") from None
        self._locked = False
        self._access, self._expires = "", 0.0
        self._scopes: list[str] = []

    def _headers(self, extra: dict | None = None) -> dict:
        if time.time() > self._expires:
            token = _token_request(self._client, grant_type="refresh_token", refresh_token=self._refresh)
            self._locked = False
            self._access, self._expires = token["access_token"], time.time() + token["expires_in"] - 120
            self._scopes = token.get("scope", "").split()
        return {"Authorization": f"Bearer {self._access}", **(extra or {})}

    def assert_channel(self, handle: str = guard.LOCK["handle"]) -> str:
        self._locked = False
        channel = guard.assert_channel(self, handle)
        self._locked = True
        return channel

    def _call(self, method: str, url: str, data: bytes | None = None, headers: dict | None = None,
              *, permit: guard.WritePermit | guard.PostpublishPermit | None = None):
        postpublish = type(permit) is guard.PostpublishPermit
        if postpublish:
            if headers is not None:  # 不让调用者替换令牌、Host、请求方法或内容类型。
                raise guard.ProtectedEpisode()
            headers = {"Content-Type": "application/json; charset=UTF-8"}
        elif method != "GET":
            if type(permit) is not guard.WritePermit:
                raise guard.ProtectedEpisode()
            _check_regular_write(permit, method, url, data)

        def send():
            if postpublish:
                permit.check(API, method, url, data)
                self._assert_published(permit.video_id)
            auth = self._headers(headers)
            if method != "GET" and not self._locked:
                # 包括 401 重试、断点续传：只允许刚刚核对过的那张访问令牌写入。
                self.assert_channel()
                auth["Authorization"] = f"Bearer {self._access}"
            return _send(urllib.request.Request(url, data=data, headers=auth, method=method))

        reply = send()
        if reply[0] == 401:  # 访问令牌失效：换一个，同一个请求（上传时是同一个会话）再发一次
            self._expires = 0.0
            reply = send()
        return reply

    def get(self, resource: str, **query: str) -> dict:
        status, _, raw = self._call("GET", f"{API}/{resource}?{urllib.parse.urlencode(query)}")
        return _json(status, raw)

    def _assert_published(self, video_id: str) -> None:
        self.assert_channel()
        items = self.get("videos", part="snippet,status", id=video_id).get("items", [])
        if (len(items) != 1 or items[0].get("id") != video_id
                or items[0].get("status", {}).get("privacyStatus") != "public"):
            raise guard.ProtectedEpisode()
        guard.assert_uploaded(items[0])

    def postpublish(self, *, video_id: str, action: str, allow_path: Path | None = None,
                    playlist_id: str | None = None, comment: str | None = None) -> dict:
        """单次真实写入：playlistItems.insert 配 playlist_id，commentThreads.insert 配 comment。"""
        permit = guard.PostpublishPermit(video_id, action, allow_path, playlist_id, comment)
        url, data = permit.request(API)
        status, _, raw = self._call("POST", url, data, permit=permit)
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
        permit = guard.WritePermit(query, body)
        url = f"{UPLOAD}/videos?{urllib.parse.urlencode({'uploadType': 'resumable', **query})}"
        status, headers, raw = self._call("POST", url, json.dumps(body).encode(), {
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size),
        }, permit=permit)
        _json(status, raw)
        return headers["Location"]

    def send_file(self, session: str, path: Path, say=print, before_send=lambda: None) -> dict:
        """按会话地址续传到完成，返回视频资源。

        先问服务器收到哪了，所以中断后重跑接着传；网络错误和 408/429/5xx 退避后同样先问再传。
        末块发出后没收到结果时只查询、不另开会话，不会传出第二个视频。
        before_send 只在真的还有数据要发时调一次。
        """
        permit = guard.WritePermit(path, session=session)
        origin = urllib.parse.urlsplit(UPLOAD)
        target = urllib.parse.urlsplit(session)
        if (target.scheme, target.netloc) != (origin.scheme, origin.netloc):
            raise ApiError("续传会话地址不属于上传服务")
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
                    status, headers, raw = self._call("PUT", session, data, extra, permit=permit)
                    if status in (200, 201):
                        video = _json(status, raw)
                        guard.assert_uploaded(video)
                        guard.assert_writable(video.get("id"))
                        return video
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
        permit = guard.WritePermit(video_id, path)
        url = f"{UPLOAD}/thumbnails/set?{urllib.parse.urlencode({'videoId': video_id, 'uploadType': 'media'})}"
        kind = "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
        data = path.read_bytes()
        status, _, raw = self._call("POST", url, data, {"Content-Type": kind}, permit=permit)
        # 只给成功回执补本地证据；摘要取实际发送的字节，不二次读取可能已变化的文件。
        return dict(_json(status, raw), videoId=video_id, sha256=hashlib.sha256(data).hexdigest())

    def update_snippet(self, video_id: str, snippet: dict) -> dict:
        """videos.update part=snippet：没写上的可写字段会被清掉，调用方要给全。"""
        permit = guard.WritePermit(video_id, snippet)
        data = json.dumps({"id": video_id, "snippet": snippet}).encode()
        code, _, raw = self._call("PUT", f"{API}/videos?part=snippet", data,
                                  {"Content-Type": "application/json; charset=UTF-8"}, permit=permit)
        return _json(code, raw)

    def update_status(self, video_id: str, status: dict) -> dict:
        """videos.update part=status：没写上的可写字段会被清掉，调用方要给全。"""
        return self._put_status(video_id, status)

    def _put_status(self, video_id: str, status: dict, *, include_protected=False, confirm_video_id=None) -> dict:
        # 即使内部调用也不能借叫停确认放行定时或公开。
        if status.get("privacyStatus") == "private" and "publishAt" not in status:
            permit = guard.WritePermit(status, halt_video_id=video_id, include_protected=include_protected,
                                       confirm_video_id=confirm_video_id)
        else:
            permit = guard.WritePermit(video_id, status)
        data = json.dumps({"id": video_id, "status": status}).encode()
        code, _, raw = self._call("PUT", f"{API}/videos?part=status", data,
                                  {"Content-Type": "application/json; charset=UTF-8"}, permit=permit)
        return _json(code, raw)

    def video_status(self, video_id: str) -> dict:
        items = self.get("videos", part="status", id=video_id).get("items", [])
        if len(items) != 1 or items[0].get("id") != video_id or not items[0].get("status"):
            raise ApiError("读不到目标视频状态")
        return items[0]["status"]

    def unschedule(self, video_id: str, manifest: dict, uploaded: dict, *, include_protected=False,
                   confirm_video_id=None) -> tuple[dict, dict]:
        """唯一允许应急确认的写操作。返回撤回前状态、已回读确认的私享状态。"""
        guard.assert_writable(manifest, halt_video_id=video_id, include_protected=include_protected,
                              confirm_video_id=confirm_video_id)
        self.assert_channel(manifest.get("channelHandle", guard.LOCK["handle"]))
        before = self.video_status(video_id)
        if before.get("privacyStatus") == "public":
            raise AlreadyPublic("E_ALREADY_PUBLIC")
        desired = mf.status_update(manifest, before, uploaded, None)
        after = before
        if before.get("publishAt"):
            self._put_status(video_id, desired, include_protected=include_protected, confirm_video_id=confirm_video_id)
            after = self.video_status(video_id)
            if after.get("privacyStatus") != "private" or after.get("publishAt"):
                raise ApiError("撤回后回读未确认私享且无定时")
        result = {**desired, **after}
        result.pop("publishAt", None)
        return before, result

    def insert_caption(self, body: dict, path: Path) -> dict:
        permit = guard.WritePermit(body, path)
        boundary = secrets.token_hex(16)
        data = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps(body)}\r\n"
                f"--{boundary}\r\nContent-Type: application/octet-stream\r\n\r\n").encode()
        data += path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
        status, _, raw = self._call("POST", f"{UPLOAD}/captions?uploadType=multipart&part=snippet", data,
                                    {"Content-Type": f"multipart/related; boundary={boundary}"}, permit=permit)
        return _json(status, raw)
