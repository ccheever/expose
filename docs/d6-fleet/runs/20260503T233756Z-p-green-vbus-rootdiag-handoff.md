# P-GREEN VBUS Root-Port Diagnostic Handoff Capsule

Time: 2026-05-03T23:37:56Z
Lane: P-GREEN
Attention: attended
Classification: blocked

## Purpose

This is a prepared post-admission sacrificial run for P-GREEN. It exists so
the risky follow-up to P-MUSTANG's Pixel USB work can move to Green after Green
passes admission and qualification, instead of spending Porcelain's controlled
evidence lane on recovery-heavy role/VBUS/root-port variants.

Do not run this before:

1. P-GREEN bootloader baseline capture passes.
2. P-GREEN bootloader unlock is complete.
3. P-GREEN physical-unit restore proof is complete.
4. P-GREEN common/GKI `init_boot` qualification smoke passes.
5. The board deliberately assigns the post-017 risky follow-up to P-GREEN.

## Capsule

```yaml
capsule_version: 1
lane_id: P-GREEN
board_claims:
  - operator
  - build-machine-adb-server
  - build-machine-fastboot
  - build-machine-usb-p-green
  - powered-hub-keyboard
cross_lane_dependency: P-MUSTANG 014/015/016/017 define the hypothesis; P-GREEN must reproduce evidence on its own hardware before it can support any D6 routing decision.
serial_pinning:
  adb: adb -s 63180DLCQ000AN
  fastboot: fastboot -s 63180DLCQ000AN
stop_conditions:
  - P-GREEN admission or qualification is incomplete
  - P-MUSTANG 017 has not been run or its result does not justify moving risk to Green
  - operator cannot move Green to the powered hub/keyboard during the switch window
  - stock init_boot restore image hash does not match `65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`
  - any command target is not serial-pinned to `63180DLCQ000AN`
post_run_board_update: Record result in P-GREEN lane file, update board, and note whether the next Pixel role/VBUS/xHCI risk remains on P-GREEN or returns to P-MUSTANG.
attention_class: attended
device:
  name: Pixel 10 Pro XL Green
  serial: 63180DLCQ000AN
  product: mustang
  current_slot: capture immediately before run
  expected_post_run_state: stock Android with stock init_boot restored, or bootloader fastboot awaiting operator recovery
host:
  name: build-machine
  transport: ssh
  adb_expected: true
  fastboot_expected: true
  wifi_adb_expected: false
  windows_pink_expected: false
topology:
  phone_cable: start on build-machine USB, then operator moves Green to powered hub/keyboard during the payload's 60-second switch window
  control_cable: build-machine USB before and after hub window
  hub: powered USB-C hub used for Pixel D4 attempts
  keyboard: physical USB keyboard attached to powered hub
  power_source: powered hub during keyboard window
  attach_sequence: stock Android -> bootloader -> flash probe init_boot on active slot -> reboot into no-handoff payload -> move to hub during switch window -> wait for fastboot/ADB or manual bootloader recovery -> restore stock init_boot
  operator_physical_steps:
    - move Green from build-machine USB to powered hub/keyboard during the 60-second switch window
    - observe screen/keyboard LEDs if possible
    - be ready for Power+Volume Down bootloader recovery
artifact:
  label: pixel-d4-direct-role-vbus-rootdiag-017-attended-wait
  image_path: /home/ccheever/expose-build/images/pixel-d4-direct-role-vbus-rootdiag-017-attended-wait/init_boot.img
  image_sha256: 33196a28b57941c008741551d1f77c8f82923988cba9f2d5a7d82f275b8e3558
  payload_paths:
    - src/phase0/nothing-builtin-init/payload/expose-pixel-direct-role-vbus-rootdiag-017-attended-wait.rc
  payload_sha256:
    - 58ff6dc43bfbb52574151318c7cfce1f02cfb20db099e453de123d7032c4ab70
  rc_files:
    - src/phase0/nothing-builtin-init/payload/expose-pixel-direct-role-vbus-rootdiag-017-attended-wait.rc
  module_lists:
    - scripts/pixel-10-pro-xl-stage0-google-charger-gcpm.modules.load
  module_list_sha256:
    - e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66
  root_tree_manifest: /home/ccheever/expose-build/images/pixel-d4-direct-role-vbus-rootdiag-017-attended-wait/inputs.txt
writes:
  class: public-class-typec
  paths:
    - /sys/module/dwc_dptx/parameters/dp_enabled
    - /sys/class/typec/port0/port0.0/mode1/active
    - /sys/class/usb_role/c450000.usb3-role-switch/role
    - /sys/class/usb_role/i2c-10-003e-eusb2-repeater-role-switch/role
    - /sys/devices/platform/simple_usb_bus/c450000.usb3/desired_role
    - active-slot init_boot flash before run
  expected_effect: direct role/VBUS/root-port diagnostic with durable metadata markers; stock init_boot restored afterward
timeout:
  max_runtime_seconds: 1500
  recovery_watch: 014 showed this family may require Power+Volume Down; operator must be present for recovery.
restore:
  image_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img
  image_sha256: 65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7
  slot: active slot captured immediately before run
  command: serial-pinned fastboot flash init_boot_<slot>, then reboot to stock Android
  manual_buttons_expected: true
  automatic_restore_prequalified: false
proof:
  evidence_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/<timestamp>/durable-017-green
  expected_signal: non-none orientation plus host/source state, downstream `1-1` or `2-1` descriptors, and HID/input evidence.
  secondary_attended_signal: screen and keyboard LED/input observation during the hub window.
disproof:
  evidence_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/<timestamp>/durable-017-green
  expected_signal: stock-like orientation/PD/root-hub state but no downstream connect, or a split identifying which Type-C/MAX77759/C410/root-port state diverges.
forbidden_post_steps:
  - no metadata/userdata rootfs formatting
  - no additional role ladder after 017 writes
  - no second Pixel phone run until Green is restored or parked in a documented state
classification_notes: Prepared only. This is a future P-GREEN sacrificial acceleration run, not an admission or qualification run.
```

## Artifact Verification

- `init_boot.img` sha256: `33196a28b57941c008741551d1f77c8f82923988cba9f2d5a7d82f275b8e3558`
- `build.log` sha256: `73f414dadcbbab2a75d1ade5636f935119bf4f07e56e4c5120df7b2d50a86d10`
- `inputs.txt` sha256: `c8ae5e0b97d49cf033c90a3e0db0b351232f6475ddc60744e1fbcf204150d8e3`
- artifact `SHA256SUMS` sha256: `5c3fc27fd3f434b4dacb748c1d4a380b028f879be2f6bea6d899f69bcc201c1e`
- source commit recorded by the build: `3f0a1fc652dc6897ce344fd9b558fb035e803828`

## Result

Blocked. This capsule is ready only as a post-admission/post-qualification
handoff if P-MUSTANG's 017 result or its successor says the next useful Pixel
move is a riskier role/VBUS/root-port repeat on a sacrificial unit.
