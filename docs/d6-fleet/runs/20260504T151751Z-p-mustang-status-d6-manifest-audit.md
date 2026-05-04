# 20260504T151751Z P-MUSTANG Status D6 Manifest Audit

Lane: `P-MUSTANG`
Attention: unattended / no-device status hygiene
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Objective

Keep Porcelain's normal no-device status surface aligned with the current D6
completion audit while the operator is asleep. The previous build-machine lane
status ran the D6 auditor without the checked-in P-MUSTANG manifest template, so
it counted missing manifest identity/template fields and reported
`d6_audit_gap_count=29` even though the explicit current audit with the template
reports `gap_count=25`.

## Change

`scripts/check-p-mustang-max77759-intake.sh` now uses
`docs/d6-fleet/templates/p-mustang-d6-claimed-run.manifest.template` as the
default D6 manifest and exposes `--d6-manifest` for overrides. The parent lane
status file now copies the resolved `d6_manifest` path from the intake output.

This does not loosen any D6 gate. The manifest template still leaves all
unproven D6 gates as `no`; it only prevents the status surface from counting
the presence of the template itself as missing.

## Verification

Local syntax and no-device smoke:

```text
bash -n scripts/check-p-mustang-max77759-intake.sh scripts/check-p-mustang-lane-status.sh
git diff --check -- scripts/check-p-mustang-max77759-intake.sh scripts/check-p-mustang-lane-status.sh
./scripts/check-p-mustang-lane-status.sh --status-file /tmp/p-mustang-status-after-d6-manifest.txt
```

The local Mac still lacks the build-machine retained Porcelain evidence bundle,
so local-only `d6_audit_*` fields remain `missing`; the status still reports
`lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY`.

Build-machine status at commit `0170fcf`:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
mustang_018_attended_preflight_gap_count=17
intake_result=BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE
intake_artifact_gaps=0
d6_manifest=/home/ccheever/projects/expose-p-mustang-main-20260504T004911Z/docs/d6-fleet/templates/p-mustang-d6-claimed-run.manifest.template
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_pass_count=6
d6_audit_gap_count=25
d6_audit_exit_status=3
```

Build-machine-local watcher:

```text
/tmp/p-mustang-build-local-watch-after-d6-manifest/20260504T151751Z
final_lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
final_mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
final_mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
final_mustang_018_attended_preflight_gap_count=17
final_d6_audit_result=FAIL_D6_INCOMPLETE
final_d6_audit_gap_count=25
exit_status=3
```

Local SSH watcher:

```text
/tmp/p-mustang-local-ssh-watch-after-d6-manifest/20260504T151750Z
final_lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
final_mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
final_mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
final_mustang_018_attended_preflight_gap_count=17
final_d6_audit_result=FAIL_D6_INCOMPLETE
final_d6_audit_gap_count=25
exit_status=3
```

The blocker summary from both watchers now reports:

```text
summary_result=BLOCKED
operator_blocker=yes
gate_blocker=no
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
claim_plan_command=./scripts/print-p-mustang-018-claim-plan.sh
execute_command=./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute
```

## Current Blocker

Porcelain is still not D6-complete. The only current phone action remains the
prepared `018` module/bind audit, and it remains blocked until the operator is
available and P-MUSTANG has fresh board rows plus filesystem locks for
`operator`, `powered-hub-keyboard`, `build-machine-adb-server`,
`build-machine-fastboot`, `build-machine-usb-p-mustang`, and
`pixel-destructive-write`.
