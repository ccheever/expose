# 20260504T131755Z P-MUSTANG 018 Supplier Reviewer Gate

Lane: `P-MUSTANG`
Status: ready; no phone run
Attention: no-device reviewer hardening

## Result

P-MUSTANG 018 is meant to answer supplier/deferred-probe/device-link and
DisplayPort-altmode possibilities, but the wrapper reviewer only printed those
booleans. It did not require the supplier-refresh retained files to exist.

The shared 018 reviewer now has an opt-in
`REQUIRE_018_SUPPLIER_REFRESH_FILES=yes` mode. The P-MUSTANG wrapper enables it
by default, so a Porcelain 018 review now fails if retained supplier/deferred,
device-link, or DP-altmode discriminator files are missing. The shared P-GREEN
reviewer remains opt-in so existing Green 018 artifacts are not silently
reclassified.

This also fixed a review-reporting bug: missing retained files are now
accumulated as gaps instead of exiting immediately under `set -e`, so failed
reviews print the final `gap_count` and `result`.

## Verification

```text
bash -n scripts/review-p-green-module-bind-audit-018.sh scripts/review-p-mustang-module-bind-audit-018.sh scripts/test-p-mustang-018-reviewer-supplier-files.sh
git diff --check -- scripts/review-p-green-module-bind-audit-018.sh scripts/review-p-mustang-module-bind-audit-018.sh scripts/test-p-mustang-018-reviewer-supplier-files.sh
./scripts/test-p-mustang-018-reviewer-supplier-files.sh
```

Fixture output:

```text
PASS supplier_refresh_complete
PASS supplier_refresh_missing_file_blocks
PASS shared_reviewer_supplier_refresh_opt_in
```

Build-machine verification after syncing `/home/ccheever/projects/expose-p-mustang-main`
to `7cdd4ac`:

```text
PASS supplier_refresh_complete
PASS supplier_refresh_missing_file_blocks
PASS shared_reviewer_supplier_refresh_opt_in
PASS ready status=READY_FOR_018_ATTENDED_EXECUTE gaps=0
PASS operator_unavailable status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING gaps=1
PASS missing_lock status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS expired_claim status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=6
```

The post-sync no-device status sample is:

```text
/tmp/p-mustang-build-machine-status-after-supplier-reviewer-gate/20260504T131940Z/p-mustang-build-machine-status-20260504T131940Z.txt
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
mustang_018_attended_preflight_gap_count=17
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
```

## Next

No Porcelain phone command was run. The next phone action remains the 018
attended execute only after operator availability, fresh P-MUSTANG board rows,
and matching build-machine locks.
