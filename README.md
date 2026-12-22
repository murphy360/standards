# murphy360/standards

The one standard every murphy360 project follows, so that no project rebuilds the same tooling. A project depends on
it by calling its actions and workflows at a pinned version tag (`@v3`), copying its templates, and keeping its
rules.

## What is here

| Path | What it is |
|---|---|
| `actions/checks` | the quick checks as one step of a project's own job: `standards-check`, the lint (`python-lint` or `node-lint`), `shell-lint`, `actionlint` and `secret-scan`, each the check the reusable workflow of that name runs, with the same inputs, and `layering`, `reuse` and `glossary`, which are the action's alone; `zizmor` and `hadolint` are opt-in, off the default list until v4; `checks` names which run; every one runs, also after one failed, and the step fails at the end ("One job runs the quick checks", below) |
| `actions/take-ownership` | the first step of a project's own job, before the checkout: on a self-hosted runner it takes back the files a previous job's containers left in the workspace; on a GitHub-hosted runner it does nothing |
| `.github/workflows/standards-check.yml` | Fails a project that lacks a `.github/dependabot.yml` covering its ecosystems, pins an action to anything but a commit SHA, or has no instruction file (`AGENTS.md`, or a `CLAUDE.md` alone); six more checks run by default, each with a `check-*` input that turns it off: the pull request template, the pre-commit config, the ticket template, the agent settings, one ruff version, and `check-templates`, which fails a project whose copy of the shared text of `AGENTS.md` fell behind the template, whose `CLAUDE.md` does not import the `AGENTS.md` beside it, or whose CI has no job named `result` |
| `.github/workflows/python-lint.yml` | ruff with the project's config plus the standard's rules, no `# noqa`, every silencer with its reason, and the file-size limit (`tools/code_rules.py`), on every file; `format-check: true` adds `ruff format --check`; `paths` limits it to some directories; it lints with the ruff the project pins (`project-ruff: false` takes the standard's default) |
| `.github/workflows/node-lint.yml` | ESLint with the project's config plus the standard complexity limits, no `eslint-disable` comment, every silencer with its reason, and the file-size limit (`tools/code_rules.py --eslint`), on every file; `format-check: true` adds `prettier --check` on every file; `paths` limits it to some directories. Added in v2.2.0 |
| `.github/workflows/type-check.yml` | pyright, pinned (the default in `tools/pyright/package.json` and its lockfile, which Dependabot updates; installed with no install scripts), on a Python project (`basic` mode unless the project's pyright config sets one), or the project's own `tsc --noEmit` on a TypeScript one (`language: typescript`); `install-command` installs what the code imports, so that pyright sees it; each finding is printed with its line, rule and fix (`tools/type_check.py`). No baseline: a project with debt narrows `include` in its own config |
| `.github/workflows/shell-lint.yml` | shellcheck on every tracked `*.sh`, pinned by digest (v0.12.0, the version the pre-commit template pins) |
| `.github/workflows/actionlint.yml` | actionlint on the project's workflows, pinned by digest |
| `.github/workflows/secret-scan.yml` | gitleaks, pinned by digest, on the commits of a pull request or a push; `full-history: true` scans every commit. A finding names the file, the line and the rule, never the secret |
| `.github/workflows/test-docker.yml` | builds the project's image and runs its tests inside it; `cpus` limits the test container and its builder |
| `.github/workflows/image.yml` | multi-arch image (amd64 and arm64 on native runners, or amd64 alone with `arm64: false`) pushed to ghcr.io as one manifest list; `scan: true` runs trivy on each architecture's build before push (or on a PR build), with `scan-severity` and `scan-ignore-unfixed`; every image carries the OCI labels (`org.opencontainers.image.source`, `revision`, `version`), so GHCR links it to its repository; only a push from a branch writes the build cache, so a pull request never evicts main's; `sbom: true` and `provenance: true` (off by default) attach an SBOM and SLSA provenance (`mode=max`) to each pushed image; `cpus` limits each build's builder |
| `tools/code_rules.py` | the code rules: every file is clean, on every run; each finding printed with its line, rule and fix; every skip, xfail, type ignore and the like carries its reason, and is counted (`--no-silencers` leaves that out); `--eslint` adds the project's ESLint and `--prettier` adds `prettier --check`. CI runs it, and a project runs it as a pre-commit hook |
| `tools/run_checks.py` | what `actions/checks` runs: each check the step names, whatever the one before it did, then a line per check and the highest exit code; on GitHub a log group per check, an error annotation per failed check and a table in the job summary |
| `tools/steps/` | the shell of each check step, one script each (`standards-check.sh`, `code-rules.sh`, `shell-lint.sh`, `actionlint.sh`, `zizmor.sh`, `hadolint.sh`, `secret-scan.sh`, `trivy-image-scan.sh`, `take-ownership.sh`, `cpu-limit.sh`): the reusable workflow and the action run the same file where both exist, and the tests run that file |
| `tools/layering.py` | the `layering` check: the project's layering contracts, in import-linter's `.importlinter` shape, checked with Python's own `ast`; a broken contract fails, every allowed import names its ticket, and one that no longer happens fails; no `.importlinter`, nothing to check ("Layering contracts and the reuse report", below) |
| `tools/reuse_report.py` | the `reuse` check: names defined in more than one file and blocks of eight lines or more written twice; on a pull request the job summary says what the change added; it never fails |
| `tools/glossary.py` | the `glossary` check: `docs/GLOSSARY.md` is what `docs/terms.yaml` gives, and no name is defined twice; `--write` makes the page; `--undefined` lists the bold terms of the docs that no term defines (a report; `--strict` fails on them); no terms file, nothing to check ("The glossary", below) |
| `tools/yaml_subset.py` | the strict subset of YAML that `glossary.py` reads `docs/terms.yaml` with, in the standard library: block mappings and sequences, plain, quoted and block scalars, one-line `[lists]` and comments; anything else is an error that names its line |
| `tools/type_check.py` | the type check `type-check` runs: pyright, or the project's `tsc --noEmit` with `--language typescript`; it reads the checker's output and prints each finding the way `code_rules.py` does |
| `.pre-commit-hooks.yaml` | the code rules as pre-commit hooks: `code-rules` is what `python-lint` runs and `code-rules-node` is what `node-lint` runs; `layering` is what the `layering` check runs, and `glossary` writes the page the `glossary` check checks. pre-commit installs this repository (`pyproject.toml`: the modules under `tools/` and the pinned ruff) into the hook's own environment, so a project installs nothing |
| `tools/check_standards.py` | the checks `standards-check` runs; six of them have a flag that turns one off (`--no-require-pr-template`, `--no-require-pre-commit`, `--no-require-ticket-template`, `--no-require-current-templates`, `--no-require-agent-settings`, `--no-require-one-ruff-version`) |
| `tools/ruff_version.py` | which ruff a project is linted with: the `ruff-version` input, the project's own pin, or the standard's default, which is written once, in `pyproject.toml` (also with `project-ruff: false`). The lint workflows install ruff with it and `code_rules.py` imports it, so CI and the hook choose the same way |
| `tools/images/`, `tools/image-ref.sh` | the images the workflows run (shellcheck, actionlint, gitleaks, zizmor, hadolint, trivy and alpine), each by tag and digest in a Dockerfile of its own, where Dependabot updates them; the script reads one for a workflow |
| `tools/sync_templates.py` | brings a project's copy of the templates up to date: rewrites the shared text of its `AGENTS.md` (or `CLAUDE.md`) from the template and touches nothing else; `--check` changes nothing and exits 1 if something would change; `--to-agents-md` moves a project's instructions from `CLAUDE.md` to `AGENTS.md`; `--all` also copies the templates the project lacks, the agent settings and `CODEOWNERS` included ("Staying current", below) |
| `tools/install_skills.py` | installs the skills under `skills/` once per machine, into each agent tool's user-level skills directory, as links to this checkout (`--copy` for copies); `--dry-run` and `--check` change nothing, `--uninstall` removes only what this checkout made, and a skill it did not make is never replaced without `--force` ("Installing the skills on a machine", below) |
| `tools/agent_app.py` | gives each agent its own GitHub identity (a GitHub App): the link that creates it, a one-hour token (`--repo` limits it to one repository), the commit author lines |
| `tools/repo-settings.sh` | applies a repository's settings and its branch ruleset (below), turns on GitHub's secret scanning and push protection where GitHub offers them, and syncs the standard labels (`templates/labels.json`): it creates a missing one and updates a changed one, and never deletes a label; `--labels <path>` syncs another file, `--no-labels` skips them. After the rulesets it runs "Update branch" on each open pull request whose head has no run of a required check (`result`), so none is left BLOCKED. It warns when the repository has no `.github/dependabot.yml`, or one with no security-update group. `--dry-run` prints what it would send and changes nothing: it reads the open pull requests to list the ones it would update |
| `tools/fleet.py` | the fleet report: one row per repository, with the version of the standard it follows and what it lacks; `--run-tools <ref>` is the rehearsal before a release ("The fleet report", below) |
| `templates/ci.yml` | a project's CI: one `checks` job for the quick checks, the test and image workflows, one run per ref, a fixed-name `result` job to require |
| `templates/eslint.config.mjs` | the ESLint config a TypeScript project starts from |
| `templates/dependabot.yml` | Dependabot for actions, pip, docker and npm, weekly and grouped; security updates are grouped too (`applies-to: security-updates`), one pull request per ecosystem, not one per package |
| `templates/release.yml` | the sections of GitHub's generated release notes, by pull request label (`breaking`, `feat`, `fix`, `deploy`, `docs`, `ci`, `dependencies`), copied to `.github/release.yml`; this repository keeps the same file ("Versions", below) |
| `templates/AGENTS.md` | the one instruction file, which every agent tool reads: how work arrives, worktrees, Docker tests, the definition of done; the shared text sits between two marker comments, so a tool can compare and rewrite it |
| `templates/CLAUDE.md` | Claude Code's import of that file, `@AGENTS.md`, and nothing else ("Which tools read `AGENTS.md`", below) |
| `templates/pull_request_template.md` | the pull request body from "Definition of done" |
| `templates/ISSUE_TEMPLATE/ticket.md` | the ticket, an implementer's whole brief: the problem or the owner's direction, what to build, the acceptance checklist, "For the implementer", what is out of scope, the decisions the owner reserves |
| `templates/ISSUE_TEMPLATE/config.yml` | keeps the blank issue beside the ticket template, for a quick note |
| `templates/pre-commit-config.yaml` | the code rules (the `code-rules` hook, which runs ruff with the standard's rules), ruff format, shellcheck, actionlint and gitleaks, each pinned at the version CI uses, so a finding is caught before the push and a secret before the commit |
| `templates/claude/settings.json` | what a Claude Code session refuses, copied to `.claude/settings.json`: deny rules for the simple forms of the never-rules, and a `PreToolUse` hook that runs the guard before every shell command. Nothing else: no model, no allow list |
| `templates/claude/guard.py` | the guard, copied to `.claude/guard.py`: it refuses `git stash`, a push to the default branch, a reset onto another commit, an admin merge, `--no-verify` and a forced push, says what to do instead, and runs `pre-commit run --all-files` before a push |
| `templates/rulesets/main.json` | the branch ruleset `tools/repo-settings.sh` applies: pull request required, linear history, no force push, the `result` job required, the code owner's review where `CODEOWNERS` names one; the owner can merge a pull request past a failed check, and nobody can push to main directly |
| `templates/CODEOWNERS` | copied to `.github/CODEOWNERS`: the owner is the code owner of `.github/`, `.claude/` and `.pre-commit-config.yaml`, so with the branch ruleset a change to them waits for the owner's approval |
| `templates/labels.json` | the standard labels, each with its name, color and description: the change kinds (`feat`, `fix`, `docs`, `ci`, `deploy`, `breaking`, `dependencies`), the workflow states (`epic`, `blocked`, `owner-decision`, `owner-action`, `queue`) and three priorities; `tools/repo-settings.sh` applies them |
| `docs/project-management.md` | tickets, epics, labels, the `owner-decision`, `blocked` and `owner-action` handoffs, and closing a milestone |
| `docs/roadmap.md` | the roadmap is the milestones: one per release plus `Backlog`, no hand-edited `ROADMAP.md`, and a cross-project board that repeats no milestone state |
| `templates/rulesets/version-tags.json` | the tag ruleset `tools/repo-settings.sh` applies: only the owner can create, move or delete a `v*` tag |
| `docs/agent-guards.md` | the guard in Codex, Gemini CLI, Cursor and GitHub Copilot: the `--format` each needs, its hook settings, and how each was verified |
| `docs/versioning.md` | the versioning and release standard for a project: SemVer or CalVer, what makes a patch, a minor or a major, the deprecation window, deployer `Note:` lines, and GitHub Releases as the changelog |
| `skills/` | the cross-agent skills, one `SKILL.md` each in the open SKILL.md format: `implement-ticket`, `write-ticket`, `cut-release`, `adopt-standards`, `triage-dependabot` and `review-pr`; each gives the steps and points to the README, the docs and the templates ("Skills", below) |
| `tests/fixtures/` | the three small projects (Node, Python, Docker) this repository's own CI runs `node-lint`, `python-lint` (with the newer ruff the Python project pins), `type-check`, `test-docker` and `image` on, so every workflow runs here before a tag moves |

The five quick checks (standards-check, python-lint or node-lint, shell-lint, actionlint, secret-scan) exist twice:
as one step of the project's own job, through `actions/checks`, and each as a reusable workflow, a job of its own. A
project starts with the action ("One job runs the quick checks", below). The five workflows keep working at v3, with
the inputs of the action. They are deprecated, and a later major removes them. type-check, test-docker and image
stay workflows.

Every reusable workflow takes `runs-on`: GitHub's `ubuntu-latest` by default, or a JSON list of labels for a
self-hosted runner (`'["ci", "X64"]'`). A private project pays for hosted minutes, and each job is billed at least one
minute however short, so a project with its own runners passes them here ("Self-hosted runners", below).
`templates/ci.yml` reads the repository variable `CI_RUNNER`, so one setting moves every job. A job that
uses the actions is the project's own: it names its runner as any job does, and `actions/take-ownership` is its first
step.

`test-docker` and `image` build with docker/build-push-action, which uploads a build record of every build as an
artifact (`<repo>~<id>.dockerbuild`). Artifacts count against the account's Actions storage, and GitHub keeps one
for the repository's retention setting, 90 days by default. Both workflows keep the build record 2 days instead:
`build-record-retention-days` takes another number.

The workflows that run a tool (standards-check, python-lint, node-lint, type-check) take the tool from the commit they were
called at. A project at `@v3` runs the tools of `v3`, a project pinned at a commit runs the tools of that commit, and
this repository's own CI runs the tools of the pull request. GitHub names that commit to the workflow as
`job.workflow_sha`. The run prints it: `standards tools: murphy360/standards@<commit> (<workflow ref>)`. The tools are
fetched into the runner's temp directory, so nothing is added to the project's workspace. The `standards-ref` input
is deprecated and has no default: a project that still passes it keeps working, and it is read only if GitHub does
not name the commit. An action needs none of this: GitHub downloads this repository at the ref the step names, and
the action runs the tools beside it.

## Skills

`templates/AGENTS.md` stays short, so it stays in every session's context and rarely changes. The longer workflows
are skills, under `skills/`, one directory each with a `SKILL.md`: YAML front matter with `name` and `description`,
then the steps. The format is open, so any agent tool that reads skills can load them.

| Skill | When |
|---|---|
| `implement-ticket` | take the next ticket in the `RUN ORDER`, build it, open its pull request and see it merged |
| `write-ticket` | file a ticket in the shape of the template and give it its line in the `RUN ORDER` |
| `cut-release` | cut a release, only when the owner says so; `release.yml` then moves the major tag by itself |
| `adopt-standards` | bring a repository onto the standard, or move it to a newer version |
| `triage-dependabot` | the weekly grouped updates, a ruff pin, action and image pins |
| `review-pr` | review a pull request against its ticket and the definition of done |

A skill points to the README, the docs and the templates; it does not repeat them. Where a skill and the shared text
of `AGENTS.md` differ, `AGENTS.md` wins. `tests/test_skills.py` checks each skill's front matter and house style, and
that every file of this repository it names exists. A project does not copy them: they are installed once per
machine.

### Installing the skills on a machine

Keep one checkout of this repository on the machine, and link its skills into each agent tool's user-level skills
directory. Every tool then sees the same skills in every repository, and `git pull` updates them all.

```sh
git clone https://github.com/murphy360/standards.git ~/src/standards
python3 ~/src/standards/tools/install_skills.py --dry-run   # what it would do; changes nothing
python3 ~/src/standards/tools/install_skills.py             # link every skill for every tool
git -C ~/src/standards pull                                 # later: the links follow the checkout
python3 ~/src/standards/tools/install_skills.py             # after a pull that adds or drops a skill
```

`--target` picks the tools, and can be given more than once. Each one is the user-level directory the tool's own
documentation names, under `$HOME`:

| `--target` | Directory | Who reads it |
|---|---|---|
| `claude` | `~/.claude/skills` | Claude Code |
| `codex` | `~/.agents/skills` | OpenAI Codex, which documents only this, the cross-tool location; Gemini CLI, Antigravity and Cursor read it too |
| `gemini` | `~/.gemini/skills` | Gemini CLI |
| `antigravity` | `~/.gemini/config/skills` | Antigravity |
| `cursor` | `~/.cursor/skills` | Cursor |
| `all` (the default) | `~/.claude/skills` and `~/.agents/skills` | every tool above, each from one directory only |

`all` fills the fewest directories that reach every tool, so no tool finds a skill twice. Claude Code reads only
its own directory; the others all read `~/.agents/skills`. Name a tool's own directory only for a tool set up not to
read the shared one. Each of the five documents a user-level `SKILL.md` directory, so none is left out. No tool
documents a variable that moves its skills directory, so the tool reads only `$HOME`; `--dir <path>` installs into
any other directory instead.

The tool manages only what it made: a link into this checkout's `skills/`, or a `--copy` copy holding the marker file
`.standards-skill`. A skill of the same name that it did not make is reported and left alone, and the run exits 1;
`--force` replaces it, and the old one is gone. `--uninstall` removes this checkout's links and copies and nothing
else. A link or copy of a skill this checkout no longer has is removed on the next run. Use `--copy` only where a
tool does not follow links; a copy goes stale until the tool runs again, and `--check` exits 1 while it is.

## Self-hosted runners

A private project that runs out of hosted minutes, or wants its CI near its own machines, runs the same workflows on
its own runners. `templates/ci.yml` reads the runner from one repository variable, so the jobs move together.

### CI_RUNNER

Set the repository variable `CI_RUNNER` to one runner label, for example `self-hosted` or a label you registered the
runner with. Every job in the template runs on it.

```yaml
runs-on: ${{ vars.CI_RUNNER || 'ubuntu-latest' }}
```

`checks` and `result` use that line as their own `runs-on`. `test`, `image` and the commented-out `types` job pass
the same expression as the `runs-on` input of the workflow they call. `checks` already starts with
`actions/take-ownership`, which a self-hosted runner needs before its checkout.

Leave the variable unset and the expression is `ubuntu-latest`, so the jobs stay on GitHub's hosted runners.

- **One label.** The value is a single label. A job that needs several labels, or a different
  runner from the rest, sets its own `runs-on` instead: a JSON list for a reusable workflow
  (`'["self-hosted", "linux"]'`), or a normal `runs-on:` line for a job of the project's own. The arm64 build of
  `image.yml` stays on `ubuntu-24.04-arm` until the project passes `arm64: false` or `arm64-runner`.
- **A personal account.** Each repository needs its own registered runner, and its own `CI_RUNNER`. A runner
  registered on a user account belongs to that one repository. An organization can register one runner and share
  it with its repositories.
- **A public repository stays on hosted runners.** A pull request from a fork can run its code on the runner the
  workflow names. On a self-hosted runner that code runs on your machine. Leave `CI_RUNNER` unset on a public
  repository.

### When a job names its own runner

- **Labels.** Pass `runs-on` to a reusable workflow as a JSON list of the runner's labels, in quotes:
  `runs-on: '["self-hosted", "linux"]'`. A single label is a plain string (`runs-on: my-runner`). A job of the
  project's own, such as `checks`, writes its `runs-on:` line as any job does, with no JSON string. `CI_RUNNER` is
  the label for every job; this is how one job names a different runner.
- **Every job reads it.** In `image.yml`, `runs-on` is the merge job's runner and the amd64 build's;
  `amd64-runner` (default: empty, so `runs-on`) and `arm64-runner` (default `ubuntu-24.04-arm`) name a build's
  own runner, as a label or a JSON list.
- **arm64 off.** `image.yml` builds arm64 on a native arm64 runner. A project with no arm64 runner of its own
  passes `arm64: false`: it builds amd64 alone and pushes the same tags, and the `digest` output is the manifest
  list's, with one architecture in it. The default (`true`) builds both, as before.
- **Take ownership first.** A self-hosted runner keeps its workspace between jobs, and a container that ran as root
  leaves files there the next checkout cannot remove. Every job of a reusable workflow that checks out first runs
  `tools/steps/take-ownership.sh` (test-docker and image included), and a project's own job starts with
  `actions/take-ownership`. The step runs in the workspace itself, so a `working-directory` that the checkout
  creates (a project's `web`) is never needed before it exists. On a GitHub-hosted runner it does nothing.
- **Shared machine.** The runners of one machine share its Docker and its `/tmp`. `test-docker.yml` tags its test
  image for the job alone and removes it at the end; `image.yml` passes its digests as job outputs, so nothing of
  one run is left for the next. See "Shared machine: CPU and the image build", below, for the CPU a job uses and the
  image build on a pull request.
- **The runner needs** Docker, git, bash and `jq` (the merge job, and the template's `result` job). The tools are
  fetched from GitHub at the commit the workflow was called at, so the runner reaches github.com.
- **Artifacts.** A self-hosted runner's minutes are free, but its artifacts still count against the account's
  Actions storage quota, and once that is full every upload fails. The workflows here upload none: `image.yml`
  hands each digest to its merge job as a job output. A project's own upload sets a short `retention-days`, and
  one that is only diagnostic sets `continue-on-error: true`. The Docker layer cache (`type=gha`) is the repository's
  Actions cache, which GitHub evicts by itself.

### Shared machine: CPU and the image build

A runner on a machine that also runs services shares that machine's CPUs with them. Two settings keep CI lighter
there.

- **The image is built after a merge.** In `templates/ci.yml` the `image` job runs on the push to main, not on a
  pull request. `test` has already built the same Dockerfile up to its test target, so a second build on every
  push to a pull request only threw its result away. `result` counts the skipped job as passed. The cost: a break in
  the Dockerfile's final stage, after the test target, shows up after the merge, not before it. A project whose
  final stage breaks often keeps the pull request build: set the repository variable `IMAGE_ON_PULL_REQUEST` to
  `true`, and a pull request builds the image again without pushing it, as before.
- **`cpus` limits a job.** `test-docker.yml` and `image.yml` take `cpus`, a number of CPUs as `docker run --cpus`
  takes it (`"2"`, `"1.5"`). `test-docker.yml` runs the test container with `--cpus`, and both give the buildx
  builder the same limit. The builder is a container of the `docker-container` driver, which takes no `cpus`
  option, so it gets the CFS pair instead: `cpu-period=100000` and `cpu-quota` as that period times the CPUs
  (Docker's [docker-container driver options](https://docs.docker.com/build/builders/drivers/docker-container/)).
  Empty, the default, sets no limit, as before. The template shows it, commented out, on `test` and `image`.
- **A limit on the runner alone does not reach the jobs.** A runner that uses the host's Docker socket starts the
  test container and the builder through it. They are the runner's siblings, not its children, so a `--cpus` on the
  runner's own container leaves them unlimited. The limit has to be on each container the job starts, which is
  what `cpus` does.

A project that copied `templates/ci.yml` before this change keeps building its image on every pull request until
it changes its own `ci.yml`: add the `image` job's `if:` line from the template, and `cpus` where it wants one.

## One job runs the quick checks

`templates/ci.yml` has one `checks` job. It is the project's own job, so it names its runner and its time limit, and
its steps are the standard's actions:

```yaml
  checks:
    runs-on: ${{ vars.CI_RUNNER || 'ubuntu-latest' }}   # unset: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: murphy360/standards/actions/take-ownership@v3
      - uses: actions/checkout@<commit SHA>  # <version>
        with:
          persist-credentials: false
          fetch-depth: 0     # the secret scan reads the commits of the change
      - uses: murphy360/standards/actions/checks@v3
        with:
          format-check: true
```

- **What runs.** `checks` names the checks, separated by spaces, each by the name of the reusable workflow that runs
  the same check. The default is
  `standards-check python-lint shell-lint actionlint secret-scan layering reuse glossary`. `layering`, `reuse` and
  `glossary` have no reusable workflow ("Layering contracts and the reuse report" and "The glossary", below). A
  JavaScript or TypeScript project writes `node-lint` in place of `python-lint`, and leaves out `layering` and
  `reuse` unless it has Python code; `node-lint` lints the project's Python files too. A second lint, in another
  directory, is a second `checks` step with `checks: node-lint`, its own `working-directory`, and
  `if: ${{ !cancelled() }}` so that it runs after a failure.
- **Every check runs.** A check that fails does not stop the next one, and the step fails at the end, so one run
  reports every tool's findings. Each check's output is a group of the step's log. The last lines say which passed
  and which failed (`checks: FAILED, 2 of 8: python-lint, actionlint`), each failed check is an error annotation
  that names its group, and the job summary holds the same table. The step's exit code is the highest of the
  checks'. A name that is no check fails the step too, and the others still run.
- **The inputs are the workflows'.** Same names and same defaults: `paths`, `format-check`, `working-directory`,
  `no-inline-config`, `silencers`, `project-ruff`, `ruff-version`, `python-version`, `node-version`, the six
  `check-*` inputs of standards-check, `shellcheck-version`, `actionlint-version`, `zizmor-version`, `hadolint-version`
  and `full-history`. `zizmor` and `hadolint` are not in the default list in v3; name them in `checks` to try them
  before v4 turns them on by default. Every check runs
  in full by default: an input set to `false` turns one part off, with the reason beside it. Where this page says an input goes on `python-lint`, on `node-lint` or in `standards-check`'s
  `with:`, the `checks` step takes it the same way. `working-directory` is the lint's, and `layering`, `reuse` and
  `glossary` run there too: the other checks run in the root of the checkout. `reuse` reads `paths` as the lint
  does. There is no `runs-on` and no `standards-ref`.
- **The tools are the pinned ref's.** An action finds its own files (`github.action_path`), so the step runs the
  tools of the ref it names: nothing is fetched a second time, and nothing is added to the workspace.
- **The checkout is the project's.** It fetches the whole history (`fetch-depth: 0`), because the secret scan
  reads the commits of the change. A shallow checkout fails the secret scan, which says what to set.
- **The runner needs** Docker, git and bash: shellcheck, actionlint, gitleaks, and the opt-in zizmor and hadolint
  checks run from their images.
- **What stays a job of its own.** `type-check`, `test-docker` and `image` install or build, so each is still a
  reusable workflow, and `result` needs them beside `checks`.

A project that calls the five reusable workflows moves in one pull request. Replace the `standards`, `lint`,
`shell`, `workflows` and `secret-scan` jobs by the `checks` job. Move each `with:` line as it is. Write a `runs-on`
input as the job's own `runs-on`, and drop `standards-ref`. Name `checks` where a `needs:` named the five.

### What a run costs

A private repository is billed for each job, in whole minutes, rounded up. So a job that works for eight seconds
costs a minute.

| | Jobs | Measured | Billed |
|---|---|---|---|
| Before | `standards`, `lint`, `shell`, `workflows`, `secret-scan` | 8 s each: 40 s | 5 minutes |
| After | `checks` | 9 s: 7 s for the step that runs the five checks, 2 s to set up and check out | 1 minute |
| Both | `result` | 2 s | 1 minute |

- **Measured.** One run on this repository, on GitHub's `ubuntu-latest`: the run of this change's pull request
  (#56) at commit `ec56584`, which holds the five jobs and the `checks` job side by side. Each time is from the
  start of a job or a step to its end, as GitHub's API reports it, without the wait for a runner. The `checks`
  job here has one more step, which lints the Node fixture: 38 s that a project's job does not have, and that
  the table leaves out. With it the job took 50 s.
- **Arithmetic.** The billed minutes are counted from the rule above, one minute for each job under a minute. No
  bill was read: this repository is public, and a public repository is billed nothing. For a private project that
  runs these jobs it is 6 minutes a run before and 2 after. Its test and image jobs cost the same before and after.

## Layering contracts and the reuse report

A project with more than one package says which may import which, and sees the code it writes twice. Both are
checks of `actions/checks`, on by default: `layering` and `reuse`. Neither has a reusable workflow: they start in the
one job. Both run in `working-directory`. The tools use the standard library only (`tools/layering.py`,
`tools/reuse_report.py`), so there is no import-linter, pylint or vulture to install.

### Layering: `.importlinter`

The contracts are in `.importlinter`, in the directory the check runs in, in import-linter's INI shape. A project
without one passes, and the log says there is nothing to check.

```ini
# Which package may import which: the `layering` check of murphy360/standards/actions/checks.
[importlinter]
root_packages =
    shop

[importlinter:contract:domain]
name = The domain imports no web module and no command line
type = forbidden
source_modules =
    shop.domain
forbidden_modules =
    shop.web
    shop.cli
ignore_imports =
    shop.domain.cart -> shop.web.render  # #123 the cart still renders itself
exempt_modules =
    shop.domain.debug  # a developer page: showing every layer is its job
```

- **A contract** is `forbidden`: no module of `source_modules`, or inside one, imports a module of
  `forbidden_modules`. Direct imports only, as import-linter's `allow_indirect_imports = True`. Every import counts,
  also one inside a function or under `if TYPE_CHECKING:`. Tests are not read.
- **Where the packages are.** Each root package, and the package of each source module, is looked for among the
  tracked `*.py` files: a `src/` layout, a package at the root, a package two levels down (a ROS workspace's
  `src/<pkg>/<pkg>/`), or a directory of scripts with no `__init__.py` (`tools`, whose modules are
  `tools.<script>`). A package that is not in the checkout (one the project installs) is said, and not read.
- **An allowed import names its ticket.** A line of `ignore_imports` is `importer -> imported`, with the ticket that
  removes it in a comment: `# #123`, `# owner/repo#123`, or the issue's URL. A line with no ticket fails. A line
  whose import no longer happens fails too, so the list only shrinks.
- **An exempt module** (`exempt_modules`, a line `module  # why`) is one a contract allows for good: its imports are
  not checked. The reason is required, and an exempt module that imports nothing the contract forbids fails.
  import-linter does not know this option.
- **Not supported:** other contract types (`layers`, `independence`), wildcards, and contracts in `pyproject.toml`
  or `setup.cfg`. Each is an error that fails the check, never a silent pass.
- **Before a push.** The `layering` hook of `.pre-commit-hooks.yaml` runs the same tool in the root of the checkout.
  A project whose `.importlinter` is in a subdirectory gives the hook `args: [--config, api/.importlinter]`.

### The reuse report

It reads every tracked `*.py` file in the directory it runs in, narrowed by `paths`, tests left out, and lists:

- **names defined twice**: a top-level function or class of one name in more than one file (`main` aside);
- **duplicated blocks**: eight or more lines alike in two places. Comments, docstrings, imports, blank lines and
  lines of brackets alone are left out before comparing, as pylint's `duplicate-code` does.

It informs and never fails: the log lists both, and a fault of its own is one line of the log. On a pull request it
compares with the pull request's base. It reads the base's files with git (`git ls-tree`, `git cat-file`), so
nothing is checked out, and the checkout's history (`fetch-depth: 0`) is enough. The job summary gives the counts
and what the change added: a name now defined in a file that did not define it, and a block that is new or has more
copies. On a push the summary gives the counts.

There is no unused-code list. vulture is not in the standard library, and what it finds at 80 % confidence is mostly
unused imports, which the lint fails on already (F401).

## The glossary

Every project defines its terms once, in `docs/terms.yaml`, and the docs carry a page made from it,
`docs/GLOSSARY.md`. Each new term goes in `docs/terms.yaml` in the pull request that brings it in. The `glossary`
check of `actions/checks` is on by default and runs in `working-directory`. A project without `docs/terms.yaml`
passes, and the log says there is no glossary to check and where terms go.

```yaml
# The terms of this project. docs/GLOSSARY.md is made from this file (murphy360/standards, "The glossary").
- term: Waypoint
  definition: A point the vehicle steers to.
  synonyms: [WP, mark]             # other names for it
  see: [Route]                     # related terms
- term: Route
  definition: >
    The waypoints of one mission, in the order the vehicle visits them.
    A long definition folds onto more lines like this one.
  synonyms:                        # or other names by audience or domain
    operators: [track]
    navy: [lane]
```

- **A term** has `term` and `definition`, both required. `definition` is Markdown. `synonyms` is a list of names, or
  a mapping of an audience or a domain to a list of names. `see` lists other terms of the file. No other key is
  allowed.
- **Each name is defined once.** A term or a synonym that another entry defines too fails, compared without case,
  and so does a synonym that is its own term and a `see` that names no term or names a synonym.
- **The page.** The `glossary` hook writes `docs/GLOSSARY.md` (`tools/glossary.py --write`): the terms A to Z,
  each under its own heading, so each has an anchor to link to; its other names; links to the terms it sees; then
  every other name, A to Z, linked to its term. A comment at the top says the page is made and how to make it again.
- **The check.** CI only checks: the `glossary` check runs the tool without `--write`. It fails when the page is
  missing or is not what the terms give, and prints the difference, the command that fixes it, and where new terms
  go. Trailing whitespace and line endings do not count. A file it cannot read fails too, with its line.
- **The file is a subset of YAML.** The standard's tools use the standard library only, and the checks action
  installs no Python package, so `tools/yaml_subset.py` reads the file: block mappings and sequences, plain values
  (also over more lines), quoted values on one line, `>` and `|` blocks, `[a, b]` lists on one line, and comments.
  Every value is text. Anchors, aliases, tags, `{mappings}`, a key given twice and a plain value holding `: ` are
  errors that name the line. What it reads, YAML reads the same way, so pre-commit's `check-yaml` passes the file
  too.
- **Undefined terms.** `--undefined` also lists bold text (`**Term**`) in the tracked Markdown files that no term or
  synonym names, with the first place each is used. Headings, code blocks, code spans and the page are skipped. Bold
  text counts as a term when it is one to four words, holds a capital or a digit, and does not end in punctuation:
  `**Note:**` and `**Every check runs.**` are lead-ins, and `**never**` is emphasis. A leading article goes, and a
  plural matches its term. It is a report: only `--strict` fails on it, and the check does not run it. A project
  that wants it before a push gives the hook `args: [--write, --undefined]`.
  Capitalised words that are not bold are not looked at: every sentence starts with one, so the list would be mostly
  noise.
- **Before a push.** The `glossary` hook of `.pre-commit-hooks.yaml` is a fixer, like `ruff-format`: in the root
  of the checkout it writes the page from the terms, and pre-commit fails that run because a file changed. Commit
  the page, and the next run passes. `pre-commit run --all-files`, the one command, runs it with the rest. A project
  whose docs are in a subdirectory gives it `args: [--write, --terms, api/docs/terms.yaml]`, and `args: []` makes
  it only check.
- **Agents.** The shared text of `AGENTS.md` does not mention the glossary yet: a change to it makes every adopter's
  template check fail until it syncs, so the line waits for the next batch of template changes. Until then the
  check's log and this section say where new terms go.

## The rules

- **Style: ruff's defaults.** 88 columns and `ruff format`, the de facto Python standard (Black's line length). A
  project changes a setting only with a reason written beside it. Existing projects move to it with one mechanical
  `ruff format` pull request. The formatter owns the layout, so the lint has no line-length or whitespace rule.
- **The lint looks for bugs.** ruff runs with the project's config plus the standard's rules: pyflakes (`F`), the
  pycodestyle errors ruff checks by default (`E4`, `E7`, `E9`), likely bugs (`B`, without `B008`), old syntax (`UP`),
  simpler code (`SIM`), import order (`I`), and the complexity limits (`C901`, `PLR0915`). Not `W`, not `E501` and
  not `PLR0912`. `B008` (a call in a default argument) flags FastAPI's `Depends()`, so the standard leaves it out; a
  project whose ruff config names `B008` itself keeps it. `ruff check --fix` fixes most findings of `UP` and `I` by
  itself, and the fix line says so.
- **JavaScript and TypeScript style: Prettier's defaults.** ESLint recommended and typescript-eslint recommended
  (`templates/eslint.config.mjs`). ESLint and Prettier are the project's devDependencies, so the lockfile pins them
  and Dependabot updates them. Complexity is 15, and 60 statements per function, the limits ESLint has. The file-size
  limit is the same one. `node-lint` checks them the way `python-lint` checks ruff: every file, and no baseline.
- **Complexity and size.** McCabe complexity 15 and 60 statements per function; 800 lines per source file, 1200 per
  test. ESLint checks complexity 15 and 60 statements.
- **Every file is clean.** Every file is formatted, has no ruff finding, keeps every function within the complexity
  limits and is under the size limit. Every run checks every file in `paths`, and a finding in any file fails it.
  There is no baseline file, no changed-files mode and no flag that lets a finding pass.
- **No `# noqa`.** ruff runs with `--ignore-noqa`, so a `# noqa` hides nothing, and a `# noqa` or `# ruff: noqa`
  comment is a problem of its own. A setting a project really needs goes in its ruff config, with its reason beside
  it.
- **What a project's own config may change.** Its ruff config may add rules of its own, set the line length with a
  reason beside it, and exclude files. Every tracked Python file ruff does not check is then printed by name on
  every run, and the last line counts them. The config may not switch a standard rule off. A standard finding under
  `per-file-ignores` or `lint.exclude` is reported like any other, and an `extend-per-file-ignores` entry that names
  a standard rule is a problem of its own. For ESLint, `node-lint` does the same to an `eslint-disable` comment: it
  hides nothing and is a problem, as a `# noqa` is. `no-inline-config: false` turns that off (on by default since
  v3).
- **Every silencer carries its reason.** A `# noqa` is not allowed at all. The other ways to turn a check off in a
  file are allowed with a reason, and `python-lint` and `node-lint` check that each has one. On by default since v3:
  `silencers: false` (`code_rules.py --no-silencers`) turns it off.
  - A pytest `skip`, `skipif` or `xfail` mark needs a `reason=`. A condition says when, not why. The text of
    `pytest.mark.skip("text")`, `pytest.skip("text")` and `pytest.xfail("text")` is the reason.
    `pytest.importorskip` names the module that is missing, and that is its reason.
  - A `# type: ignore` or `# pyright: ignore` needs its error code in brackets, and a comment that says why: after
    it on the same line, or on the line above.
  - A `# pragma: no cover` and a `# shellcheck disable=` need a comment on the line above that says why.
    shellcheck directives are read in `*.sh` and in workflow files, where actionlint runs shellcheck on every
    `run:` script.
  - In a JavaScript or TypeScript test file, `.skip` on `it`, `test` or `describe` needs a comment on the line
    above. `.only` is always a problem.

  A silencer without its reason is a problem line with its fix. The last line of every run counts the silencers
  left, with or without a reason, and the `eslint-disable` comments, so a rising count shows. The tool checks that
  a reason is there; a review checks that it is a good one. It cannot see a removed test or a weakened assertion:
  that is the review's part too.
- **Each finding says how to fix it.** A file that fails is followed by one line per finding: path, line and column,
  the rule, the linter's message, and a one-sentence fix. At most 50 are shown.
- **Types are checked.** `type-check` runs pyright on a Python project and the project's own `tsc --noEmit` on a
  TypeScript one. A name, an argument or an attribute that does not exist fails there, before any test runs. pyright
  runs in `basic` mode unless the project's pyright config sets `typeCheckingMode`. An error is a finding; a warning
  is counted and fails nothing. Each finding is printed like a code-rules finding: path, line and column, the rule,
  the message and a one-sentence fix. There is no baseline and no input that lets a finding pass. A project with
  debt narrows `include` in its pyright config or its `tsconfig.json`, with the reason beside it, and widens it as
  it pays the debt down. A `# type: ignore` in a file is a silencer, and carries its reason (above). The check is
  opt-in: a project sees nothing until it calls the workflow.
- **A project with debt.** There is no changed-files mode. A project that adopts the standard with findings left
  narrows `paths` to the directories that are clean, writes the reason beside it, and widens it as it pays the debt
  down, as `type-check` narrows `include`.
- **Dependencies stay current.** Every third-party action is pinned to a commit SHA with its version in a comment, and
  Dependabot updates the actions, pip, docker and npm dependencies weekly, one grouped pull request per ecosystem.
  Turn on Dependabot alerts and security updates in each repository's settings (`tools/repo-settings.sh` does this).
  Every entry of `templates/dependabot.yml` sets `cooldown: {default-days: 7}`: a version update waits a week after
  its release, so a compromised release that is pulled in that time never reaches a pull request. Cooldown applies to
  version updates only. A security update comes at once.
- **Images say where they come from.** `image.yml` gives every image the standard OCI labels from
  `docker/metadata-action`: source, revision, version and created. GHCR links the package to its repository by the
  source label. A build reads the build cache of its image and architecture, and only a push from a branch writes
  it: a pull request never evicts main's cache. `sbom: true` attaches an SBOM attestation to each pushed image, and
  `provenance: true` SLSA provenance at `mode=max`. Both are off by default in v3. With `provenance` off,
  `docker/build-push-action` still adds its own default provenance: `mode=min`, or `mode=max` in a public repository.
  The attestations are stored in the registry beside the image, so `packages: write` is all they need. GitHub's
  signed artifact attestations (`actions/attest-build-provenance`) are another thing: they need `id-token: write`
  and `attestations: write`, and a reusable workflow that asked for those would fail in every caller that does not
  grant them, so they wait for v4. A build that is not pushed attaches neither: a local or cache-only build keeps no
  attestations.
- **The linters stay current the same way.** Each linter version sits where Dependabot reads it.
  - *ESLint and Prettier* are the project's devDependencies, and its lockfile pins them.
  - *ruff* is the project's too. The project writes `ruff==<version>` in `requirements-dev.txt`, and `python-lint`
    and `node-lint` lint with it. Another `requirements*.txt`, a dependency group or an extra of
    `pyproject.toml` counts too, and `requirements-dev.txt` is read first. Only an exact pin counts, and only in
    the directory the lint runs in. Dependabot's pip pull request moves the pin, and CI on that pull request lints
    with the new release: its findings show up there, alone, and not on someone's unrelated change. The run prints
    the release and the file that names it. A project that pins none gets the standard's default, and the
    `ruff-version` input still wins over both. `project-ruff: false` takes the default even where the project pins
    one. The project's pin is the default since v3.
  - *The standard's default pyright* is written once, in `tools/pyright/package.json` and its lockfile, which
    Dependabot's npm ecosystem reads. `type-check` installs it from the lockfile with `npm ci --ignore-scripts`; a
    project's `pyright-version` still wins, installed with `--ignore-scripts` too.
  - *The standard's default ruff* is written once, in this repository's `pyproject.toml`
    (`tools/ruff_version.py` reads it). A new default reaches every project that pins none at once, so it moves
    only with a release that says so.
  - *shellcheck, actionlint, gitleaks, zizmor, hadolint, trivy and alpine* run as container images. Each is named
    by tag and digest in a Dockerfile of its own under `tools/images/`, which Dependabot's docker ecosystem reads.
    Dependabot reads no image in a `run:` step and no `docker://` reference in a workflow. `shellcheck-version`,
    `actionlint-version`, `zizmor-version` and `hadolint-version` still take another release, by its tag. `trivy` is
    opt-in through `image.yml`'s `scan` inputs; it stays off by default.
  - *One ruff, locally and in CI.* The `code-rules` hook runs the release the project pins, as the lint does: it
    installs that release into its own environment on the first run. `standards-check` fails a project whose ruff
    versions differ: its pins, its `ruff-pre-commit` rev, what its `code-rules` hook runs and what its lint jobs run
    (`check-ruff-version: false` turns that off).
- **Agents work the same way everywhere.** `AGENTS.md` from the template, the one file every agent tool reads:
  draft until green, ready once, no `git stash` across worktrees, never reset onto a moved base. It names the one
  command before a push and links here for the rules; it does not repeat the numbers CI enforces.
- **Work arrives as a ticket, in the milestone's RUN ORDER.** The ticket is the implementer's whole brief, so
  every ticket has the sections of `templates/ISSUE_TEMPLATE/ticket.md`. A milestone's description carries a
  numbered RUN ORDER of its tickets. A ticket assigned to the owner is the owner's. An agent takes the first open
  ticket in the order that is not. Where a decision the owner reserved is unclear, the agent asks in one comment
  and takes the next ticket. It never guesses.
- **The never-rules are refused, not only written.** A long session may no longer have `AGENTS.md` in view, so
  `templates/claude/settings.json` and `templates/claude/guard.py`, copied to `.claude/`, make Claude Code refuse
  the command before it runs: `git stash` in a form that saves (listing or showing a stash is fine), a push to the
  default branch, `git reset --hard` or `--soft` onto another commit, `gh pr merge --admin`, `--no-verify` on a
  commit or a push, and a forced push. A refusal names the rule and says what to do instead. The guard reads the
  command the way a shell does: it finds it after `cd x &&`, after `;`, in a subshell, in `$(...)`, after
  `git -C dir` and in `bash -c '...'`, and it lets through a command that only says the words (an `echo`, a `grep`,
  a commit message). Before a push it lets through, it runs `pre-commit run --all-files` when the project has a
  `.pre-commit-config.yaml`, and refuses the push with the end of the output when that fails. The run has a time
  limit of 300 seconds (`GUARD_PRE_COMMIT_TIMEOUT` sets another); past it the push is refused, and the session
  runs the command itself once, which installs the hooks. Where `pre-commit` is not installed the push goes
  through with a one-line note, and CI is the backstop. The deny rules in the settings file cover the simple forms
  on their own, should the guard not start (no `python3`), but they give no reason.
- **The guard is a guard rail, not a sandbox.** It cannot see a script or a Makefile target that runs the command,
  a here-document fed to a shell, a git alias, a command built from a variable, or a tool other than the shell (an
  API call that merges). Claude
  Code reads `.claude/settings.json` from the folder a session starts in: a session started above the project,
  which only changes into it, is not guarded, and neither is another agent tool. When the guard cannot read a call
  it lets the call through and says so. The branch ruleset is the real stop.
- **Parallel agent work does not queue or collide.** `templates/ci.yml` runs one pipeline per ref: a pull request's
  superseded run is cancelled, so a second push never waits behind the first, and a push to main always finishes.
  Every job carries a `timeout-minutes` (`checks` sets its own; a job calling a reusable workflow cannot, so the
  reusable workflow's job carries it instead), so a stuck job no longer holds a runner for six hours. A single job named
  `result` depends on the rest; it is the one check a ruleset requires, so a cancelled or skipped job elsewhere
  never leaves the required check missing. `templates/rulesets/main.json` and `tools/repo-settings.sh` turn this
  into branch protection: pull request required, linear history, no force push, `result` required, the owner can
  bypass.
- **Local equals CI: one command before a push.** `pre-commit run --all-files` runs what the lint in CI runs.
  `templates/pre-commit-config.yaml` holds the `code-rules` hook (`.pre-commit-hooks.yaml`): the code rules on
  every file, with the complexity limits, the `# noqa` rule, the size limit and the format, printing the lines CI
  prints. It also holds ruff format at the standard's default ruff, shellcheck at the version
  `shell-lint.yml` uses, actionlint, gitleaks, and the usual hygiene hooks (merge conflicts, large files, end of
  file). Every hook is pinned to a commit SHA. pre-commit builds each hook's own environment, with the default
  ruff in it, so nothing is installed on the machine and no second ruff can drift. A project that pins its own
  ruff gets that release in the hook too ("The linters stay current", above). The
  machine needs pre-commit and Python 3.12 or newer.
- **The hook's commit follows the release.** A project pins `murphy360/standards` in its pre-commit config at the
  commit of the release its CI calls, so the hook and CI hold the same rules. When the standard releases, the
  project moves that `rev` to the new release's commit; the template names it. A project whose lint job passes
  `paths` or `working-directory`, or runs without `format-check`, or with `silencers: false`, `project-ruff: false`
  or `ruff-version`, gives the hook the same in `args` (`--paths src`, `--root <directory>`, `--no-format`,
  `--no-silencers`, `--no-project-ruff`, `--ruff-version <version>`).
- **A secret is stopped before the commit, and again in CI.** The gitleaks hook refuses a commit that stages a
  credential. `secret-scan` scans the commits of a pull request or a push with the same gitleaks version, so a
  commit made without the hook is stopped before it is merged. A finding names the file, the line and the rule,
  never the secret. `full-history: true` scans every commit: once when a project adopts it, or on a schedule. A
  secret that reached GitHub is revoked first; its fingerprint then goes in `.gitleaksignore`, and a false
  positive goes there too, or in `.gitleaks.toml`, with its reason. pre-commit builds gitleaks from source at
  the pin on first use, and fetches Go when the machine has none.
- **GitHub's own secret scanning is on where GitHub offers it.** GitHub's documentation (read 2026-11-13) gives
  secret scanning and push protection free to a public repository, and to a private one only under an
  organization that pays for GitHub Secret Protection, or under an Enterprise Managed User. A private repository
  on an ordinary personal account gets neither, so there the hook and `secret-scan` are the only check.
  `tools/repo-settings.sh` asks for both, and warns and carries on where GitHub refuses.
- **A test fixture is made up.** It is never a saved response from a real account: once committed, personal data
  is in git for good, and no scanner knows a real name from an invented one (`templates/AGENTS.md`).
- **A service image that starts other programs runs under an init.** A container's first process must reap every
  orphaned process inside it. An app such as `node dist/index.js` or `python -m app` does not reap a process it did
  not start itself, so when a program it runs (`git`, `ffmpeg`, a shell script) leaves a background child behind,
  the finished child stays a zombie until the container restarts. Zombies use no CPU, but each holds a process id,
  and a container or host that runs out of them cannot start anything new. So the image sets a small init as its
  `ENTRYPOINT`, and the image is right wherever it runs:

  ```dockerfile
  RUN apt-get update && apt-get install -y --no-install-recommends tini && rm -rf /var/lib/apt/lists/*
  ENTRYPOINT ["/usr/bin/tini", "--"]
  CMD ["node", "dist/index.js"]
  ```

  On Alpine: `apk add --no-cache tini` and `ENTRYPOINT ["/sbin/tini", "--"]`. For an image the project does not
  build, `init: true` in Compose or `docker run --init` is the fallback. The rule does not apply to an app that
  starts no other program, and it is not checked: a tool cannot tell whether an app starts one.
- **The pull request body follows "Definition of done".** `templates/pull_request_template.md`.

## Adopting it in a project

A new Python project starts from the template repository, `gh repo create <name> --template
murphy360/template-python`, which already holds the steps below. An existing project takes them by hand:

1. Copy `templates/ci.yml` to `.github/workflows/ci.yml` and keep the jobs that apply. Its `checks` job runs the
   quick checks ("One job runs the quick checks", above). Set the repository variable `CI_RUNNER` to run the jobs
   on your own runner ("CI_RUNNER", above). Every check runs in full by default: until a template
   below is in, the step turns its check off (`check-pr-template: false`, and so on).
2. Copy `templates/dependabot.yml` to `.github/dependabot.yml`; `standards-check` names any ecosystem left out.
3. Copy `templates/AGENTS.md` to `AGENTS.md` and `templates/CLAUDE.md` to `CLAUDE.md`. In `AGENTS.md`, fill in
   the title and "This project", and keep the two marker comments: the text between them is the standard's
   ("Staying current", below). `CLAUDE.md` stays as it is: it imports `AGENTS.md`.
4. Copy `templates/pull_request_template.md` to `.github/pull_request_template.md`.
5. Copy `templates/pre-commit-config.yaml` to `.pre-commit-config.yaml`; `pip install pre-commit && pre-commit
   install` once per checkout. It holds the code rules as a hook, so nothing else is installed: no ruff, and no
   checkout of this repository. `standards-check` requires both templates by default; until they are in, the
   `checks` step turns the two checks off (`check-pr-template: false`, `check-pre-commit-config: false`).
6. Pin every other action in the project's workflows to a commit SHA.
7. See what is left: `pre-commit run --all-files`. The `code-rules` hook prints every finding CI would print.
8. Fix what `ruff check --fix` fixes by itself, then the rest by hand. If anything is left, set `paths` on the
   `checks` step to the directories that are clean, with the reason beside it, and the same `--paths` in the `args`
   of the `code-rules` hook. Widen both as the rest is fixed.
9. With `format-check: true`, Python files must be formatted too. Re-format everything once, in one `ruff format`
   pull request that changes nothing else, so a review sees that it is only layout.
10. `tools/repo-settings.sh <owner>/<repo>` (`--dry-run` first): squash merge only, auto-merge and "Update branch"
    on, the head branch deleted after a merge, Dependabot security updates on, secret scanning and push protection
    on where GitHub offers them, and the
    branch and tag rulesets (`templates/rulesets/main.json`,
    `templates/rulesets/version-tags.json`) applied to the repository. The branch ruleset requires the code
    owner's review (step 14).
11. Copy `templates/ISSUE_TEMPLATE/` to `.github/ISSUE_TEMPLATE/` (`ticket.md` and `config.yml`): `standards-check`
    requires a ticket template (`check-ticket-template: false` turns that off until it is in). Give each milestone
    a RUN ORDER ("Tickets and milestones", below).
12. Copy `templates/claude/settings.json` to `.claude/settings.json` and `templates/claude/guard.py` to
    `.claude/guard.py`, and commit both: a Claude Code session started in the project then refuses the never-rules
    ("The rules", above). The guard needs `python3`. A project that already has a `.claude/settings.json` adds the
    `deny` rules and the `PreToolUse` hook to its own. `standards-check` requires the settings file, its guard
    hook, and the guard file the hook names (`check-agent-settings: false` turns that off until they are in).
13. Pin ruff in the project, so that a new ruff arrives as one pull request of its own. Write `ruff==<version>` in
    `requirements-dev.txt`, starting from the version the lint prints today, and set the `ruff-pre-commit` rev to
    the commit of the same release. The lint and the `code-rules` hook run the pin by themselves.
    `templates/dependabot.yml` already watches pip, so Dependabot opens a pull request when ruff releases: CI lints
    it with the new release, and the fixes go in that pull request. Dependabot does not move the `ruff-pre-commit`
    rev with it, so `standards-check` fails that pull request and prints the line to set, commit and version:
    `rev: <sha>  # v<version>`. Copy it into `.pre-commit-config.yaml` and push.
14. Copy `templates/CODEOWNERS` to `.github/CODEOWNERS`. It names the owner as the code owner of `.github/`,
    `.claude/` and `.pre-commit-config.yaml`: the files that steer agents and CI. The branch ruleset sets
    `require_code_owner_review`, so a pull request that changes one of them waits for the owner's approval, and an
    agent cannot change its own rules and merge the change alone ("Agent identities", below). The owner's own pull
    requests merge through the bypass. A project under another owner puts that owner's handle in the file.

A JavaScript or TypeScript project names `node-lint` in `checks` in place of `python-lint`, or runs it as a second
`checks` step in its own directory. Copy
`templates/eslint.config.mjs` to `eslint.config.mjs`. Add `eslint`, `@eslint/js`, `typescript-eslint` and `prettier`
to devDependencies and commit the lockfile. `npm ci` installs them, and Dependabot updates them. The same `paths`
apply, and `format-check: true` runs `prettier --check` on every file in them. In `.pre-commit-config.yaml`, use the
`code-rules-node` hook in place of `code-rules` (add `--prettier` to its `args` with `format-check: true`), run
`npm ci`, and see what ESLint reports with `pre-commit run --all-files`.

The type check is a job of its own; `templates/ci.yml` shows it, commented out. A Python project passes
`install-command`: the command that installs what its code imports into the job's Python. That is
`pip install -r requirements.txt`, `pip install -e .`, or `pip install -e ".[dev]"` when the tests are checked too.
Without it every third-party import is a finding. A project that imports only the standard library passes nothing.
pyright reads the project's `pyrightconfig.json`, or `[tool.pyright]` in `pyproject.toml`. With neither it checks
every Python file. A TypeScript project passes `language: typescript`, and needs a `tsconfig.json` and `typescript`
in devDependencies. To see the findings before the first push, run the checker itself: `npx pyright@<version>`
with the version `tools/pyright/package.json` pins, or `npx tsc --noEmit`. With no pyright config, pyright alone runs in its own
default mode, `standard`, which reports a little more than `basic`; a project that sets `typeCheckingMode` in its
config has one mode in both places. A project with findings left narrows `include` to the directories that are
clean, writes the reason beside it, and widens it as the rest is fixed. This repository does so itself, in
`pyproject.toml`.

### Staying current

A copy falls behind when its template changes. The shared text of `AGENTS.md` is everything between two marker
comments, `<!-- standards:shared:begin -->` and `<!-- standards:shared:end -->`, which a rendered page does not show.
The title and "This project" are outside them. Two things keep a project's copy current:

- **The sync tool.** `python3 <standards>/tools/sync_templates.py <checkout>` rewrites the text between the markers
  from the template and touches nothing outside them. It prints what it changed. `--check` changes nothing and
  exits 1 if something would change. `--all` also copies the pull request template, the pre-commit config,
  `dependabot.yml`, `release.yml`, the issue templates (`ticket.md` and `config.yml`, when the project has no
  issue template of its own), the agent settings (`.claude/settings.json` and `.claude/guard.py`) and
  `.github/CODEOWNERS` (when the project has no `CODEOWNERS` where GitHub looks) when the project lacks them; an
  existing file is kept unless `--overwrite` is given. The
  rulesets are not copied: `tools/repo-settings.sh` applies them. `<standards>` is a checkout at the version the
  project's CI calls: `git clone --depth 1 --branch v3 https://github.com/murphy360/standards /tmp/standards`.
- **The check.** `standards-check` fails a pull request while the shared text differs from the template of the
  version the workflow is called at. It names the file, shows the first lines that differ and prints the command
  above. Trailing whitespace and line endings do not count. The same check requires a CI job named `result`, and a
  `CLAUDE.md` beside an `AGENTS.md` to import it. It is on by default since v3; `check-templates: false` turns it
  off.

An instruction file copied before the markers existed has none. Run the tool once with
`--shared-until "## This project"`: everything under the title down to that heading is replaced by the shared text,
between markers, so move anything of the project's own under the heading first. Without that flag the tool changes
nothing in such a file and says what to do: it never guesses where a project's own text starts.

A project that copied the template before `AGENTS.md` existed keeps its instructions in `CLAUDE.md`. It still
passes: `standards-check` accepts either file, and the tool rewrites the shared text where it is. Nothing is moved
unless the project asks, with `--to-agents-md`:

- **`CLAUDE.md` alone.** It becomes `AGENTS.md`, byte for byte, so the title and "This project" are kept. The
  shared text is then brought up to date there, and `CLAUDE.md` becomes the template's import. A file without
  markers moves as it is; add `--shared-until "## This project"` to give it the shared text in the same run.
- **Both files, and `CLAUDE.md` imports `AGENTS.md`**, or **`AGENTS.md` alone.** Nothing to move. `--all` gives an
  `AGENTS.md` that stands alone the `CLAUDE.md` that imports it.
- **Both files, and no import.** The tool never merges two files. If both hold the same text, `CLAUDE.md` becomes
  the import. If they differ, it moves nothing and says what to do by hand: put what every agent needs in
  `AGENTS.md`, and leave in `CLAUDE.md` the line `@AGENTS.md` and what only Claude needs.

`--check` shows the move and changes nothing.

Run the tool whenever the project moves to a new version of the standard. A project at `@v3` moves when the `v3`
tag does. With the template check on, the first pull request after a release that changed the shared text fails
until the tool has run. The rehearsal (`tools/fleet.py --run-tools <ref>`) names those projects before the tag moves.

### Which tools read `AGENTS.md`

`AGENTS.md` is the name the agent tools agreed on (https://agents.md): plain Markdown at the root of a repository.
Read in each tool's own documentation on 2026-11-13: Claude Code loads `AGENTS.md` through the `@AGENTS.md` import
in `CLAUDE.md`, and from v2.1.277 reads it directly when a project has no `CLAUDE.md`, though some sessions cannot,
so the template keeps the import (https://code.claude.com/docs/en/memory); Codex reads `AGENTS.md` before any work;
GitHub Copilot reads it, the nearest one in the tree first; Jules looks for it in the root. Not verified: Grok,
whose documentation does not name the file, and the other tools https://agents.md lists (Cursor, Gemini CLI, Aider
and more), which were taken from that list only. A project that has both files and no import keeps two files in
step, because Claude Code then reads `CLAUDE.md` alone.

### Tickets and milestones

GitHub reads issue templates from `.github/ISSUE_TEMPLATE` on the default branch (its documentation, read
2026-11-13). A Markdown template needs `name` and `about` in its front matter. The standard's template sets
nothing else: no label and no assignee, because a project may not have them (`tools/repo-settings.sh` creates the
standard labels; `docs/project-management.md` says what each one means). Once the copy is merged, a new issue
offers "Ticket" and a blank issue. The blank one stays for the owner's quick notes (`config.yml`).

The ticket keeps every section, with "none" where one has nothing to say. "Acceptance" is the checklist someone
else verifies. "Done", under "For the implementer", says where the work stops: what the one pull request holds,
and what is left to the owner. "Owner decision" lists what the owner reserves. With "none" there, nothing is
reserved.

GitHub has no template for a milestone, so the description is written by hand in this shape:

```text
<one or two sentences: what this milestone is for, and where it came from>

RUN ORDER

1. #<number> <title>
2. #<number> <title>
3. #<number> <title>

Tickets assigned to the owner are the owner's. An agent takes the first open ticket that is not.
```

An agent takes its work from the order, so a ticket that is not in it is not taken: a new ticket gets its line
when it is filed. `gh` has no milestone command, so the description is set through the API:
`gh api -X PATCH repos/<owner>/<repo>/milestones/<number> -F description=@milestone.txt`.
### The refusals in another agent tool

The settings file is Claude Code's, read from the project a session starts in. The same hook in a settings source
of the session itself guards every clone that session works in (verified by passing the hook with `--settings`;
the user file `~/.claude/settings.json` takes the same keys, and is the owner's to change). For every tool,
GitHub refuses a push and a forced push to main where the ruleset is applied, and an agent identity holds no
bypass (`templates/rulesets/main.json`, "Agent identities", below); nothing on GitHub's side stops `git stash`, a
reset or `--no-verify`. Codex, Gemini CLI, Cursor and GitHub Copilot each document a hook that runs before a shell
command and can refuse it. The guard reads each one's input with `--format` (`codex`, `gemini`, `cursor`,
`copilot`, or `auto`, the default, which tells them apart). [docs/agent-guards.md](docs/agent-guards.md) has the
hook settings for each tool, the documentation each was checked against and when, and which were verified live:
only Claude Code; the others are verified by documentation.

### The rulesets' bypass actor

Both rulesets name the owner as an `actor_type: "User"` bypass actor by numeric GitHub id, not a `RepositoryRole`:
GitHub's own schema says `OrganizationAdmin` does not apply to a personal repository, and every murphy360 project is
one. A project under a different owner changes `actor_id` in both files to that owner's numeric id
(`curl https://api.github.com/users/<login>`, the `id` field).

In `main.json` the bypass is `bypass_mode: "pull_request"`. The owner can merge a pull request whose checks failed,
but a direct push to main is refused, from the owner's login too. In `version-tags.json` the bypass is `always`:
the owner moves a major tag by hand when releasing. A session that signs in with the owner's login still holds
both bypasses, so agent sessions are meant to sign in as an identity of their own, with the write role and no bypass.

### Agent identities

Each agent (Claude, Grok, Codex, Copilot, Jules) signs in to GitHub as its own GitHub App, never with the owner's
login. Its commits and pull requests show as `<owner>-<agent>[bot]`, and it holds neither ruleset's bypass. An
agent that already pushes through its own App, from its vendor, needs nothing more; check it on a real pull request.

For an agent that would otherwise use the owner's login:

1. `python3 tools/agent_app.py register claude` prints a link. Open it, create the App, generate a private key,
   and install the App on the repositories the agent works in. Keep the key outside every repository, readable
   only by the agent (`chmod 600`).
2. The agent's session sets `AGENT_APP_ID` and `AGENT_APP_KEY` (the key's path), then
   `export GH_TOKEN="$(python3 tools/agent_app.py token)"` and `gh auth setup-git`. The token lasts an hour; run
   it again for a longer session. Without `--repo` the token reaches every repository the App is installed on.
   A session that works in one repository asks for that one only: `token --repo <name>`, or `AGENT_APP_REPO`
   set to the name. GitHub then gives a token that reaches nothing else.
3. `python3 tools/agent_app.py git-identity <app-slug>` prints the `git config` lines that make the App the
   commits' author.
4. An agent the owner lets cut versions is named to the tag ruleset:
   `tools/repo-settings.sh <owner>/<repo> --release-app <app-id>`. It moves a version tag only when the owner
   says so; the ruleset keeps every other agent out.

An agent App holds `workflows: write`, so it can change a workflow, the agent settings or the pre-commit hooks.
`templates/CODEOWNERS` and the branch ruleset's `require_code_owner_review` make such a pull request wait for the
owner's approval. The ruleset requires no approval on any other pull request. A repository gets this only when
`tools/repo-settings.sh` is run on it again, and when it has the `CODEOWNERS` file.

A key on a machine is as safe as the machine: an agent that can read the owner's own `gh` login can still use it.
Give each agent its own key and nothing else.

### From v2 to v3

v3 is a breaking release. The migration machinery of v2 is gone, the rule set is new (#35), and the checks that
were opt-in are on by default (#36).

What breaks:

- **No changed-files mode.** The `mode` input, its base detection and `CODE_RULES_BASE` are gone: every run checks
  every file in `paths`. A reusable workflow refuses an input it does not have, so a caller that still passes
  `mode` fails until the line goes.
- **No format-only proof.** The `format-only` input and `code_rules.py --format-only` are gone. A re-format is one
  pull request that changes nothing else.
- **The rule set.** F, E4, E7, E9, B (without B008), UP, SIM, I, C901 and PLR0915. W, E501 and PLR0912 are no longer
  the standard's.
- **On by default.** The six `check-*` inputs of standards-check, `silencers`, `no-inline-config` and `project-ruff`
  are `true` unless a project sets them `false`. `code_rules.py` runs the silencer check and the project's ruff pin
  by itself (`--no-silencers`, `--no-project-ruff`, `--inline-config` turn them off), and `check_standards.py` runs
  its six checks (each has a `--no-require-` flag).
- **`--all`** is still accepted by `code_rules.py`, and changes nothing: every run checks every file. It goes in v4.
- **The v1 baseline note** is gone. A `code_rules_baseline.json` left over from v1 is not read; delete it.

What a project does, in one pull request:

1. Change `@v2` to `@v3` in every workflow that calls the standard. Move the `rev` of the `code-rules` hook in
   `.pre-commit-config.yaml` to the v3 release's commit once the template names it (it follows the release).
2. Remove `mode:` and `format-only:` from the lint inputs, and every `check-*: true`, `silencers: true`,
   `no-inline-config: true` and `project-ruff: true`, which are now the defaults. From the `code-rules` hook's
   `args`, remove `--all`, `--silencers` and `--project-ruff`.
3. Run `ruff check --fix` with the new rules (`pre-commit run --all-files` shows them), then fix the rest by hand.
   For B905, `zip()` without `strict=`: write `strict=True` only where the iterables must be the same length, and
   `strict=False` where the shortest may end the loop. For B904, raise the new exception `from` the one caught.
4. A project with findings it cannot fix in this pull request narrows `paths` (and the hook's `--paths`) to the
   directories that are clean, writes the reason beside it, and widens it as it pays the debt down. A project that
   needs a check off sets its input to `false`, with the reason beside it.

The rehearsal (`tools/fleet.py --run-tools v3.0.0`) runs the v3 tools on every adopter as it will be after these
steps, and the fleet report shows who still passes `mode` or `format-only`.

### From v1 to v2

v2 is a breaking release. What changed, and what a project must do:

- **The ratchet baseline is gone.** `code_rules_baseline.json` and `--update` no longer exist. Delete the file.
- **`mode: all` is the default.** A finding in any file now fails every run. A project with findings left sets
  `mode: changed` until it has none.
- **`# noqa` is not allowed.** A finding under a `# noqa` is reported, and the comment is a problem itself. Fix
  the finding and remove the comment.
- **`--report-only` is gone.** `pre-commit run --all-files` lists what is left; it fails while anything is.
- **New:** each finding is printed with its line, rule and fix; `paths` limits the check to some directories; and
  `format-only: true` proves a pull request only re-formats.

## Versions

Projects pin `@v3`. A compatible change is released as `v3.x.y` and the `v3` tag moves to it; a breaking change is
`v4`, with release notes saying what a project must change. The tag moves only to a commit whose CI passed here.

The tag moves by itself. Publishing a release, from the Releases page or with `gh release create`, runs
`release.yml`: for a `vX.Y.Z` that is not a pre-release, it waits for the `result` check on the release's commit
and moves `vX` there (`vX.0.0` creates `vX`). It moves nothing for a fix to an older line, and fails the run, with
the tag where it was, when CI did not pass. Its token comes from the release App, whose id is the `RELEASE_APP_ID`
variable and whose key is the `RELEASE_APP_KEY` secret of the `release` environment (only `v*` tags may use it).
Running the workflow by hand is a dry run: it says what a release of the tag you give would move.
The release notes are GitHub's, sorted by `.github/release.yml` (`templates/release.yml`): no `CHANGELOG.md`.
How a project numbers and releases its own versions is in [docs/versioning.md](docs/versioning.md).
A change is compatible when no adopter's next ordinary pull request newly fails under it. The step before a release
is the rehearsal: `python3 tools/fleet.py --run-tools <ref>` runs the new tools, as they are at `<ref>`, against
every repository that calls the standard's workflows.

### The fleet report

`python3 tools/fleet.py` prints one table, a row per repository of the owner that is not archived. A row shows the
workflows the repository calls and at which ref (`v3`, an older major, or a commit SHA), its lint mode and whether a
caller passes `format-only` (two v2 inputs that v3 removed: `changed` and `yes` must go before a repository moves),
the instruction file it has (`AGENTS.md`, `CLAUDE.md` or `both`), the other
templates it has, whether a CI job is named `result`, whether the `main` ruleset is
applied, and its open Dependabot pull requests with the age of the oldest. A repository that runs the checks in one
job is an adopter like any other: the `checks` column shows the ref of its `checks` step, and each check the step
names shows that ref in its own column, so the lint mode and `format-only` read the same for both ways of calling
a check. Under the table it counts the adopters at
the current major, at an older major and at a commit SHA, the adopters with the one `checks` job, and the
repositories outside the standard. `--json` prints
the same for a program, `--repo <name>` keeps one repository, and `--owner` names another owner. It needs `gh`,
signed in.

A repository that stays outside the standard says so with the repository topic `no-standards`
(`gh repo edit <owner>/<repo> --add-topic no-standards`). No list of names is kept here.

The report is printed and never written to a file. This repository is public and most of the repositories the
report names are private: do not commit its output, and do not paste it in a pull request or a ticket. Counts are
fine.

`--run-tools <ref>` is the rehearsal. It takes `tools/` and `templates/` of this checkout at `<ref>` (a tag, a branch or a commit),
clones each adopter into a temporary directory, and runs the tools the way the adopter's workflows would, with the
defaults of the ref's major: `code_rules.py` for a caller of `python-lint`, with its `format-check`, `paths`,
`working-directory`, `silencers`, `project-ruff` and `ruff-version`, `check_standards.py` for a caller of
`standards-check`, with its `check-*` inputs, and `layering.py` for a caller of `layering` and `glossary.py` for a
caller of `glossary`, each in its `working-directory`. At a v3 ref every check is on unless the caller set it
`false`, so the rehearsal shows what an adopter meets once it has moved. A `checks` step counts as a caller of each
check it names, with the step's inputs. It prints pass or FAIL for each repository with the last line of each tool,
deletes the clones, and exits 1 when a repository fails. `debt` is a failure of `code_rules.py` in a repository that
lints in `mode: changed` (v2): its pull requests check only the files they touch, and at v3 it narrows `paths`
instead. Run it at the current tag first to see what fails already. `node-lint` is not rehearsed, and neither is
`reuse`, which never fails.

`code_rules.py` needs ruff. Where ruff is not installed the rehearsal stops and prints this command, which runs it
in Docker from the root of this repository:

```sh
GH_TOKEN="$(gh auth token)" docker run --rm -e GH_TOKEN \
  -e DEBIAN_FRONTEND=noninteractive -e PIP_ROOT_USER_ACTION=ignore \
  -v "$PWD:/standards:ro" -w /standards python:3.12-slim sh -c '
    apt-get -qq update && apt-get -qq install -y git gh >/dev/null &&
    python tools/ruff_version.py --install &&
    git config --global --add safe.directory /standards &&
    python tools/fleet.py --run-tools <ref>'
```

## Licence and security

PolyForm Noncommercial 1.0.0 (`LICENSE`): free for any non-commercial use; commercial use is not licensed.
Report a vulnerability privately, as `SECURITY.md` says.
