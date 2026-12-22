#!/usr/bin/env bash
# Applies the repository settings every murphy360 project keeps: squash merge only, auto-merge and "Update branch"
# on, Dependabot security updates on, secret scanning and push protection on where GitHub offers them, and two
# rulesets:
#   templates/rulesets/main.json: pull request required, linear history, no force push, the "result" job required,
#     and the code owner's review of a change to a file CODEOWNERS names. The owner can merge a pull request past a
#     failed check, but a direct push to main is refused for everyone.
#   templates/rulesets/version-tags.json: only the owner can create, move or delete a v* tag.
# Last, the standard labels (templates/labels.json): a missing one is created, and one whose color or description
# differs is updated. A label the file does not name is left as it is: nothing is ever deleted.
#
# The bypass actor is a User (murphy360's numeric GitHub id), not a RepositoryRole: these are personal
# repositories, and GitHub's own schema says "OrganizationAdmin is not applicable for personal repositories".
#
#   tools/repo-settings.sh <owner>/<repo> [--dry-run] [--ruleset <path>]... [--release-app <app-id>]
#                          [--labels <path> | --no-labels]
#
# `--ruleset` replaces the two default rulesets; give it more than once to apply several. `--release-app` lets that
# GitHub App (an agent's own identity, tools/agent_app.py) past every tag ruleset too, so it can cut a version.
# `--labels` syncs the labels of another file in the same shape; `--no-labels` leaves the labels alone. Needs `gh`,
# authenticated with admin rights on the target repository, and `jq`. `--dry-run` prints what would be sent, without
# calling the API: it cannot see the labels the repository has, so it plans a create for each one.
set -euo pipefail

usage() {
  echo "Usage: $0 <owner>/<repo> [--dry-run] [--ruleset <path>]... [--release-app <app-id>]" \
    "[--labels <path> | --no-labels]" >&2
  exit 1
}

[ $# -ge 1 ] || usage
repo="$1"
shift

dry_run=0
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ruleset_paths=()
release_app=""
labels_path="$script_dir/../templates/labels.json"
sync_labels=1

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run)
      dry_run=1
      shift
      ;;
    --ruleset)
      [ $# -ge 2 ] || usage
      ruleset_paths+=("$2")
      shift 2
      ;;
    --release-app)
      [ $# -ge 2 ] || usage
      case "$2" in
        '' | *[!0-9]*) usage ;;
      esac
      release_app="$2"
      shift 2
      ;;
    --labels)
      [ $# -ge 2 ] || usage
      labels_path="$2"
      shift 2
      ;;
    --no-labels)
      sync_labels=0
      shift
      ;;
    *)
      usage
      ;;
  esac
done

case "$repo" in
  */*) ;;
  *) usage ;;
esac

if [ "${#ruleset_paths[@]}" -eq 0 ]; then
  ruleset_paths=(
    "$script_dir/../templates/rulesets/main.json"
    "$script_dir/../templates/rulesets/version-tags.json"
  )
fi

for ruleset_path in "${ruleset_paths[@]}"; do
  [ -f "$ruleset_path" ] || {
    echo "ruleset file not found: $ruleset_path" >&2
    exit 1
  }
done

if [ "$sync_labels" -eq 1 ]; then
  [ -f "$labels_path" ] || {
    echo "labels file not found: $labels_path" >&2
    exit 1
  }
  command -v jq >/dev/null || {
    echo "jq is needed to sync the labels (or pass --no-labels)" >&2
    exit 1
  }
  jq -e 'type == "array" and all(.[]; (.name | type) == "string" and (.color | type) == "string"
    and (.description | type) == "string")' "$labels_path" >/dev/null || {
    echo "labels file is not a list of {name, color, description}: $labels_path" >&2
    exit 1
  }
fi

# api METHOD PATH [JSON_BODY]: calls `gh api`, or prints what it would send with --dry-run.
api() {
  local method="$1" path="$2" body="${3:-}"
  if [ "$dry_run" -eq 1 ]; then
    printf 'DRY RUN: gh api --method %s %s\n' "$method" "$path"
    [ -z "$body" ] || printf '%s\n' "$body"
    return 0
  fi
  if [ -n "$body" ]; then
    printf '%s' "$body" | gh api --method "$method" "$path" --input -
  else
    gh api --method "$method" "$path"
  fi
}

echo "Repository settings: squash merge only, auto-merge and \"Update branch\" on"
api PATCH "repos/$repo" '{
  "allow_squash_merge": true,
  "allow_merge_commit": false,
  "allow_rebase_merge": false,
  "allow_auto_merge": true,
  "allow_update_branch": true
}'

echo "Dependabot: vulnerability alerts on"
api PUT "repos/$repo/vulnerability-alerts"

echo "Dependabot: automated security fixes on"
api PUT "repos/$repo/automated-security-fixes"

# GitHub's own secret scanning and push protection. GitHub offers them on a public repository, and on a private one
# only to an organization that pays for Secret Protection: a private repository on a personal account gets
# neither, and the API refuses. That is a warning, not a failure: the settings after it still apply, and the
# gitleaks hook and secret-scan.yml are what cover such a repository.
# enable_security FEATURE LABEL: turns one security_and_analysis feature on, or warns and carries on.
enable_security() {
  local feature="$1" label="$2"
  echo "$label on, where GitHub offers it"
  api PATCH "repos/$repo" "{
  \"security_and_analysis\": {
    \"$feature\": {\"status\": \"enabled\"}
  }
}" || echo "warning: GitHub refused to turn on $label for $repo (README, \"The rules\", says where it is offered)" >&2
}

enable_security secret_scanning "Secret scanning"
enable_security secret_scanning_push_protection "Push protection"

# apply_ruleset PATH: creates the ruleset, or replaces the one of the same name.
apply_ruleset() {
  local path="$1" name body existing_id=""
  name="$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['name'])" "$path")"
  # A tag ruleset also lets the release App through, when one is named.
  body="$(
    python3 - "$path" "$release_app" <<'PY'
import json, sys
data = json.load(open(sys.argv[1]))
if sys.argv[2] and data.get("target") == "tag":
    data.setdefault("bypass_actors", []).append(
        {"actor_id": int(sys.argv[2]), "actor_type": "Integration", "bypass_mode": "always"}
    )
print(json.dumps(data, indent=2))
PY
  )"
  echo "Ruleset '$name' from $path"

  if [ "$dry_run" -eq 0 ]; then
    existing_id="$(
      gh api "repos/$repo/rulesets" 2>/dev/null \
        | jq -r --arg name "$name" '.[] | select(.name == $name) | .id' \
        | head -n 1
    )" || existing_id="" # no list (no access, no rulesets API): create it
  fi

  if [ -n "$existing_id" ]; then
    api PUT "repos/$repo/rulesets/$existing_id" "$body"
  else
    api POST "repos/$repo/rulesets" "$body"
  fi
}

for ruleset_path in "${ruleset_paths[@]}"; do
  apply_ruleset "$ruleset_path"
done

# sync_labels_from PATH: creates each label of the file the repository lacks, and updates one whose color or
# description differs. GitHub matches label names without case, so this does too. A label the file does not name is
# never touched.
sync_labels_from() {
  local path="$1" existing="[]" count i want name color description current body
  echo "Labels from $path"

  if [ "$dry_run" -eq 0 ]; then
    # A failed list is not fatal: every label is then created, and a create GitHub refuses because the label
    # exists falls back to an update.
    existing="$(gh api --paginate "repos/$repo/labels?per_page=100" 2>/dev/null | jq -s 'add // []')" || {
      echo "warning: could not list the labels of $repo; creating each, updating where it exists" >&2
      existing="[]"
    }
  fi

  count="$(jq 'length' "$path")"
  for ((i = 0; i < count; i++)); do
    want="$(jq -c --argjson i "$i" '.[$i] | {name, color: (.color | ltrimstr("#") | ascii_downcase), description}' "$path")"
    name="$(jq -r '.name' <<<"$want")"
    color="$(jq -r '.color' <<<"$want")"
    description="$(jq -r '.description' <<<"$want")"
    body="$(jq -c '{new_name: .name, color, description}' <<<"$want")"
    current="$(
      jq -c --arg name "$name" \
        'map(select((.name | ascii_downcase) == ($name | ascii_downcase))) | .[0] // empty' <<<"$existing"
    )"

    if [ -z "$current" ]; then
      echo "Label '$name': create"
      api POST "repos/$repo/labels" "$want" || {
        echo "warning: GitHub refused to create label '$name'; updating it instead" >&2
        api PATCH "repos/$repo/labels/$(jq -rn --arg name "$name" '$name | @uri')" "$body"
      }
      continue
    fi

    if jq -e --arg name "$name" --arg color "$color" --arg description "$description" \
      '.name == $name and (.color | ascii_downcase) == $color and (.description // "") == $description' \
      <<<"$current" >/dev/null; then
      echo "Label '$name': up to date"
      continue
    fi

    echo "Label '$name': update"
    api PATCH "repos/$repo/labels/$(jq -r '.name | @uri' <<<"$current")" "$body"
  done
}

if [ "$sync_labels" -eq 1 ]; then
  sync_labels_from "$labels_path"
fi

if [ "$dry_run" -eq 1 ]; then
  echo "Done (dry run: nothing was changed)"
else
  echo "Done"
fi
