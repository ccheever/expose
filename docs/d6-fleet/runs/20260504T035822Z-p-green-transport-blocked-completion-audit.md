# P-GREEN Transport-Blocked Completion Audit

Type: Audit
Status: Fail, D6 incomplete
Lane: P-GREEN
Attention: Unattended, read-only
Agent: Codex P-GREEN
Date: 2026-05-04T03:58:22Z

## Objective Restatement

P-GREEN's lane goal is to reach LLP 0120 D6 on the single Green Pixel 10 Pro XL
device, under LLP 0134 coordination. The concrete success criteria are:

1. Green boots an Expose-built kernel.
2. Expose-owned PID 1 runs without handing off to stock `/init` for the demo
   session.
3. The boot path is repeatable from host or bootloader.
4. Text is visible on Green's built-in display.
5. A physical USB-C keyboard types into an on-screen shell.
6. The shell writes and reads a file on an on-device rootfs.
7. That file survives reboot and a physical power cycle.
8. Exact image, source ref, partition layout, and recovery docs exist.
9. A non-operator can reproduce the demo from docs.
10. The recipe records how no-handoff state is observed or controlled before,
    during, or after the USB keyboard phase.

## Current Live State

The build-machine supervisor is still running and remains blocked before any
phone run:

```text
pid=1308917
progress_timestamp_utc=20260504T035717Z
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
recapture_result=DRY_RUN_USB_ONLY
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
max77759_result=BLOCKED_GATES_INCOMPLETE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
later_destructive_capsule_present=yes
pixel_d6_payload_rc_present=yes
rootfs_target_signed_off=no
first_destructive_recovery_recorded=no
next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
```

ADB/fastboot state at 2026-05-04T03:57:28Z:

```text
ADB: no 63180DLCQ000AN; only 00339362A000940 and 58160DLCQ001ZL are authorized
FASTBOOT: empty
USB: Green still appears only as Google Pixel MTP 18d1:4ee1
```

No boot, flash, MAX77759 handoff, powered-hub move, keyboard test, metadata
write, or destructive rootfs action occurred during this audit.

## Prompt-To-Artifact Checklist

| Requirement | Evidence inspected | Result |
| --- | --- | --- |
| Follow LLP 0134 P-GREEN lane ownership | `docs/d6-fleet/board.md`, P-GREEN resource locks, live supervisor PID `1308917` | PASS for coordination; P-GREEN owns build-machine ADB/fastboot/USB-p-green locks through 2026-05-04T15:42:02Z |
| Work unattended | Live supervisor `scripts/supervise-p-green-postrestore-unattended.sh --execute` | PASS; supervisor polls and remains read-only while MTP-only |
| Expose-built kernel active | `scripts/audit-p-green-d6-completion.sh` output | GAP; no P-GREEN claimed-run manifest or Green Expose kernel evidence |
| Expose PID 1 / no stock init | Audit output | GAP; no Green no-handoff D6 evidence |
| Repeatable boot path | Audit output | GAP; no Green D6 claimed-run manifest |
| Built-in display text | Audit output | GAP; P-GREEN has no Green display-text proof |
| USB keyboard shell input | Audit output and retained 017 comparator | GAP; comparator verdict is `SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW`, downstream/HID/input all `no` |
| Rootfs write/readback | Rootfs bundle review plus audit output | GAP; bundle review passes, but no on-phone shell write/readback |
| Reboot persistence | Audit output | GAP |
| Power-cycle persistence | Audit output | GAP |
| Image/source/partition/recovery docs | Audit output | GAP for D6 claim; preparatory docs exist but no final D6 manifest |
| Non-operator reproduction | Audit output | GAP |
| Evidence/control transition | Audit output | GAP |
| Current transport | build-machine ADB/fastboot/USB listing | BLOCKED; Green is MTP-only and absent from ADB/fastboot |

## Audit Command

Host: `build-machine`

```sh
cd /home/ccheever/projects/expose-p-green-rootfs-capsule-work
ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
EXPECTED_FASTBOOT_PRODUCT=mustang \
scripts/audit-p-green-d6-completion.sh \
  --rootfs-bundle /home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T012419Z-p-green-d6-metadata-rootfs-audit \
  > /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260504T035822Z-transport-blocked-audit.txt
```

The script exited nonzero as expected for an incomplete D6 audit.

## Audit Result

```text
P-GREEN D6 Completion Audit
expected_lane=P-GREEN
expected_serial=63180DLCQ000AN
expected_product=mustang
manifest=none
rootfs_bundle=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T012419Z-p-green-d6-metadata-rootfs-audit
repo_root=/home/ccheever/projects/expose-p-green-rootfs-capsule-work

PASS  usb_comparator - exit=0
PASS  rootfs_bundle_review - result=PASS

usb_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
usb_candidate_downstream=no
usb_candidate_hid=no
usb_candidate_input=no
pass_count=2
gap_count=29
audit_result=FAIL_D6_INCOMPLETE
```

The full retained audit file is:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260504T035822Z-transport-blocked-audit.txt
```

## Missing Requirements

The audit still lacks every real on-phone D6 proof: claimed-run manifest,
Expose-built kernel evidence on Green, Expose PID 1/no-stock-init evidence,
host-repeatable boot evidence, visible display text, physical keyboard shell
input, rootfs write/readback, reboot persistence, power-cycle persistence,
final recovery/reproduction docs, and no-handoff evidence/control transition.

The immediate blocker remains physical transport. Green must appear as either
authorized ADB or fastboot for the serial-pinned supervisor to advance.

## Result

`blocked`: no D6 completion. The live supervisor remains the right unattended
action. The next required operator action is to authorize USB debugging on
Green or manually enter bootloader with Power+Volume Down while it remains
connected to `build-machine`.
