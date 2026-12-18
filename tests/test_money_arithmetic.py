"""The money-arithmetic warning of standards-check (tools/money_arithmetic.py).

The rule is README "Architecture": the server computes every figure that matters, and
an app's UI shows it as it came. The check is a heuristic, so it warns and never fails.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))  # the tools import their sibling modules

check_standards = importlib.import_module("check_standards")
money = importlib.import_module("money_arithmetic")

UI = "app/src/main/kotlin/com/example/app/ui/summary/SummaryScreen.kt"


def repo(tmp_path: Path, files: dict[str, str]) -> Path:
    for rel, text in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    return tmp_path


@pytest.mark.parametrize(
    "line",
    [
        "val total = cash + holdings.amount",
        'Text("${state.total - state.cash}")',
        "val sum = items.sumOf { it.price }",
        "val r = 100 * unitPrice",
        "val share = part / totalCost",
        "runningBalance += payment",
        "val net = balance.minus(fees)",
    ],
)
def test_arithmetic_on_a_money_name_is_found(line):
    assert money.is_money_arithmetic(line)


@pytest.mark.parametrize(
    "line",
    [
        "Text(figure.display)",
        "val shown = state.balance",
        "// total + 1 is the server's job",
        " * cash + holdings = total, checked on the server",
        'Text("Total: " + label)',
        "{ amount -> AmountLine(amount) }",
        "Modifier.padding(16.dp).weight(1f)",
        "val next = feedItems.size + 1",
        "val ok = syntax.length - 1",
    ],
)
def test_a_line_without_money_arithmetic_is_not(line):
    assert not money.is_money_arithmetic(line)


def test_only_android_ui_files_are_read():
    composable = "@Composable\nfun A() {}\n"
    assert money.is_ui_file(UI, "")
    assert money.is_ui_file("app/src/main/kotlin/x/Home.kt", composable)
    assert not money.is_ui_file("app/src/main/kotlin/x/data/Repo.kt", "")
    assert not money.is_ui_file("app/src/test/kotlin/x/ui/ScreenTest.kt", composable)
    assert not money.is_ui_file("app/src/androidTest/kotlin/x/ui/A.kt", composable)
    assert not money.is_ui_file("server/ui/totals.py", composable)


def test_a_warning_names_the_file_the_line_and_the_code(tmp_path):
    root = repo(
        tmp_path,
        {
            UI: "package x\n\nval sum = cash.amount + holdings.amount\n",
            "app/src/main/kotlin/x/data/Repo.kt": "val sum = cash.amount + holdings.amount\n",
        },
    )
    found = money.warnings(root, check_standards.tracked(root))
    assert len(found) == 1
    assert found[0].startswith(f"{UI}:3: arithmetic on money in UI code")
    assert "`val sum = cash.amount + holdings.amount`" in found[0]
    assert money.annotation(found[0]).startswith(
        f"::warning file={UI},line=3,title=money arithmetic::"
    )


def test_standards_check_warns_and_still_passes(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    root = repo(
        tmp_path,
        {
            ".github/dependabot.yml": "version: 2\nupdates: []\n",
            "AGENTS.md": "x",
            UI: "val sum = cash.amount + holdings.amount\n",
        },
    )
    flags = [f"--no-require-{name}" for name, _ in check_standards.REQUIRE]
    code = check_standards.main(["--root", str(root), *flags])
    out = capsys.readouterr().out.splitlines()
    assert code == 0
    assert out[0].startswith(f"warning: {UI}:1:")
    assert out[-1] == "standards: OK, 1 warning(s)"


def test_on_github_a_warning_is_an_annotation(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    root = repo(tmp_path, {UI: "val sum = cash.amount + holdings.amount\n"})
    assert len(check_standards.money_warnings(root)) == 1
    assert capsys.readouterr().out.startswith(f"::warning file={UI},line=1,")


def test_the_android_template_has_no_money_arithmetic():
    template = ROOT / "templates" / "android"
    files = [p.relative_to(template).as_posix() for p in template.rglob("*.kt")]
    assert any("/ui/" in f for f in files)
    assert money.warnings(template, files) == []
