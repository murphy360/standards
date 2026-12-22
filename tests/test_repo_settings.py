"""tools/repo-settings.sh and the templates it applies.

A stub ``gh`` stands first on the PATH and no login is in reach, so the script is
tested without network access or a real token. ``--dry-run`` only reads (the open
pull requests and the Dependabot config), and its stub refuses any call that would
change something; only the printed plan is checked.
"""

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "repo-settings.sh"
RULESET = ROOT / "templates" / "rulesets" / "main.json"
TAG_RULESET = ROOT / "templates" / "rulesets" / "version-tags.json"
LABELS = ROOT / "templates" / "labels.json"
RELEASE = ROOT / "templates" / "release.yml"
PRE_COMMIT = ROOT / "templates" / "pre-commit-config.yaml"
DEPENDABOT = ROOT / "templates" / "dependabot.yml"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
RULESET_LOOKUP_STUB = """#!/bin/sh
# Logs calls; answers ruleset list lookup for a name with quotes in it.
body=""
case " $* " in *" --input "*) body="$(cat)" ;; esac
printf '%s %s\\n' "$*" "$(printf '%s' "$body" | tr -d ' \\n')" >> "$GH_LOG"
case "$*" in
  *repos/example-owner/example-repo/rulesets*)
    printf '%s\\n' '[{"id": 77, "name": "main \\"break\\" jq"}]'
    ;;
  *)
    echo '[]'
    ;;
esac
"""

GH_STUB = """#!/bin/sh
# Stands in for gh: logs each call, and refuses the calls whose body holds $GH_REFUSE,
# as GitHub refuses secret scanning on a private repository of a personal account.
# With $GH_READ_ONLY set, every call that would change something is refused.
body=""
case " $* " in *" --input "*) body="$(cat)" ;; esac
printf '%s %s\\n' "$*" "$(printf '%s' "$body" | tr -d ' \\n')" >> "$GH_LOG"
case "$*" in
  *"--method"*)
    [ -z "$GH_READ_ONLY" ] || { echo "gh: a dry run sent a change" >&2; exit 1; }
    ;;
  *"/contents/.github/dependabot.y"*)
    # the Dependabot config: the file $GH_DEPENDABOT, or none (HTTP 404)
    [ -n "$GH_DEPENDABOT" ] || { echo "gh: Not Found (HTTP 404)" >&2; exit 1; }
    cat "$GH_DEPENDABOT"
    exit 0
    ;;
  *"/pulls?"*)
    # the open pull requests: $GH_PULLS, or a failure with $GH_PULLS_FAIL
    [ -z "$GH_PULLS_FAIL" ] || { echo "gh: HTTP 502" >&2; exit 1; }
    printf '%s' "${GH_PULLS:-[]}"
    exit 0
    ;;
  *"/check-runs"*)
    # a head named in $GH_NO_RESULT has no run of the check; any other has one
    sha="${*#*commits/}"
    sha="${sha%%/*}"
    case " $GH_NO_RESULT " in
      *" $sha "*) echo '{"total_count": 0, "check_runs": []}' ;;
      *) echo '{"total_count": 1, "check_runs": [{"name": "result"}]}' ;;
    esac
    exit 0
    ;;
  *"/labels"*)
    # the label list: $GH_LABELS, or a failure with $GH_LABELS_FAIL
    [ -z "$GH_LABELS_FAIL" ] || { echo "gh: HTTP 502" >&2; exit 1; }
    printf '%s' "${GH_LABELS:-[]}"
    exit 0
    ;;
esac
case "$body" in
  *"$GH_REFUSE"*)
    echo '{"message": "Secret scanning is not available for this repository."}'
    echo "gh: Secret scanning is not available for this repository. (HTTP 422)" >&2
    exit 1
    ;;
esac
"""


def stub_env(tmp: Path, **extra_env: str) -> dict[str, str]:
    """A PATH with the stub ``gh`` first, no login in reach, and its log in ``tmp``."""
    bin_dir = tmp / "bin"
    bin_dir.mkdir()
    (bin_dir / "gh").write_text(GH_STUB)
    (bin_dir / "gh").chmod(0o755)
    return {
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "HOME": str(tmp),  # no login in reach, whatever gh this finds
        "GH_CONFIG_DIR": str(tmp / "no-login"),
        "GH_LOG": str(tmp / "gh.log"),
        "GH_REFUSE": "nothing-is-refused",
        "GH_LABELS_FAIL": "",
        "GH_DEPENDABOT": str(DEPENDABOT),
        **extra_env,
    }


def run_logged(*args: str, **extra_env: str) -> tuple[subprocess.CompletedProcess, str]:
    """The script against the read-only stub ``gh``, and the calls it made."""
    with tempfile.TemporaryDirectory() as tmp:
        env = stub_env(Path(tmp), GH_READ_ONLY="1", **extra_env)
        res = subprocess.run(
            ["bash", str(SCRIPT), *args],
            check=False,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
        log = Path(env["GH_LOG"])
        return res, log.read_text() if log.exists() else ""


def run(*args: str) -> subprocess.CompletedProcess:
    return run_logged(*args)[0]


def test_dry_run_plans_every_call_and_sends_none():
    res, log = run_logged("murphy360/standards", "--dry-run")
    assert res.returncode == 0, res.stderr
    assert "--method" not in log  # only reads reached gh
    out = res.stdout
    assert "DRY RUN: gh api --method PATCH repos/murphy360/standards" in out
    assert '"allow_squash_merge": true' in out
    assert '"allow_merge_commit": false' in out
    assert '"allow_auto_merge": true' in out
    assert '"allow_update_branch": true' in out
    assert '"delete_branch_on_merge": true' in out
    assert (
        "DRY RUN: gh api --method PUT repos/murphy360/standards/vulnerability-alerts"
        in out
    )
    assert "repos/murphy360/standards/automated-security-fixes" in out
    assert "DRY RUN: gh api --method POST repos/murphy360/standards/rulesets" in out
    assert '"name": "main"' in out
    assert '"name": "version-tags"' in out
    assert (
        out.count("DRY RUN: gh api --method POST repos/murphy360/standards/rulesets")
        == 2
    )
    assert "Done (dry run: nothing was changed)" in out


def test_dry_run_plans_secret_scanning_and_push_protection():
    res = run("murphy360/standards", "--dry-run")
    assert res.returncode == 0, res.stderr
    out = res.stdout
    assert '"secret_scanning": {"status": "enabled"}' in out
    assert '"secret_scanning_push_protection": {"status": "enabled"}' in out
    # one call each, apart from the merge settings: one refusal does not take the other
    assert out.count("DRY RUN: gh api --method PATCH repos/murphy360/standards\n") == 3
    assert "warning" not in res.stderr


def run_with_stub_gh(
    tmp_path, refuse: str, *args: str, **extra_env: str
) -> tuple[subprocess.CompletedProcess, str]:
    """The script for real, against a stub ``gh`` that refuses some calls."""
    env = stub_env(tmp_path, GH_REFUSE=refuse, **extra_env)
    log = Path(env["GH_LOG"])
    res = subprocess.run(
        ["bash", str(SCRIPT), "example-owner/example-repo", *args],
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    return res, log.read_text()


def test_refused_secret_scanning_is_a_warning_and_the_rest_still_applies(tmp_path):
    res, log = run_with_stub_gh(tmp_path, "security_and_analysis")
    assert res.returncode == 0, res.stderr
    assert "warning: GitHub refused to turn on Secret scanning" in res.stderr
    assert "warning: GitHub refused to turn on Push protection" in res.stderr
    assert res.stderr.count("warning:") == 2
    calls = log.splitlines()
    refused = max(i for i, call in enumerate(calls) if "security_and_analysis" in call)
    after = calls[refused + 1 :]
    posts = "--method POST repos/example-owner/example-repo/rulesets"
    assert sum(posts in call for call in after) == 2  # both rulesets still applied
    assert res.stdout.rstrip().endswith("Done")


def test_any_other_refused_call_still_stops_the_script(tmp_path):
    res, log = run_with_stub_gh(tmp_path, "allow_squash_merge")
    assert res.returncode != 0
    assert "warning:" not in res.stderr
    assert len(log.splitlines()) == 1  # nothing was sent after the refusal


def test_usage_errors_without_calling_gh():
    assert run().returncode == 1
    assert "Usage:" in run().stderr
    assert run("not-a-slash-repo", "--dry-run").returncode == 1
    missing = run("owner/repo", "--dry-run", "--ruleset", "/no/such/file.json")
    assert missing.returncode == 1
    assert "ruleset file not found" in missing.stderr


def test_a_custom_ruleset_names_itself_in_the_plan(tmp_path):
    custom = tmp_path / "other.json"
    custom.write_text(json.dumps({"name": "custom-ruleset", "rules": []}))
    res = run("owner/repo", "--dry-run", "--ruleset", str(custom))
    assert res.returncode == 0, res.stderr
    assert "Ruleset 'custom-ruleset'" in res.stdout
    assert '"name": "custom-ruleset"' in res.stdout
    assert "version-tags" not in res.stdout  # --ruleset replaces the defaults


def test_release_app_is_let_past_tag_rulesets_only():
    res = run("owner/repo", "--dry-run", "--release-app", "42")
    assert res.returncode == 0, res.stderr
    main_part, tag_part = res.stdout.split("Ruleset 'version-tags'")
    assert '"actor_type": "Integration"' not in main_part
    assert '"actor_id": 42' in tag_part
    assert '"actor_type": "Integration"' in tag_part
    assert run("owner/repo", "--dry-run", "--release-app", "x").returncode == 1


def test_ruleset_lookup_treats_the_name_as_data_not_jq_code(tmp_path):
    evil_name = 'main "break" jq'
    ruleset = tmp_path / "evil.json"
    ruleset.write_text(json.dumps({"name": evil_name, "rules": []}))
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "gh").write_text(RULESET_LOOKUP_STUB)
    (bin_dir / "gh").chmod(0o755)
    log = tmp_path / "gh.log"
    env = {
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "HOME": str(tmp_path),
        "GH_CONFIG_DIR": str(tmp_path / "no-login"),
        "GH_LOG": str(log),
    }
    res = subprocess.run(
        ["bash", str(SCRIPT), "example-owner/example-repo", "--ruleset", str(ruleset)],
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr
    assert (
        "--method PUT repos/example-owner/example-repo/rulesets/77" in log.read_text()
    )
    assert "Ruleset 'main \"break\" jq'" in res.stdout


def test_ruleset_can_be_given_more_than_once(tmp_path):
    paths = []
    for name in ("first", "second"):
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps({"name": name, "rules": []}))
        paths += ["--ruleset", str(path)]
    res = run("owner/repo", "--dry-run", *paths)
    assert res.returncode == 0, res.stderr
    assert "Ruleset 'first'" in res.stdout
    assert "Ruleset 'second'" in res.stdout


# the labels: templates/labels.json, synced last; a label it does not name is kept

STANDARD_LABELS = {
    "feat",
    "fix",
    "docs",
    "ci",
    "deploy",
    "breaking",
    "dependencies",
    "epic",
    "blocked",
    "owner-decision",
    "owner-action",
    "queue",
    "priority:high",
    "priority:medium",
    "priority:low",
}
NO_REFUSAL = "nothing-is-refused"
LABEL_CALLS = "repos/example-owner/example-repo/labels"


def standard_labels() -> list[dict]:
    return json.loads(LABELS.read_text())


def test_the_labels_template_lists_each_standard_label_once():
    labels = standard_labels()
    assert {label["name"] for label in labels} == STANDARD_LABELS
    assert len(labels) == len(STANDARD_LABELS)
    for label in labels:
        assert set(label) == {"name", "color", "description"}
        assert re.fullmatch(r"[0-9a-f]{6}", label["color"]), label
        assert 0 < len(label["description"]) <= 100, label  # GitHub's limit


def release_labels(text: str) -> set[str]:
    """The label names under every ``labels:`` key of a release.yml."""
    names: set[str] = set()
    lines = text.splitlines()
    for i, line in enumerate(lines):
        found = re.match(r"^(\s*)labels:\s*(.*)$", line)
        if not found:
            continue
        indent, rest = len(found.group(1)), found.group(2).split(" #")[0].strip()
        if rest.startswith("["):
            items = rest.strip("[]").split(",")
        else:
            items = []
            for item in lines[i + 1 :]:
                listed = re.match(r"^(\s*)-\s*(.+)$", item)
                if not listed or len(listed.group(1)) < indent:
                    break
                items.append(listed.group(2))
        names |= {item.strip().strip("'\"") for item in items if item.strip()}
    return names - {"*"}


def test_release_labels_parse_both_list_forms():
    text = (
        "a:\n  labels:\n    - feat\n    - 'fix'\n  x: 1\nb:\n  labels: [docs, \"*\"]\n"
    )
    assert release_labels(text) == {"feat", "fix", "docs"}


def test_every_release_yml_label_is_a_standard_label():
    if not RELEASE.exists():
        pytest.skip("templates/release.yml is not here yet")
    names = release_labels(RELEASE.read_text())
    assert names, "templates/release.yml names no label"
    assert names <= {label["name"] for label in standard_labels()}


def test_dry_run_plans_a_create_for_each_standard_label():
    res = run("owner/repo", "--dry-run")
    assert res.returncode == 0, res.stderr
    out = res.stdout
    assert out.count("DRY RUN: gh api --method POST repos/owner/repo/labels") == len(
        STANDARD_LABELS
    )
    for label in standard_labels():
        assert json.dumps(label, separators=(",", ":")) in out
    assert "--method DELETE" not in out
    assert out.rstrip().endswith("Done (dry run: nothing was changed)")


def test_no_labels_leaves_the_labels_alone():
    res = run("owner/repo", "--dry-run", "--no-labels")
    assert res.returncode == 0, res.stderr
    assert "labels" not in res.stdout.lower()


def test_a_custom_labels_file_replaces_the_standard_one(tmp_path):
    custom = tmp_path / "labels.json"
    custom.write_text(
        json.dumps([{"name": "triage", "color": "#ABCDEF", "description": "New"}])
    )
    res = run("owner/repo", "--dry-run", "--labels", str(custom))
    assert res.returncode == 0, res.stderr
    assert res.stdout.count("repos/owner/repo/labels") == 1
    assert '{"name":"triage","color":"abcdef","description":"New"}' in res.stdout
    missing = run("owner/repo", "--dry-run", "--labels", str(tmp_path / "no.json"))
    assert missing.returncode == 1
    assert "labels file not found" in missing.stderr
    custom.write_text(json.dumps({"name": "triage"}))
    assert run("owner/repo", "--dry-run", "--labels", str(custom)).returncode == 1


def label_calls(log: str) -> list[str]:
    return [
        call for call in log.splitlines() if "--method" in call and "/labels" in call
    ]


def test_sync_creates_missing_updates_changed_and_keeps_custom_labels(tmp_path):
    existing = [
        next(label for label in standard_labels() if label["name"] == "feat"),
        {"name": "Priority:High", "color": "FF0000", "description": "old"},
        {"name": "wontfix", "color": "ffffff", "description": "a custom label"},
    ]
    res, log = run_with_stub_gh(tmp_path, NO_REFUSAL, GH_LABELS=json.dumps(existing))
    assert res.returncode == 0, res.stderr
    calls = label_calls(log)
    assert not any("DELETE" in call or "wontfix" in call for call in calls)
    assert "Label 'feat': up to date" in res.stdout
    assert not any('"feat"' in call for call in calls)
    patches = [call for call in calls if "--method PATCH" in call]
    assert len(patches) == 1
    assert f"{LABEL_CALLS}/Priority%3AHigh " in patches[0]
    assert '"new_name":"priority:high","color":"b60205"' in patches[0]
    posts = [call for call in calls if f"--method POST {LABEL_CALLS} " in call]
    assert len(posts) == len(STANDARD_LABELS) - 2


def test_sync_is_idempotent(tmp_path):
    res, log = run_with_stub_gh(
        tmp_path, NO_REFUSAL, GH_LABELS=json.dumps(standard_labels())
    )
    assert res.returncode == 0, res.stderr
    assert label_calls(log) == []
    assert res.stdout.count(": up to date") == len(STANDARD_LABELS)


def test_a_failed_label_list_creates_each_and_updates_what_exists(tmp_path):
    res, log = run_with_stub_gh(tmp_path, '"name":"feat"', GH_LABELS_FAIL="1")
    assert res.returncode == 0, res.stderr
    assert "warning: could not list the labels" in res.stderr
    assert "warning: GitHub refused to create label 'feat'" in res.stderr
    calls = label_calls(log)
    assert len([c for c in calls if "--method POST" in c]) == len(STANDARD_LABELS)
    assert [c for c in calls if "--method PATCH" in c] == [
        (
            f"api --method PATCH {LABEL_CALLS}/feat --input - "
            '{"new_name":"feat","color":"0e8a16",'
            '"description":"Anewfeatureorbehaviour(branchfeat/)"}'
        )
    ]
    assert res.stdout.rstrip().endswith("Done")


# templates/rulesets/main.json: the ticket's four rules; the owner's bypass works
# only through a pull request, so a direct push to main is refused for everyone


def test_the_ruleset_template_has_the_rules_the_ticket_names():
    data = json.loads(RULESET.read_text())
    types = {r["type"] for r in data["rules"]}
    assert types == {
        "required_linear_history",
        "non_fast_forward",
        "pull_request",
        "required_status_checks",
    }
    checks = next(r for r in data["rules"] if r["type"] == "required_status_checks")[
        "parameters"
    ]["required_status_checks"]
    assert {c["context"] for c in checks} == {"result"}
    # No approval count, but a change to a file templates/CODEOWNERS names waits
    # for the code owner: an agent cannot change its own rules and merge alone.
    review = next(r for r in data["rules"] if r["type"] == "pull_request")
    assert review["parameters"]["required_approving_review_count"] == 0
    assert review["parameters"]["require_code_owner_review"] is True
    bypass = data["bypass_actors"]
    assert len(bypass) == 1
    assert bypass[0]["actor_type"] == "User"  # OrganizationAdmin: not a personal repo
    assert bypass[0]["bypass_mode"] == "pull_request"
    assert isinstance(bypass[0]["actor_id"], int)


# templates/rulesets/version-tags.json: only the owner makes, moves or deletes a v* tag


def test_the_tag_ruleset_guards_every_version_tag():
    data = json.loads(TAG_RULESET.read_text())
    assert data["target"] == "tag"
    assert data["enforcement"] == "active"
    assert data["conditions"]["ref_name"]["include"] == ["refs/tags/v*"]
    types = {r["type"] for r in data["rules"]}
    assert types == {"creation", "update", "deletion", "non_fast_forward"}
    bypass = data["bypass_actors"]
    owner = json.loads(RULESET.read_text())["bypass_actors"][0]["actor_id"]
    assert bypass == [
        {"actor_id": owner, "actor_type": "User", "bypass_mode": "always"}
    ]


# templates/pre-commit-config.yaml: every hook pinned to a commit SHA


def test_every_pre_commit_hook_is_pinned_to_a_commit_sha():
    revs = re.findall(r"^\s*rev:\s*(\S+)", PRE_COMMIT.read_text(), re.MULTILINE)
    # pre-commit-hooks, ruff, the code rules, shellcheck, actionlint, gitleaks
    assert len(revs) == 6
    assert all(SHA_RE.match(rev) for rev in revs), revs


def test_pre_commit_config_names_the_tools_it_pins():
    text = PRE_COMMIT.read_text()
    hooks = ("ruff-format", "shellcheck", "actionlint-docker", "gitleaks")
    for hook_id in (*hooks, "code-rules"):
        assert f"id: {hook_id}\n" in text


RULESET_LIST_FAILS_STUB = """#!/bin/sh
# Logs calls; the ruleset list fails (no access), every other call answers [].
body=""
case " $* " in *" --input "*) body="$(cat)" ;; esac
printf '%s %s\\n' "$*" "$(printf '%s' "$body" | tr -d ' \\n')" >> "$GH_LOG"
case "$*" in
  "api repos/example-owner/example-repo/rulesets") exit 1 ;;
esac
echo '[]'
"""


def test_a_ruleset_list_that_fails_still_creates_the_ruleset(tmp_path):
    ruleset = tmp_path / "main.json"
    ruleset.write_text(json.dumps({"name": "main", "rules": []}))
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "gh").write_text(RULESET_LIST_FAILS_STUB)
    (bin_dir / "gh").chmod(0o755)
    log = tmp_path / "gh.log"
    env = {
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "HOME": str(tmp_path),
        "GH_CONFIG_DIR": str(tmp_path / "no-login"),
        "GH_LOG": str(log),
    }
    res = subprocess.run(
        ["bash", str(SCRIPT), "example-owner/example-repo", "--ruleset", str(ruleset)],
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr
    assert "--method POST repos/example-owner/example-repo/rulesets" in log.read_text()


# open pull requests whose head has no run of the required "result" check get
# "Update branch" after the rulesets, so none is left BLOCKED

PULLS = json.dumps(
    [
        {"number": 4, "head": {"sha": "aaa111"}},
        {"number": 7, "head": {"sha": "bbb222"}},
    ]
)
UPDATE = "repos/example-owner/example-repo/pulls/{}/update-branch"


def test_a_pull_request_with_no_result_run_gets_update_branch(tmp_path):
    res, log = run_with_stub_gh(
        tmp_path, NO_REFUSAL, GH_PULLS=PULLS, GH_NO_RESULT="bbb222"
    )
    assert res.returncode == 0, res.stderr
    assert "check-runs?check_name=result" in log
    updates = [call for call in log.splitlines() if "update-branch" in call]
    assert updates == [
        (
            f"api --method PUT {UPDATE.format(7)} --input - "
            '{"expected_head_sha":"bbb222"}'
        )
    ]
    assert "Pull request #7: no 'result' check on its head" in res.stdout
    calls = log.splitlines()
    last_ruleset = max(i for i, call in enumerate(calls) if "/rulesets" in call)
    update_at = next(i for i, call in enumerate(calls) if "update-branch" in call)
    assert update_at > last_ruleset  # after the ruleset that requires it


def test_dry_run_lists_the_pull_requests_it_would_update():
    res, log = run_logged(
        "example-owner/example-repo", "--dry-run", GH_PULLS=PULLS, GH_NO_RESULT="aaa111"
    )
    assert res.returncode == 0, res.stderr
    assert "--method" not in log
    assert f"DRY RUN: gh api --method PUT {UPDATE.format(4)}" in res.stdout
    assert UPDATE.format(7) not in res.stdout


def test_a_failed_pull_request_list_is_a_warning(tmp_path):
    res, log = run_with_stub_gh(tmp_path, NO_REFUSAL, GH_PULLS_FAIL="1")
    assert res.returncode == 0, res.stderr
    assert "warning: could not list the open pull requests" in res.stderr
    assert "update-branch" not in log
    assert res.stdout.rstrip().endswith("Done")


def test_a_refused_update_branch_is_a_warning(tmp_path):
    res, _ = run_with_stub_gh(
        tmp_path, "expected_head_sha", GH_PULLS=PULLS, GH_NO_RESULT="aaa111 bbb222"
    )
    assert res.returncode == 0, res.stderr
    assert res.stderr.count("warning: GitHub refused to update the branch") == 2
    assert res.stdout.rstrip().endswith("Done")


def test_a_ruleset_that_requires_no_check_updates_no_pull_request(tmp_path):
    custom = tmp_path / "other.json"
    custom.write_text(json.dumps({"name": "custom-ruleset", "rules": []}))
    res, log = run_logged(
        "owner/repo", "--dry-run", "--ruleset", str(custom), GH_PULLS=PULLS
    )
    assert res.returncode == 0, res.stderr
    assert "/pulls" not in log
    assert "update-branch" not in res.stdout


# Dependabot security updates: grouped per ecosystem in the template, and a warning
# for a repository whose config would give one pull request per package


def test_the_dependabot_template_groups_security_updates_per_ecosystem():
    text = DEPENDABOT.read_text()
    entries = re.split(r"^  - package-ecosystem:", text, flags=re.MULTILINE)[1:]
    assert len(entries) == 4
    for entry in entries:
        groups = re.findall(r"^      ([a-z-]+): \{(.*)\}", entry, re.MULTILINE)
        security = [name for name, body in groups if "security-updates" in body]
        assert len(security) == 1, entry
        assert re.fullmatch(r"[a-z]+(-[a-z]+)*", security[0])  # GitHub's identifier
        body = dict(groups)[security[0]]
        assert body == 'applies-to: security-updates, patterns: ["*"]'


def test_no_dependabot_config_is_a_warning(tmp_path):
    res, log = run_with_stub_gh(tmp_path, NO_REFUSAL, GH_DEPENDABOT="")
    assert res.returncode == 0, res.stderr
    assert "contents/.github/dependabot.yml" in log
    assert "contents/.github/dependabot.yaml" in log
    assert "has no .github/dependabot.yml" in res.stderr
    assert "templates/dependabot.yml" in res.stderr


def test_a_config_with_no_security_group_is_a_warning(tmp_path):
    config = tmp_path / "dependabot.yml"
    config.write_text(
        "version: 2\nupdates:\n  - package-ecosystem: pip\n    directory: /\n"
        '    groups:\n      python: {patterns: ["*"]}\n'
    )
    res, _ = run_with_stub_gh(tmp_path, NO_REFUSAL, GH_DEPENDABOT=str(config))
    assert res.returncode == 0, res.stderr
    assert "has no security-update group" in res.stderr


def test_the_template_config_gets_no_warning():
    res = run("owner/repo", "--dry-run")
    assert res.returncode == 0, res.stderr
    assert "dependabot" not in res.stderr
