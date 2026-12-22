---
name: cut-release
description: Cut a release of a project that follows murphy360/standards, or of the standard itself, once the owner has said to. Covers the milestone check, the rehearsal, green CI, the GitHub Release with its generated notes, and the steps after it. Use only when the owner asks for a release in this session.
---

# Cut a release

An agent cuts a release only when the owner says so, in this session. A finished milestone is not that instruction.
Without it, stop and say the milestone is ready to release.

The rules are in `docs/versioning.md` and the README, "Versions".

## Before the release

1. **The milestone.** Every ticket in its `RUN ORDER` is closed, or moved to the next milestone or `Backlog` with a
   line in that order. None still carries `owner-decision` or `blocked` (`docs/project-management.md`, "Closing a
   milestone").
2. **The number.** Pick it by what the change does to users (`docs/versioning.md`): a fix is a patch, something new is
   a minor, anything a user must change is a major. A pull request labelled `breaking` since the last release makes
   it a major. A CalVer project takes the next `vYYYY.M.N`.
3. **The version in the code.** Where the project writes its version in a file (this repository: `pyproject.toml`
   `version`), a pull request sets it to the version about to be cut, and merges first.
4. **The rehearsal** (this repository only). Run `python3 tools/fleet.py --run-tools <ref>` at the commit to release,
   in Docker as the README shows. A project it fails makes the change breaking: it waits for the next major.
5. **Green CI.** The commit to release is on the default branch, and its CI passed, `result` included.
6. **Deployer notes.** Collect the `Note:` lines since the last release:
   `git log <last-tag>..HEAD --format=%B | grep '^Note:'`. Put them, and the migration section of a major, in a
   file to go above the generated notes.

## The release

Publish a GitHub Release. It creates the tag, and GitHub writes the notes from the merged pull requests, sorted
into sections by `.github/release.yml` (`templates/release.yml`):

```sh
gh release create vX.Y.Z --target <commit> --generate-notes [--notes-file before-you-deploy.md]
```

- No hand-edited `CHANGELOG.md`.
- Never create, move or reuse a tag by hand. A wrong release is fixed by the next one.
- Where the project has the `release.yml` workflow, as this repository does, it moves the major tag (`vX`) by
  itself: it waits for `result` on the release's commit, then moves `vX` there. A `vX.0.0` creates `vX`. It moves
  nothing for a fix to an older line, and fails with the tag left where it was when CI did not pass. Check that run.

## After the release

1. Close the milestone.
2. This repository: set the `murphy360/standards` rev in `templates/pre-commit-config.yaml` to the released commit,
   with its version in the comment. A commit cannot name itself, so the template follows one step behind. That is
   a pull request of its own.
3. A release that changed the shared text of `templates/AGENTS.md` fails each adopter's next pull request until it
   runs `tools/sync_templates.py`. The adopt-standards skill covers that step.
