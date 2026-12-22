"""The supply chain of images and dependencies: image.yml's labels, cache and
attestations, and Dependabot's cooldown. These tests read the files only, with no
YAML library.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"

DEPENDABOT = [
    ROOT / ".github" / "dependabot.yml",
    ROOT / "templates" / "dependabot.yml",
]


def image() -> str:
    return (WORKFLOWS / "image.yml").read_text()


def build_job() -> str:
    return image().split("\n  build:\n", 1)[1].split("\n  merge:\n", 1)[0]


def build_step() -> str:
    step = build_job().split("      - id: build\n", 1)[1]
    return step.split("\n      - ", 1)[0]


def test_sbom_and_provenance_are_opt_in():
    """Off by default in v3, so no caller's permissions or images change."""
    inputs = image().split("    inputs:\n", 1)[1].split("\n    outputs:", 1)[0]
    assert "      sbom: {type: boolean, default: false," in inputs
    assert "      provenance: {type: boolean, default: false," in inputs
    step = build_step()
    # on a pushed image only; '' leaves docker/build-push-action's own default
    assert "sbom: ${{ inputs.push && inputs.sbom && 'true' || '' }}" in step
    assert (
        "provenance: ${{ inputs.push && inputs.provenance && 'mode=max' || '' }}"
        in step
    )


def test_image_yml_asks_for_no_new_permission():
    """A permission the workflow asks for, every caller must grant."""
    head = image().split("\njobs:\n", 1)[0]
    block = head.split("\npermissions:\n", 1)[1].split("\n# ", 1)[0]
    assert block.splitlines() == ["  contents: read", "  packages: write"]
    assert "id-token" not in block and "attestations" not in block


def test_each_built_image_carries_the_oci_labels():
    job = build_job()
    meta = job.split("      - id: meta\n", 1)[1].split("\n      - ", 1)[0]
    assert "uses: docker/metadata-action@" in meta
    assert job.index("      - id: meta\n") < job.index("      - id: build\n")
    assert "labels: ${{ steps.meta.outputs.labels }}" in build_step()
    # the version label is the version the merge job tags
    merge = image().split("\n  merge:\n", 1)[1]
    tags = re.compile(r"          tags: \|\n((?:            .*\n)+)")
    assert tags.search(meta + "\n").group(1) == tags.search(merge).group(1)


def test_a_pull_request_reads_the_cache_and_never_writes_it():
    step = build_step()
    assert "cache-from: type=gha,scope=${{ inputs.image }}-${{ matrix.arch }}" in step
    line = re.search(r"^ +cache-to: (.*)$", step, re.MULTILINE).group(1)
    assert line.startswith("${{ inputs.push && github.event_name != 'pull_request' &&")
    assert line.endswith("|| '' }}")
    assert "type=gha,mode=max" in line


@pytest.mark.parametrize("path", DEPENDABOT, ids=lambda p: str(p.relative_to(ROOT)))
def test_every_dependabot_entry_waits_seven_days(path):
    """cooldown delays version updates only; security updates come at once."""
    text = path.read_text()
    entries = text.split("  - package-ecosystem:")[1:]
    assert entries
    for entry in entries:
        assert "\n    cooldown: {default-days: 7}\n" in entry, entry.splitlines()[0]
    assert "Security updates do not wait" in text
