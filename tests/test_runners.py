"""Every reusable workflow runs on a self-hosted runner as well as on GitHub's.

Each takes ``runs-on`` (a label, or a JSON list of labels) and every job reads it.
Every job that checks out first takes back the files a previous job's containers
left in the workspace, from the workspace itself, so that a default
working-directory the checkout creates is never needed before it exists. image.yml
can leave arm64 out. These tests read the files only, with no YAML library.
"""

import re
from pathlib import Path

from test_same_ref import tools_shell
from test_selftest import ci_jobs, reusable
from test_steps import _run_script_bodies

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
TEMPLATE = (ROOT / "templates" / "ci.yml").read_text()
# Unset, or empty, the `||` is ubuntu-latest: the runner the template named before.
CI_RUNNER = "${{ vars.CI_RUNNER || 'ubuntu-latest' }}"
RUNS_ON = (
    "${{ startsWith(inputs.runs-on, '[') && fromJSON(inputs.runs-on) "
    "|| inputs.runs-on }}"
)
RUNS_ON_INPUT = (
    '      runs-on: {type: string, default: "ubuntu-latest", description: "a runner '
    "label, or a JSON list of labels (a self-hosted runner)"
)
OWNERSHIP = "- name: Take ownership of the previous job's files (a self-hosted runner)"
CHECKOUT = "- uses: actions/checkout@"


def text(name: str) -> str:
    return (WORKFLOWS / name).read_text()


def steps_of(lines: list[str]) -> list[str]:
    """A job's steps, each as one string of its lines."""
    steps: list[str] = []
    for line in lines:
        if line.startswith("      - "):
            steps.append(line.strip() + "\n")
        elif steps and line.startswith("        "):
            steps[-1] += line.strip() + "\n"
    return steps


def test_every_template_job_takes_its_runner_from_ci_runner():
    """The template's jobs read CI_RUNNER. Unset, the expression is ubuntu-latest."""
    jobs = ci_jobs(TEMPLATE)
    assert list(jobs) == ["checks", "test", "image", "result"]
    for name in ("checks", "result"):
        runs = [line for line in jobs[name] if line.startswith("    runs-on:")]
        assert runs == [f"    runs-on: {CI_RUNNER}"], name
    for name in ("test", "image"):
        runs = [line for line in jobs[name] if line.startswith("      runs-on:")]
        assert runs == [f"      runs-on: {CI_RUNNER}"], name
    # uncommenting types keeps the same runner
    types = TEMPLATE.split("  # types:\n", 1)[1].split("\n  test:\n", 1)[0]
    assert f"#     runs-on: {CI_RUNNER}\n" in types
    readme = (ROOT / "README.md").read_text().split("\n### CI_RUNNER\n", 1)[1]
    section = readme.split("\n### ", 1)[0]
    assert CI_RUNNER in section
    assert "ubuntu-latest" in section
    assert "own registered runner" in section
    assert "public repository" in section
    assert "fork" in section
    assert "hosted runners" in section
    assert "single label" in section


def test_every_reusable_workflow_takes_runs_on():
    for name in sorted(reusable()):
        assert RUNS_ON_INPUT in text(name), name


def test_every_job_runs_on_the_runner_the_caller_names():
    for name in sorted(reusable()):
        for job, lines in ci_jobs(text(name)).items():
            runs = [line for line in lines if line.startswith("    runs-on:")]
            assert len(runs) == 1, (name, job)
            if (name, job) == ("image.yml", "build"):
                continue  # a runner for each architecture: the next test
            assert runs[0] == f"    runs-on: {RUNS_ON}", (name, job)


def test_image_builds_each_architecture_on_its_runner():
    body = "\n".join(ci_jobs(text("image.yml"))["build"])
    expression = body.split("    runs-on: >-\n", 1)[1].split("\n    timeout", 1)[0]
    folded = " ".join(line.strip() for line in expression.splitlines())
    assert folded == (
        "${{ matrix.arch == 'arm64' && (startsWith(inputs.arm64-runner, '[') && "
        "fromJSON(inputs.arm64-runner) || inputs.arm64-runner) || "
        "(startsWith(inputs.amd64-runner || inputs.runs-on, '[') && "
        "fromJSON(inputs.amd64-runner || inputs.runs-on) || inputs.amd64-runner "
        "|| inputs.runs-on) }}"
    )
    # each line of the folded scalar at one indent, so YAML joins them with spaces
    assert (
        len({len(line) - len(line.lstrip()) for line in expression.splitlines()}) == 1
    )


def test_image_can_leave_arm64_out_and_keeps_its_defaults():
    image = text("image.yml")
    assert '      arm64: {type: boolean, default: true, description: "' in image
    assert '      arm64-runner: {type: string, default: "ubuntu-24.04-arm", ' in image
    assert '      amd64-runner: {type: string, default: "", ' in image  # then runs-on
    assert (
        '        arch: ${{ fromJSON(inputs.arm64 && \'["amd64", "arm64"]\' '
        "|| '[\"amd64\"]') }}\n"
    ) in image
    # the merge job takes whatever digests were built: one, or one per architecture.
    # Job outputs, not artifacts: an artifact fails once the account's storage is full.
    build = "\n".join(ci_jobs(image)["build"])
    assert "      amd64: ${{ steps.digest.outputs.amd64 }}" in build
    assert "      arm64: ${{ steps.digest.outputs.arm64 }}" in build
    merge = "\n".join(ci_jobs(image)["merge"])
    assert "AMD64: ${{ needs.build.outputs.amd64 }}" in merge
    assert "ARM64: ${{ needs.build.outputs.arm64 }}" in merge
    assert "upload-artifact@" not in image
    assert "download-artifact@" not in image


def test_every_job_that_checks_out_takes_ownership_first():
    for name in sorted(reusable()):
        for job, lines in ci_jobs(text(name)).items():
            steps = steps_of(lines)
            checkouts = [i for i, s in enumerate(steps) if s.startswith(CHECKOUT)]
            if not checkouts:
                continue
            owning = [i for i, s in enumerate(steps) if s.startswith(OWNERSHIP)]
            assert owning and owning[0] < checkouts[0], (name, job)
            step = steps[owning[0]]
            assert "if: runner.environment == 'self-hosted'\n" in step, (name, job)
            # never in a folder the checkout creates (a default working-directory)
            assert "working-directory: ${{ github.workspace }}\n" in step, (name, job)


def test_the_action_takes_ownership_from_the_workspace():
    action = (ROOT / "actions" / "take-ownership" / "action.yml").read_text()
    assert "      working-directory: ${{ github.workspace }}\n" in action


def test_the_container_jobs_fetch_the_tools_as_the_check_workflows_do():
    """test-docker and image fetch the tools only for take-ownership, so only on a
    self-hosted runner, from the commit the workflow was called at."""
    for name in ("test-docker", "image"):
        # These two declare no standards-ref, so their fetch step names the
        # workflow commit alone. The rest of the step is the check workflows'.
        shell = tools_shell(name)
        assert 'ref="$WORKFLOW_SHA"' in shell
        assert "STANDARDS_REF" not in shell
        assert "standards-ref" not in shell
        step = text(f"{name}.yml").split(
            "- name: The standards' tools, from the commit this workflow was called at\n",
            1,
        )[1]
        if name == "image":
            assert step.startswith(
                "        if: runner.environment == 'self-hosted' || inputs.scan\n"
            )
        else:
            assert step.startswith("        if: runner.environment == 'self-hosted'\n")


def test_nothing_is_kept_in_the_shared_tmp():
    """/tmp outlives a job on a self-hosted runner and is shared by its runners:
    files go in the job's own temp directory, which the runner empties."""
    for name in sorted(reusable()):
        lines = [
            line
            for line in text(name).splitlines()
            if not line.lstrip().startswith("#")
        ]
        assert not any(re.search(r"(?<![\w}])/tmp/", line) for line in lines), name


def test_artifacts_are_short_lived():
    """Artifacts count against the account's storage: a digest is kept a day."""
    for name in sorted(reusable()):
        for line in text(name).splitlines():
            if "actions/upload-artifact@" in line:
                block = text(name).split(line, 1)[1].split("\n      - ", 1)[0]
                assert "retention-days: 1" in block, name


def test_test_docker_tags_its_image_per_job_and_removes_it():
    test_docker = text("test-docker.yml")
    assert "IMAGE_TAG: ${{ steps.image.outputs.tag }}" in test_docker
    assert "WORKDIR: ${{ inputs.workdir }}" in test_docker
    assert "COMMAND: ${{ inputs.command }}" in test_docker
    assert (
        "tags: ${{ steps.image.outputs.tag }}" in test_docker
    )  # build-push-action, not run:
    assert 'docker image rm "${IMAGE_TAG}"' in test_docker
    for body in _run_script_bodies(test_docker):
        assert "${{ inputs." not in body
        assert "${{ steps." not in body
