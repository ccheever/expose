# 20260504T015957Z P-MUSTANG D6 Audit Status

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, current gate blocked
Classification: status-file improvement; no phone payload

## Purpose

The P-MUSTANG intake checker already ran
`scripts/audit-p-mustang-d6-completion.sh`, but its status file did not carry
the audit fields upward. This update exports the D6 audit result, pass count,
gap count, and exit status from the intake checker into the lane status file.

This makes `scripts/check-p-mustang-lane-status.sh` a single read-only status
source for:

- P-GREEN transport and MAX77759 readiness;
- P-MUSTANG candidate intake readiness;
- P-MUSTANG D6 completion status.

## Script Changes

`scripts/check-p-mustang-max77759-intake.sh` now writes:

```text
d6_audit_result=<result>
d6_audit_pass_count=<count>
d6_audit_gap_count=<count>
d6_audit_exit_status=<rc>
```

`scripts/check-p-mustang-lane-status.sh` copies those fields into its own
status file.

## Verification

Syntax:

```sh
bash -n scripts/check-p-mustang-max77759-intake.sh
bash -n scripts/check-p-mustang-lane-status.sh
```

Build-machine command:

```sh
cd /home/ccheever/projects/expose-p-mustang-main
scripts/check-p-mustang-lane-status.sh \
  --status-file /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-status/p-mustang-status-build-machine.txt \
  --check-device
```

Result:

```text
timestamp_utc=20260504T015957Z
green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_recapture_result=DRY_RUN_USB_ONLY
green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
green_max77759_result=BLOCKED_GATES_INCOMPLETE
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
intake_gate_result=NO_READY_CANDIDATES
intake_artifact_gaps=0
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
d6_audit_pass_count=2
d6_audit_exit_status=3
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
exit_status=3
```

The `--check-device` run again used only serial-pinned read-only stock checks
for Porcelain.

## Result

Ready. P-MUSTANG's live status now exposes both the upstream Green blocker and
the D6 completion blocker. The current D6 audit remains incomplete and no
Porcelain phone run is authorized.
