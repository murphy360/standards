---
name: triage-dependabot
description: Handle the Dependabot pull requests of a project that follows murphy360/standards, and of the standard itself. Covers the weekly grouped updates, a ruff pin, action pins and image pins, and what each needs before it merges. Use when asked to deal with Dependabot pull requests, dependency updates or a stalled update.
---

# Triage Dependabot pull requests

Dependabot opens one grouped pull request per ecosystem each week (`templates/dependabot.yml`). CI on that pull
request is the test of the new versions. The README, "The rules", says where each version lives. This repository's
`AGENTS.md` lists what each kind needs here.

## For every pull request

1. List them: `gh pr list --author "app/dependabot"`.
2. Close one that a newer pull request supersedes, with a comment that names the newer one.
3. Read the change: which packages, from which version to which. Read the release notes of a major bump.
4. Wait for CI. A red check is fixed in the same pull request, by a commit on its branch, never by a pin back.
5. A green pull request whose required checks pass is merged by squash, or labelled `queue` where the project has a
   merge train. Never `--admin`.

## By kind

- **Grouped pip, npm or docker updates.** Nothing else to change when CI is green. A new version that breaks the
  code: fix the code in the pull request, or split that package out and file a ticket.
- **A project's ruff pin** (`ruff==<version>` in `requirements-dev.txt`). CI lints with the new release, and its
  findings show up on this pull request alone. Fix them here. Dependabot does not move the `ruff-pre-commit` rev,
  so `standards-check` fails and prints the line to set: `rev: <sha>  # v<version>`. Copy it into
  `.pre-commit-config.yaml` and push.
- **Action pins.** Each action stays pinned to a commit SHA, with its version in a comment. Every workflow names the
  same commit. A file Dependabot does not read is set to the same commit by hand.
- **ESLint and Prettier.** The lockfile moves them. Fix new findings in the pull request.

## In murphy360/standards itself

`AGENTS.md` here is the full list. In short:

- **ruff in `pyproject.toml`** is the default for every project that pins none. Set the `ruff-pre-commit` rev in
  `.pre-commit-config.yaml` and `templates/pre-commit-config.yaml` to the commit of the same release; the failing
  test names the command that finds it. Every file here must be clean under it. Run the rehearsal
  (`tools/fleet.py --run-tools`) before merging. A project it fails makes this breaking: it waits for the next major.
- **An image in `tools/images/`.** shellcheck, actionlint and gitleaks each have a hook in both pre-commit configs,
  at the same release. Set the hook's rev to the commit of that release; the test says which. The README row of
  `shell-lint.yml` names the shellcheck version.
- **Actions.** `templates/ci.yml` pins `actions/checkout` too, and Dependabot does not read it. Set it to the same
  commit. The tests fail until every place agrees.
- **The fixtures.** The Python fixture's ruff pin stays newer than the default. The others need nothing more.
