---
name: adopt-standards
description: Bring a repository onto murphy360/standards, or move it to a newer version of the standard. Covers the copied templates, the sync tool, the repository settings, and narrowing paths or include for a project with lint or type debt. Use when asked to adopt, apply or upgrade the standard in a repository, or when standards-check says the templates fell behind.
---

# Adopt or upgrade the standard

The full steps are in the README, "Adopting it in a project" and "Staying current". This is the path through them.
Work as in the implement-ticket skill: a scratch worktree, one pull request.

## Get the standard

Clone it at the version the project will call:
`git clone --depth 1 --branch v3 https://github.com/murphy360/standards /tmp/standards`.

## A new project

A new Python project starts from the template repository: `gh repo create <name> --template
murphy360/template-python`. It already holds the steps below.

## An existing project

1. Copy what it lacks: `python3 /tmp/standards/tools/sync_templates.py <checkout> --all`. It keeps every existing
   file unless `--overwrite` is given.
2. Copy `templates/ci.yml` to `.github/workflows/ci.yml` and keep the jobs that apply. Keep the job named `result`.
3. Fill in the title and "This project" of `AGENTS.md`. Leave the text between the two `standards:shared` markers.
4. Until a template is in, turn its check off on the `checks` step (`check-pr-template: false`, and so on).
5. Pin every other action to a commit SHA, with its version in a comment.
6. Pin ruff in `requirements-dev.txt`, and set the `ruff-pre-commit` rev to the commit of the same release.
7. Run `pre-commit run --all-files` to see what is left. Fix what `ruff check --fix` fixes, then the rest by hand.
8. Debt that is left: narrow `paths` on the `checks` step, and the same `--paths` on the `code-rules` hook, to the
   directories that are clean. Write the reason beside it. For the type check, narrow `include` in the pyright config
   or `tsconfig.json`. There is no baseline and no changed-files mode. Widen both as the debt is paid.
9. With `format-check: true`, reformat everything in one `ruff format` pull request that changes nothing else.
10. Apply the settings: `tools/repo-settings.sh <owner>/<repo> --dry-run`, read what it would send, then run it
    without `--dry-run`. It needs admin rights on the repository. It sets squash merge only, the rulesets and the
    standard labels.

A JavaScript or TypeScript project uses `node-lint` and the `code-rules-node` hook (README, "Adopting it in a
project").

## Upgrade a project

1. Run the sync tool with `--check` first: `python3 /tmp/standards/tools/sync_templates.py <checkout> --check`.
2. Run it without `--check`. It rewrites only the text between the markers.
3. A file with no markers: move the project's own text under `## This project`, then run with
   `--shared-until "## This project"`.
4. Instructions still in `CLAUDE.md` alone: `--to-agents-md` moves them to `AGENTS.md`. It never merges two files
   that differ; it says what to do by hand.
5. Moving to a new major: follow that major's migration section in the README ("From v2 to v3") first.
6. Bump the `@vX` pins in the workflows, then run `pre-commit run --all-files` and push.

## Check it

- `standards-check` (in the `checks` job) passes, with no check turned off that the project can now keep.
- `python3 /tmp/standards/tools/fleet.py --repo <name>` shows the row as an adopter at the current major.
