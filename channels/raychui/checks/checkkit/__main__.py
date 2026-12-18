"""check rules | look | review | names | fixture   （通过 channels/raychui/checks/check 运行，见 README.md）

退出码：0 可判定的规则全部通过；1 有规则不通过或没查完；2 输入有误（数据不合法、文件缺失、渲染失败等）。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import fixtures, run_checks
from .stage import StageError
from .video import VideoError
from workroot import WorkDirError


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["baseline"]:
        from .baseline import main as baseline
        return baseline(argv[1:])
    ap = argparse.ArgumentParser(prog="check")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("baseline", help="频道画面基线，见 check baseline --help")
    from .redlines import arguments
    arguments(sub.add_parser("redlines", help="七项画面红线，输出 raychui.redlines.v1 JSON"))
    sound = sub.add_parser("sound", help="声音五项硬检与静态试听页", description="以 --narration 为默认输入目录；英文稿空行分段，picks.json 必须覆盖正文。")
    for name, label in {
        'narration': '母带、picks.json、synth-copy.txt 与录音脚本目录', 'script': '英文配音稿.txt / voiceover.txt',
        'words': '逐词表 words.json', 'route': '含片尾起点的 route.json', 'film': '成片或含片尾的音轨',
        'page': '静态试听页路径（compare.html）', 'ref-film': '参考成片', 'report': '写入 sound.json 的目录',
        'scripts': '额外检查的配音脚本目录', 'takes': '原条 WAV 目录', 'mapping': '口播拼写映射表.md',
    }.items():
        sound.add_argument('--' + name, type=Path, help=label)
    names = sub.add_parser("names", help="检查本期对外文字和数据是否含源视频作者信息")
    names.add_argument("--episode", required=True, type=Path, help="期目录")

    material = sub.add_parser("material", help="纸张、用色、字幕带与窗口三色灯")
    material.add_argument("--data", required=True, type=Path)
    images = material.add_mutually_exclusive_group()
    images.add_argument("--images", type=Path)
    images.add_argument("--no-images", action="store_true")
    ru = sub.add_parser("rules", help="逐条判定硬规则，打印报告")
    ru.add_argument("--data", required=True, type=Path, help="放 layout.json、route.json、words.json 的目录")
    ru.add_argument("--video", type=Path, help="渲染出的成片（不给就只查数据）")
    ru.add_argument("--assets", type=Path, help="本期素材根，默认 <数据目录>/assets；查成片时要用它渲染对照片")
    ru.add_argument("--full-compare", action="store_true", help="显式渲染两条全长对照片核对字幕遮挡")
    ru.add_argument("--report", type=Path, help="把 report.md 和 report.json 写到这个目录")

    look = sub.add_parser("look", help="实测小炸屏上大小、镜头稳定度和画面节奏")
    look.add_argument("--data", required=True, type=Path, help="本期数据目录")
    look.add_argument("--from", dest="start", type=float, default=0.0, help="起点秒数")
    look.add_argument("--to", dest="stop", type=float, help="终点秒数（最多查到正片末尾）")
    look.add_argument("--pacing", action="store_true", help="加查画面、动作和音效节奏")
    look.add_argument("--report", type=Path, help="把 look.md 和 look.json 写到这个目录")
    look.add_argument("--video", type=Path, help="成片（或音轨）：加查正片中段静音，口播前后不算，超过 0.8 秒不通过")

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
        if a.cmd == "redlines":
            from .redlines import run
            sys.exit(run(a, ap))
        if a.cmd == 'sound':
            from .sound import main as check_sound
            sys.exit(check_sound(a))
        if a.cmd == "material":
            from .material import inspect
            try:
                errors = inspect(a.data, a.images, no_images=a.no_images)
            except (ValueError, KeyError, TypeError, OSError) as err:
                ap.error(str(err))
            print("\n".join(errors) or "材质检查通过")
            sys.exit(int(bool(errors)))
        if a.cmd == "rules":
            if a.full_compare and not a.video:
                ap.error("--full-compare 需要 --video")
            report = run_checks(a.data, video=a.video, assets=a.assets, full_compare=a.full_compare)
            md = report.to_markdown()
            print(md, end="")
            if a.report:
                a.report.mkdir(parents=True, exist_ok=True)
                (a.report / "report.md").write_text(md)
                (a.report / "report.json").write_text(report.to_json())
            sys.exit(0 if report.passed else 1)
        elif a.cmd == "names":
            from .names import check_names

            sys.exit(check_names(a.episode))
        elif a.cmd == "look":
            from .look import run_look

            try:
                report = run_look(a.data, a.start, a.stop, a.pacing, a.video)
                md = report.to_markdown()
                if a.report:
                    a.report.mkdir(parents=True, exist_ok=True)
                    (a.report / "look.md").write_text(md, encoding="utf-8")
                    (a.report / "look.json").write_text(report.to_json(), encoding="utf-8")
                print(md, end="")
            except (OSError, ValueError) as err:
                raise StageError(f"观感检查输入有误：{err}") from err
            sys.exit(0 if report.passed else 1)
        elif a.cmd == "review":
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
    except StageError as err:
        print(err, file=sys.stderr)
        sys.exit(2)
    except (VideoError, WorkDirError, FileNotFoundError) as err:
        print(f"出错：{err}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
