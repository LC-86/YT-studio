"""只读换票与频道探活。没有 OAuth 明示的刷新期限，就不承诺提前 24 小时预警。"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import guard
import manifest as mf
import youtube_api as yt

CODES = {"OK": 0, "EXPIRING_24H": 10, "UNKNOWN_EXPIRY_OK": 11,
         "UNREACHABLE": 13, "EXPIRED": 17, "WRONG_CHANNEL": 18}


def _metadata(data: dict) -> dict:
    # 不能把整份 OAuth 响应、任意 scope 或旧文件里的额外字段抄到日志和元数据。
    seconds = data.get("refresh_token_expires_in")
    expires = mf.bj_time(data.get("refresh_expires_at_bj")) if data.get("expiry_source") == "oauth_field" else None
    return {
        "issued_at_bj": mf.bj_time(data.get("issued_at_bj")),
        "refresh_expires_at_bj": expires,
        "refresh_token_expires_in": seconds if type(seconds) is int else None,
        "expiry_source": "oauth_field" if expires else "unknown",
        "last_probe_at_bj": datetime.now(mf.BJ).isoformat(timespec="seconds"),
        "last_probe_ok": False,
        "channel_id": None,
        "scopes": sorted(set(yt.SCOPES).intersection(data.get("scopes", []))),
    }


def record_authorization(directory: Path, token: dict) -> None:
    issued = datetime.now(mf.BJ).replace(microsecond=0)
    seconds = token.get("refresh_token_expires_in")
    meta = _metadata({"issued_at_bj": issued.isoformat(), "scopes": token["scope"].split()})
    if seconds is not None:
        try:
            seconds = int(seconds)
            expires = issued + timedelta(seconds=seconds)
        except (TypeError, ValueError, OverflowError):
            raise yt.ApiError("OAuth 返回了无效的刷新期限") from None
        meta.update(refresh_expires_at_bj=expires.isoformat(), refresh_token_expires_in=seconds,
                    expiry_source="oauth_field")
    meta.update(last_probe_ok=True, channel_id=guard.LOCK["channelId"])
    # 换票中途若中断，旧期限不能套在新令牌上。
    path = directory / "token-meta.json"
    path.unlink(missing_ok=True)
    yt.write_private(directory / "token.json", {"refresh_token": token["refresh_token"]})
    yt.write_private(path, meta)


def preflight(directory: Path) -> tuple[int, dict]:
    path = directory / "token-meta.json"
    try:
        meta = _metadata(json.loads(path.read_text()) if path.exists() else {})
    except (ValueError, TypeError, AttributeError, mf.ManifestError):
        meta = _metadata({})
    expires = mf.parse_time(meta["refresh_expires_at_bj"]) if meta["refresh_expires_at_bj"] else None
    now = datetime.now(mf.BJ)
    status = "EXPIRED"
    if not expires or expires > now:
        try:
            api = yt.YouTube(directory)
            meta["channel_id"] = api.assert_channel()
            scopes = set(yt.SCOPES).intersection(api.granted_scopes())
            if scopes:
                meta["scopes"] = sorted(scopes)
            meta["last_probe_ok"] = True
            if not expires:
                status = "UNKNOWN_EXPIRY_OK"
            else:
                status = "EXPIRING_24H" if expires <= now + timedelta(hours=24) else "OK"
        except guard.WrongChannel:
            status = "WRONG_CHANNEL"
        except yt.Expired:
            status = "EXPIRED"
        except (yt.ApiError, OSError, KeyError, ValueError, TypeError):
            status = "UNREACHABLE"
    yt.write_private(path, meta)
    return CODES[status], {"schema": "youtube.preflight.v1", "status": status, "code": CODES[status], **meta}
