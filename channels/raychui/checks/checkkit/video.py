"""读成片：基本信息、切镜检测，以及借画布底座的渲染命令找出压在字幕胶带下面的站点内容。

只通过底座已有的命令与底座打交道：`npm run render -- --data … --assets … --out …`（在 channels/raychui/stage 下）。
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .episode import BASE_H, DATA_FILES, FPS, FRAME_H, FRAME_W
from .stage import STAGE  # 同时把 tools/workdir 放进 sys.path
from workroot import require_disk, work_env, work_root


class VideoError(RuntimeError):
    pass


def _run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


@dataclass
class VideoInfo:
    width: int
    height: int
    fps: float
    frames: int
    duration: float
    has_audio: bool


def probe(video: Path) -> VideoInfo:
    out = _run(["ffprobe", "-v", "error", "-count_packets", "-show_entries",
                "stream=codec_type,width,height,r_frame_rate,nb_read_packets:format=duration", "-of", "json", str(video)]).stdout
    doc = json.loads(out)
    v = next(s for s in doc["streams"] if s["codec_type"] == "video")
    num, den = (int(x) for x in v["r_frame_rate"].split("/"))
    return VideoInfo(v["width"], v["height"], num / den, int(v["nb_read_packets"]), float(doc["format"]["duration"]),
                     any(s["codec_type"] == "audio" for s in doc["streams"]))


def read_frames(video: Path, vf: str, w: int, h: int, channels: int, window=None):
    """逐帧读出解码后的画面（numpy 数组）。"""
    fmt = {1: "gray", 3: "rgb24"}[channels]
    seek = ["-ss", str(window[0] / FPS)] if window else []
    count = ["-frames:v", str(window[1] - window[0])] if window else []
    proc = subprocess.Popen(["ffmpeg", "-loglevel", "error", *seek, "-i", str(video), *count, "-vf", f"{vf},format={fmt}", "-f", "rawvideo", "-"],
                            stdout=subprocess.PIPE)
    size = w * h * channels
    try:
        while True:
            buf = proc.stdout.read(size)  # type: ignore[union-attr]
            if len(buf) < size:
                if proc.wait() or buf:
                    raise VideoError(f"成片解码失败：{video}")
                break
            yield np.frombuffer(buf, np.uint8).reshape(h, w, channels) if channels > 1 else np.frombuffer(buf, np.uint8).reshape(h, w)
    finally:
        proc.stdout.close()  # type: ignore[union-attr]
        proc.wait()


# ---------- 切镜 ----------

CUT_W, CUT_H = 160, 90
CUT_WINDOW = 10  # 前后各取 10 帧做比较
CUT_RATIO = 6.0  # 帧差是前后帧差中位数的 6 倍以上（v11 最高 2.5 倍，剪接处 13 倍以上）
CUT_MIN_DIFF = 3.0  # 且帧差本身至少 3（0–255 灰度平均），排除几乎静止时的噪声


def keep_mask(box: tuple[float, float, float, float], frame_w: int, frame_h: int) -> np.ndarray:
    """160×90 的布尔图：画面范围 box（画面像素）之外为真。"""
    keep = np.ones((CUT_H, CUT_W), bool)
    x0, y0 = int(box[0] * CUT_W / frame_w), int(box[1] * CUT_H / frame_h)
    x1, y1 = int(np.ceil(box[2] * CUT_W / frame_w)), int(np.ceil(box[3] * CUT_H / frame_h))
    keep[y0:y1, x0:x1] = False
    return keep


def frame_diffs(video: Path, keep_from: tuple[int, np.ndarray] | None = None, window=None) -> np.ndarray:
    """相邻两帧缩成 160×90 灰度后的平均绝对差，d[i] 是第 i 帧到第 i+1 帧。
    keep_from = (i0, keep)：从 d[i0] 起只平均 keep 为真的像素（扣掉前景小炸，见 Episode.front_box）。"""
    d, prev = [], None
    for f in read_frames(video, f"scale={CUT_W}:{CUT_H}:flags=area", CUT_W, CUT_H, 1, window):
        f = f.astype(np.float32)
        if prev is not None:
            diff = np.abs(f - prev)
            if keep_from is not None and len(d) + (window[0] if window else 0) >= keep_from[0]:
                d.append(float(diff[keep_from[1]].mean()))
            else:
                d.append(float(diff.mean()))
        prev = f
    return np.array(d)


def find_cuts(video: Path, keep_from: tuple[int, np.ndarray] | None = None, window=None) -> list[tuple[float, float, float]]:
    """返回 (时间, 帧差/邻近中位数, 帧差)：画面突变、与前后帧的变化不连续的地方。keep_from 见 frame_diffs。"""
    d = frame_diffs(video, keep_from, window)
    cuts = []
    for i in range(len(d)):
        nb = np.concatenate([d[max(0, i - CUT_WINDOW):i], d[i + 1:i + 1 + CUT_WINDOW]])
        ratio = d[i] / (float(np.median(nb)) + 0.5) if len(nb) else 0.0
        if ratio >= CUT_RATIO and d[i] >= CUT_MIN_DIFF:
            cuts.append(((i + 1 + (window[0] if window else 0)) / FPS, ratio, float(d[i])))
    return cuts


# ---------- 用底座渲染对照片 ----------


def media_root() -> Path:
    root = os.environ.get("RAYCHUI_MEDIA_ROOT")
    if not root:
        raise VideoError("没有设 RAYCHUI_MEDIA_ROOT（频道大文件库），渲染对照片需要它")
    return Path(root)


def work_dir() -> Path:
    """对照片缓存：默认在本机工作目录下，RAYCHUI_CHECKS_WORK 可另指。"""
    own = os.environ.get("RAYCHUI_CHECKS_WORK")
    d = require_disk(own) if own else work_root() / "raychui-checks"
    d.mkdir(parents=True, exist_ok=True)
    return d


def render_variant(docs: dict[str, dict], assets: Path, name: str) -> Path:
    """把改过的本期数据交给底座渲染。同样的数据和素材根只渲一次（缓存在工作目录）。"""
    if not (STAGE / "node_modules").exists():
        raise VideoError(f"画布底座还没装依赖：先在 {STAGE} 运行 npm ci")
    blob = json.dumps(docs, sort_keys=True) + str(assets.resolve())
    key = hashlib.sha256(blob.encode()).hexdigest()[:16]
    out = work_dir() / f"{name}-{key}.mp4"
    if out.exists():
        return out
    data = work_dir() / f"{name}-{key}-data"
    data.mkdir(exist_ok=True)
    for f, doc in docs.items():
        (data / f).write_text(json.dumps(doc, ensure_ascii=False))
    env = work_env() | {"RAYCHUI_MEDIA_ROOT": str(media_root())}
    r = subprocess.run(["npm", "run", "--silent", "render", "--", "--data", str(data), "--assets", str(assets.resolve()), "--out", str(out)],
                       cwd=STAGE, env=env, capture_output=True, text=True)
    if r.returncode != 0 or not out.exists():
        raise VideoError(f"底座渲染对照片失败（{name}）：\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
    return out


def caption_free_variants(data_dir: Path) -> tuple[dict, dict]:
    """去掉字幕的一份（clean），再去掉站点内容的一份（bare）。音频去掉，只为看画面。"""
    docs = {f: json.loads((data_dir / f).read_text()) for f in DATA_FILES}
    docs["route.json"]["audio"] = []
    docs["route.json"]["sfx"] = []
    docs["words.json"]["sentences"] = []
    clean = json.loads(json.dumps(docs))
    for s in docs["layout.json"]["stations"]:
        s["elements"] = []
    return clean, docs


# ---------- 字幕胶带下面的站点内容 ----------

BAND = 240  # 只看画面底部 240 像素（三行胶带约 210）。以下画面像素量按 720 高定义，按画面高 / 720 折算
HALF = 2  # 降一半分辨率计算
TEXT_DIFF = 60  # 字幕字迹与底下画面的差（RGB 最大通道）
CONTENT_DIFF = 40  # 站点内容与空白纸的差
TAPE_PAD_X, TAPE_PAD_Y = 28, 10  # 胶带比字迹多出的边（底座 Captions 的内边距）
TAPE_TOP_MIN = 500  # 三行胶带的顶边约在 536；比 500 还高的地方也和数据渲出的画面不同，说明成片和数据对不上
MISMATCH_PX = 50


@dataclass
class CaptionFrame:
    frame: int
    tape: tuple[int, int, int, int] | None  # 画面像素 x0, y0, x1, y1
    covered: int  # 胶带下站点内容的像素数（画面像素）
    share: float  # 占胶带面积的比例
    mismatch: bool = False  # 成片这一帧和按数据渲出的画面对不上，没法判定


def band_px(frame_h: int) -> int:
    return int(round(BAND * frame_h / BASE_H / HALF)) * HALF


def band_frames(video: Path, frame_w: int = FRAME_W, frame_h: int = FRAME_H):
    band = band_px(frame_h)
    w, h = frame_w // HALF, band // HALF
    return read_frames(video, f"crop={frame_w}:{band}:0:{frame_h - band},scale={w}:{h}:flags=area", w, h, 3)


def caption_coverage(video: Path, clean: Path, bare: Path, active: list[bool], frame_w: int = FRAME_W, frame_h: int = FRAME_H) -> list[CaptionFrame]:
    """逐帧：字幕胶带在哪（成片 vs 无字幕片的差），胶带下面有多少站点内容（无字幕片 vs 无内容片的差）。"""
    out: list[CaptionFrame] = []
    k = frame_h / BASE_H
    ys0 = frame_h - band_px(frame_h)
    for i, (v, c, b) in enumerate(zip(band_frames(video, frame_w, frame_h), band_frames(clean, frame_w, frame_h), band_frames(bare, frame_w, frame_h))):
        if i >= len(active) or not active[i]:
            continue
        v16, c16, b16 = v.astype(np.int16), c.astype(np.int16), b.astype(np.int16)
        text = np.abs(v16 - c16).max(axis=2) > TEXT_DIFF
        top = (int(round(TAPE_TOP_MIN * k)) - ys0) // HALF
        if int(text[:top].sum()) * HALF * HALF > MISMATCH_PX * k * k:
            out.append(CaptionFrame(i, None, 0, 0.0, mismatch=True))
            continue
        ys, xs = np.nonzero(text)
        if len(xs) < 20:
            out.append(CaptionFrame(i, None, 0, 0.0))
            continue
        x0, x1 = np.percentile(xs, 0.5), np.percentile(xs, 99.5)
        y0, y1 = np.percentile(ys, 0.5), np.percentile(ys, 99.5)
        tx0 = max(0, int(x0 - TAPE_PAD_X * k / HALF)); tx1 = min(text.shape[1], int(x1 + TAPE_PAD_X * k / HALF) + 1)
        ty0 = max(0, int(y0 - TAPE_PAD_Y * k / HALF)); ty1 = min(text.shape[0], int(y1 + TAPE_PAD_Y * k / HALF) + 1)
        content = np.abs(c16 - b16).max(axis=2) > CONTENT_DIFF
        covered = int(content[ty0:ty1, tx0:tx1].sum())
        area = (tx1 - tx0) * (ty1 - ty0)
        tape = (tx0 * HALF, ys0 + ty0 * HALF, tx1 * HALF, ys0 + ty1 * HALF)
        out.append(CaptionFrame(i, tape, covered * HALF * HALF, covered / area if area else 0.0))
    return out
