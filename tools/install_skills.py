#!/usr/bin/env python3
"""Install the standards' skills once per machine, for every agent tool.

    python3 install_skills.py                     # link them for every tool (--target all)
    python3 install_skills.py --target claude     # one tool; give --target again for more
    python3 install_skills.py --dir <path>        # a directory of your own instead
    python3 install_skills.py --copy              # copies, not links
    python3 install_skills.py --dry-run           # change nothing; say what it would do
    python3 install_skills.py --check             # the same; exit 1 if it would change
    python3 install_skills.py --uninstall         # take away what this checkout put there

A skill is a directory under ``skills/`` of this checkout that holds a ``SKILL.md``.
Each one goes into the user-level skills directory of each tool, as a link to the
checkout by default, so ``git pull`` updates every tool at once. The directories are
the ones each tool documents (the README, "Skills"), under ``$HOME``.

The tool manages only what it made: a link that points into this checkout's
``skills/``, or a copy that holds the marker file ``.standards-skill`` naming it. It
never changes anything else in a skills directory. A skill whose name is already
taken by something it did not make is left alone and reported, and the run exits 1;
``--force`` replaces it. A managed link or copy of a skill the checkout no longer has
is removed.

Exit codes: 0 done (or nothing to do), 1 a skill was refused or ``--check`` found a
change to make, 2 no skills to install.
"""

import argparse
import filecmp
import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "skills"
MARKER = ".standards-skill"
# Each tool's user-level skills directory, under $HOME, as its own docs give it.
# Codex documents only ~/.agents/skills, the cross-tool location; Gemini CLI,
# Antigravity and Cursor read it too.
TARGETS = {
    "claude": ".claude/skills",
    "codex": ".agents/skills",
    "gemini": ".gemini/skills",
    "antigravity": ".gemini/config/skills",
    "cursor": ".cursor/skills",
}
# `all`: the fewest directories that reach every tool. Claude Code reads only its
# own; the other four read ~/.agents/skills. One copy each, so no tool loads a skill
# twice from two of its directories.
ALL = ("claude", "codex")


@dataclass
class Run:
    """What one run did, or would do: changes, refusals, and lines that need no work."""

    changed: list[str] = field(default_factory=list)
    refused: list[str] = field(default_factory=list)
    current: list[str] = field(default_factory=list)


def find_skills(skills: Path) -> dict[str, Path]:
    """The skills of the checkout by name: every directory with a ``SKILL.md``."""
    return {p.parent.name: p.parent for p in sorted(skills.glob("*/SKILL.md"))}


def target_dirs(targets: list[str], home: Path) -> list[Path]:
    """The skills directories ``--target`` names, each once, in the order given."""
    names = [n for t in targets for n in (ALL if t == "all" else (t,))]
    return list(dict.fromkeys(home / TARGETS[n] for n in names))


def is_managed(dest: Path, skills: Path) -> bool:
    """Whether ``dest`` is a link or a copy this checkout made."""
    if dest.is_symlink():
        target = Path(os.path.realpath(dest))
        return target.parent == skills.resolve()
    marker = dest / MARKER
    return (
        dest.is_dir()
        and marker.is_file()
        and marker.read_text().strip() == str(skills.resolve())
    )


def same_copy(dest: Path, source: Path) -> bool:
    """Whether a managed copy holds exactly the files of its source."""
    cmp = filecmp.dircmp(source, dest, ignore=[MARKER])
    return _same(cmp)


def _same(cmp: filecmp.dircmp) -> bool:
    if cmp.left_only or cmp.right_only or cmp.diff_files or cmp.funny_files:
        return False
    return all(_same(sub) for sub in cmp.subdirs.values())


def is_current(dest: Path, source: Path, copy: bool) -> bool:
    """Whether a managed ``dest`` is already what this run would make."""
    if copy:
        return not dest.is_symlink() and same_copy(dest, source)
    return dest.is_symlink() and Path(os.path.realpath(dest)) == source.resolve()


def remove(dest: Path) -> None:
    if dest.is_symlink() or dest.is_file():
        dest.unlink()
    else:
        shutil.rmtree(dest)


def place(dest: Path, source: Path, skills: Path, copy: bool) -> None:
    """Make ``dest`` a link to ``source``, or a marked copy of it."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if copy:
        shutil.copytree(source, dest, symlinks=True)
        (dest / MARKER).write_text(f"{skills.resolve()}\n")
    else:
        dest.symlink_to(source.resolve(), target_is_directory=True)


def install_one(dest: Path, source: Path, skills: Path, a, run: Run) -> None:
    """Bring one skill in one directory up to date, or say why not."""
    how = "copy" if a.copy else "link"
    exists = dest.exists() or dest.is_symlink()
    managed = exists and is_managed(dest, skills)
    if managed and is_current(dest, source, a.copy):
        run.current.append(f"current {dest}")
        return
    if exists and not managed and not a.force:
        run.refused.append(
            f"refused {dest}: not made by this checkout; --force replaces it"
        )
        return
    verb = "replace" if exists else how
    run.changed.append(f"{verb} {dest} -> {source.resolve()}")
    if a.write:
        if exists:
            remove(dest)
        place(dest, source, skills, a.copy)


def managed_entries(directory: Path, skills: Path) -> list[Path]:
    """The entries of a skills directory this checkout made."""
    if not directory.is_dir():
        return []
    return [d for d in sorted(directory.iterdir()) if is_managed(d, skills)]


def install(directory: Path, found: dict[str, Path], skills: Path, a, run: Run):
    for name, source in found.items():
        install_one(directory / name, source, skills, a, run)
    for dest in managed_entries(directory, skills):
        if dest.name not in found:
            run.changed.append(f"remove {dest}: the checkout has no such skill")
            if a.write:
                remove(dest)


def uninstall(directory: Path, skills: Path, a, run: Run):
    for dest in managed_entries(directory, skills):
        run.changed.append(f"remove {dest}")
        if a.write:
            remove(dest)


def parse_args(argv):
    p = argparse.ArgumentParser(
        description="Install the standards' skills into each agent tool's "
        "user-level skills directory."
    )
    p.add_argument(
        "--target",
        action="append",
        choices=[*TARGETS, "all"],
        help="a tool whose skills directory to fill; repeat for more (default: all)",
    )
    p.add_argument(
        "--dir",
        action="append",
        type=Path,
        help="a skills directory of your own; repeat for more (replaces the default)",
    )
    p.add_argument("--copy", action="store_true", help="copy the skills, not link")
    p.add_argument(
        "--force",
        action="store_true",
        help="replace a skill this checkout did not make",
    )
    p.add_argument("--uninstall", action="store_true", help="remove what it made")
    p.add_argument("--dry-run", action="store_true", help="change nothing")
    p.add_argument(
        "--check", action="store_true", help="change nothing; exit 1 if it would"
    )
    a = p.parse_args(argv)
    a.write = not (a.dry_run or a.check)
    return a


def main(argv=None, skills: Path = SKILLS) -> int:
    a = parse_args(argv)
    found = find_skills(skills)
    if not found and not a.uninstall:
        print(f"install_skills: no skills under {skills}", file=sys.stderr)
        return 2
    targets = a.target or ([] if a.dir else ["all"])
    extra: list[Path] = a.dir or []
    dirs: list[Path] = []
    for directory in [*target_dirs(targets, Path.home()), *extra]:
        if directory not in dirs:
            dirs.append(directory)
    run = Run()
    for directory in dirs:
        if a.uninstall:
            uninstall(directory, skills, a, run)
        else:
            install(directory, found, skills, a, run)
    for line in run.changed + run.refused:
        print(line)
    verb = "made" if a.write else "to make"
    summary = (
        f"{len(run.changed)} change(s) {verb}" if run.changed else "nothing to change"
    )
    if run.refused:
        summary += f", {len(run.refused)} refused"
    print(f"install_skills: {summary} in {', '.join(map(str, dirs))}")
    return 1 if run.refused or (a.check and run.changed) else 0


if __name__ == "__main__":
    sys.exit(main())
