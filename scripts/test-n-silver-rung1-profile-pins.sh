#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd -P)"
checker="$repo_root/tools/llp0151/n-silver-rung1-exact-touch-v1/check_profile_identity_pins.py"
runbook="$repo_root/docs/nothing-rung1-n-silver-attended-run.md"
test_root="$(mktemp -d)"
trap 'rm -rf "$test_root"' EXIT

python3 "$checker"

bad_runbook="$test_root/stale-runbook.md"
stale_sha="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
sed \
  "s/^export EXPECTED_BOOT_SHA256=.*/export EXPECTED_BOOT_SHA256=$stale_sha/" \
  "$runbook" >"$bad_runbook"

if python3 "$checker" --runbook "$bad_runbook" >/dev/null 2>&1; then
  echo "checker accepted a stale runbook boot-image pin" >&2
  exit 1
fi

echo "profile identity pin checks passed"
