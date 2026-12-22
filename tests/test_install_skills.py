"""tools/install_skills.py on scratch directories, never the real home directory.

Each test builds a small checkout of skills in a temporary directory, points ``HOME``
at another one, and installs into it with ``--dir`` or ``--target``.
"""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "install_skills", ROOT / "tools" / "install_skills.py"
)
inst = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inst)


@pytest.fixture
def skills(tmp_path, monkeypatch):
    """A checkout's ``skills/`` with two skills, and a scratch ``HOME``."""
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    root = tmp_path / "checkout" / "skills"
    for name in ("alpha", "beta"):
        (root / name).mkdir(parents=True)
        (root / name / "SKILL.md").write_text(f"---\nname: {name}\n---\nsteps\n")
    (root / "not-a-skill").mkdir()  # no SKILL.md: left out
    return root


def run(skills, *args):
    return inst.main(list(args), skills=skills)


def snapshot(path: Path) -> dict:
    """Every entry under ``path``: a link's target, a file's text, or a directory."""
    out = {}
    for p in sorted(path.rglob("*")):
        rel = str(p.relative_to(path))
        if p.is_symlink():
            out[rel] = ("link", str(p.readlink()))
        elif p.is_file():
            out[rel] = ("file", p.read_text())
        else:
            out[rel] = ("dir",)
    return out


def test_links_every_skill_and_is_idempotent(skills, tmp_path, capsys):
    dest = tmp_path / "dest"
    assert run(skills, "--dir", str(dest)) == 0
    assert sorted(p.name for p in dest.iterdir()) == ["alpha", "beta"]
    for name in ("alpha", "beta"):
        assert (dest / name).is_symlink()
        assert (dest / name).resolve() == (skills / name).resolve()
    before = snapshot(dest)
    capsys.readouterr()
    assert run(skills, "--dir", str(dest)) == 0
    assert snapshot(dest) == before
    assert "nothing to change" in capsys.readouterr().out


def test_copy_makes_marked_copies_and_keeps_them_current(skills, tmp_path):
    dest = tmp_path / "dest"
    assert run(skills, "--dir", str(dest), "--copy") == 0
    copy = dest / "alpha"
    assert copy.is_dir() and not copy.is_symlink()
    assert (copy / "SKILL.md").read_text() == (skills / "alpha/SKILL.md").read_text()
    assert (copy / inst.MARKER).is_file()
    before = snapshot(dest)
    assert run(skills, "--dir", str(dest), "--copy", "--check") == 0
    assert snapshot(dest) == before
    (skills / "alpha" / "SKILL.md").write_text("---\nname: alpha\n---\nnew steps\n")
    assert run(skills, "--dir", str(dest), "--copy", "--check") == 1
    assert run(skills, "--dir", str(dest), "--copy") == 0
    assert (copy / "SKILL.md").read_text().endswith("new steps\n")


@pytest.mark.parametrize("flag", ["--dry-run", "--check"])
def test_dry_run_changes_nothing_and_says_what_it_would_do(
    skills, tmp_path, capsys, flag
):
    dest = tmp_path / "dest"
    code = run(skills, "--dir", str(dest), flag)
    assert not dest.exists()
    out = capsys.readouterr().out
    assert f"link {dest / 'alpha'}" in out and f"link {dest / 'beta'}" in out
    assert "2 change(s) to make" in out
    assert code == (1 if flag == "--check" else 0)


def test_uninstall_removes_only_what_this_checkout_made(skills, tmp_path):
    dest = tmp_path / "dest"
    other = tmp_path / "elsewhere" / "gamma"
    other.mkdir(parents=True)
    (dest / "mine").mkdir(parents=True)
    (dest / "mine" / "SKILL.md").write_text("a skill of the user's\n")
    (dest / "gamma").symlink_to(other)
    assert run(skills, "--dir", str(dest)) == 0
    assert run(skills, "--dir", str(dest), "--uninstall", "--dry-run") == 0
    assert (dest / "alpha").is_symlink()
    assert run(skills, "--dir", str(dest), "--uninstall") == 0
    assert sorted(p.name for p in dest.iterdir()) == ["gamma", "mine"]
    assert (dest / "gamma").resolve() == other.resolve()
    assert (skills / "alpha" / "SKILL.md").is_file()  # the source is untouched


def test_uninstall_removes_managed_copies_too(skills, tmp_path):
    dest = tmp_path / "dest"
    assert run(skills, "--dir", str(dest), "--copy") == 0
    assert run(skills, "--dir", str(dest), "--uninstall") == 0
    assert list(dest.iterdir()) == []


@pytest.mark.parametrize("kind", ["dir", "foreign-link", "file"])
def test_never_replaces_an_unmanaged_skill_without_force(
    skills, tmp_path, capsys, kind
):
    dest = tmp_path / "dest"
    dest.mkdir()
    taken = dest / "alpha"
    if kind == "dir":
        taken.mkdir()
        (taken / "SKILL.md").write_text("the user's own alpha\n")
    elif kind == "foreign-link":
        (tmp_path / "theirs").mkdir()
        taken.symlink_to(tmp_path / "theirs")
    else:
        taken.write_text("a file\n")
    before = snapshot(dest)
    assert run(skills, "--dir", str(dest)) == 1
    assert "refused" in capsys.readouterr().out
    assert snapshot(dest)["alpha"] == before["alpha"]
    assert (dest / "beta").is_symlink()  # the others still go in
    assert run(skills, "--dir", str(dest), "--force") == 0
    assert taken.is_symlink() and taken.resolve() == (skills / "alpha").resolve()


def test_a_skill_the_checkout_dropped_is_removed(skills, tmp_path):
    dest = tmp_path / "dest"
    assert run(skills, "--dir", str(dest)) == 0
    (skills / "beta" / "SKILL.md").unlink()
    (skills / "beta").rmdir()
    assert run(skills, "--dir", str(dest)) == 0
    assert sorted(p.name for p in dest.iterdir()) == ["alpha"]


def test_targets_are_under_home(skills, tmp_path):
    home = tmp_path / "home"
    assert run(skills, "--target", "claude", "--target", "cursor") == 0
    assert (home / ".claude/skills/alpha").is_symlink()
    assert (home / ".cursor/skills/beta").is_symlink()
    assert not (home / ".agents").exists()


def test_all_fills_the_fewest_directories_that_reach_every_tool(skills, tmp_path):
    home = tmp_path / "home"
    assert run(skills) == 0
    assert sorted(p.name for p in home.iterdir()) == [".agents", ".claude"]
    assert (home / ".agents/skills/alpha").is_symlink()
    assert (home / ".claude/skills/alpha").is_symlink()


def test_every_target_is_a_skills_directory_under_home():
    home = Path("/scratch-home")
    for name in inst.TARGETS:
        (directory,) = inst.target_dirs([name], home)
        assert directory.is_relative_to(home) and directory.name == "skills"


def test_no_skills_is_an_error(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    empty = tmp_path / "skills"
    empty.mkdir()
    assert run(empty, "--dir", str(tmp_path / "dest")) == 2


def test_the_repository_skills_are_found():
    assert set(inst.find_skills(inst.SKILLS)) >= {"implement-ticket", "review-pr"}
