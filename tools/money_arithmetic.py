#!/usr/bin/env python3
"""Arithmetic on money in Android UI code: a warning of ``standards-check``.

    python3 money_arithmetic.py [--root .]    # one warning line per finding; exit 0

The rule (README, "Architecture"): the server computes every figure that matters,
and the app shows it as it came. A screen that adds, subtracts or multiplies money
ends up disagreeing with the server. This check looks for that in the Kotlin files
of an Android app's UI: a tracked ``*.kt`` file outside ``src/test`` and
``src/androidTest`` that holds a ``@Composable`` or sits in a ``ui`` directory.

It is a heuristic, so it only warns and never fails: a line where a name that
reads like money (``amount``, ``price``, ``total``, ``balance``, ``cost`` and the
like) stands beside an arithmetic operator, or is summed with ``sumOf``, ``sum``,
``plus``, ``minus``, ``times``, ``div``, ``fold`` or ``reduce``. Comments are
skipped, and of a string literal only its ``${...}`` templates are read.

Standard library only.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

MONEY = (
    r"[\w.]*?(?i:amount|price|total|balance|cost|cents|money|fees?(?![a-z])"
    r"|tax(?![a-z])|payment|profit|pnl|refund)\w*"
)
# A money name, then an operator (not the arrow `->`); or an operator, then a money name.
OPERATOR_AFTER = re.compile(rf"\b{MONEY}\s*\)?\s*(?:\+\+|--|[-+*/%](?![>/*]))")
OPERATOR_BEFORE = re.compile(
    rf"(?<![-+*/>])(?:[-+*%]|/(?![/*]))(?!>)=?\s*\(?\s*{MONEY}"
)
FOLD = re.compile(r"\.(?:sumOf|sum|plus|minus|times|div|fold|reduce)\b")
MONEY_WORD = re.compile(MONEY)
STRING = re.compile(r'"(?:[^"\\]|\\.)*"')
TEMPLATE = re.compile(r"\$\{([^}]*)\}")
WHERE = '(murphy360/standards, README "Architecture")'


def code_of(line: str) -> str:
    """The line without its comment, each string reduced to its templates."""
    stripped = line.strip()
    if stripped.startswith(("*", "/*")):
        return ""
    line = STRING.sub(lambda m: " ".join(TEMPLATE.findall(m.group(0))), line)
    return line.split("//", 1)[0]


def is_money_arithmetic(line: str) -> bool:
    code = code_of(line)
    if OPERATOR_AFTER.search(code) or OPERATOR_BEFORE.search(code):
        return True
    return bool(FOLD.search(code) and MONEY_WORD.search(code))


def is_ui_file(path: str, text: str) -> bool:
    parts = path.split("/")
    if not path.endswith(".kt") or "test" in parts or "androidTest" in parts:
        return False
    return "@Composable" in text or "ui" in parts[:-1]


def warnings(root: Path, files: list[str]) -> list[str]:
    """One line per finding: the file, the line and the code."""
    found = []
    for path in files:
        if not path.endswith(".kt"):
            continue
        try:
            text = (root / path).read_text(errors="replace")
        except OSError:
            continue
        if not is_ui_file(path, text):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if is_money_arithmetic(line):
                found.append(
                    f"{path}:{number}: arithmetic on money in UI code "
                    f"(`{line.strip()}`); let the server compute it and show its "
                    f"figure as it came {WHERE}"
                )
    return found


def annotation(warning: str) -> str:
    """The warning as a GitHub Actions annotation on its file and line."""
    path, line, message = warning.split(":", 2)
    return (
        f"::warning file={path},line={line},title=money arithmetic::{message.strip()}"
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("--root", default=".")
    root = Path(ap.parse_args(argv).root).resolve()
    files = [p.relative_to(root).as_posix() for p in root.rglob("*.kt")]
    for w in warnings(root, files):
        print(f"warning: {w}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
