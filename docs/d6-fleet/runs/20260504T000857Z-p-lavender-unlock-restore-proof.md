# 20260504T000857Z P-LAVENDER Unlock And Restore Proof Capsule

Lane: `P-LAVENDER`
Attention: attended
Status: queued; blocked until operator accepts destructive Pixel 10a work

## Purpose

This capsule promotes P-LAVENDER from stock-admitted hardware-diversity lane to
a recoverable Pixel 10a experiment lane. It captures the locked bootloader
baseline, unlocks the physical unit, proves the local official factory restore
path works on serial `5B281JEA315841`, then recaptures stock Android and
bootloader state.

This is not an unattended run. It requires physical confirmation for
`fastboot flashing unlock`, and the unlock/restore flow is expected to wipe
userdata and metadata.

## Capsule

```yaml
capsule_version: 1
lane_id: P-LAVENDER
board_claims:
  - operator
  - build-machine-adb-server
  - build-machine-fastboot
  - build-machine-usb-p-lavender
  - pixel-destructive-write
serial_pinning:
  adb: adb -s 5B281JEA315841
  fastboot: fastboot -s 5B281JEA315841
stop_conditions:
  - operator is not present
  - board or remote lock conflict exists
  - any command target is not serial-pinned to `5B281JEA315841`
  - locked bootloader baseline capture is missing or not reviewed
  - `fastboot -s 5B281JEA315841 getvar product` is not `stallion`
  - staged factory bundle checksum is not `verified` / `full-sha256`
  - staged bundle bootloader/baseband requirements do not match the device
  - restore wrapper is not run with `PIXEL_RESTORE_SUBDIR=pixel-10a`
post_run_board_update: Update P-LAVENDER lane, LLP 0135, operator log if present, and board with unlock state, restore evidence path, post-restore stock build, fastboot slot, and whether Pixel 10a qualification smoke may be prepared.
attention_class: attended
device:
  name: Pixel 10a Lavender
  serial: 5B281JEA315841
  product: stallion
  current_slot: capture immediately before unlock and after restore
  expected_post_run_state: stock Android restored from official `BD6A.251031.001.A4` factory image; bootloader remains unlocked unless a separate relock capsule is approved
host:
  name: build-machine
  transport: ssh
  adb_expected: true before unlock; may require reauthorization after wipe
  fastboot_expected: true
topology:
  phone_cable: existing build-machine USB cable
  hub: none
  keyboard: none
  attach_sequence: stock Android -> locked bootloader baseline -> unlock confirmation on phone -> setup/ADB reauthorization if needed -> serial-pinned official factory restore -> stock captures
  operator_physical_steps:
    - confirm `fastboot flashing unlock` on the phone
    - after wipe, complete enough Android setup to enable/authorize USB debugging for post-restore stock capture if needed
    - use Power+Volume Down only if the phone fails to return to bootloader/Android automatically
artifact:
  label: p-lavender-unlock-restore-proof
  image_path: /home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-bd6a.251031.001.a4-factory-7420a527
  image_sha256: 7420a527d57c9f52192c4d54e0add37ae41c87b3f0f5c468b3c467cfc9c33182
  root_tree_manifest: /home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-bd6a.251031.001.a4-factory-7420a527/staging-metadata.txt
writes:
  class: destructive-restore
  paths:
    - boot chain and logical partitions named by factory `fastboot-info.txt`
    - userdata
    - metadata
  expected_effect: bootloader unlock wipe plus official stock restore; no Expose D6 payload remains installed
timeout:
  max_runtime_seconds: 1800
  recovery_watch: if restore fails, leave the phone in bootloader and stop for operator decision
restore:
  image_path: /home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-bd6a.251031.001.a4-factory-7420a527
  image_sha256: 7420a527d57c9f52192c4d54e0add37ae41c87b3f0f5c468b3c467cfc9c33182
  slot: factory `flash-all.sh` / fastbootd flow controls slot state; capture before and after
  command: serial-pinned `PIXEL_RESTORE_SUBDIR=pixel-10a scripts/restore-pixel-10-pro-xl-stock.sh --execute`
  manual_buttons_expected: unlock confirmation only; recovery buttons only if automation fails
  automatic_restore_prequalified: false until this capsule passes
proof:
  evidence_path: /home/ccheever/expose-build/firmware/pixel-10a/restore-runs/<timestamp>
  expected_signal: restore wrapper summary shows serial `5B281JEA315841`, product `stallion`, checksum `verified`, matching bootloader/baseband requirements, and a complete `flash-all.sh` transcript; post-restore stock capture reports Android boot completed and Pixel 10a stock build.
  secondary_attended_signal: operator confirms unlock prompt was accepted and any Android setup/ADB authorization needed for post-restore capture was completed.
disproof:
  evidence_path: /home/ccheever/expose-build/firmware/pixel-10a/restore-runs/<timestamp>
  expected_signal: serial mismatch, product mismatch, checksum mismatch, bootloader/baseband mismatch, `flash-all.sh` failure, no Android return, or inability to recapture stock state.
forbidden_post_steps:
  - no Pixel 10a D6 smoke until restore proof and post-restore captures are reviewed
  - no Pixel 10a rootfs/metadata write
  - no bootloader relock in this capsule
classification_notes: This is an attended destructive stock-restore proof. It intentionally spends the P-LAVENDER wipe only after the operator accepts Pixel 10a unlock/restore work.
```

## Command Sequence

Run on `build-machine` after taking board claims and lock files, from a current
checkout that includes the `PIXEL_*_SUBDIR` script environment support.

```sh
cd /home/ccheever/projects/expose

ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
EXPECTED_ADB_PRODUCT=stallion \
EXPECTED_FASTBOOT_PRODUCT=stallion \
PIXEL_BOOTLOADER_SUBDIR=pixel-10a \
REBOOT_AFTER_CAPTURE=no \
./scripts/capture-pixel-10-pro-xl-bootloader-state.sh --label p-lavender-pre-unlock-locked

PRE_UNLOCK_BOOTLOADER_RUN="$(readlink -f /home/ccheever/expose-build/firmware/pixel-10a/bootloader-state/latest)"
EXPECTED_SERIAL=5B281JEA315841 \
EXPECTED_PRODUCT=stallion \
EXPECTED_UNLOCKED=no \
EXPECTED_LABEL=p-lavender-pre-unlock-locked \
EXPECT_REBOOT_AFTER=no \
./scripts/review-pixel-10-pro-xl-bootloader-state.sh "$PRE_UNLOCK_BOOTLOADER_RUN"

fastboot -s 5B281JEA315841 flashing unlock
# Confirm unlock on the phone. Expect userdata wipe.

ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
EXPECTED_ADB_PRODUCT=stallion \
EXPECTED_FASTBOOT_PRODUCT=stallion \
PIXEL_RESTORE_SUBDIR=pixel-10a \
./scripts/restore-pixel-10-pro-xl-stock.sh --execute \
  /home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-bd6a.251031.001.a4-factory-7420a527

RESTORE_RUN="$(ls -td /home/ccheever/expose-build/firmware/pixel-10a/restore-runs/* | head -1)"
EXPECTED_SERIAL=5B281JEA315841 \
EXPECTED_PRODUCT=stallion \
./scripts/review-pixel-10-pro-xl-restore-run.sh "$RESTORE_RUN"

ANDROID_SERIAL=5B281JEA315841 \
./scripts/capture-pixel-10a-stock-admission.sh \
  --serial 5B281JEA315841 \
  --expected-product stallion \
  --label p-lavender-post-restore-stock

ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
EXPECTED_ADB_PRODUCT=stallion \
EXPECTED_FASTBOOT_PRODUCT=stallion \
PIXEL_BOOTLOADER_SUBDIR=pixel-10a \
REBOOT_AFTER_CAPTURE=yes \
./scripts/capture-pixel-10-pro-xl-bootloader-state.sh --label p-lavender-post-restore-unlocked

POST_RESTORE_BOOTLOADER_RUN="$(readlink -f /home/ccheever/expose-build/firmware/pixel-10a/bootloader-state/latest)"
EXPECTED_SERIAL=5B281JEA315841 \
EXPECTED_PRODUCT=stallion \
EXPECTED_UNLOCKED=yes \
EXPECTED_LABEL=p-lavender-post-restore-unlocked \
EXPECT_REBOOT_AFTER=yes \
./scripts/review-pixel-10-pro-xl-bootloader-state.sh "$POST_RESTORE_BOOTLOADER_RUN"
```

## Result

Prepared only. No unlock, restore, flash, wipe, bootloader cycle, or phone
command was run for this capsule.
