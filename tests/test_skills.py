"""The skills under ``skills/``: one ``SKILL.md`` each, in the open SKILL.md format.

Each file opens with YAML front matter that names the skill and says when to use it,
then gives short steps that point to the README, the docs and the templates. These
tests read the files only. They keep the front matter what the format asks for, keep
the house style, and check that every file of this repository a skill names exists.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
EXPECTED = {
    "implement-ticket",
    "write-ticket",
    "cut-release",
    "adopt-standards",
    "triage-dependabot",
    "review-pr",
}
# The keys the open SKILL.md format defines; name and description are required.
ALLOWED_KEYS = {"name", "description", "license", "compatibility", "metadata"}
NAME_RE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
MAX_NAME = 64
MAX_DESCRIPTION = 1024
MAX_LINES = 100
# A path in this repository: under one of its top directories, not inside another path
# (``/tmp/standards/tools/...``) and not a project's copy (``.github/...``). Not
# ``actions/``: ``actions/checkout`` is GitHub's, and reads the same as a local path.
LOCAL_REF_RE = re.compile(
    r"(?<![\w./-])((?:docs|skills|templates|tests|tools)/[\w./-]*[\w/])"
)

FILES = sorted(SKILLS.glob("*/SKILL.md"))


def front_matter(text: str) -> tuple[dict[str, str], str]:
    """The front matter's keys and one-line values, and the body under it."""
    lines = text.splitlines()
    assert lines and lines[0] == "---", "the file must open with the front matter"
    end = lines.index("---", 1)
    pairs = {}
    for line in lines[1:end]:
        key, sep, value = line.partition(": ")
        assert sep and key and not key.startswith(" "), f"not a key: value pair: {line}"
        assert key not in pairs, f"{key} is given twice"
        pairs[key] = value.strip()
    return pairs, "\n".join(lines[end + 1 :])


def test_the_six_core_skills_are_there():
    assert {path.parent.name for path in FILES} >= EXPECTED


def test_every_skill_directory_holds_a_skill_md():
    dirs = {path.name for path in SKILLS.iterdir() if path.is_dir()}
    assert dirs == {path.parent.name for path in FILES}


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.parent.name)
def test_front_matter_names_the_skill_and_says_when_to_use_it(path):
    pairs, body = front_matter(path.read_text())
    assert set(pairs) <= ALLOWED_KEYS, set(pairs) - ALLOWED_KEYS
    assert pairs.get("name") == path.parent.name
    assert NAME_RE.fullmatch(pairs["name"]) and len(pairs["name"]) <= MAX_NAME
    description = pairs.get("description", "")
    assert description and len(description) <= MAX_DESCRIPTION
    # A plain YAML scalar: no colon and space, comment or leading quote changes it.
    assert ": " not in description and " #" not in description
    assert description[0] not in "'\"[{>|&*!%@`"
    assert body.strip(), "the instructions are empty"


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.parent.name)
def test_skill_keeps_the_house_style(path):
    text = path.read_text()
    assert "—" not in text and "–" not in text  # no em-dash, no en-dash
    assert text.endswith("\n") and not re.search(r"[ \t]+$", text, re.MULTILINE)
    assert len(text.splitlines()) < MAX_LINES, "keep a skill short"


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.parent.name)
def test_every_local_reference_exists(path):
    refs = set(LOCAL_REF_RE.findall(path.read_text()))
    missing = sorted(ref for ref in refs if not (ROOT / ref).exists())
    assert not missing, f"{path.relative_to(ROOT)} names files that do not exist"


@pytest.mark.parametrize(
    ("text", "refs"),
    [
        ("see `docs/versioning.md`.", ["docs/versioning.md"]),
        ("run `tools/fleet.py --run-tools`", ["tools/fleet.py"]),
        ("in `tools/images/`", ["tools/images/"]),
        ("/tmp/standards/tools/sync_templates.py", []),
        ("`.github/ISSUE_TEMPLATE/ticket.md`", []),
        ("pins `actions/checkout` too", []),
    ],
)
def test_reference_pattern(text, refs):
    assert LOCAL_REF_RE.findall(text) == refs
