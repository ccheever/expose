# 20260504T014938Z P-MUSTANG Green Lane Status Intake

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, current gate blocked
Classification: checker/status-file improvement; no phone payload

## Purpose

P-GREEN now has a read-only lane-status checker that collapses recapture,
qualification-chain, and MAX77759 handoff dry-run gates into one
`lane_status` value. This update makes P-MUSTANG's intake checker read that
status file in addition to the lower-level qualification-chain summary.

## Script Change

New options in `scripts/check-p-mustang-max77759-intake.sh`:

```text
--green-status-file FILE
--skip-green-status
```

Default status file:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-status/latest.txt
```

The checker now prints an informational `green_lane_status` line and writes
these status-file fields:

```text
green_status_file=<path>
green_status_lane=<lane-status>
green_status_recapture_result=<result>
green_status_qualification_result=<result>
green_status_max77759_result=<result>
green_status_max77759_gate_gap_count=<count>
```

This remains reporting only. It does not run a phone payload or approve a
Porcelain run.

## Verification

Build-machine command:

```sh
cd /home/ccheever/projects/expose-p-mustang-main
status=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/p-mustang-max77759-intake-status-green-lane.txt
bash -n scripts/check-p-mustang-max77759-intake.sh
scripts/check-p-mustang-max77759-intake.sh --status-file "$status" --check-device
```

Result:

```text
PASS  artifact:green_init_boot - e49ff8b201c199c0a8c1d3ec95ad343380a083c2b4bd71d95a33bf769badf8d0
PASS  artifact:green_boot - 2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749
PASS  artifact:green_module_list - e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66
PASS  artifact:green_wrapper_sha256sums - f84eeb04e750db784663a7522e2e490dd6c0e6662ccd8af94222a5921df5fff2
PASS  artifact:green_patch_diff - 28ad864004a2fdcf331c7be4927bea6f20e8c4d57e32a1b2ad0828004305ab50
PASS  artifact:payload_rc - 58ff6dc43bfbb52574151318c7cfce1f02cfb20db099e453de123d7032c4ab70
PASS  rootfs_bundle_review - result=PASS
INFO  green_qualification_chain - result=DRY_RUN_BLOCKED_USB_ONLY recapture=DRY_RUN_USB_ONLY adb=absent fastboot=no usb=yes
INFO  green_lane_status - lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER recapture=DRY_RUN_USB_ONLY qualification=DRY_RUN_BLOCKED_USB_ONLY max77759=BLOCKED_GATES_INCOMPLETE gaps=1
GAP   candidate_scan - ready=0 malformed=0
INFO  d6_audit - pass_count=2 gap_count=29 result=FAIL_D6_INCOMPLETE
PASS  device_stock - adb=device boot_completed=1 fastboot_rows=0

pass_count=8
gap_count=1
info_count=3
artifact_gaps=0
gate_result=NO_READY_CANDIDATES
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
exit_status=3
```

Status-file additions:

```text
created_utc=2026-05-04T01:49:38Z
green_status_lane=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_status_recapture_result=DRY_RUN_USB_ONLY
green_status_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
green_status_max77759_result=BLOCKED_GATES_INCOMPLETE
green_status_max77759_gate_gap_count=1
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
```

## Result

P-MUSTANG remains blocked. The current upstream Green blocker is now visible
from the P-MUSTANG status file itself: Green is USB-only and requires ADB
authorization or manual bootloader entry before recapture, qualification, and
MAX77759 phone evidence can proceed. Porcelain was checked read-only and still
passes the stock Android device check.
