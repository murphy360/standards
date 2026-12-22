# Project management on GitHub

How a murphy360 project keeps its tickets, epics, labels and milestones. The ticket's shape is
`templates/ISSUE_TEMPLATE/ticket.md`. How an agent takes work is the shared text of `templates/AGENTS.md`. The
milestone description and its `RUN ORDER` are in the README, "Tickets and milestones". This page adds the rest. The
roadmap, which milestones exist and why, is `docs/roadmap.md`.

## Tickets

- One ticket is one piece of work and one pull request. It is the whole brief: whoever takes it needs nothing else.
- A ticket keeps every section of the template, with "none" where one has nothing to say.
- A ticket belongs to one milestone, and has its line in that milestone's `RUN ORDER` from the day it is filed. A
  ticket that is not in the order is not taken.
- An idea that comes up during other work becomes a ticket of its own. It does not grow the pull request in hand.
- A ticket is closed by its pull request (`Closes #N`), or by the owner with a comment that says why.

## Epics

- An epic groups tickets that only make sense together. It carries the `epic` label and lists its tickets, as
  GitHub sub-issues or as a checklist.
- An agent never takes an epic as work. It takes the tickets under it, in the milestone's `RUN ORDER`.
- The epic closes when its last ticket closes. Its own text says what "done" means for the whole.

## Labels

Every project has the same labels. `tools/repo-settings.sh` creates them from `templates/labels.json`, and updates
their color and description. It never deletes a label, so a project keeps labels of its own beside them.

| Label | Means |
|---|---|
| `feat`, `fix`, `docs`, `ci`, `deploy` | the kind of change, the same word as the branch prefix (`feat/...`) |
| `breaking` | a project or a user must act on this change; it waits for the next major version |
| `dependencies` | a dependency update, most often from Dependabot |
| `epic` | groups other tickets; never taken as work |
| `blocked` | waits on another ticket or an outside change, which a comment names |
| `owner-decision` | waits on a question to the owner |
| `owner-action` | a step only the owner can do |
| `queue` | a finished pull request, ready for the merge train |
| `priority:high`, `priority:medium`, `priority:low` | how much the ticket matters within its milestone |

The release notes group merged pull requests by the change labels (`templates/release.yml`). A pull request takes
the label of its kind, so it lands in the right section.

Priority does not reorder the work. The milestone's `RUN ORDER` is the order. Priority says what to move up when
the owner next edits that order, and what to drop when a milestone is cut short.

## Waiting on the owner: `owner-decision`

A ticket's "Owner decision" section lists what the owner reserves. When one of those is unclear, or a new question
comes up that only the owner can answer:

1. Ask in one comment on the ticket. One question, in plain words, with a recommendation.
2. Add the `owner-decision` label.
3. Take the next ticket in the `RUN ORDER`. Never guess the answer.

The next agent skips a ticket that carries `owner-decision`. The owner answers in a comment and removes the label.
The ticket is then open to take again, in its place in the order.

## Waiting on something else: `blocked`

A ticket that cannot start until another ticket merges, or until something outside the project changes, carries
`blocked`. A comment names what it waits on, with a link. An agent skips it, as it skips `owner-decision`. Whoever
clears the block removes the label.

## Steps only the owner can do: `owner-action`

Some steps need the owner: a settings page with no API, a key only the owner holds, a device in the owner's hands.
Before filing one, the agent checks two things: whether it can do the step itself after all, and whether the step is
already done. Only a step that is still needed, and that only the owner can do, becomes an `owner-action` issue:

- one issue, labelled `owner-action`, with an imperative title ("Turn on push protection in the settings page");
- the exact command to run, or the link to the page, and what to set there;
- how to check that it is done.

One issue covers a batch of identical steps, such as the same setting in seven repositories. The pull request that
needs the step links that issue. It does not carry the step in its own body, where it is lost once the pull request
merges. The owner closes the issue when the step is done.

## Closing a milestone

A milestone is done when every ticket in its `RUN ORDER` is closed. Before closing it:

1. Move each open ticket that is left to the next milestone, or to `Backlog`, and give it a line in that `RUN ORDER`.
2. Check that no ticket in it still carries `owner-decision` or `blocked`. Each one is answered, or moved.
3. Where the milestone is a release, the owner cuts it (`docs/roadmap.md`). An agent cuts a version only when
   the owner says so.
4. Close the milestone.
