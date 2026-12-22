#!/usr/bin/env bash
# The CPU limit of a job on a shared machine: test-docker.yml's and image.yml's `cpus` input, a number of CPUs as
# `docker run --cpus` takes it (1, 2, 1.5). It checks the number and writes the buildx builder's driver options to
# $GITHUB_OUTPUT as `driver-opts`, one per line, the form docker/setup-buildx-action reads. The docker-container
# driver takes no `cpus` option, only the CFS pair: cpu-period, and cpu-quota as that period times the CPUs.
# https://docs.docker.com/build/builders/drivers/docker-container/ (the driver options, under "Synopsis")
#
#   CPUS=2 cpu-limit.sh   # driver-opts: cpu-period=100000 and cpu-quota=200000
#
# Empty CPUS writes an empty `driver-opts`: the builder has no limit, as before the input existed.
set -euo pipefail
: "${GITHUB_OUTPUT:?GITHUB_OUTPUT is the step output file}"
cpus="${CPUS:-}"
period=100000
if [ -z "$cpus" ]; then
  echo "driver-opts=" >> "$GITHUB_OUTPUT"
  exit 0
fi
if ! [[ "$cpus" =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
  echo "::error::cpus must be a number of CPUs, such as 2 or 1.5; got '$cpus'."
  exit 1
fi
# The kernel takes no quota under 1 ms, so the least is 0.01 of a CPU.
quota="$(awk -v c="$cpus" -v p="$period" 'BEGIN { printf "%d", c * p + 0.5 }')"
if [ "$quota" -lt 1000 ]; then
  echo "::error::cpus must be at least 0.01; got '$cpus'."
  exit 1
fi
{
  echo "driver-opts<<CPU_LIMIT_EOF"
  echo "cpu-period=$period"
  echo "cpu-quota=$quota"
  echo "CPU_LIMIT_EOF"
} >> "$GITHUB_OUTPUT"
echo "CPU limit: $cpus CPUs (cpu-period=$period, cpu-quota=$quota)"
