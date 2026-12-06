"""小炸按动作库取用（route.json 的 zig.source.kind = "library"）时，检查工具照常判定。

小炸的位置由底座给出（`npm run validate -- --zig`）：停留点和到达时刻与 zig.path 相同，
走路段内按动作库的步子沿 zig.path 前进。要从动作库取用，需要 RAYCHUI_MEDIA_ROOT 和 uv。
"""
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from checkkit import run_checks
from checkkit.episode import Episode, sample_keys
from tests.support import V11_DATA, rule
from tests.test_data_rules import DATA_RULES

PEN = {"src": "props/pen.png", "dx": -14, "dy": -18, "width": 92, "rotate": -8, "transformOrigin": "14% 55%"}


def v11_from_the_library() -> Path:
    """v11 的三份数据，只把小炸的画面来源换成动作库。"""
    out = Path(tempfile.mkdtemp(prefix="v11-zig-library-"))
    for f in ("layout.json", "words.json"):
        shutil.copy(V11_DATA / f, out / f)
    route = json.loads((V11_DATA / "route.json").read_text())
    route["zig"]["source"] = {"kind": "library", "items": {"pen": PEN}}
    (out / "route.json").write_text(json.dumps(route))
    return out


@unittest.skipUnless(os.environ.get("RAYCHUI_MEDIA_ROOT"), "设 RAYCHUI_MEDIA_ROOT 才跑（要从动作库取用小炸）")
class V11FromTheZigLibrary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = v11_from_the_library()

    def test_every_data_rule_still_passes(self):
        report = run_checks(self.data)
        for rid in DATA_RULES:
            with self.subTest(rule=rid):
                r = rule(report, rid)
                self.assertEqual(r.problems, [], f"{rid} 不该报问题")
                self.assertNotEqual(r.status, "fail")

    def test_zig_stops_where_the_route_says_and_walks_on_the_library_steps(self):
        ep = Episode.load(self.data)
        path = ep.route["zig"]["path"]
        on_path = lambda i: (sample_keys(path, ep.times[i], "x"), sample_keys(path, ep.times[i], "y"))  # noqa: E731
        # 停住时就在路线上：到达那一帧（852、1032）停步，收脚至多 0.25 秒（15 帧）后站定在停留点
        for i in (0, 852 + 15, 900, 1032 + 15, 1100):
            self.assertAlmostEqual(ep.zig_feet[i][0], on_path(i)[0], places=2)
            self.assertAlmostEqual(ep.zig_feet[i][1], on_path(i)[1], places=2)
        # 15.5–17.2 秒这段动作库按步子走：段内不是匀速滑动
        off = max(abs(ep.zig_feet[i][0] - on_path(i)[0]) for i in range(930, 1032))
        self.assertGreater(off, 2)
        # 外框按动作库的精灵（644×874，脚底 322, 849）
        x, y = ep.zig_feet[0]
        k = ep.route["zig"]["height"] / 874
        self.assertEqual([round(v, 3) for v in ep.zig_box(0)], [round(v, 3) for v in (x - 322 * k, y - 849 * k, x + 322 * k, y + 25 * k)])


if __name__ == "__main__":
    unittest.main()
