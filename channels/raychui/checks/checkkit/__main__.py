"""check rules | review | fixture   （通过 channels/raychui/checks/check 运行，见 README.md）

退出码：0 可判定的规则全部通过；1 有规则不通过或没查完；2 输入有误（数据不合法、文件缺失、渲染失败等）。
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from . import fixtures, run_checks
from .video import STAGE, VideoError


def validate(data: Path, assets: Path | None) -> None:
    """先用画布底座的校验命令查数据是否合法；不合法就停下。"""
    if not (STAGE / "node_modules").exists():
        sys.exit(f"画布底座还没装依赖，无法校验数据：先在 {STAGE} 运行 npm ci")
    cmd = ["npm", "run", "--silent", "validate", "--", "--data", str(data.resolve())]
    if assets and assets.exists():
        cmd += ["--assets", str(assets.resolve())]
    r = subprocess.run(cmd, cwd=STAGE, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr or r.stdout, file=sys.stderr, end="")
        print("本期数据不合法，没有检查硬规则。", file=sys.stderr)
        sys.exit(2)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="check")
    sub = ap.add_subparsers(dest="cmd", required=True)

    ru = sub.add_parser("rules", help="逐条判定硬规则，打印报告")
    ru.add_argument("--data", required=True, type=Path, help="放 layout.json、route.json、words.json 的目录")
    ru.add_argument("--video", type=Path, help="渲染出的成片（不给就只查数据）")
    ru.add_argument("--assets", type=Path, help="本期素材根，默认 <数据目录>/assets；查成片时要用它渲染对照片")
    ru.add_argument("--report", type=Path, help="把 report.md 和 report.json 写到这个目录")

    rv = sub.add_parser("review", help="输出审看片：成片原速带声，右侧面板画镜头轨迹和小炸位置")
    rv.add_argument("--data", required=True, type=Path)
    rv.add_argument("--video", required=True, type=Path)
    rv.add_argument("--out", required=True, type=Path)
    rv.add_argument("--report", type=Path, help="check rules 写出的 report.json；给了就用它标问题时段（含成片部分），不给只按数据判定")

    fx = sub.add_parser("fixture", help="写出违规样例（v11 + 补丁）的数据目录，或列出全部样例")
    fx.add_argument("name", nargs="?")
    fx.add_argument("--list", action="store_true")
    fx.add_argument("--out", type=Path)
    fx.add_argument("--film", type=Path, help="同时把该样例的成片复制到这里（要渲染或剪接，需要 RAYCHUI_MEDIA_ROOT）")

    a = ap.parse_args(argv)
    try:
        if a.cmd == "rules":
            validate(a.data, a.assets)
            report = run_checks(a.data, video=a.video, assets=a.assets)
            md = report.to_markdown()
            print(md, end="")
            if a.report:
                a.report.mkdir(parents=True, exist_ok=True)
                (a.report / "report.md").write_text(md)
                (a.report / "report.json").write_text(report.to_json())
            sys.exit(0 if report.passed else 1)
        elif a.cmd == "review":
            validate(a.data, None)
            from .review import make_review

            out = make_review(a.data, a.video, a.out, report_json=a.report)
            print(f"审看片：{out}")
        else:
            if a.list or not a.name:
                for name in fixtures.names():
                    fx_doc = fixtures.load(name)
                    print(f"{name}\t{fx_doc['rule']}\t{fx_doc['about']}")
                return
            if not a.out:
                ap.error("fixture 需要 --out")
            fixtures.materialize(a.name, a.out)
            print(f"数据：{a.out}")
            if a.film:
                import shutil

                a.film.parent.mkdir(parents=True, exist_ok=True)
                src = fixtures.film(a.name) if fixtures.load(a.name).get("needs") == "video" else None
                if src is None:
                    sys.exit("这份样例只涉及数据；要成片请用画布底座渲染 --out 目录里的数据")
                shutil.copy(src, a.film)
                print(f"成片：{a.film}")
    except (VideoError, FileNotFoundError, KeyError) as err:
        print(f"出错：{err}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
