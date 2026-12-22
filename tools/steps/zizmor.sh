#!/usr/bin/env bash
# zizmor on the project's workflows and local actions: the zizmor part of the `checks` action when a project names
# it in checks. The image is the one tools/images/Dockerfile.zizmor pins by tag and digest. A version, given as the
# one argument, is another release by its tag (image-ref.sh).
#
#   zizmor.sh            # the pinned release
#   zizmor.sh 1.33.0     # that release
#
# It runs read-only in the root of the project's checkout. Missing .github/workflows and actions: nothing runs, and
# it passes.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
image="$(sh "$here/../image-ref.sh" zizmor "${1:-}")"
targets=()
[ -d .github/workflows ] && targets+=(.github/workflows)
[ -d actions ] && targets+=(actions)
if [ "${#targets[@]}" -eq 0 ]; then
  exit 0
fi
docker run --rm --network none -v "$PWD:/repo:ro" -w /repo -e ZIZMOR_OFFLINE=1 "$image" --offline "${targets[@]}"