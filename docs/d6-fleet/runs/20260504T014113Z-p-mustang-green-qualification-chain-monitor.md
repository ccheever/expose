# 20260504T014113Z P-MUSTANG Green Qualification Chain Monitor

Lane: `P-MUSTANG`
Attention: unattended monitor
Status: blocked
Classification: no Porcelain phone run; no Green mutation

## Purpose

P-MUSTANG is parked until P-GREEN produces reviewed phone-run evidence that
passes the MAX77759 intake gate and the board assigns a Porcelain replication.
After Green was moved back to the Linux build-machine cable, this monitor
checked whether the Green prerequisite had become actionable.

## Build-Machine State

The current ADB/fastboot inventory on `build-machine` listed Porcelain and the
silver Nothing unit only:

```text
00339362A000940        device usb:7-1 product:FroggerPro model=A069P device=FroggerPro
58160DLCQ001ZL         device usb:5-1 product:mustang model=Pixel_10_Pro_XL device=mustang
```

Linux USB sysfs still sees Green, but only as an MTP/sysfs device:

```text
path=4-1 vendor=18d1 product_id=4ee1 serial=63180DLCQ000AN manufacturer=Google product_name=Pixel 10 Pro XL
```

## Green Recapture Dry-Run

Command:

```sh
cd /home/ccheever/projects/expose-p-green-main
scripts/recapture-p-green-post-restore-state.sh
```

Result:

```text
run=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/post-restore-recapture-runs/20260504T014007Z
adb_state=absent
fastboot_present=no
usb_present=yes
result=DRY_RUN_USB_ONLY
```

## Green Qualification Chain Dry-Run

Command:

```sh
cd /home/ccheever/projects/expose-p-green-main
scripts/run-p-green-postrestore-qualification-chain.sh
```

Result:

```text
run=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs/20260504T014113Z
recapture_result=DRY_RUN_USB_ONLY
recapture_adb_state=absent
recapture_fastboot_present=no
recapture_usb_present=yes
result=DRY_RUN_BLOCKED_USB_ONLY
```

## P-MUSTANG Intake Gate

The P-MUSTANG intake checker was rerun from the refreshed build-machine
checkout and wrote:

```text
status_file=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/p-mustang-max77759-intake-status.txt
created_utc=2026-05-04T01:39:43Z
pass_count=7
gap_count=1
artifact_gaps=0
gate_result=NO_READY_CANDIDATES
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
exit_status=3
```

## Result

No P-MUSTANG reopen condition is met. Green still needs USB debugging
authorization or manual bootloader entry before its post-restore recaptures can
run; Porcelain remains stock and parked.
