#!/usr/bin/env bash
# @ref LLP 0137#dated-closure-and-pivot-gate — mechanical acceptance-pin validation
# Validates the 2026-07-21 LLP 0137/0138 acceptance record: no unresolved
# placeholders, pinned section digest matches the live contract text, pinned
# headings exist, and the recorded content-commit blobs match the record.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REC="$REPO_ROOT/llp/acceptance-records/2026-07-21-llp-0137-0138-acceptance.md"
D0137="llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md"
D0138="llp/0138-project-convergence-reset.plan.md"

fail() { echo "FAIL: $*" >&2; exit 1; }
note() { echo "ok: $*"; }

[ -f "$REC" ] || fail "acceptance record missing: $REC"

if grep -q "PIN_" "$REC"; then
  fail "unresolved PIN_ placeholder in acceptance record"
fi
note "no unresolved placeholders"

# Pinned Stock-KMI contract section digest must match the live 0137 text.
live_digest="$(awk '/^### Stock-KMI kernel-module contract/{f=1} f&&/^### Vendor-island admission gates/{exit} f' \
  "$REPO_ROOT/$D0137" | shasum -a 256 | cut -d' ' -f1)"
grep -q "$live_digest" "$REC" \
  || fail "Stock-KMI section digest mismatch: live=$live_digest (contract text drifted from the pinned revision)"
note "Stock-KMI contract section digest matches ($live_digest)"

# Pinned headings must exist in their documents.
grep -q '^### Stock-KMI kernel-module contract' "$REPO_ROOT/$D0137" \
  || fail "pinned heading missing in 0137"
for h in "## Attended Operating Model" "## Risk Posture" "## Resource Claims" \
         "## Claim Rules" "### Atomic Locks" "## Run Capsule Requirements" \
         "## Common Safety Rules"; do
  grep -q "^$h" "$REPO_ROOT/llp/0134-six-phone-d6-fleet-coordination.plan.md" \
    || fail "pinned 0134 safety heading missing: $h"
done
grep -q '^## First Rule: Find The Host Before The Phone' \
  "$REPO_ROOT/llp/0126-machine-and-device-landscape.guide.md" \
  || fail "pinned 0126 heading missing"
note "all pinned headings present"

# Recorded content commit must exist and its 0137/0138 blobs must match.
commit="$(sed -n 's/^| Acceptance content commit | `\([0-9a-f]\{7,40\}\)` |$/\1/p' "$REC")"
[ -n "$commit" ] || fail "content-commit pin not found in record"
git -C "$REPO_ROOT" cat-file -e "$commit^{commit}" 2>/dev/null \
  || fail "recorded content commit $commit does not exist"
for spec in "$D0137=LLP 0137 blob at acceptance" "$D0138=LLP 0138 blob at acceptance"; do
  path="${spec%%=*}" label="${spec#*=}"
  recorded="$(sed -n "s/^| $label | \`\([0-9a-f]\{40\}\)\` |$/\1/p" "$REC")"
  [ -n "$recorded" ] || fail "pin not found: $label"
  actual="$(git -C "$REPO_ROOT" rev-parse "$commit:$path")"
  [ "$recorded" = "$actual" ] || fail "$label mismatch: record=$recorded commit=$actual"
done
note "content-commit blob pins verified against $commit"

echo "PASS: acceptance pins valid"
