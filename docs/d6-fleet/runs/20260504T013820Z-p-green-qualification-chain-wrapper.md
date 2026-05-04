# 20260504T013820Z P-GREEN Qualification Chain Wrapper

Lane: `P-GREEN`
Attention: unattended preparation / semi-attended execution
Status: ready, build-machine dry-run blocked on USB-only Green
Classification: script added; no phone write in verification

## Purpose

After Green closes post-restore recaptures, the next required gate is the
common/GKI `init_boot` qualification smoke. This wrapper packages the sequence
into one serial-pinned command:

1. Run `scripts/recapture-p-green-post-restore-state.sh --execute`.
2. Require `result=PASS_STOCK_AND_BOOTLOADER_RECAPTURED`.
3. Run `scripts/run-pixel-10-pro-xl-common-gki-init-boot-wrapper-probe.sh`
   with the Green qualification-smoke settings.
4. Review the smoke with `scripts/review-p-green-qualification-smoke.sh`.

The wrapper defaults to a dry-run readiness check. It does not perform the
phone run unless `--execute` is passed.

## Script

Path:

```text
scripts/run-p-green-postrestore-qualification-chain.sh
```

Execution still requires board claims for:

```text
build-machine-adb-server
build-machine-fastboot
build-machine-usb-p-green
```

## Verification

Syntax check:

```sh
bash -n scripts/run-p-green-postrestore-qualification-chain.sh
```

Build-machine snapshot refresh:

```text
snapshot=/home/ccheever/projects/expose-p-green-main-20260504T013922Z
link=/home/ccheever/projects/expose-p-green-main
```

Verified dry-run while Green remains MTP-only:

```text
run=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs/20260504T013937Z
recapture_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/post-restore-recapture-runs/20260504T013937Z
result=DRY_RUN_BLOCKED_USB_ONLY
recapture_result=DRY_RUN_USB_ONLY
recapture_adb_state=absent
recapture_fastboot_present=no
recapture_usb_present=yes
recapture_usb_sysfs_first_line=path=4-1 vendor=18d1 product_id=4ee1 serial=63180DLCQ000AN manufacturer=Google product_name=Pixel 10 Pro XL
```

## Operator Command

After Green is USB-debugging authorized and ready for the post-restore
recapture plus qualification smoke:

```sh
cd /home/ccheever/projects/expose-p-green-main

ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
EXPECTED_FASTBOOT_PRODUCT=mustang \
./scripts/run-p-green-postrestore-qualification-chain.sh --execute
```

If Green is only in bootloader, run the narrower recapture helper first with
`--execute --mode bootloader`; the qualification chain requires stock Android
ADB because the smoke runner starts from Android.

## Result

Ready as a guarded wrapper. Green is still MTP-only, so execution remains
blocked until the operator enables/authorizes USB debugging. If the operator
manually enters bootloader first, use the recapture helper's bootloader-only
mode, then return Green to stock Android/ADB before running this chain for the
qualification smoke.
