# 20260504T154128Z P-MUSTANG Blocker Source-Ref Surface

Lane: `P-MUSTANG`
Attention: unattended / no-device watcher hygiene
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Objective

Make the existing 018 blocker summary explain lock source-ref failures directly.
The runner and status preflight already block stale or missing lock
`source_ref` values; watcher artifacts should expose that reason without
requiring a human to parse the raw gap string.

## Change

`scripts/summarize-p-mustang-018-blocker.sh` now carries:

```text
mustang_018_source_ref=<expected source ref>
mustang_018_source_ref_status=<source status>
source_ref_blocker=yes|no
source_ref_blockers=<resource list or 018_source_ref_missing>
```

`scripts/test-p-mustang-018-blocker-summary.sh` now covers a synthetic
`lock_pixel-destructive-write_source_ref_mismatch` status and verifies the
summary reports `source_ref_blocker=yes` while keeping the generic lock blocker
count stable.

## Verification

```text
bash -n scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-blocker-summary.sh
./scripts/test-p-mustang-018-blocker-summary.sh
PASS p-mustang-018-blocker-summary
git diff --check -- scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-blocker-summary.sh
```

This is a parser-only change; it reads existing status/watch files and does
not run device, SSH, ADB, fastboot, board mutation, or lock creation commands.

## Build-Machine Verification

Post-push build-machine mirror:

```text
repo=/home/ccheever/projects/expose-p-mustang-main
source_ref=953fcaa9a49db514c65f2daace57758e3a0a3e27
./scripts/test-p-mustang-018-blocker-summary.sh
PASS p-mustang-018-blocker-summary
```

Fresh no-device 018 dry-run:

```text
summary=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T154417Z/summary.txt
source_ref=953fcaa9a49db514c65f2daace57758e3a0a3e27
source_ref_status=local_git_head
gate_gap_count=0
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
```

No-device status and blocker summary after that dry-run:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_source_ref=953fcaa9a49db514c65f2daace57758e3a0a3e27
mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
mustang_018_attended_preflight_gap_count=17
source_ref_blocker=no
source_ref_blockers=none
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
```
