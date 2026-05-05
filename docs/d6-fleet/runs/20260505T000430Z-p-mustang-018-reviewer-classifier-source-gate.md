# P-MUSTANG 018 Reviewer Classifier Source Gate

Date: 2026-05-05T00:04:30Z
Lane: P-MUSTANG / Porcelain
Scope: no-device reviewer hardening

## Summary

Porcelain remains blocked from phone work by P-GREEN's shared Pixel claims and
the unattended/no-operator window. The useful host-only improvement was to make
the future P-MUSTANG 018 review stricter before it can recommend a successor.

The 018 payload already retains several TCPC, Type-C, xHCI, debug-regmap, and
kmsg files that the reviewer uses while classifying supplier, bind, and
downstream state. With the Porcelain supplier-refresh gate enabled, the reviewer
now requires those classifier source files to exist before a review can pass.
This prevents a future attended 018 packet from silently losing a discriminator
and still producing a broad next action.

No P-MUSTANG phone, ADB, fastboot, hub, board, lock, or `say` action was run.

## Verification

```text
bash -n scripts/review-p-green-module-bind-audit-018.sh scripts/test-p-mustang-018-reviewer-supplier-files.sh scripts/review-p-mustang-module-bind-audit-018.sh
scripts/test-p-mustang-018-reviewer-supplier-files.sh
for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do "$t" || exit $?; done
git diff --check -- scripts/review-p-green-module-bind-audit-018.sh scripts/test-p-mustang-018-reviewer-supplier-files.sh
```

Result: all P-MUSTANG tests passed. The new fixture
`supplier_refresh_classifier_source_file_blocks` proves a missing retained
`role-tcpc-device-t8` file blocks the Porcelain supplier-refresh review.

## Lane State

P-MUSTANG is still not D6. Current status remains
`BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS`, D6 audit remains
`FAIL_D6_INCOMPLETE`, and the minimum next step is still the attended 018
module/bind audit before any rootfs persistence work.
