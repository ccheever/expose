# P-GREEN Stock Admission Capture

Time: 2026-05-03T23:28:47Z
Lane: P-GREEN
Attention: unattended
Classification: inventory

## Capsule

```yaml
capsule_version: 1
lane_id: P-GREEN
board_claims:
  - build-machine-adb-server
  - build-machine-fastboot
  - build-machine-usb-p-green
cross_lane_dependency: P-MUSTANG facts justify expecting product `mustang`, but P-GREEN must prove its own stock baseline.
serial_pinning:
  adb: adb -s 63180DLCQ000AN
  fastboot: fastboot -s 63180DLCQ000AN
stop_conditions:
  - ADB serial `63180DLCQ000AN` is not visible as product `mustang`
  - any command targets a device without `ANDROID_SERIAL=63180DLCQ000AN`
  - capture would require screen prompts, cable movement, reboot, or unlock action
post_run_board_update: Update P-GREEN lane file with stock capture path and release claims.
attention_class: unattended
device:
  name: Pixel 10 Pro XL Green
  serial: 63180DLCQ000AN
  product: mustang
  current_slot: unknown before capture
  expected_post_run_state: stock Android, no reboot
host:
  name: build-machine
  transport: ssh
  adb_expected: true
  fastboot_expected: false
  wifi_adb_expected: false
  windows_pink_expected: false
topology:
  phone_cable: existing build-machine USB cable, no movement
  control_cable: same USB cable
  hub: none
  keyboard: none
  power_source: build-machine USB
  attach_sequence: already attached before capture
  operator_physical_steps: []
artifact:
  label: stock-android-admission-capture
  image_path: ""
  image_sha256: ""
  payload_paths: []
  payload_sha256: []
  rc_files: []
  module_lists: []
  module_list_sha256: []
  root_tree_manifest: ""
writes:
  class: read-only-inventory
  paths: []
  expected_effect: host-side stock-state bundle only
timeout:
  max_runtime_seconds: 300
  recovery_watch: no reboot expected
restore:
  image_path: ""
  image_sha256: ""
  slot: ""
  command: none
  manual_buttons_expected: false
  automatic_restore_prequalified: false
proof:
  evidence_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/latest
  expected_signal: summary reports serial 63180DLCQ000AN, product mustang, stock fingerprint, slot, lock state, and model.
  secondary_attended_signal: ""
disproof:
  evidence_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/latest
  expected_signal: missing or unauthorized ADB, non-mustang product, or failed required stock captures.
forbidden_post_steps:
  - no reboot
  - no unlock
  - no fastboot flash
classification_notes: LLP 0130 U-STOCK-NOHUB-CAPTURE; read-only over existing ADB.
```

## Result

Completed on `build-machine` with `ANDROID_SERIAL=63180DLCQ000AN` and
`EXPECTED_ADB_PRODUCT=mustang`.

- Evidence path: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/20260503T232923Z-p-green-admission-stock`
- Bundle index: `SHA256SUMS` sha256 `1e65df4c0547df50f88580d41ec1c827fdcf167475dd50db326bbee01ce5fd81`
- Serial: `63180DLCQ000AN`
- Product/model: `mustang` / Pixel 10 Pro XL
- Platform/SoC: `laguna` / Tensor G5
- Stock build: `google/mustang/mustang:16/CP1A.260305.018/14887507:user/release-keys`
- Slot from Android: `_a`
- Bootloader state from Android properties: locked, green verified boot, `flash_locked=1`
- Bootloader/baseband properties: `deepspace-16.4-14791471`, `g5400i-251201-260127-B-14784805,g5400i-251201-260127-B-14784805`
- Capture failures: optional `proc-device-tree-ls` and `display-modes:/sys/class/drm/card0-DSI-1/modes`; required captures succeeded.

Interpretation: P-GREEN passed the stock Android identity part of admission and
confirmed the box serial is also the transport serial. It remains blocked on
bootloader baseline, unlock state transition, and physical-unit restore proof
before any D6 probe, stage0 smoke, persistent `init_boot`, or destructive Pixel
storage work.
