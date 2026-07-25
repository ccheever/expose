#!/usr/bin/env bash
# @ref LLP 0138#workstream-d-establish-one-engineering-verification-spine —
# the mandatory host gate must handle an over-ARG_MAX corpus and must not turn
# classifier launch or parse failures into a false PASS or dirty its checkout.
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

test_tmp="$(mktemp -d "${TMPDIR:-/tmp}/expose-dev-stage0-gate.XXXXXX")"
trap 'rm -rf "$test_tmp"' EXIT

baseline="$test_tmp/baseline.txt"
large_json_path="$test_tmp/large.json"
log="$test_tmp/gate.log"
printf '# empty test baseline\n' >"$baseline"

python3 - "$large_json_path" <<'PY'
import json
import sys

# This is larger than Linux's usual ARG_MAX. Successful manifests model the
# real corpus size without making the classifier emit a multi-megabyte result.
manifests = [
    {"recipe": "/fixtures/large-%05d.rc" % index, "errors": []}
    for index in range(60000)
]
manifests.append({"recipe": "/fixtures/new-failure.rc", "errors": ["fixture"]})
with open(sys.argv[1], "w", encoding="utf-8") as output:
    json.dump({"manifests": manifests}, output)
PY

large_json="$(<"$large_json_path")"
classification="$(
  python3 tools/stage0-check/compare_baseline.py "$baseline" <<<"$large_json"
)"
expected=$'NEW:new-failure.rc\nSTALE:'
if [[ "$classification" != "$expected" ]]; then
  printf 'large-input classification mismatch: %q\n' "$classification" >&2
  exit 1
fi

# Source the gate so its classifier seam can model execve/parse failures
# without recursively running the complete developer command.
source "$repo_root/dev"

# Linux pytest collection imports repository modules. The verification spine
# must suppress bytecode caches so a clean admitted checkout remains clean.
mkdir "$test_tmp/python-import"
printf 'VALUE = 1\n' >"$test_tmp/python-import/gate_fixture.py"
PYTHONPATH="$test_tmp/python-import" python3 -c 'import gate_fixture'
if [[ -d "$test_tmp/python-import/__pycache__" ]]; then
  echo "dev gate allowed Python to write an untracked bytecode cache" >&2
  exit 1
fi

compare_stage0_recipe_baseline() {
  command "$test_tmp/classifier-does-not-exist"
}
PASS=0
FAIL=0
SKIP=0
check_stage0 >"$log" 2>&1
if [[ "$FAIL" -ne 1 ]] ||
   ! grep -qF 'FAIL  stage0-recipes (baseline classifier errored)' "$log" ||
   grep -qF 'PASS  stage0-recipes' "$log"; then
  cat "$log" >&2
  echo "classifier launch failure did not fail the host gate honestly" >&2
  exit 1
fi

compare_stage0_recipe_baseline() {
  python3 tools/stage0-check/compare_baseline.py "$1" </dev/null
}
PASS=0
FAIL=0
SKIP=0
check_stage0 >"$log" 2>&1
if [[ "$FAIL" -ne 1 ]] ||
   ! grep -qF 'FAIL  stage0-recipes (baseline classifier errored)' "$log" ||
   grep -qF 'PASS  stage0-recipes' "$log"; then
  cat "$log" >&2
  echo "classifier parse failure did not fail the host gate honestly" >&2
  exit 1
fi

echo "PASS  dev-stage0-recipe-gate large-input and classifier-failure regressions"
