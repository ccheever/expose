# 20260504T041824Z P-MUSTANG Controlled Replication Rootfs Pin

Lane: `P-MUSTANG`
Attention: unattended static prep
Status: ready, current gate blocked
Classification: run-capsule correction; no phone payload

## Purpose

Update the blocked controlled-replication capsule so any future Porcelain
replication audits against the source/doc-pinned P-MUSTANG metadata-rootfs
bundle:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T030851Z-p-mustang-d6-metadata-rootfs-pinned
```

The older reviewed bundle remains useful historical evidence, but the pinned
bundle is the current default used by `scripts/check-p-mustang-max77759-intake.sh`.

No `adb`, `fastboot`, flash, boot, reboot, or phone-side write was run.

## Updated Files

```text
docs/d6-fleet/runs/20260504T002411Z-p-mustang-controlled-replication-gate.md
docs/d6-fleet/runs/20260504T022648Z-p-mustang-controlled-replication-manifest-closure.md
```

## Verification

Current host-only completion audit on build-machine, retained 017 plus pinned
rootfs bundle:

```text
usb_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
usb_candidate_downstream=no
usb_candidate_hid=no
usb_candidate_input=no
pass_count=2
gap_count=29
audit_result=FAIL_D6_INCOMPLETE
```

The audit is expected to fail because no Porcelain D6 claimed-run manifest,
keyboard shell input, rootfs write/readback, reboot/power-cycle persistence, or
non-operator reproduction evidence exists.

## Result

Ready. This does not authorize a Porcelain phone run; it only keeps the future
blocked replication capsule aligned with the current pinned rootfs bundle.
