# P-GREEN Bootloader Baseline Capsule

Time: 2026-05-03T23:33:02Z
Lane: P-GREEN
Attention: semi-attended
Classification: pass

## Capsule

```yaml
capsule_version: 1
lane_id: P-GREEN
board_claims:
  - build-machine-adb-server
  - build-machine-fastboot
  - build-machine-usb-p-green
cross_lane_dependency: P-MUSTANG proves the script shape on a Pixel 10 Pro XL, but Green must capture its own fastboot slot and lock state.
serial_pinning:
  adb: adb -s 63180DLCQ000AN
  fastboot: fastboot -s 63180DLCQ000AN
stop_conditions:
  - any visible target other than known lane serials appears on build-machine
  - `fastboot -s 63180DLCQ000AN getvar product` is not `mustang`
  - device fails to return to stock Android without manual action
post_run_board_update: Update P-GREEN lane file with bootloader evidence path, fastboot slot, lock state, and next unlock/restore step.
attention_class: semi-attended
device:
  name: Pixel 10 Pro XL Green
  serial: 63180DLCQ000AN
  product: mustang
  current_slot: _a from Android property; fastboot slot to be captured
  expected_post_run_state: stock Android, no unlock, no flash
host:
  name: build-machine
  transport: ssh
  adb_expected: true
  fastboot_expected: true
  wifi_adb_expected: false
  windows_pink_expected: false
topology:
  phone_cable: existing build-machine USB cable, no movement
  control_cable: same USB cable
  hub: none
  keyboard: none
  power_source: build-machine USB
  attach_sequence: adb stock Android -> reboot bootloader -> serial-pinned fastboot reads -> reboot Android
  operator_physical_steps:
    - confirm phone returns to Android if the script does not see ADB again
artifact:
  label: p-green-locked-bootloader-baseline
  image_path: ""
  image_sha256: ""
  payload_paths:
    - /home/ccheever/projects/expose-p-green-main/scripts/capture-pixel-10-pro-xl-bootloader-state.sh
    - /home/ccheever/projects/expose-p-green-main/scripts/review-pixel-10-pro-xl-bootloader-state.sh
  payload_sha256: capture immediately before run
  rc_files: []
  module_lists: []
  module_list_sha256: []
  root_tree_manifest: ""
writes:
  class: read-only-inventory
  paths: []
  expected_effect: fastboot read-only bundle only
timeout:
  max_runtime_seconds: 180
  recovery_watch: if ADB does not return, leave phone in bootloader and wait for operator
restore:
  image_path: ""
  image_sha256: ""
  slot: ""
  command: none
  manual_buttons_expected: false
  automatic_restore_prequalified: false
proof:
  evidence_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/bootloader-state/<timestamp>-p-green-locked
  expected_signal: product `mustang`, serial `63180DLCQ000AN`, current slot, locked state, slot health, partition sizes.
  secondary_attended_signal: operator confirms phone returned to Android if automation is uncertain.
disproof:
  evidence_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/bootloader-state/<timestamp>-p-green-locked
  expected_signal: product mismatch, serial mismatch, timeout waiting for fastboot, or no automatic return to Android.
forbidden_post_steps:
  - no unlock
  - no flashing
  - no fastboot erase
classification_notes: Not run while operator is away because LLP 0130's unattended allowlist does not include reboot-to-bootloader capture.
```

## Command

```sh
ssh build-machine
cd /home/ccheever/projects/expose-p-green-main
ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
EXPECTED_FASTBOOT_PRODUCT=mustang \
REBOOT_AFTER_CAPTURE=yes \
./scripts/capture-pixel-10-pro-xl-bootloader-state.sh --label p-green-locked

BOOTLOADER_RUN="$(readlink -f /home/ccheever/expose-build/firmware/pixel-10-pro-xl/bootloader-state/latest)"
EXPECTED_SERIAL=63180DLCQ000AN \
EXPECTED_PRODUCT=mustang \
EXPECTED_UNLOCKED=no \
EXPECTED_LABEL=p-green-locked \
EXPECT_REBOOT_AFTER=yes \
./scripts/review-pixel-10-pro-xl-bootloader-state.sh "$BOOTLOADER_RUN"
```

## Result

Completed in the 2026-05-04T00:23Z attended window.

- Evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260504T002358Z-p-green-locked`
- Reviewer: `scripts/review-pixel-10-pro-xl-bootloader-state.sh`
- Reviewer result: `pass_count=35`, `gap_count=0`, `result=PASS`
- Fastboot product/serial: `mustang` / `63180DLCQ000AN`
- Lock state: `unlocked=no`, `secure=yes`
- Fastboot slot: `b`
- Bootloader/baseband: `deepspace-16.4-14791471` /
  `g5400i-251201-260127-B-14784805`
- Partition sizes captured for `metadata`, `userdata`, `super`, `boot_a/b`,
  `init_boot_a/b`, `vendor_boot_a/b`, and `vendor_kernel_boot_a/b`.
- Return proof: Green returned to stock Android ADB on serial
  `63180DLCQ000AN`; `sys.boot_completed=1` at 2026-05-04T00:25:11Z.
- Post-return stock state: fingerprint
  `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`,
  slot `_b`, verified boot `green`, `flash_locked=1`.

This closes only the locked bootloader baseline gate. P-GREEN still needs the
attended unlock and official restore-proof capsule before qualification smoke,
custom `init_boot`, MAX77759, or destructive storage work.
