#!/usr/bin/env bash
# hadolint on every tracked Dockerfile*: the hadolint part of the `checks` action when a project names it in checks.
# The image is the one tools/images/Dockerfile.hadolint pins by tag and digest. A version, given as the one argument,
# is another release by its tag (image-ref.sh).
#
#   hadolint.sh            # the pinned release
#   hadolint.sh v2.13.0    # that release
#
# It runs read-only in the root of the project's checkout. No tracked Dockerfile*: nothing runs, and it passes.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
image="$(sh "$here/../image-ref.sh" hadolint "${1:-}")"
mapfile -d '' -t files < <(git ls-files -z 'Dockerfile*' || true)
if [ "${#files[@]}" -eq 0 ]; then
  exit 0
fi
for file in "${files[@]}"; do
  docker run --rm --network none -v "$PWD:/repo:ro" -w /repo "$image" "$file"
done