# The roadmap

A murphy360 project keeps its roadmap in its GitHub milestones, and nowhere else. This page says how. The rules for
tickets, labels and closing a milestone are in `docs/project-management.md`.

## Milestones are releases

- Each milestone is one release, named by its version: `v1.3`, `v2.0`. Its tickets are what that release holds.
- A milestone whose release breaks something a user or a project relies on is the next major version. Its tickets
  carry the `breaking` label, and the release notes say what to change.
- One more milestone, `Backlog`, holds the tickets no release has taken yet. It is never closed.
- A milestone may carry a due date when the owner gives one. It is a target, not a promise.
- The description says what the release is for, then its `RUN ORDER` (README, "Tickets and milestones").

Moving a ticket from `Backlog` into a release milestone is the decision to ship it in that release. Moving it out
again is the decision not to.

## The roadmap is the list of open milestones

The open milestones, in version order, are the roadmap. GitHub shows them at `/milestones`, with each one's open and
closed tickets. Nobody writes them down twice.

A project does not keep a hand-edited `ROADMAP.md`. Such a file drifts from the milestones within weeks, and then a
reader cannot tell which one is true. Where a project wants a page, the page links to the milestones, or is made from
them by a tool on each run.

## From milestone to release

When the last ticket of a release milestone closes, the owner cuts the release from `main`. GitHub drafts its notes
from the merged pull requests, grouped by their change labels (`templates/release.yml`). The milestone is then
closed (`docs/project-management.md`, "Closing a milestone").

## A board across projects

A GitHub Projects board may sit on top, to see several projects' work in one place. It reads the issues and their
milestones. It does not keep a state of its own: no "release" field that repeats the milestone, no status column
that disagrees with the labels. Where the board and a milestone differ, the milestone is right, and the board is
fixed.
