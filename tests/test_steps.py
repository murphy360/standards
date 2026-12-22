"""tools/steps: the shell of each check step, in one place.

A reusable workflow and the ``checks`` action run the same script, so neither holds
a copy of its own. Each script is run here as they run it: by ``bash``, in a scratch
repository, with the inputs in the environment. ``docker`` and, where a test says
so, ``python3`` are stand-ins that record what they were asked. No network.

The code rules step's flags are here and in ``test_silencers.py`` and
``test_code_rules_config.py``, and the secret scan is in ``test_secret_scan.py``.
"""

import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
WORKFLOWS = ROOT / ".github" / "workflows"
STEPS = ROOT / "tools" / "steps"
IMAGES = ROOT / "tools" / "images"
CHECKS = (
    "standards-check",
    "python-lint",
    "node-lint",
    "shell-lint",
    "actionlint",
    "secret-scan",
)
# Step scripts the checks action runs alone; no reusable workflow uses them yet.
ACTION_ONLY_STEPS = frozenset({"zizmor.sh", "hadolint.sh"})
TOOLS_STEP = "- name: The standards' tools, from the commit this workflow was called at"
RUN_RE = re.compile(r"^\s+(?:- )?run: (.*)$", re.MULTILINE)
SCRIPT_RUN_RE = re.compile(
    r'(bash|sh|python3) "\$RUNNER_TEMP/standards/tools/([\w./-]+)"( [\w"$ -]+)?'
)
GIT_ENV = {
    "GIT_AUTHOR_NAME": "Standards Tests",
    "GIT_AUTHOR_EMAIL": "tests@example.com",
    "GIT_COMMITTER_NAME": "Standards Tests",
    "GIT_COMMITTER_EMAIL": "tests@example.com",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_SYSTEM": os.devnull,
}
STUB = """#!/bin/sh
# Stands in for a program: records what it was asked, exits as the test says.
printf '%s\\n' "$@" > "$STUB_ARGS"
exit "${STUB_EXIT:-0}"
"""
FLAGS = [
    ("CHECK_PR_TEMPLATE", "--require-pr-template"),
    ("CHECK_PRE_COMMIT_CONFIG", "--require-pre-commit"),
    ("CHECK_TICKET_TEMPLATE", "--require-ticket-template"),
    ("CHECK_TEMPLATES", "--require-current-templates"),
    ("CHECK_AGENT_SETTINGS", "--require-agent-settings"),
    ("CHECK_RUFF_VERSION", "--require-one-ruff-version"),
]


def pinned(name: str) -> str:
    """The image a Dockerfile under tools/images names, by tag and digest."""
    text = (IMAGES / f"Dockerfile.{name}").read_text()
    return re.search(r"^FROM (\S+)$", text, re.MULTILINE).group(1)


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=root,
        env={**os.environ, **GIT_ENV},
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def commit(root: Path, files: dict[str, str], message: str = "a change") -> str:
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path) -> Path:
    """A repository with one commit on main, which serves any commit by its SHA."""
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "uploadpack.allowAnySHA1InWant", "true")
    commit(root, {"README.md": "a project\n"})
    return root


class Stubs:
    """A directory first on the PATH that holds stand-ins, and what they were asked."""

    def __init__(self, tmp_path: Path):
        self.bin = tmp_path / "stub-bin"
        self.bin.mkdir()
        self.asked = tmp_path / "stub-args"

    def add(self, program: str) -> "Stubs":
        (self.bin / program).write_text(STUB)
        (self.bin / program).chmod(0o755)
        return self

    def run(self, argv: list[str], cwd: Path, **env: str):
        full = {
            **os.environ,
            **GIT_ENV,
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "STUB_ARGS": str(self.asked),
            **env,
        }
        return subprocess.run(argv, cwd=cwd, env=full, capture_output=True, text=True)

    def args(self) -> list[str]:
        return self.asked.read_text().splitlines()


@pytest.fixture
def stubs(tmp_path) -> Stubs:
    return Stubs(tmp_path).add("docker")


def step(name: str, *args: str) -> list[str]:
    return ["bash", str(STEPS / name), *args]


# the workflows: no shell of their own left


@pytest.mark.parametrize("name", CHECKS)
def test_a_check_workflow_holds_no_shell_but_the_step_that_fetches_the_tools(name):
    """Every other ``run:`` is one line that runs a file under tools/, and the tests
    run that file. The step that fetches the tools is run by test_same_ref.py."""
    text = (WORKFLOWS / f"{name}.yml").read_text()
    runs = RUN_RE.findall(text)
    assert runs.count("|") == 1, "one block of shell: the step that fetches the tools"
    block = text.split(TOOLS_STEP, 1)[1].split("\n      - ", 1)[0]
    assert "run: |\n" in block
    for run in runs:
        if run in ("|", "npm ci"):
            continue
        hit = SCRIPT_RUN_RE.fullmatch(run)
        assert hit, f"{name}.yml: `run: {run}` is not one script under tools/"
        assert (ROOT / "tools" / hit.group(2)).is_file(), run


def test_every_bash_step_script_uses_pipefail():
    for path in sorted(STEPS.glob("*.sh")):
        if path.name == "take-ownership.sh":
            continue
        head = path.read_text().splitlines()[:20]
        assert "set -euo pipefail" in head, path.name


def test_every_step_script_is_run_by_a_workflow_and_by_bash():
    """No script is left behind when a workflow goes, and none needs its mode bits:
    a workflow and the action name the shell that runs it."""
    workflows = "".join(p.read_text() for p in sorted(WORKFLOWS.glob("*.yml")))
    scripts = sorted(STEPS.glob("*.sh"))
    assert [p.name for p in scripts] == [
        "actionlint.sh",
        "code-rules.sh",
        "cpu-limit.sh",
        "hadolint.sh",
        "secret-scan.sh",
        "shell-lint.sh",
        "standards-check.sh",
        "take-ownership.sh",
        "trivy-image-scan.sh",
        "zizmor.sh",
    ]
    for path in scripts:
        if path.name in ACTION_ONLY_STEPS:
            continue
        shell = "sh" if path.name == "take-ownership.sh" else "bash"
        assert f'{shell} "$RUNNER_TEMP/standards/tools/steps/{path.name}"' in workflows
        first = path.read_text().splitlines()[0]
        assert first == ("#!/bin/sh" if shell == "sh" else "#!/usr/bin/env bash")


# take-ownership.sh


def test_take_ownership_gives_the_workspace_to_the_user_of_the_job(tmp_path, stubs):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    res = stubs.run(
        ["sh", str(STEPS / "take-ownership.sh")],
        tmp_path,
        GITHUB_WORKSPACE=str(workspace),
    )
    assert res.returncode == 0, res.stderr
    owner = f"{os.getuid()}:{os.getgid()}"
    assert stubs.args() == [
        "run",
        "--rm",
        "-v",
        f"{workspace}:/w",
        pinned("alpine"),
        "chown",
        "-R",
        owner,
        "/w",
    ]
    assert "alpine image: " in res.stderr  # image-ref.sh says which, for the log


def test_take_ownership_fails_when_docker_does(tmp_path, stubs):
    res = stubs.run(
        ["sh", str(STEPS / "take-ownership.sh")],
        tmp_path,
        GITHUB_WORKSPACE=str(tmp_path),
        STUB_EXIT="125",
    )
    assert res.returncode == 125


# shell-lint.sh and actionlint.sh


def test_shell_lint_gives_shellcheck_every_tracked_script(repo, stubs):
    commit(repo, {"run.sh": "echo hi\n", "deploy/up.sh": "echo up\n", "a.py": ""})
    (repo / "scratch.sh").write_text("echo not tracked\n")
    res = stubs.run(step("shell-lint.sh"), repo)
    assert res.returncode == 0, res.stderr
    args = stubs.args()
    assert args[:8] == [
        "run",
        "--rm",
        "--network",
        "none",
        "-v",
        f"{repo}:/mnt:ro",
        "-w",
        "/mnt",
    ]
    assert args[8] == pinned("shellcheck")
    assert sorted(args[9:]) == ["deploy/up.sh", "run.sh"]


def test_shell_lint_takes_another_release_by_its_tag(repo, stubs):
    commit(repo, {"run.sh": "echo hi\n"})
    assert stubs.run(step("shell-lint.sh", "v0.9.0"), repo).returncode == 0
    assert "koalaman/shellcheck:v0.9.0" in stubs.args()
    assert stubs.run(step("shell-lint.sh", ""), repo).returncode == 0  # the input
    assert pinned("shellcheck") in stubs.args()  # left empty: the pin


def test_shell_lint_passes_without_a_script_and_fails_with_a_finding(repo, stubs):
    res = stubs.run(step("shell-lint.sh"), repo, STUB_EXIT="1")
    assert res.returncode == 0  # no tracked *.sh: shellcheck is not run at all
    assert not stubs.asked.exists()
    commit(repo, {"run.sh": "echo $1\n"})
    res = stubs.run(step("shell-lint.sh"), repo, STUB_EXIT="1")
    assert res.returncode != 0  # xargs reports that the command failed


def test_shell_lint_fails_when_git_ls_files_fails(repo, stubs):
    import shutil

    shutil.rmtree(repo / ".git")
    res = stubs.run(step("shell-lint.sh"), repo)
    assert res.returncode != 0


def test_actionlint_runs_its_image_on_the_checkout(repo, stubs):
    res = stubs.run(step("actionlint.sh"), repo)
    assert res.returncode == 0, res.stderr
    assert stubs.args() == [
        "run",
        "--rm",
        "--network",
        "none",
        "-v",
        f"{repo}:/repo:ro",
        "-w",
        "/repo",
        pinned("actionlint"),
        "-color",
    ]
    assert stubs.run(step("actionlint.sh", "1.7.7"), repo).returncode == 0
    assert "rhysd/actionlint:1.7.7" in stubs.args()
    assert stubs.run(step("actionlint.sh"), repo, STUB_EXIT="1").returncode == 1


def test_zizmor_runs_offline_on_workflows_and_actions(repo, stubs):
    (repo / ".github" / "workflows").mkdir(parents=True)
    commit(
        repo,
        {".github/workflows/ci.yml": "on: push\n", "actions/x/action.yml": "runs:\n"},
    )
    res = stubs.run(step("zizmor.sh"), repo)
    assert res.returncode == 0, res.stderr
    assert stubs.args() == [
        "run",
        "--rm",
        "--network",
        "none",
        "-v",
        f"{repo}:/repo:ro",
        "-w",
        "/repo",
        "-e",
        "ZIZMOR_OFFLINE=1",
        pinned("zizmor"),
        "--offline",
        ".github/workflows",
        "actions",
    ]
    assert stubs.run(step("zizmor.sh"), repo, STUB_EXIT="1").returncode == 1


def test_zizmor_passes_without_workflows_or_actions(repo, stubs):
    assert stubs.run(step("zizmor.sh"), repo).returncode == 0
    assert not stubs.asked.exists()


def test_hadolint_runs_on_tracked_dockerfiles(repo, stubs):
    commit(repo, {"Dockerfile": "FROM alpine:3\n", "notes.txt": "not a dockerfile\n"})
    (repo / "Dockerfile.scratch").write_text("FROM scratch\n")
    res = stubs.run(step("hadolint.sh"), repo)
    assert res.returncode == 0, res.stderr
    assert stubs.args() == [
        "run",
        "--rm",
        "--network",
        "none",
        "-v",
        f"{repo}:/repo:ro",
        "-w",
        "/repo",
        pinned("hadolint"),
        "Dockerfile",
    ]
    assert stubs.run(step("hadolint.sh"), repo, STUB_EXIT="1").returncode == 1


def test_hadolint_passes_without_a_dockerfile(repo, stubs):
    assert stubs.run(step("hadolint.sh"), repo).returncode == 0
    assert not stubs.asked.exists()


def test_trivy_image_scan_asks_trivy_with_the_inputs(tmp_path, stubs):
    res = stubs.run(
        ["bash", str(STEPS / "trivy-image-scan.sh")],
        tmp_path,
        TRIVY_IMAGE_REF="ghcr.io/org/svc@sha256:abc",
        TRIVY_SEVERITY="CRITICAL",
        TRIVY_IGNORE_UNFIXED="false",
    )
    assert res.returncode == 0, res.stderr
    assert stubs.args() == [
        "run",
        "--rm",
        "-v",
        "/var/run/docker.sock:/var/run/docker.sock",
        pinned("trivy"),
        "image",
        "--severity",
        "CRITICAL",
        "--exit-code",
        "1",
        "--skip-version-check",
        "ghcr.io/org/svc@sha256:abc",
    ]


# cpu-limit.sh


def _cpu_limit(tmp_path: Path, cpus: str):
    output = tmp_path / "github-output"
    output.write_text("")
    res = subprocess.run(
        ["bash", str(STEPS / "cpu-limit.sh")],
        cwd=tmp_path,
        env={**os.environ, "CPUS": cpus, "GITHUB_OUTPUT": str(output)},
        capture_output=True,
        text=True,
    )
    return res, output.read_text()


@pytest.mark.parametrize(
    ("cpus", "quota"), [("2", "200000"), ("1.5", "150000"), ("0.01", "1000")]
)
def test_cpu_limit_gives_the_builder_the_cfs_pair(tmp_path, cpus, quota):
    """The docker-container driver takes cpu-period and cpu-quota, not cpus."""
    res, output = _cpu_limit(tmp_path, cpus)
    assert res.returncode == 0, res.stdout + res.stderr
    assert output == (
        "driver-opts<<CPU_LIMIT_EOF\n"
        "cpu-period=100000\n"
        f"cpu-quota={quota}\n"
        "CPU_LIMIT_EOF\n"
    )


def test_cpu_limit_unset_sets_no_driver_option(tmp_path):
    res, output = _cpu_limit(tmp_path, "")
    assert res.returncode == 0, res.stderr
    assert output == "driver-opts=\n"


@pytest.mark.parametrize("cpus", ["two", "-1", "2,5", "0", "0.001", "1 "])
def test_cpu_limit_refuses_what_is_not_a_number_of_cpus(tmp_path, cpus):
    res, output = _cpu_limit(tmp_path, cpus)
    assert res.returncode == 1
    assert "::error::cpus must be" in res.stdout
    assert output == ""


# standards-check.sh


@pytest.mark.parametrize(("variable", "flag"), FLAGS)
def test_standards_check_turns_each_input_set_false_into_its_no_flag(
    repo, stubs, variable, flag
):
    """v3: every check is on; `false` turns one off."""
    stubs.add("python3")
    res = stubs.run(step("standards-check.sh"), repo, **{variable: "false"})
    assert res.returncode == 0, res.stderr
    tool, *flags = stubs.args()
    assert Path(tool).resolve() == ROOT / "tools" / "check_standards.py"
    assert flags == [flag.replace("--", "--no-", 1)]


def test_standards_check_leaves_a_check_on_unless_its_input_reads_false(repo, stubs):
    stubs.add("python3")
    on = {variable: "true" for variable, _ in FLAGS}
    on["CHECK_TEMPLATES"] = "yes"  # not `false`: on
    on["CHECK_RUFF_VERSION"] = ""  # not passed: on
    assert stubs.run(step("standards-check.sh"), repo, **on).returncode == 0
    assert len(stubs.args()) == 1  # the tool, and no flag
    off = {variable: "false" for variable, _ in FLAGS}
    assert stubs.run(step("standards-check.sh"), repo, **off).returncode == 0
    assert stubs.args()[1:] == [flag.replace("--", "--no-", 1) for _, flag in FLAGS]
    failed = stubs.run(step("standards-check.sh"), repo, STUB_EXIT="1")
    assert failed.returncode == 1  # the tool's exit code is the step's


# code-rules.sh: the inputs, as flags of code_rules.py, and nothing else


LINT_INPUTS = ("FORMAT_CHECK", "NO_INLINE_CONFIG", "SILENCERS", "PATHS")


def test_code_rules_needs_a_language_it_knows(repo, stubs):
    for args in ([], ["ruby"]):
        res = stubs.run(step("code-rules.sh", *args), repo)
        assert res.returncode == 2 and "usage: code-rules.sh python|node" in res.stderr


@pytest.mark.parametrize(
    ("language", "given", "flags"),
    [
        ("python", {}, ["--no-format"]),
        (
            "python",
            {"FORMAT_CHECK": "true", "SILENCERS": "false", "PATHS": " src  tools "},
            ["--no-silencers", "--paths", "src", "tools"],
        ),
        ("python", {"NO_INLINE_CONFIG": "false"}, ["--no-format"]),  # node's
        ("node", {"SILENCERS": "true"}, ["--eslint", "--no-format"]),
        (
            "node",
            {"FORMAT_CHECK": "true", "NO_INLINE_CONFIG": "false"},
            ["--eslint", "--no-format", "--prettier", "--inline-config"],
        ),
    ],
)
def test_code_rules_turns_the_inputs_into_flags(repo, stubs, language, given, flags):
    """Every file in PATHS, always: no mode and no base to find."""
    stubs.add("python3")
    env = {name: "" for name in LINT_INPUTS} | given
    res = stubs.run(step("code-rules.sh", language), repo, **env)
    assert res.returncode == 0, res.stdout + res.stderr
    tool, *args = stubs.args()
    assert Path(tool).resolve() == ROOT / "tools" / "code_rules.py"
    assert args == flags
    assert stubs.run(step("code-rules.sh", language), repo, STUB_EXIT="1").returncode


# workflow hardening: env-pass expressions, persist-credentials false


FORBIDDEN_IN_RUN = re.compile(r"\$\{\{\s*(?:inputs\.|steps\.|toJSON\s*\(\s*needs\s*\))")
TEMPLATE_CI = ROOT / "templates" / "ci.yml"
CHECKOUT = "- uses: actions/checkout@"


def _run_script_bodies(text: str) -> list[str]:
    """Each ``run:`` script body in a workflow file (single line or ``|`` block)."""
    bodies: list[str] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        match = re.match(r"^(\s+)run: (.*)$", lines[i])
        if not match:
            i += 1
            continue
        indent = len(match.group(1))
        rest = match.group(2)
        if rest == "|":
            i += 1
            body: list[str] = []
            while i < len(lines):
                line = lines[i]
                if line.strip() and len(line) - len(line.lstrip()) <= indent:
                    break
                body.append(line)
                i += 1
            bodies.append("\n".join(body))
            continue
        if rest == ">":
            i += 1
            body = []
            while i < len(lines):
                line = lines[i]
                if line.strip() and len(line) - len(line.lstrip()) <= indent:
                    break
                body.append(line)
                i += 1
            bodies.append("\n".join(body))
            continue
        bodies.append(rest)
        i += 1
    return bodies


def _checkout_step_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if CHECKOUT in line and not line.lstrip().startswith("#"):
            blocks.append("\n".join(lines[i : i + 8]))
    return blocks


@pytest.mark.parametrize(
    "path",
    sorted(WORKFLOWS.glob("*.yml")) + [TEMPLATE_CI],
    ids=lambda p: p.name if p.parent.name == "workflows" else "templates/ci.yml",
)
def test_workflows_pass_github_expressions_through_env_not_run(path):
    for body in _run_script_bodies(path.read_text()):
        assert not FORBIDDEN_IN_RUN.search(body), (
            f"{path}: interpolate inputs, steps, or toJSON(needs) only through env, not in run"
        )


def test_every_checkout_turns_off_persisted_credentials():
    paths = sorted(WORKFLOWS.glob("*.yml")) + [TEMPLATE_CI]
    for path in paths:
        blocks = _checkout_step_blocks(path.read_text())
        assert blocks, f"{path} has no checkout step to check"
        for block in blocks:
            assert "persist-credentials: false" in block, path
