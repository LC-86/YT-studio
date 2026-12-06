"""审看片：成片原速带声，右边接一块 400 像素宽的面板，画出镜头在整张画布上的轨迹和小炸的位置。

面板和画面等高，宽、字号、间距、线宽都按 画面高 / 720 放大（1080 高时面板宽 600）。

面板从上到下：
- 全画布小图：站点区域（灰框和名字）、镜头中心走过的路线（浅蓝细线）、最近 2 秒的镜头轨迹（蓝粗线）、
  此刻镜头看到的范围（蓝框）、小炸路线（浅橙细线）、最近 2 秒的小炸轨迹（橙粗线）、小炸此刻位置（橙点）。
- 文字：时间；镜头在平移（带方向）、推近、拉远还是静止；小炸在走动还是原地、做什么动作；镜头落点站点和小炸所在站点。
- 此刻有问题的规则（红字）。
- 前后 6 秒的滚动曲线：镜头平移速度、镜头缩放、小炸走动速度、小炸动作，中间竖线是此刻。
- 底部时间条上标出全片所有问题时段（红），白线是播放位置。
"""
from __future__ import annotations

import json
import math
import os
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import criteria as K
from .episode import FPS, Episode
from .report import RuleResult
from .rules import camera_focus, check_data

PANEL_W = 400  # 以下像素量按 720 高定义，实际乘 ep.k
MAP_PAD = 12
TRAIL_S = 2.0
WINDOW_S = 6.0  # 滚动曲线显示此刻前后各 6 秒
STRIP_H = 46

FONT_CANDIDATES = [
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
]

BG = (27, 42, 74)
PAPER = (250, 246, 236)
STATION = (120, 128, 140)
CAM = (60, 140, 230)
CAM_PATH = (160, 196, 236)
ZIG = (230, 110, 60)
ZIG_PATH = (240, 190, 160)
TEXT = (240, 236, 226)
MUTED = (170, 176, 190)
RED = (240, 80, 70)

ARROWS = "→↘↓↙←↖↑↗"


def _font(size: int) -> ImageFont.FreeTypeFont:
    path = os.environ.get("RAYCHUI_CHECKS_FONT") or next((p for p in FONT_CANDIDATES if Path(p).exists()), None)
    if not path:
        raise RuntimeError("找不到中文字体，用环境变量 RAYCHUI_CHECKS_FONT 指定一个 .ttf/.ttc")
    return ImageFont.truetype(path, size)


def _arrow(dx: float, dy: float) -> str:
    ang = math.degrees(math.atan2(dy, dx)) % 360
    return ARROWS[int((ang + 22.5) // 45) % 8]


class Panel:
    def __init__(self, ep: Episode, results: list[RuleResult]):
        self.ep = ep
        self.u = ep.k
        self.H = ep.frame_h
        self.pw = self.n(PANEL_W) // 2 * 2  # 偶数宽，yuv420 要求
        self.pad = self.n(MAP_PAD)
        self.strip_h = self.n(STRIP_H)
        W, H = ep.layout["canvas"]["width"], ep.layout["canvas"]["height"]
        self.k = (self.pw - 2 * self.pad) / W
        self.map_h = int(H * self.k)
        self.f_big, self.f_mid, self.f_small = _font(self.n(20)), _font(self.n(17)), _font(self.n(12))
        self.problems = [(r.number, r.title, p) for r in results for p in r.problems]
        self.focus = camera_focus(ep)
        pan, zoom = ep.camera_speed
        f = ep.zig_feet
        zs = list(map(float, (((f[1:, 0] - f[:-1, 0]) ** 2 + (f[1:, 1] - f[:-1, 1]) ** 2) ** 0.5) * FPS)) + [0.0]
        scale = [float(c[2]) for c in ep.camera]
        self.strips = [
            ("镜头平移 px/s", list(map(float, pan)), 0.0, max(200.0 * self.u, float(max(pan))), CAM),
            ("镜头缩放 ×", scale, min(scale) * 0.95, max(scale) * 1.05, CAM_PATH),
            ("小炸走动 px/s", zs, 0.0, max(200.0, max(zs)), ZIG),
        ]
        self.chart_y = self.pad + self.map_h + self.n(190)
        self.base = self._base(W, H)

    def n(self, v: float) -> int:
        return int(round(v * self.u))

    def m(self, x: float, y: float) -> tuple[float, float]:
        return self.pad + x * self.k, self.pad + y * self.k

    def _base(self, W: int, H: int) -> Image.Image:
        img = Image.new("RGB", (self.pw, self.H), BG)
        d = ImageDraw.Draw(img)
        d.rectangle([*self.m(0, 0), *self.m(W, H)], fill=PAPER)
        for sid, (x0, y0, x1, y1) in self.ep.stations:
            d.rectangle([*self.m(x0, y0), *self.m(x1, y1)], outline=STATION, width=max(1, self.n(1)))
            d.text((self.m(x0, y0)[0] + self.n(3), self.m(x0, y0)[1] + self.n(2)), sid, font=self.f_small, fill=STATION)
        cam = [self.m(x, y) for x, y, _ in self.ep.camera[:: FPS // 10]]
        d.line(cam, fill=CAM_PATH, width=max(1, self.n(1)))
        zig = [self.m(x, y) for x, y in self.ep.zig_feet[:: FPS // 10]]
        d.line(zig, fill=ZIG_PATH, width=max(1, self.n(1)))
        # 时间条上的问题时段
        y = self.H - self.n(40)
        d.rectangle([self.pad, y, self.pw - self.pad, y + self.n(10)], fill=(60, 74, 104))
        for _, _, p in self.problems:
            x0, x1 = self._tx(p.start), self._tx(max(p.end, p.start + 0.15))
            d.rectangle([x0, y, x1, y + self.n(10)], fill=RED)
        for k, (label, *_rest) in enumerate(self.strips):
            sy = self.chart_y + k * (self.strip_h + self.n(6))
            d.rectangle([self.pad, sy, self.pw - self.pad, sy + self.strip_h], fill=(36, 54, 92))
            d.text((self.pad + self.n(4), sy + self.n(2)), label, font=self.f_small, fill=MUTED)
        ay = self.chart_y + 3 * (self.strip_h + self.n(6))
        d.rectangle([self.pad, ay, self.pw - self.pad, ay + self.n(22)], fill=(36, 54, 92))
        legend = "蓝框 镜头画面　蓝线 镜头走过　橙点 小炸　红 有问题"
        d.text((self.pad, self.H - self.n(24)), legend, font=self.f_small, fill=MUTED)
        return img

    def _tx(self, t: float) -> float:
        return self.pad + (self.pw - 2 * self.pad) * t / self.ep.duration

    def draw(self, i: int) -> Image.Image:
        ep = self.ep
        t = i / FPS
        img = self.base.copy()
        d = ImageDraw.Draw(img)
        j0 = max(0, i - int(TRAIL_S * FPS))
        cam_trail = [self.m(x, y) for x, y, _ in ep.camera[j0 : i + 1]]
        if len(cam_trail) > 1:
            d.line(cam_trail, fill=CAM, width=max(1, self.n(3)))
        zig_trail = [self.m(x, y) for x, y in ep.zig_feet[j0 : i + 1]]
        if len(zig_trail) > 1:
            d.line(zig_trail, fill=ZIG, width=max(1, self.n(3)))
        v = ep.views[i]
        d.rectangle([*self.m(v[0], v[1]), *self.m(v[2], v[3])], outline=CAM, width=max(1, self.n(2)))
        zx, zy = self.m(*ep.zig_feet[i])
        d.ellipse([zx - self.n(5), zy - self.n(5), zx + self.n(5), zy + self.n(5)], fill=ZIG, outline=(120, 50, 20))

        y = self.pad + self.map_h + self.n(14)
        d.text((self.pad, y), f"{int(t // 60)}:{t % 60:05.2f}", font=self.f_big, fill=TEXT)
        y += self.n(34)
        d.text((self.pad, y), self._camera_text(i), font=self.f_mid, fill=CAM_PATH)
        y += self.n(28)
        d.text((self.pad, y), self._zig_text(i, t), font=self.f_mid, fill=ZIG_PATH)
        y += self.n(28)
        zs = "、".join(ep.zig_stations(i)) or "站点之间"
        d.text((self.pad, y), f"镜头落点 {self.focus[i] or '无（全景或站点之间）'}　小炸在 {zs}", font=self.f_small, fill=MUTED)
        y += self.n(26)
        for num, title, p in self.problems:
            if p.start - 0.25 <= t <= p.end + 0.25:
                d.text((self.pad, y), f"问题 · 第{num}条 {title}", font=self.f_mid, fill=RED)
                y += self.n(24)
                if y > self.H - self.n(70):
                    break
        self._draw_strips(d, i, t)
        px = self._tx(t)
        d.line([px, self.H - self.n(44), px, self.H - self.n(26)], fill=(255, 255, 255), width=max(1, self.n(2)))
        return img

    def _wx(self, dt: float) -> float:
        return self.pad + (self.pw - 2 * self.pad) * (dt + WINDOW_S) / (2 * WINDOW_S)

    def _draw_strips(self, d: ImageDraw.ImageDraw, i: int, t: float) -> None:
        ep = self.ep
        lo, hi = max(0, i - int(WINDOW_S * FPS)), min(ep.n_frames, i + int(WINDOW_S * FPS))
        for k, (_label, values, vmin, vmax, color) in enumerate(self.strips):
            sy = self.chart_y + k * (self.strip_h + self.n(6))
            pts = [(self._wx((j - i) / FPS), sy + self.strip_h - self.n(3) - (self.strip_h - self.n(16)) * (values[j] - vmin) / (vmax - vmin)) for j in range(lo, hi + 1, 2)]
            if len(pts) > 1:
                d.line(pts, fill=color, width=max(1, self.n(2)))
        ay = self.chart_y + 3 * (self.strip_h + self.n(6))
        for n, a in enumerate(ep.actions_between(t - WINDOW_S, t + WINDOW_S)):
            x0, x1 = self._wx(max(a["start"] - t, -WINDOW_S)), self._wx(min(a["end"] - t, WINDOW_S))
            d.rectangle([x0, ay + self.n(2), max(x0, x1 - 1), ay + self.n(20)], fill=(70, 90, 130) if n % 2 else (90, 110, 150))
            if x1 - x0 > self.n(24):
                d.text((x0 + self.n(3), ay + self.n(4)), a["action"], font=self.f_small, fill=TEXT)
        cx = self._wx(0)
        d.line([cx, self.chart_y, cx, ay + self.n(22)], fill=(255, 255, 255), width=max(1, self.n(1)))

    def _camera_text(self, i: int) -> str:
        ep = self.ep
        pan, zoom = ep.camera_speed
        p, z = pan[min(i, len(pan) - 2)], zoom[min(i, len(zoom) - 2)]
        parts = []
        if p >= K.STILL_PAN_SPEED * ep.k:
            a, b = ep.camera[i], ep.camera[min(i + 1, ep.n_frames)]
            parts.append(f"平移 {_arrow(b[0] - a[0], b[1] - a[1])} {p:.0f}px/s")
        if abs(z) >= K.STILL_ZOOM_SPEED:
            parts.append(f"{'推近' if z > 0 else '拉远'} {abs(z) * 100:.0f}%/s")
        return "镜头　" + ("　".join(parts) if parts else "静止") + f"　×{ep.camera[i][2]:.2f}"

    def _zig_text(self, i: int, t: float) -> str:
        ep = self.ep
        a, b = ep.zig_feet[max(0, i - 1)], ep.zig_feet[min(i + 1, ep.n_frames)]
        speed = math.hypot(b[0] - a[0], b[1] - a[1]) * FPS / 2
        act = ep.action_at(t)
        what = f"{act['action']}{'→' if act['facing'] == 'right' else '←'}" if act else "没有动作"
        move = f"走动 {_arrow(b[0] - a[0], b[1] - a[1])} {speed:.0f}px/s" if speed > 20 else "原地"
        return f"小炸　{move}　{what}"


def make_review(data_dir: Path, video: Path, out: Path, report_json: Path | None = None) -> Path:
    from .stage import validated_layout

    data_dir = Path(data_dir)
    ep = Episode.load(data_dir, validated_layout(data_dir))
    if report_json:
        from .report import Problem

        doc = json.loads(Path(report_json).read_text())
        results = [RuleResult(r["id"], r["number"], r["title"], r["status"], [Problem(**p) for p in r["problems"]]) for r in doc["rules"]]
    else:
        results = check_data(ep)
    panel = Panel(ep, results)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.stem + ".part.mp4")
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", str(video),
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{panel.pw}x{ep.frame_h}", "-r", str(FPS), "-i", "pipe:0",
           "-filter_complex", f"[0:v]scale={ep.frame_w}:{ep.frame_h},setsar=1[a];[1:v]setsar=1[b];[a][b]hstack=inputs=2,format=yuv420p[v]",
           "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "copy",
           "-frames:v", str(ep.n_frames), str(tmp)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(ep.n_frames):
            proc.stdin.write(panel.draw(i).tobytes())  # type: ignore[union-attr]
        proc.stdin.close()  # type: ignore[union-attr]
    except BrokenPipeError:
        pass
    if proc.wait() != 0:
        tmp.unlink(missing_ok=True)
        raise RuntimeError("ffmpeg 合成审看片失败")
    tmp.replace(out)
    return out
