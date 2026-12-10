"""RayChui 检查工具：按频道硬规则检查本期数据和成片，输出带镜头轨迹的审看片。用法见 README.md。"""
from __future__ import annotations

from pathlib import Path

from .episode import Episode
from .report import Report
from .rules import check_data
from .stage import validated_layout

FILM_RULES = ("one-take", "caption-safe-area")


def run_checks(data_dir: Path, video: Path | None = None, assets: Path | None = None, *, full_compare=False) -> Report:
    """逐条判定硬规则。先用底座校验数据（不合法抛 StageError）；不给成片时只查数据，需要成片的部分在报告里注明没有查。"""
    data_dir = Path(data_dir)
    assets = Path(assets) if assets else data_dir / "assets"
    ep = Episode.load(data_dir, validated_layout(data_dir, assets if video else None))
    results = check_data(ep)
    if video:
        from .film import check_film

        check_film(ep, Path(video), assets, results, full_compare=full_compare)
    else:
        for r in results:
            if r.id in FILM_RULES:
                r.notes.append("成片部分没有查（没有给成片）")
    return Report(str(data_dir), str(video) if video else None, results)
