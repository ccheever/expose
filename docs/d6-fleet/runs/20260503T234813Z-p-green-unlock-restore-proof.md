# P-GREEN Unlock And Restore Proof Capsule

Time: 2026-05-03T23:48:13Z
Lane: P-GREEN
Attention: attended
Classification: blocked

## Purpose

This capsule covers the operator-window step that promotes P-GREEN from stock
admission to a recoverable sacrificial Pixel lane: capture the locked
bootloader baseline, unlock the physical unit, prove that the local official
factory restore path works on serial `63180DLCQ000AN`, then recapture stock
Android and bootloader state.

This is not an unattended capsule. It requires physical confirmation on the
phone for `fastboot flashing unlock`, and the unlock/restore flow is expected
to wipe user data.

## Capsule

```yaml
capsule_version: 1
lane_id: P-GREEN
board_claims:
  - operator
  - build-machine-adb-server
  - build-machine-fastboot
  - build-machine-usb-p-green
  - pixel-destructive-write
cross_lane_dependency: none for proof; Porcelain only justifies the script family shape.
serial_pinning:
  adb: adb -s 63180DLCQ000AN
  fastboot: fastboot -s 63180DLCQ000AN
stop_conditions:
  - operator is not present
  - locked bootloader baseline capture is missing or not reviewed
  - any visible target other than known lane serials appears on build-machine and serial pinning cannot be verified
  - `fastboot -s 63180DLCQ000AN getvar product` is not `mustang`
  - staged factory bundle checksum is not `verified` / `full-sha256`
  - staged bundle bootloader/baseband requirements do not match the device
  - restore wrapper is not the serial-pinning version that creates a fastboot wrapper for `flash-all.sh`
post_run_board_update: Update P-GREEN lane, operator log, and board with unlock state, restore evidence path, post-restore stock build, fastboot slot, and whether qualification smoke may proceed.
attention_class: attended
device:
  name: Pixel 10 Pro XL Green
  serial: 63180DLCQ000AN
  product: mustang
  current_slot: capture immediately before unlock and after restore
  expected_post_run_state: stock Android restored from official factory image; bootloader remains unlocked unless operator explicitly relocks in a separate capsule
host:
  name: build-machine
  transport: ssh
  adb_expected: true before unlock; may require reauthorization after wipe
  fastboot_expected: true
  wifi_adb_expected: false
  windows_pink_expected: false
topology:
  phone_cable: existing build-machine USB cable
  control_cable: same USB cable
  hub: none
  keyboard: none
  power_source: build-machine USB
  attach_sequence: stock Android -> locked bootloader baseline -> unlock confirmation on phone -> setup/ADB reauthorization if needed -> serial-pinned official factory restore -> stock captures
  operator_physical_steps:
    - confirm `fastboot flashing unlock` on the phone
    - after wipe, complete enough Android setup to re-enable/authorize USB debugging if the post-restore stock capture needs ADB
    - use Power+Volume Down only if the phone fails to return to bootloader/Android automatically
artifact:
  label: p-green-unlock-restore-proof
  image_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273
  image_sha256: 7d9d82730ac54306622ca666cd97cc13991a33c05983a9aa75b6b8d4d61f1ab1
  payload_paths:
    - /home/ccheever/projects/expose-p-green-main/scripts/capture-pixel-10-pro-xl-bootloader-state.sh
    - /home/ccheever/projects/expose-p-green-main/scripts/review-pixel-10-pro-xl-bootloader-state.sh
    - /home/ccheever/projects/expose-p-green-main/scripts/restore-pixel-10-pro-xl-stock.sh
    - /home/ccheever/projects/expose-p-green-main/scripts/review-pixel-10-pro-xl-restore-run.sh
    - /home/ccheever/projects/expose-p-green-main/scripts/collect-pixel-10-pro-xl-device-info.sh
  payload_sha256: capture immediately before run
  rc_files: []
  module_lists: []
  module_list_sha256: []
  root_tree_manifest: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/staging-metadata.txt
writes:
  class: destructive-restore
  paths:
    - boot chain and logical partitions named by the factory `fastboot-info.txt`
    - userdata
    - metadata
  expected_effect: bootloader unlock wipe plus official stock restore; no Expose D6 payload remains installed
timeout:
  max_runtime_seconds: 1800
  recovery_watch: if restore fails, leave the phone in bootloader and stop for operator decision
restore:
  image_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273
  image_sha256: 7d9d82730ac54306622ca666cd97cc13991a33c05983a9aa75b6b8d4d61f1ab1
  slot: factory `flash-all.sh` / fastbootd flow controls slot state; capture before and after
  command: serial-pinned `scripts/restore-pixel-10-pro-xl-stock.sh --execute`
  manual_buttons_expected: unlock confirmation only; recovery buttons only if automation fails
  automatic_restore_prequalified: false until this capsule passes
proof:
  evidence_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/restore-runs/<timestamp>
  expected_signal: restore wrapper summary shows serial `63180DLCQ000AN`, product `mustang`, checksum `verified`, matching bootloader/baseband requirements, and a complete `flash-all.sh` transcript; post-restore stock capture reports Android boot completed and Pixel 10 Pro XL stock build.
  secondary_attended_signal: operator confirms unlock prompt was accepted and any Android setup/ADB authorization needed for post-restore capture was completed.
disproof:
  evidence_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/restore-runs/<timestamp>
  expected_signal: serial mismatch, product mismatch, checksum mismatch, bootloader/baseband mismatch, `flash-all.sh` failure, no Android return, or inability to recapture stock state.
forbidden_post_steps:
  - no qualification smoke until restore proof and post-restore captures are reviewed
  - no P-GREEN D4 role/VBUS probes
  - no metadata rootfs write
  - no bootloader relock in this capsule
classification_notes: This is an attended destructive stock-restore proof. It intentionally spends the P-GREEN wipe because Green is the sacrificial-after-admission Pixel lane under LLP 0134.
```

## Command Sequence

Run on `build-machine` after taking board claims and lock files:

```sh
cd /home/ccheever/projects/expose-p-green-main

ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
EXPECTED_FASTBOOT_PRODUCT=mustang \
REBOOT_AFTER_CAPTURE=no \
./scripts/capture-pixel-10-pro-xl-bootloader-state.sh --label p-green-pre-unlock-locked

PRE_UNLOCK_BOOTLOADER_RUN="$(readlink -f /home/ccheever/expose-build/firmware/pixel-10-pro-xl/bootloader-state/latest)"
EXPECTED_SERIAL=63180DLCQ000AN \
EXPECTED_PRODUCT=mustang \
EXPECTED_UNLOCKED=no \
EXPECTED_LABEL=p-green-pre-unlock-locked \
EXPECT_REBOOT_AFTER=no \
./scripts/review-pixel-10-pro-xl-bootloader-state.sh "$PRE_UNLOCK_BOOTLOADER_RUN"

fastboot -s 63180DLCQ000AN flashing unlock
# Confirm unlock on the phone. Expect userdata wipe.

ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
EXPECTED_FASTBOOT_PRODUCT=mustang \
./scripts/restore-pixel-10-pro-xl-stock.sh --execute \
  /home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273

RESTORE_RUN="$(ls -td /home/ccheever/expose-build/firmware/pixel-10-pro-xl/restore-runs/* | head -1)"
EXPECTED_SERIAL=63180DLCQ000AN \
EXPECTED_PRODUCT=mustang \
./scripts/review-pixel-10-pro-xl-restore-run.sh "$RESTORE_RUN"

ANDROID_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
./scripts/collect-pixel-10-pro-xl-device-info.sh --label p-green-post-restore-stock

ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
EXPECTED_FASTBOOT_PRODUCT=mustang \
REBOOT_AFTER_CAPTURE=yes \
./scripts/capture-pixel-10-pro-xl-bootloader-state.sh --label p-green-post-restore-unlocked

POST_RESTORE_BOOTLOADER_RUN="$(readlink -f /home/ccheever/expose-build/firmware/pixel-10-pro-xl/bootloader-state/latest)"
EXPECTED_SERIAL=63180DLCQ000AN \
EXPECTED_PRODUCT=mustang \
EXPECTED_UNLOCKED=yes \
EXPECTED_LABEL=p-green-post-restore-unlocked \
EXPECT_REBOOT_AFTER=yes \
./scripts/review-pixel-10-pro-xl-bootloader-state.sh "$POST_RESTORE_BOOTLOADER_RUN"
```

## Result

Superseded by the attended run recorded in
`docs/d6-fleet/runs/20260504T004443Z-p-green-unlock-restore-proof-run.md`.
The operator confirmed the unlock prompt and the official restore transcript
reviewed PASS, but post-restore stock and unlocked bootloader recaptures remain
pending because Green disappeared from ADB/fastboot after the restore reboot.
