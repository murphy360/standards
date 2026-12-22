---
name: write-ticket
description: Write a ticket for a project that follows murphy360/standards, in the shape of its ticket template and the house prose style, and give it a line in its milestone's RUN ORDER. Use when asked to file, write or open a ticket, or when an idea that came up during other work needs one.
---

# Write a ticket

A ticket is one piece of work and one pull request. It is the whole brief: whoever takes it needs nothing else
(`docs/project-management.md`).

## Before writing

1. Search the open and closed issues for the same work. Comment on a match instead of filing a second one.
2. Pick the milestone: a release, or `Backlog` (`docs/roadmap.md`).
3. Split work that would need two pull requests into two tickets. Group tickets that only make sense together under
   an `epic`.

## Write it

Use the sections of `templates/ISSUE_TEMPLATE/ticket.md` (the project's `.github/ISSUE_TEMPLATE/ticket.md`), in order.
Keep every section. Write "none" where one has nothing to say.

- **Problem**: the owner's direction, quoted, with its date. Otherwise what is wrong or missing, and for whom.
- **What to build**: a short list of what exists when this is done.
- **App or UI update**: "yes" with the screens and what changes on each, or "no" with one line why.
- **Acceptance**: a checklist someone else can verify without asking.
- **For the implementer**: "Read first", "Build", "Tests", "Docs" and "Done". "Done" says what the one pull request
  holds and what is left to the owner.
- **Out of scope**: what this leaves alone, with the ticket that covers it.
- **Owner decision**: each decision the owner reserves, with a recommendation. "none" reserves nothing.

House style: short sentences, one idea per sentence, plain words, no em-dashes. Name files and commands in
backticks. Never put a secret or personal data in a ticket. In a public repository, write in generic terms.

## File it

1. Create the issue. The title says what changes, in plain words:
   `gh issue create --title "<title>" --body-file ticket.md --milestone "<milestone>"`.
2. Add labels from the standard set (`templates/labels.json`): the change kind (`feat`, `fix`, `docs`, `ci`,
   `deploy`), `breaking` where a user must act, a `priority:` label, and `epic`, `blocked` or `owner-decision`
   where they apply.
3. Give it a line in the milestone's `RUN ORDER` the day it is filed. A ticket not in the order is not taken.
   `gh` has no milestone command, so set the description through the API:
   - read it: `gh api repos/<owner>/<repo>/milestones/<number> --jq .description > milestone.txt`;
   - add `N. #<number> <title>` in its place in the list;
   - write it: `gh api -X PATCH repos/<owner>/<repo>/milestones/<number> -F description=@milestone.txt`.
4. For an epic, list its tickets as sub-issues or as a checklist.
