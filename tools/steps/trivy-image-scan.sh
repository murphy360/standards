#!/usr/bin/env bash
# trivy on one built image: image.yml's scan step. The image is the one tools/images/Dockerfile.trivy pins by tag
# and digest (image-ref.sh). Severity and --ignore-unfixed come from the workflow inputs through the environment.
#
#   TRIVY_IMAGE_REF=ghcr.io/org/service@sha256:… TRIVY_SEVERITY=CRITICAL,HIGH TRIVY_IGNORE_UNFIXED=true \
#     trivy-image-scan.sh
#
# It needs the Docker socket so trivy can read an image that buildx loaded or pushed.
set -euo pipefail
: "${TRIVY_IMAGE_REF:?TRIVY_IMAGE_REF is the image reference to scan}"
: "${TRIVY_SEVERITY:=CRITICAL,HIGH}"
: "${TRIVY_IGNORE_UNFIXED:=true}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
image="$(sh "$here/../image-ref.sh" trivy)"
args=(image --severity "$TRIVY_SEVERITY" --exit-code 1 --skip-version-check)
if [ "$TRIVY_IGNORE_UNFIXED" = true ]; then
  args+=(--ignore-unfixed)
fi
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock "$image" "${args[@]}" "$TRIVY_IMAGE_REF"