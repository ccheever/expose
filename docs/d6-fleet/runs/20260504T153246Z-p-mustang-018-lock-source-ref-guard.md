# 20260504T153246Z P-MUSTANG 018 Lock Source-Ref Guard

Lane: `P-MUSTANG`
Attention: unattended / no-device execution hygiene
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Objective

Close the gap between the source-ref-aware claim plan and the final remote
`018` runner. The wake-up lock owner files now carry `source_ref`, so the
runner must reject stale or hand-edited locks before it can reach any phone
command path.

## Change

`scripts/run-p-mustang-module-bind-audit-018.sh` now records its expected
source ref in every summary and requires each filesystem lock owner file to
include the same value:

```text
source_ref=<expected source ref>
```

An attended execute now fails closed as `BLOCKED_LOCK_SOURCE_REF_MISSING` or
`BLOCKED_LOCK_SOURCE_REF_MISMATCH` after artifact, operator, and board gates,
but before `adb`/`fastboot` command checks.

`scripts/check-p-mustang-lane-status.sh` copies the runner source-ref fields
into status output and treats a mismatched lock source ref as an 018
attended-preflight blocker.

## Verification

```text
bash -n scripts/run-p-mustang-module-bind-audit-018.sh scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/test-p-mustang-018-lock-source-ref-guard.sh
./scripts/test-p-mustang-018-lock-source-ref-guard.sh
PASS p-mustang-018-lock-source-ref-guard
./scripts/test-p-mustang-018-attended-preflight.sh
PASS source_ref_mismatch status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
```

The direct runner fixture uses synthetic artifact hashes, board rows, and lock
owner files, plus fake `adb`/`fastboot` sentinels. It exits with
`BLOCKED_LOCK_SOURCE_REF_MISMATCH`, `gate_gap_count=0`, and no sentinel calls,
so the guard is proven no-device and pre-phone.

## Build-Machine Verification

Post-push build-machine mirror:

```text
repo=/home/ccheever/projects/expose-p-mustang-main
source_ref=c938bf353b12b37595b215793c613756b97472af
./scripts/test-p-mustang-018-lock-source-ref-guard.sh
PASS p-mustang-018-lock-source-ref-guard
./scripts/test-p-mustang-018-attended-preflight.sh
PASS source_ref_mismatch status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
./scripts/test-p-mustang-018-claim-plan.sh
PASS p-mustang-018-claim-plan
./scripts/test-p-mustang-status-d6-manifest.sh
PASS p-mustang-status-d6-manifest
```

Fresh no-device 018 dry-run:

```text
summary=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T153751Z/summary.txt
source_ref=c938bf353b12b37595b215793c613756b97472af
source_ref_status=local_git_head
gate_gap_count=0
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
```

No-device lane status after that dry-run:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_source_ref=c938bf353b12b37595b215793c613756b97472af
mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
mustang_018_attended_preflight_gap_count=17
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
```
