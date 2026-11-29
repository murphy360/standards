"""Every workflow that builds with docker/build-push-action keeps its build record short.

The action uploads a build record of every build as an artifact (``*.dockerbuild``),
which counts against the account's Actions storage and stays for the repository's
retention setting, 90 days by default. Each such workflow takes
``build-record-retention-days`` (default 2) and hands it to the action through
``DOCKER_BUILD_RECORD_RETENTION_DAYS`` for the whole workflow. These tests read the
files only, with no YAML library.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
BUILDS = "uses: docker/build-push-action@"
INPUT = "      build-record-retention-days: {type: number, default: 2, "
ENV = (
    "\nenv:\n"
    "  DOCKER_BUILD_RECORD_RETENTION_DAYS: ${{ inputs.build-record-retention-days }}\n"
)


def builders() -> list[str]:
    return sorted(p.name for p in WORKFLOWS.glob("*.yml") if BUILDS in p.read_text())


def test_the_docker_workflows_are_found():
    assert {"test-docker.yml", "image.yml"} <= set(builders())


def test_every_build_keeps_its_record_two_days_by_default():
    for name in builders():
        text = (WORKFLOWS / name).read_text()
        assert "workflow_call:" in text, (
            f"{name}: build-push-action outside a reusable workflow"
        )
        assert INPUT in text, name
        assert ENV in text, name
        assert text.index(ENV) < text.index("\njobs:\n"), (
            f"{name}: env is the workflow's"
        )
