# P-GREEN MAX77759 USB Data-Switch Handoff

Time: 2026-05-03T23:50:49Z
Lane: P-GREEN
Attention: attended
Classification: reviewed-negative

## Purpose

This is the P-GREEN handoff capsule for the next Pixel USB input variable.
P-MUSTANG 017 proved the specific split documented in
`docs/pixel-usb-host-static-findings.md`: xHCI/root hubs exist, Type-C
orientation is non-none, but no downstream `1-1` or `2-1` hub/keyboard device
appears and kmsg lacks a positive `usb_comm capable true` transition.

2026-05-04 update: those gates were later satisfied and the attended run was
executed at `20260504T042931Z`. The review result is recorded in
`docs/d6-fleet/runs/20260504T081329Z-p-green-max77759-review-result.md`; the
candidate matched the P-MUSTANG 017 no-downstream/no-HID split and did not
produce a positive D4 keyboard signal.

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
cross_lane_dependency: P-MUSTANG 017 satisfied; retained bundle classified as `SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW`.
serial_pinning:
  adb: adb -s 63180DLCQ000AN
  fastboot: fastboot -s 63180DLCQ000AN
stop_conditions:
  - P-GREEN bootloader baseline is missing
  - P-GREEN unlock/restore proof is missing
  - P-GREEN qualification smoke is missing
  - P-MUSTANG 017 evidence or classification is later invalidated
  - implementation is a raw unreviewed SPMI/register poke instead of a source-backed TCPCI/MAX77759 driver-path helper or kernel change
  - operator cannot move Green to the powered hub/keyboard during the switch window
post_run_board_update: Record whether the MAX77759 data-switch variable creates downstream USB devices, HID/input, or a sharper negative split; update P-GREEN and Pixel USB findings.
attention_class: attended
device:
  name: Pixel 10 Pro XL Green
  serial: 63180DLCQ000AN
  product: mustang
  current_slot: capture immediately before run
  expected_post_run_state: stock Android with stock init_boot restored
host:
  name: build-machine
  transport: ssh
  adb_expected: true before run
  fastboot_expected: true
  wifi_adb_expected: false
  windows_pink_expected: false
topology:
  phone_cable: start on build-machine USB, then operator moves Green to powered hub/keyboard during the payload switch window
  control_cable: build-machine USB before and after the hub phase
  hub: powered USB-C hub with known keyboard
  keyboard: Dell KB216 and/or NK87 as used in Pixel stock oracle work
  power_source: powered hub during host-input phase
  attach_sequence: stock Android -> bootloader -> flash/boot approved `init_boot` artifact -> display wait -> operator hub move -> role/data-switch probe -> restore stock init_boot
  operator_physical_steps:
    - move Green from build-machine USB to powered hub/keyboard during the switch window
    - observe display/keyboard LEDs if visible
    - recover with Power+Volume Down only if automatic restore does not regain fastboot/ADB
artifact:
  label: p-green-max77759-usbsw-rootdiag-001-attended-wait
  init_boot_image_path: /home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/init_boot.img
  init_boot_image_sha256: e49ff8b201c199c0a8c1d3ec95ad343380a083c2b4bd71d95a33bf769badf8d0
  boot_image_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/boot.img
  boot_image_sha256: 2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749
  payload_paths:
    - /home/ccheever/projects/expose-p-green-main/scripts/run-pixel-10-pro-xl-d1b-prekeyboard-probe.sh
    - /home/ccheever/projects/expose-p-green-main/src/phase0/nothing-builtin-init/payload/expose-pixel-direct-role-vbus-rootdiag-017-attended-wait.rc
  payload_sha256:
    - capture from committed snapshot immediately before run
    - 58ff6dc43bfbb52574151318c7cfce1f02cfb20db099e453de123d7032c4ab70
  rc_files:
    - src/phase0/nothing-builtin-init/payload/expose-pixel-direct-role-vbus-rootdiag-017-attended-wait.rc
  module_lists:
    - /home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/pixel-google-charger-gcpm.modules.load
  module_list_sha256:
    - e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66
  root_tree_manifest: /home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/SHA256SUMS
writes:
  class: other
  paths:
    - active-slot init_boot
    - source-backed MAX77759/TCPCI USB data-switch path during stage0 only
  expected_effect: test whether enabling the TCPC USB data switch connects the powered hub downstream after role/root-hub creation
timeout:
  max_runtime_seconds: 900
  recovery_watch: leave phone in bootloader and wait for operator if automatic restore fails
restore:
  image_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img
  image_sha256: 65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7
  slot: active slot captured immediately before run
  command: serial-pinned stock `init_boot` flash, then reboot to stock Android
  manual_buttons_expected: only if automatic recovery fails
  automatic_restore_prequalified: false until P-GREEN qualification smoke passes
proof:
  evidence_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/<timestamp>/durable-max77759-green
  expected_signal: after the data-switch variable, downstream `1-1` or `2-1` descriptors plus HID/input appear under the same orientation/root-hub state that 017 lacked.
  secondary_attended_signal: operator reports keyboard LED or on-screen input response if visible.
disproof:
  evidence_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/<timestamp>/durable-max77759-green
  expected_signal: root hubs still no downstream, no role/root-hub creation, data-switch helper cannot reach the TCPCI/MAX77759 path, or stock restore failure.
forbidden_post_steps:
  - no raw SPMI writes without a separate review
  - no metadata rootfs write in the same run
  - no second risky Pixel run until Green is restored or parked in a documented state
classification_notes: The 017 condition is satisfied. This capsule scopes the next risky variable, but does not authorize implementation or phone execution before P-GREEN admission gates and source-backed implementation review.
```

## Runner

When the post-restore recaptures and qualification smoke have both passed, and
the operator has claimed the powered hub/keyboard window, use the existing D1b
no-handoff runner with the Green MAX77759 boot image and wrapper:

```sh
cd /home/ccheever/projects/expose-p-green-main

LABEL=p-green-max77759-usbsw-rootdiag-001-attended-wait-run-$(date -u +%Y%m%dT%H%M%SZ)
SUMMARY_PATH=/home/ccheever/expose-build/images/$LABEL.summary.txt

ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
PIXEL_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
EXPECTED_FASTBOOT_PRODUCT=mustang \
PROBE_LABEL="$LABEL" \
PROBE_INIT_BOOT_IMAGE=/home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/init_boot.img \
EXPECTED_PROBE_INIT_BOOT_SHA256=e49ff8b201c199c0a8c1d3ec95ad343380a083c2b4bd71d95a33bf769badf8d0 \
PROBE_BOOT_IMAGE=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/boot.img \
STOCK_INIT_BOOT_IMAGE=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img \
SUMMARY_PATH="$SUMMARY_PATH" \
POLL_LOG_PATH="${SUMMARY_PATH%.summary.txt}.poll.txt" \
WAIT_FOR_FASTBOOT_RETURN_SECONDS=1500 \
RECOVERY_WATCH_AFTER_TIMEOUT_SECONDS=600 \
USB_POLL_INTERVAL_SECONDS=5 \
METADATA_ACONFIG_PATTERNS='expose-pixel-d4-017-*.txt' \
DURABLE_STAGE0_MARKER_PATH=/metadata/aconfig/expose-pixel-d4-017-marker-done.txt \
./scripts/run-pixel-10-pro-xl-d1b-prekeyboard-probe.sh
```

The operator move remains mandatory: Green starts on the build-machine USB
cable, then the operator moves it to the powered hub/keyboard during the
payload's 60-second switch window. If automatic recovery does not regain
fastboot, stop and use Power+Volume Down only to return Green to bootloader for
the serial-pinned stock `init_boot` restore.

## Implementation Notes

`docs/pixel-usb-host-static-findings.md` says the relevant register is
`TCPC_VENDOR_USBSW_CTRL = 0x93`, with enable value `0x9`, but also says the
safer implementation route is through the existing TCPCI/MAX77759 driver path,
not an arbitrary raw register poke. The first implementation should therefore
be one of:

- a tiny source-backed kernel change that exposes or triggers the existing
  `set_partner_usb_comm_capable(true)` path only for this diagnostic build; or
- a helper that calls into an existing reviewed TCPCI/MAX77759 control path if
  one is available in stage0.

The run should retain the same evidence shape as 017 so the only new variable
is the data-switch enablement.

The source-backed implementation plan is recorded in
`docs/d6-fleet/runs/20260504T001107Z-p-green-max77759-source-plan.md`.

The host-only boot image packaging is recorded in
`docs/d6-fleet/runs/20260504T003755Z-p-green-max77759-boot-image-packaging.md`.
That artifact has boot image sha256
`2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749` and kernel
cmdline `tcpci_maxim.force_usb_comm_capable=1`, but it does not authorize a
phone run before the Green unlock/restore and qualification gates pass.

The host-only `init_boot` wrapper packaging is recorded in
`docs/d6-fleet/runs/20260504T010126Z-p-green-max77759-init-boot-wrapper-build.md`.
That artifact has `init_boot.img` sha256
`e49ff8b201c199c0a8c1d3ec95ad343380a083c2b4bd71d95a33bf769badf8d0`, uses the
P-MUSTANG 017 no-handoff direct-role/VBUS root-port payload shape, loads the
115-entry stock vendor_kernel_boot module list, and embeds the 18 supplemental
display/keyboard modules. It also remains blocked from any phone run until
Green post-restore recaptures, qualification smoke, and the attended powered
hub/keyboard claim pass.

## 017 Condition Status

Satisfied by
`docs/d6-fleet/runs/20260503T235219Z-p-mustang-direct-role-vbus-rootdiag-017.md`:

- c450/desired role reached `host`.
- Type-C orientation was `normal`.
- DWC3/xHCI host creation worked and root hubs appeared.
- No downstream `1-1` or `2-1` device appeared.
- No HID/input device appeared beyond baseline.
- kmsg did not show a positive `usb_comm capable true` transition.

## Result

Executed and reviewed negative. The source-backed MAX77759 boot image plus
matching `init_boot` wrapper restored stock Android, but the retained evidence
matched the P-MUSTANG 017 split: host role, normal orientation, xHCI/root hubs,
no downstream hub, no HID/input, and no `usb_comm_true`.

Review result:
`docs/d6-fleet/runs/20260504T081329Z-p-green-max77759-review-result.md`
(`result=FAIL_MATCHES_BASELINE_SPLIT`).
