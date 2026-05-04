# 20260504T023418Z P-LAVENDER D6 Audit Status

Lane: `P-LAVENDER`
Attention: unattended
Status: ready, current gate blocked
Classification: read-only status tooling; no phone payload

## Purpose

Make P-LAVENDER's lane status file carry both readiness gates and the current
D6 completion audit. The status checker already verified transport and
qualification-smoke readiness; this update also runs the existing
`scripts/audit-p-lavender-d6-completion.sh` against the Lavender claimed-run
manifest template and reviewed rootfs bundle.

This keeps a single read-only status source for:

- post-restore recapture readiness;
- qualification-smoke hash/readiness gates;
- the exact D6 proof gaps remaining on Lavender.

## Script Changes

`scripts/check-p-lavender-lane-status.sh` now writes:

```text
d6_manifest_file=<path>
d6_rootfs_bundle=<path>
d6_audit_exit_code=<rc>
d6_audit_log=<path>
d6_audit_result=<result>
d6_audit_pass_count=<count>
d6_audit_gap_count=<count>
```

`scripts/watch-p-lavender-lane-status.sh` prints `d6_audit_result` and
`d6_audit_gap_count`, writes them into `progress.txt`, and includes them in the
final summary.

## Verification

Syntax and whitespace:

```sh
bash -n scripts/check-p-lavender-lane-status.sh
bash -n scripts/watch-p-lavender-lane-status.sh
git diff --check -- scripts/check-p-lavender-lane-status.sh scripts/watch-p-lavender-lane-status.sh
```

Build-machine command:

```sh
cd /tmp/expose-p-lavender-watch
ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
EXPECTED_ADB_PRODUCT=stallion \
EXPECTED_FASTBOOT_PRODUCT=stallion \
scripts/watch-p-lavender-lane-status.sh \
  --max-iterations 1 \
  --interval-seconds 0 \
  --status-root /home/ccheever/expose-build/firmware/pixel-10a/p-lavender-status-watch
```

Result:

```text
iteration=1 checker_rc=3 lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER recapture_result=DRY_RUN_USB_ONLY adb_state=absent fastboot_present=no usb_present=yes qualification_result=DRY_RUN_BLOCKED_USB_ONLY d6_audit_result=FAIL_D6_INCOMPLETE d6_audit_gap_count=25 next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader status_file=/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-status-watch/20260504T023418Z/p-lavender-status-20260504T023418Z.txt
watcher_rc=3
```

Status file excerpt:

```text
recapture_result=DRY_RUN_USB_ONLY
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
qualification_probe_boot_image_result=pass
qualification_probe_init_boot_image_result=pass
qualification_stock_init_boot_image_result=pass
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_pass_count=6
d6_audit_gap_count=25
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
exit_status=3
```

## Result

Ready. The live P-LAVENDER status now exposes both the USB-only transport block
and the D6 proof block. The D6 audit still fails as expected: Lavender has
identity/rootfs-bundle audit scaffolding, but no on-phone Expose kernel/PID1
proof, display text, keyboard shell input, rootfs write/readback, reboot or
power-cycle persistence, recovery recipe, or non-operator reproduction.
