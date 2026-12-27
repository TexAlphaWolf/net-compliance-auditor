#!/usr/bin/env bash
# End to end for the netdrift image: version, rule count, a finding, the exit codes. Needs a built image.
# Usage: tools/docker_e2e.sh [image]
set -euo pipefail
IMG="${1:-netdrift}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SECURE=(--rm --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges --network none)
MOUNT=(-v "${ROOT}/bench:/bench:ro")

run() { docker run "${SECURE[@]}" "${MOUNT[@]}" "$IMG" "$@"; }

test "$(docker run --rm "$IMG" --version)" = "netdrift 1.0.0"

rules="$(run policy | head -1)"
case "$rules" in
    "17 rules") ;;
    *) echo "unexpected rule count: $rules"; exit 1 ;;
esac

run check /bench/samples/core-sw01.conf --fail-on none | grep -q NDC001

# a config with critical findings fails the gate; a clean one passes; a missing path is a usage error
set +e
run check /bench/samples/core-sw01.conf --fail-on critical >/dev/null; test $? -eq 1 || { echo "expected exit 1"; exit 1; }
run check /bench/samples/core-sw02.conf --fail-on info >/dev/null; test $? -eq 0 || { echo "expected exit 0"; exit 1; }
run check /bench/missing.conf >/dev/null 2>&1; test $? -eq 2 || { echo "expected exit 2"; exit 1; }
set -e

echo "docker e2e ok"
