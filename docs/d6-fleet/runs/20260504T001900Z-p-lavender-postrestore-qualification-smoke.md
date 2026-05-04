# 20260504T001900Z P-LAVENDER Post-Restore Qualification Smoke

Lane: `P-LAVENDER`
Attention: semi-attended
Status: blocked after restore proof; guarded wrappers and host artifacts staged; post-restore captures pending
Classification: future post-restore qualification capsule

## Purpose

Prepare the first Pixel 10a qualification smoke that may run only after
P-LAVENDER has bootloader baseline, unlock transition, physical restore proof,
post-restore stock capture, post-restore bootloader capture, and reviewed
Pixel 10a artifacts. This capsule exists to define the gate and restore
requirements. Host-only artifacts and guarded wrappers are now staged, but this
remains blocked from any phone command while post-restore captures are missing.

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
  - post-restore stock Android capture reports product stallion and build CP1A.260405.005 unless an operator intentionally updates first
  - post-restore bootloader capture reports product stallion and unlocked yes
  - active slot is captured from fastboot immediately before the run
  - Pixel 10a-specific qualification artifacts from `docs/d6-fleet/runs/20260504T011900Z-p-lavender-host-artifact-review.md` are staged on `build-machine`
  - guarded qualification wrappers from `docs/d6-fleet/runs/20260504T020454Z-p-lavender-qualification-chain-dry-run.md` are staged and hash-checked
  - stock init_boot restore image hash matches 2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea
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
  source_boot_image_path: /home/ccheever/expose-build/firmware/pixel-10a/probe-images/p-lavender-common-gki-builtin-initramfs-poll-handoff-001/boot.img
  source_boot_image_sha256: 168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2
  init_boot_image_path: /home/ccheever/expose-build/images/p-lavender-init-boot-wrapper-handoff-storage-smoke-001/init_boot.img
  init_boot_image_sha256: 71def6cff76f862913aa66ca51843c72b1344dacf8e5b2feff14b9f606ef3b07
  stock_init_boot_restore_sha256: 2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea
  payload_paths:
    - scripts/recapture-p-lavender-post-restore-state.sh
    - scripts/run-p-lavender-postrestore-qualification-chain.sh
    - scripts/review-p-lavender-qualification-smoke.sh
  payload_sha256:
    - 24c70bcf0461682b56380901208c0fc608bc04308c9a68ff4479f6fbfed254da
    - 479b25645d5b9dab8e04f534faa9f915b2985277bfbd55ba3f889584c1eb57ca
    - d8452242b8bae16b216d3da75aa032f33cf65878ee6699c30ec9b6e1e8c822b7
  root_tree_manifest: /home/ccheever/expose-build/firmware/pixel-10a/probe-images/p-lavender-common-gki-builtin-initramfs-poll-handoff-001/builtin-initramfs.manifest
writes:
  class: other
  paths:
    - active-slot init_boot
  expected_effect: temporary reviewed probe init_boot flash, followed by stock Pixel 10a init_boot restore in the same wrapper run
timeout:
  max_runtime_seconds: 420
  recovery_watch: leave phone in bootloader and wait for operator if automatic restore fails
restore:
  image_path: /home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1/unpacked/image/init_boot.img
  image_sha256: 2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea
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
classification_notes: Prepared only. Host artifacts and guarded wrappers are staged, but do not run or flash them until post-restore stock Android capture and post-restore bootloader capture are complete and the exact active slot is captured immediately before the run.
```

## Command

Dry-run readiness checks are authorized because they verify hashes and list
serial-pinned transport state only:

```sh
ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
./scripts/run-p-lavender-postrestore-qualification-chain.sh
```

The execute form is not authorized yet. It becomes eligible only after
post-restore stock Android and bootloader captures are recorded, the active
slot is captured immediately before the run, and the staged artifacts are
rechecked against `stallion` `CP1A.260405.005` stock restore facts:

```sh
ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
./scripts/run-p-lavender-postrestore-qualification-chain.sh --execute
```

## Result

Blocked. Official restore proof has passed and host artifacts plus guarded
wrappers are staged, but post-restore Android capture and post-restore
bootloader capture are still missing. The latest dry run passed artifact hash
checks and then stopped at `DRY_RUN_BLOCKED_USB_ONLY` because Lavender is
visible as Pixel MTP but absent from ADB and fastboot. This capsule remains a
prepared future qualification gate, not permission to flash while the operator
is away.
