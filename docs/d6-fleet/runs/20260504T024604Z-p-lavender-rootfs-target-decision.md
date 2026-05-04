# 20260504T024604Z P-LAVENDER Rootfs Target Decision

Lane: `P-LAVENDER`
Attention: unattended
Status: draft decision recorded; no write approval
Classification: host-side storage planning / no phone payload

## Purpose

Record the P-LAVENDER Pixel 10a D6 rootfs target decision before any future
storage run. This keeps Pixel 10a storage work separate from `mustang` and
prevents a later persistence run from improvising its target or recovery model.

## Inputs

- `docs/d6-fleet/runs/20260504T021644Z-p-lavender-storage-layout-static.md`
- `docs/d6-fleet/runs/20260504T021228Z-p-lavender-rootfs-bundle-audit.md`
- `docs/d6-fleet/runs/20260504T004408Z-p-lavender-stock-restore-proof.md`
- Official `CP1A.260405.005` factory `android-info.txt` and
  `fastboot-info.txt`
- Fresh dry-run status check:
  `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-status/p-lavender-status-20260504T024552Z.txt`

## Output

Created:

```text
docs/pixel-10a-rootfs-target-decision.md
```

The draft selects `metadata` as the leading P-LAVENDER target for planning
only. It keeps all phone-side writes blocked until post-restore Android and
bootloader recaptures pass, qualification smoke passes, board claims and locks
are taken, a write capsule exists, and Charlie approves the decision.

## Current Gate

The latest build-machine status check still reports:

```text
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
recapture_result=DRY_RUN_USB_ONLY
recapture_adb_state=absent
recapture_fastboot_present=no
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
```

## Result

Host-side planning advanced. No `adb` shell, reboot, fastboot flash, fastboot
erase, or phone storage write was run. P-LAVENDER remains blocked on
USB-debugging authorization or manual bootloader entry before post-restore
recapture can close.
