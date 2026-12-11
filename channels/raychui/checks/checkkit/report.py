"""检查报告：每条硬规则一个结论（通过 / 不通过 / 待人工查看 / 未检查）和出问题的时刻。"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

STATUS_TEXT = {"pass": "通过", "fail": "不通过", "manual": "待人工查看", "skipped": "未检查"}


@dataclass
class Problem:
    start: float
    end: float
    message: str

    def when(self) -> str:
        return f"{fmt_time(self.start)}" if abs(self.end - self.start) < 1e-6 else f"{fmt_time(self.start)}–{fmt_time(self.end)}"


@dataclass
class RuleResult:
    id: str
    number: int  # 频道章程「硬规则」里的序号
    title: str
    status: str = "pass"
    problems: list[Problem] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)  # 判定口径、核对过的项目、未检查的部分

    geometry_checked: bool = False

    def fail(self, start: float, end: float, message: str) -> None:
        self.problems.append(Problem(round(start, 3), round(end, 3), message))
        self.status = "fail"


@dataclass
class Report:
    data_dir: str
    video: str | None
    rules: list[RuleResult]

    @property
    def passed(self) -> bool:
        return all(r.status in ("pass", "manual") for r in self.rules)

    def to_json(self) -> str:
        return json.dumps(asdict(self) | {"passed": self.passed}, ensure_ascii=False, indent=2)

    def to_markdown(self) -> str:
        auto = [r for r in self.rules if r.status != "manual"]
        manual = [r for r in self.rules if r.status == "manual"]
        lines = [
            "# 硬规则检查报告",
            "",
            f"- 本期数据：`{self.data_dir}`",
            f"- 成片：`{self.video}`" if self.video else "- 成片：没有给，只检查了数据",
            f"- 结论：{'可判定的规则全部通过' if self.passed else '有规则不通过或没查完'}；另有 {len(manual)} 条待人工查看，不计为通过",
            "",
            "| 规则 | 结论 | 问题数 |",
            "|---|---|---|",
        ]
        for r in auto:
            lines.append(f"| {r.number}. {r.title} | {STATUS_TEXT[r.status]} | {len(r.problems)} |")
        for r in auto:
            lines += ["", f"## {r.number}. {r.title}：{STATUS_TEXT[r.status]}", ""]
            for p in r.problems:
                lines.append(f"- **{p.when()}** {p.message}")
            if r.problems and r.notes:
                lines.append("")
            for n in r.notes:
                lines.append(f"- {n}")
        lines += ["", "## 待人工查看", ""]
        for r in manual:
            lines.append(f"- **{r.number}. {r.title}**：{' '.join(r.notes)}")
        return "\n".join(lines) + "\n"


def fmt_time(t: float) -> str:
    m, s = divmod(t, 60)
    return f"{int(m)}:{s:05.2f}"
