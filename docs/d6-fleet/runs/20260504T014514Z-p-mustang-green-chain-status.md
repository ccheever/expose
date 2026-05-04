# 20260504T014514Z P-MUSTANG Green Chain Status

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, current gate blocked
Classification: checker/status-file improvement; no phone payload

## Purpose

`scripts/check-p-mustang-max77759-intake.sh` already reported whether a Green
candidate exists for Porcelain board review. This update makes the status file
explain the upstream reason when no candidate is ready by including the latest
P-GREEN qualification-chain summary fields.

## Script Change

New options:

```text
--green-chain-summary FILE
--skip-green-chain
```

Default Green chain summary:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs/latest/summary.txt
```

The checker now prints an informational `green_qualification_chain` line and
writes these status-file fields:

```text
green_chain_summary=<path>
green_chain_result=<result>
green_recapture_result=<result>
green_recapture_adb_state=<state>
green_recapture_fastboot_present=<yes|no>
green_recapture_usb_present=<yes|no>
green_recapture_usb_sysfs_first_line=<sysfs line>
```

This is reporting only. It does not authorize or run a phone payload.

## Verification

Syntax:

```sh
bash -n scripts/check-p-mustang-max77759-intake.sh
```

Build-machine command:

```sh
cd /home/ccheever/projects/expose-p-mustang-main
status=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/p-mustang-max77759-intake-status-chain.txt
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
GAP   candidate_scan - ready=0 malformed=0
INFO  d6_audit - pass_count=2 gap_count=29 result=FAIL_D6_INCOMPLETE
PASS  device_stock - adb=device boot_completed=1 fastboot_rows=0

pass_count=8
gap_count=1
info_count=2
artifact_gaps=0
gate_result=NO_READY_CANDIDATES
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
exit_status=3
```

Status-file additions:

```text
created_utc=2026-05-04T01:45:14Z
green_chain_result=DRY_RUN_BLOCKED_USB_ONLY
green_recapture_result=DRY_RUN_USB_ONLY
green_recapture_adb_state=absent
green_recapture_fastboot_present=no
green_recapture_usb_present=yes
green_recapture_usb_sysfs_first_line=path=4-1 vendor=18d1 product_id=4ee1 serial=63180DLCQ000AN manufacturer=Google product_name=Pixel 10 Pro XL
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
```

## Result

P-MUSTANG remains blocked, but the unattended status file now carries the exact
upstream Green blocker. Porcelain was checked read-only and remains stock
Android, ADB-visible, boot-completed, and absent from fastboot.
