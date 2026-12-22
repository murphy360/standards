---
name: implement-ticket
description: Take the next ticket from a milestone's RUN ORDER in a project that follows murphy360/standards, build it in a scratch worktree, and see its one pull request through to merge. Use when asked to work on a ticket or on "the next ticket in the milestone".
---

# Implement a ticket

The rules are the shared text of the project's `AGENTS.md` (`templates/AGENTS.md`). This is the order to apply them.
Where the two differ, `AGENTS.md` wins.

## Pick the ticket

1. Read the milestone description. Its `RUN ORDER` is the order of work (README, "Tickets and milestones").
2. Take the first open ticket in it that:
   - is not assigned to the owner;
   - is not an `epic` (take the tickets under it instead);
   - carries neither `owner-decision` nor `blocked`.
   A ticket that is not in the `RUN ORDER` is not taken.
3. Read the whole ticket, comments included, and every file its "Read first" names.
4. Read "Owner decision". With "none", nothing is reserved. If a reserved decision is unclear, or a new question
   only the owner can answer comes up:
   - ask in one comment, one question in plain words, with a recommendation;
   - add the `owner-decision` label;
   - take the next ticket. Never guess (`docs/project-management.md`).
5. Say on the ticket, in one comment, that you started and which branch.

## Build

1. Never change the branch of the main checkout. Work in a scratch worktree from `origin/main`:
   `git worktree add -b <type>/<short-name> /tmp/<project>-wt/<short-name> origin/main`.
   The type is `feat`, `fix`, `docs`, `ci` or `deploy`, the same word as the change label.
2. Do exactly "What to build" and "Acceptance". An idea outside them becomes a ticket of its own.
3. Add a unit test for every new behaviour. Run the tests in the project's Docker image, under your own image tag.
4. Update the docs the ticket names in the same pull request.
5. Never `git stash`. Never reset onto a base that moved on: merge the base in.

## Open the pull request

1. Commit: the first line says what changed in plain words, the body says why, then `Closes #N`. Add a `Note:` line
   for anything the deployer must do.
2. Check the diff holds only this ticket's files: `git diff --stat origin/main...HEAD`.
3. Run `pre-commit run --all-files`. What passes there passes the lint in CI.
4. Push and open a draft: `gh pr create --draft --base main`. Fill in every section of the pull request template.
   Add the change label (`feat`, `fix`, ...), and `deploy` when there is a `Note:` line. Comment the link on the
   ticket.
5. Once the tests and the lint are green locally, mark it ready once: `gh pr ready`. After that, push only to fix a
   CI failure or a review comment, and batch the fixes into one push.
6. Remove the worktree.

## Merge

1. Wait for CI. A red check caused by the change is fixed in this pull request.
2. A green pull request whose required checks pass is merged:
   - where the project has a merge train, add its label (`queue`) and let the train test and merge it;
   - otherwise squash-merge it: `gh pr merge <n> --squash`.
3. Never use `--admin`, never enable auto-merge, never push to main.
4. Leave the merge to the owner only when the ticket, a decision in it, or the project's `AGENTS.md` reserves it.
