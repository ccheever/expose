# P-GREEN Qualification Smoke Capsule

Time: 2026-05-03T23:34:14Z
Lane: P-GREEN
Attention: semi-attended
Classification: blocked

## Purpose

This is the first post-admission, post-restore-proof qualification smoke for
P-GREEN. It intentionally reproduces the known-good Porcelain Pixel
`init_boot` wrapper handoff lane before P-GREEN takes any sacrificial role,
VBUS/xHCI, no-handoff, or storage risk.

## Capsule

```yaml
capsule_version: 1
lane_id: P-GREEN
board_claims:
  - build-machine-adb-server
  - build-machine-fastboot
  - build-machine-usb-p-green
cross_lane_dependency: Porcelain proved this script family can restore stock on one Pixel 10 Pro XL; Green must reproduce it before aggressive work.
serial_pinning:
  adb: adb -s 63180DLCQ000AN
  fastboot: fastboot -s 63180DLCQ000AN
stop_conditions:
  - P-GREEN bootloader baseline is missing
  - P-GREEN bootloader unlock is incomplete
  - P-GREEN restore proof is missing
  - active slot does not match the slot selected in the command notes
  - stock `init_boot` restore image hash does not match `65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`
post_run_board_update: Update P-GREEN lane file with smoke evidence, restored stock state, and qualification progress.
attention_class: semi-attended
device:
  name: Pixel 10 Pro XL Green
  serial: 63180DLCQ000AN
  product: mustang
  current_slot: capture immediately before run
  expected_post_run_state: stock Android with stock init_boot restored
host:
  name: build-machine
  transport: ssh
  adb_expected: true
  fastboot_expected: true
  wifi_adb_expected: false
  windows_pink_expected: false
topology:
  phone_cable: existing build-machine USB cable, no hub
  control_cable: same USB cable
  hub: none
  keyboard: none
  power_source: build-machine USB
  attach_sequence: stock Android -> reboot bootloader -> flash probe init_boot on active slot -> transient fastboot boot common/GKI boot.img -> Android evidence -> restore stock init_boot
  operator_physical_steps:
    - recover to bootloader with buttons only if automatic restore does not return Android
artifact:
  label: p-green-common-gki-init-boot-wrapper-handoff-smoke
  image_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002/boot.img
  image_sha256: 38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3
  payload_paths:
    - /home/ccheever/projects/expose-p-green-rootfs-capsule-work/scripts/run-pixel-10-pro-xl-common-gki-init-boot-wrapper-probe.sh
    - /home/ccheever/projects/expose-p-green-rootfs-capsule-work/scripts/review-p-green-qualification-smoke.sh
  payload_sha256:
    - ca016a7ff2f6823ff73408f7dc91e7df58dab6f151ce26deefd5ae4cb3581723
    - b138fd0785e573be9b9d2dd5726c33541e6f0b4e0fc6dfa0ea29b0c5665a5512
  rc_files: []
  module_lists: []
  module_list_sha256: []
  root_tree_manifest: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002/manifest.txt
writes:
  class: other
  paths:
    - active-slot init_boot
  expected_effect: temporary probe init_boot flash, followed by stock init_boot restore in the same wrapper run
timeout:
  max_runtime_seconds: 420
  recovery_watch: leave phone in bootloader and wait for operator if automatic restore fails
restore:
  image_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img
  image_sha256: 65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7
  slot: active slot captured immediately before run
  command: serial-pinned fastboot flash init_boot_<slot>, then reboot to stock Android
  manual_buttons_expected: false
  automatic_restore_prequalified: false
proof:
  evidence_path: /home/ccheever/expose-build/images/p-green-common-gki-init-boot-wrapper-<timestamp>.summary.txt
  expected_signal: source common/GKI boot image active, probe init_boot marker active during run, stock init_boot restored afterward, `sys.boot_completed=1`.
  secondary_attended_signal: none
disproof:
  evidence_path: /home/ccheever/expose-build/images/p-green-common-gki-init-boot-wrapper-<timestamp>.summary.txt
  expected_signal: no Android return, product/serial mismatch, stock restore mismatch, or missing probe marker.
forbidden_post_steps:
  - no no-handoff display payload
  - no USB role writes
  - no metadata/userdata writes
classification_notes: Prepared only. Do not run until P-GREEN admission and restore proof are complete.
```

## Command

```sh
ssh build-machine
cd /home/ccheever/projects/expose-p-green-rootfs-capsule-work

SUMMARY_PATH=/home/ccheever/expose-build/images/p-green-common-gki-init-boot-wrapper-$(date -u +%Y%m%dT%H%M%SZ).summary.txt

ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
EXPECTED_FASTBOOT_PRODUCT=mustang \
WRAPPER_MODE=expose-init-poll-handoff-with-build-prop \
CONTROL_PROP_VALUE=CP1A.260405.117 \
EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER=1 \
SUMMARY_PATH="$SUMMARY_PATH" \
./scripts/run-pixel-10-pro-xl-common-gki-init-boot-wrapper-probe.sh

EXPECTED_SERIAL=63180DLCQ000AN \
EXPECTED_CONTROL_PROP_VALUE=CP1A.260405.117 \
./scripts/review-p-green-qualification-smoke.sh "$SUMMARY_PATH"
```

## Result

Blocked until P-GREEN bootloader baseline, unlock, and restore proof are
complete. This capsule is a prepared qualification run, not authorization to
touch the phone while the operator is away.

Reviewer `scripts/review-p-green-qualification-smoke.sh` is available as of
`docs/d6-fleet/runs/20260504T011700Z-p-green-qualification-smoke-reviewer.md`.
The qualification smoke is not accepted unless that reviewer returns
`result=PASS`.

## Current Hash Refresh

As of 2026-05-04T03:54Z, the live P-GREEN supervisor runs from
`/home/ccheever/projects/expose-p-green-rootfs-capsule-work` rather than the
older `/home/ccheever/projects/expose-p-green-main` symlink. The command above
and payload hashes have been refreshed to match that live worktree:

```text
ca016a7ff2f6823ff73408f7dc91e7df58dab6f151ce26deefd5ae4cb3581723  scripts/run-pixel-10-pro-xl-common-gki-init-boot-wrapper-probe.sh
b138fd0785e573be9b9d2dd5726c33541e6f0b4e0fc6dfa0ea29b0c5665a5512  scripts/review-p-green-qualification-smoke.sh
```
