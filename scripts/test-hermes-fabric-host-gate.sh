#!/usr/bin/env bash
# Host-only fixtures for the bounded Hermes/Fabric dependency and builder gate.
#
# @ref LLP 0138#bounded-hermesfabric-gate — unresolved supply-chain inputs and
# unavailable OCI execution must remain named failures in the mandatory gate.
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"
export PYTHONDONTWRITEBYTECODE=1

test_tmp="$(mktemp -d "${TMPDIR:-/tmp}/expose-hermes-fabric-gate.XXXXXX")"
trap 'rm -rf "$test_tmp"' EXIT

python3 -m unittest discover \
  -s tools/hermes-fabric-gate \
  -p 'test_*.py' >"$test_tmp/unittest.log" 2>&1

python3 tools/hermes-fabric-gate/verify.py \
  --phase static >"$test_tmp/static.log"
grep -q '^hermes_fabric_gate_verifier=PASS$' "$test_tmp/static.log"

set +e
python3 tools/hermes-fabric-gate/verify.py \
  --phase build-ready >"$test_tmp/build-ready.log" 2>&1
build_ready_status=$?
set -e
if [[ "$build_ready_status" -ne 2 ]]; then
  cat "$test_tmp/build-ready.log" >&2
  echo "build-ready verifier did not stop at the unresolved input boundary" >&2
  exit 1
fi
if [[ "$(grep -c '^error=build-ready blocker: .*UNSET$' "$test_tmp/build-ready.log")" -ne 4 ]]; then
  cat "$test_tmp/build-ready.log" >&2
  echo "build-ready verifier did not name exactly the four unresolved inputs" >&2
  exit 1
fi

bash tools/hermes-fabric-gate/tests/test-builder-preflight.sh \
  >"$test_tmp/builder-preflight.log" 2>&1

echo "PASS  hermes-fabric-host-gate static, artifact, and builder fixtures"
