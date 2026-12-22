# Versions and releases

How a project that follows murphy360/standards numbers its versions, retires what it no longer wants, and writes
its release notes. The standard itself follows the same rules ("Versions" in the README).

## Which scheme

- **SemVer** (`vX.Y.Z`) for anything another project or person depends on: a library, a tool, an action, a
  reusable workflow, an API, a plugin interface. Its users pin a version and need to know what a new one breaks.
- **CalVer** (`vYYYY.M.N`, such as `v2026.12.0`) for a deployed app or service that nobody pins: a web app, a
  server, a bot. The version says when it shipped. `N` counts the releases of that month from 0. The month has no
  leading zero, so the tag still reads as SemVer to the tools that parse one.
- A service that also offers an API others call keeps SemVer for the API (its path or its schema says the major,
  such as `/v2/`) and may use either for its releases.

The tag is the version: `v` and the number, on the commit that was released. Pick one scheme per repository and
keep it.

## What goes in a patch, a minor and a major

A change is judged by what it does to the people who use the project, not by how much code it touched.

- **Patch** (`v1.4.2` to `v1.4.3`): a fix. Behaviour that was wrong becomes what the docs already said. Nobody
  has to change anything to take it.
- **Minor** (`v1.4.3` to `v1.5.0`): something new that nothing old depends on. A new option with a default that
  keeps today's behaviour, a new endpoint, a new command. A deprecation is announced in a minor.
- **Major** (`v1.5.0` to `v2.0.0`): anything a user must change to keep working. A removed or renamed option, a
  changed default, a new required input, a new check that fails what passed before, a stricter schema. When in
  doubt, it is a major.

Before `v1.0.0` a minor may break, and the release notes say so. A project reaches `v1.0.0` when someone else
depends on it.

A CalVer project has no majors. A change its users must act on gets the `breaking` label and a `Note:` line (below),
so the release notes say what to do.

## Deprecation

Nothing a user depends on disappears without warning.

1. **Announce it in a minor.** The old way keeps working. It warns where it can (a log line, a CI annotation, a
   message on the command line), and the warning names what to use instead. The docs mark it deprecated, and the
   release notes say so.
2. **Remove it no earlier than the next major.** One major later is the earliest. A project may wait longer.
3. **The major's release notes carry a migration section.** It lists every removal and every changed default,
   each with what a user must change, in the order they should do it. The README of this repository keeps one per
   major ("From v2 to v3") as the example.

## Release notes are GitHub Releases

The changelog of a project is its GitHub Releases. No project keeps a hand-edited `CHANGELOG.md`: parallel pull
requests that each add a line to it conflict, and it drifts from what was released.

GitHub writes the notes from the pull requests merged since the last release. `.github/release.yml`, copied from
`templates/release.yml` (`tools/sync_templates.py --all` copies it), sorts them into sections by label:

| Label | Section |
|---|---|
| `breaking` | Breaking changes |
| `feat` | New features |
| `fix` | Fixes |
| `deploy` | Deployment |
| `docs` | Documentation |
| `ci` | CI and tooling |
| `dependencies` | Dependencies (Dependabot adds this label itself) |
| anything else | Other changes |

A pull request goes in the first section whose label it has, so a breaking feature shows once, under "Breaking
changes". The labels are the standard set (`templates/labels.json`), and they follow the branch prefixes of
`AGENTS.md` (`feat/`, `fix/`, `docs/`, `ci/`, `deploy/`). Nothing is excluded: every merged pull request is a change
someone may need to read about. The title of each pull request is its line in the notes, so write it for the person who
installs the release.

## Deployer notes

A commit carries a `Note:` line for anything the deployer must do (`AGENTS.md`, "Definition of done"): a new
setting, a migration to run, a secret to add. The pull request that holds it gets the `deploy` label, so it lands in
the "Deployment" section, and the release puts the notes themselves at the top, where nobody misses them.

The releaser finds them in the commits since the last release:

```sh
git log v1.4.3..HEAD --format=%B | grep '^Note:'
```

and puts them, with the migration section of a major, above the generated notes:

```sh
gh release create v1.5.0 --generate-notes --notes-file before-you-deploy.md
```

`gh` puts the text of `--notes-file` above the notes it generates. A release with no `Note:` line needs no file.

## Cutting a release

- Release from the default branch, at a commit whose CI passed.
- Publish the release from the Releases page or with `gh release create`. Either one creates the tag. A version tag
  (`vX.Y.Z`) is never moved or reused once published: a wrong release is fixed by the next one.
- A project that publishes a major tag for its users (`v3` beside `v3.2.1`) moves it only to a release whose CI
  passed, as this repository's `release.yml` workflow does.
