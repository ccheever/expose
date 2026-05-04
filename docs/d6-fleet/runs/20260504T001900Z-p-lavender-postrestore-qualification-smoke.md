# 20260504T001900Z P-LAVENDER Post-Restore Qualification Smoke

Lane: `P-LAVENDER`
Attention: semi-attended
Status: blocked-prepared
Classification: future post-restore qualification capsule

## Purpose

Prepare the first Pixel 10a qualification smoke that may run only after
P-LAVENDER has bootloader baseline, unlock transition, physical restore proof,
and post-restore stock capture. This capsule exists to define the gate and
restore requirements. It is not authorization to build, flash, or run a Pixel
10a stage0 image while restore proof is still missing.

## Capsule

```yaml
capsule_version: 1
lane_id: P-LAVENDER
board_claims:
  - build-machine-adb-server
  - build-machine-fastboot
  - build-machine-usb-p-lavender
cross_lane_dependency: Porcelain and Green use the Pixel init_boot wrapper family, but P-LAVENDER must use stallion-specific stock restore facts and a reviewed Pixel 10a artifact.
serial_pinning:
  adb: adb -s 5B281JEA315841
  fastboot: fastboot -s 5B281JEA315841
preconditions:
  - P-LAVENDER stock admission is positive
  - P-LAVENDER bootloader-side baseline is recorded
  - P-LAVENDER bootloader unlock transition is recorded
  - P-LAVENDER physical restore proof is recorded
  - post-restore stock Android capture still reports product stallion and build BD6A.251031.001.A4 unless an operator intentionally updates first
  - active slot is captured from fastboot immediately before the run
  - a Pixel 10a-specific qualification artifact is built and reviewed after restore proof
  - stock init_boot restore image hash matches 09bc564f9f01937a41debbfff0c960b6c899af2b547fce86d82b5e30934f2b26
stop_conditions:
  - any precondition is missing
  - product is not stallion
  - serial is not 5B281JEA315841
  - active slot does not match the slot selected in command notes
  - stock init_boot restore image hash does not match the expected stallion hash
  - artifact manifest target product is not stallion
  - artifact or command depends on a mustang-only boot image or factory bundle
post_run_board_update: Update P-LAVENDER lane file, LLP 0135, and board with smoke evidence, restored stock state, and whether Pixel 10a may take the next D6 gate.
attention_class: semi-attended
device:
  name: Pixel 10a Lavender
  serial: 5B281JEA315841
  product: stallion
  current_slot: capture immediately before run
  expected_post_run_state: stock Android with stock init_boot restored
host:
  name: build-machine
  transport: ssh
  adb_expected: true
  fastboot_expected: true
  wifi_adb_expected: false
topology:
  phone_cable: existing build-machine USB cable, no hub
  control_cable: same USB cable
  hub: none
  keyboard: none
  power_source: build-machine USB
  attach_sequence: stock Android -> reboot bootloader -> flash reviewed Pixel 10a probe init_boot on active slot -> transient fastboot boot reviewed compatible boot.img if required -> Android evidence -> restore stock init_boot
  operator_physical_steps:
    - recover to bootloader with buttons only if automatic restore does not return Android
artifact:
  label: p-lavender-common-gki-init-boot-wrapper-handoff-smoke
  image_path: PENDING_PIXEL_10A_REVIEWED_ARTIFACT
  image_sha256: PENDING_PIXEL_10A_REVIEWED_ARTIFACT
  payload_paths:
    - PENDING_PIXEL_10A_RUNNER_REVIEW
  payload_sha256:
    - PENDING_PIXEL_10A_RUNNER_REVIEW
  root_tree_manifest: PENDING_PIXEL_10A_REVIEWED_ARTIFACT
writes:
  class: other
  paths:
    - active-slot init_boot
  expected_effect: temporary reviewed probe init_boot flash, followed by stock Pixel 10a init_boot restore in the same wrapper run
timeout:
  max_runtime_seconds: 420
  recovery_watch: leave phone in bootloader and wait for operator if automatic restore fails
restore:
  image_path: /home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-bd6a.251031.001.a4-factory-7420a527/unpacked/image/init_boot.img
  image_sha256: 09bc564f9f01937a41debbfff0c960b6c899af2b547fce86d82b5e30934f2b26
  slot: active slot captured immediately before run
  command: serial-pinned fastboot flash init_boot_<slot>, then reboot to stock Android
  manual_buttons_expected: false
  automatic_restore_prequalified: false
proof:
  evidence_path: /home/ccheever/expose-build/images/p-lavender-common-gki-init-boot-wrapper-<timestamp>.summary.txt
  expected_signal: source compatible boot image active if used, probe init_boot marker active during run, stock init_boot restored afterward, sys.boot_completed=1.
disproof:
  evidence_path: /home/ccheever/expose-build/images/p-lavender-common-gki-init-boot-wrapper-<timestamp>.summary.txt
  expected_signal: no Android return, product/serial mismatch, stock restore mismatch, or missing probe marker.
forbidden_post_steps:
  - no no-handoff display payload
  - no USB role writes
  - no metadata/userdata writes
classification_notes: Prepared only. Do not run, flash, or build the Pixel 10a artifact until bootloader baseline, unlock transition, and physical restore proof are complete and reviewed.
```

## Command

No command is authorized yet. Fill this section only after the attended
unlock/restore proof passes and a Pixel 10a-specific qualification artifact is
built and reviewed against `stallion` stock restore facts.

## Result

Blocked. This capsule is a prepared future qualification gate, not permission
to touch the phone while the operator is away.
