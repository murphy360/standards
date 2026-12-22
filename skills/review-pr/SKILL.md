---
name: review-pr
description: Review a pull request in a project that follows murphy360/standards against its ticket and the definition of done. Covers the acceptance checklist, tests, silencer reasons, test fixture privacy, docs in the same pull request, and the commit and body. Use when asked to review a pull request, or before merging one.
---

# Review a pull request

The definition of done is in the shared text of `templates/AGENTS.md`. CI checks what a tool can see. A review checks
the rest.

## Read

1. The linked ticket (`Closes #N`), all of it: "What to build", "Acceptance", "Out of scope", "Owner decision".
2. The diff: `gh pr diff <n>`, and the files list: `gh pr view <n> --json files`.
3. The CI run: `gh pr checks <n>`.

## Check

- **One ticket.** The diff holds only that ticket's files. Work outside "What to build" is a ticket of its own.
- **Acceptance.** Verify each line of the checklist yourself, from the diff or by running it. Do not take the PR
  body's word for it.
- **Owner decisions.** Nothing the ticket reserves was decided in the pull request.
- **Tests.** Every new behaviour has a unit test. No test was removed, skipped or weakened to make CI pass. The tool
  cannot see a weakened assertion; the review can.
- **Silencers.** Each `skip`, `xfail`, `# type: ignore`, `# pragma: no cover` or `# shellcheck disable=` carries a
  reason, and the reason is a good one (README, "The rules"). No `# noqa` and no `eslint-disable` comment. A narrowed
  `paths` or `include` has its reason beside it.
- **Fixtures.** A test fixture is made up, never a saved response from a real account. It holds no personal data: no
  real name, address, email, phone number, birth date, account or record number, location, health, school or money
  record.
- **Secrets.** None in the code, the tests, the commits or the body.
- **Docs in the same pull request.** The spec for the area, the user manual, and a how-to line where the project has
  them. Written for the reader, not the developer. A pull request that changes behaviour and no doc is not done.
- **Commit and body.** The first line says what changed in plain words. The body says why and has `Closes #N`. A
  `Note:` line names anything the deployer must do, and the pull request then carries the `deploy` label. The body
  fills every section of the pull request template.
- **Label.** The change kind (`feat`, `fix`, `docs`, `ci`, `deploy`), and `breaking` where a user must act. The
  release notes sort by it (`templates/release.yml`).
- **Style.** Prose in short sentences, one idea each, no em-dashes.

## Report

1. Leave findings as review comments on the lines they concern. Say what is wrong and what would fix it.
2. Request changes for a failed check above. Approve only when every one passes.
3. A question for the owner goes on the ticket, with the `owner-decision` label, not in the review.
4. Merging is the implement-ticket skill's last step: required checks green, squash or `queue`, never `--admin`.
