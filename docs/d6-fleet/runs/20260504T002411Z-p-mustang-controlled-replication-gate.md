# 20260504T002411Z P-MUSTANG Controlled Replication Gate

Lane: `P-MUSTANG`
Attention: attended
Status: blocked
Classification: conditional run capsule / no phone run

## Purpose

Define the only currently credible way to reopen Porcelain after the 017 split:
a board-requested controlled replication of a source-backed Pixel USB variable
that first runs on `P-GREEN`. This is not approval to run Porcelain now. It is
a gate that prevents future P-MUSTANG work from drifting back into broad
userspace role ladders.

P-MUSTANG stays stock and blocked until the preconditions below are all true.

## Capsule

```yaml
capsule_version: 1
lane_id: P-MUSTANG
board_claims:
  - operator
  - build-machine-adb-server
  - build-machine-fastboot
  - build-machine-usb-p-mustang
  - powered-hub-keyboard
cross_lane_dependency: >
  P-GREEN must first run a source-backed MAX77759/TCPCI USB data-switch
  implementation or another source-backed non-role-ladder Pixel USB variable.
  The Green result may justify a Porcelain controlled replication; it is not
  proof that Porcelain has D4/D6.
serial_pinning:
  adb: adb -s 58160DLCQ001ZL
  fastboot: fastboot -s 58160DLCQ001ZL
stop_conditions:
  - P-GREEN has not produced a reviewed MAX77759/non-role-ladder phone result
  - board has not explicitly assigned a controlled replication back to P-MUSTANG
  - implementation repeats userspace /sys/class/typec or /sys/class/usb_role writes without a new source-backed variable
  - artifact image, source refs, module lists, and root tree manifest are missing
  - Porcelain stock baseline or active slot differs from the recorded preflight without a fresh restore plan
  - operator cannot move Porcelain to the powered hub/keyboard during the switch window
  - stock restore image sha256 or serial-pinned restore command is not verified before run
post_run_board_update: >
  Record whether Porcelain matches or diverges from the Green result, update
  P-MUSTANG lane state, keep Porcelain stock/restored, and do not claim D6
  unless keyboard input, shell, persistence, recovery, and reproduction gates
  are all proven on Porcelain.
post_run_audit:
  replication_gate: scripts/check-p-mustang-replication-gate.sh
  candidate_scanner: scripts/scan-p-mustang-replication-candidates.sh
  d6_completion_audit: scripts/audit-p-mustang-d6-completion.sh
  required_d6_manifest_template: docs/d6-fleet/templates/p-mustang-d6-claimed-run.manifest.template
  required_d6_manifest: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/<timestamp>/p-mustang-d6-claimed-run.manifest
  required_rootfs_bundle: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T030851Z-p-mustang-d6-metadata-rootfs-pinned
  audit_rule: >
    A successful controlled replication can reopen Porcelain review only. A D6
    claim additionally requires audit-p-mustang-d6-completion.sh to return
    PASS_D6_COMPLETE against the Porcelain evidence, a run-specific manifest
    copied from the committed template above, and the reviewed P-MUSTANG rootfs
    bundle.
attention_class: attended
device:
  name: Pixel 10 Pro XL Porcelain
  serial: 58160DLCQ001ZL
  product: mustang
  expected_preflight_fingerprint: google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
  expected_preflight_slot: _b
  expected_post_run_state: stock Android with stock init_boot restored
host:
  name: build-machine
  transport: ssh
  clean_checkout: /home/ccheever/projects/expose-p-mustang-main
  adb_expected: true before run
  fastboot_expected: true during bootloader phase
topology:
  phone_cable: start on build-machine USB, then operator moves Porcelain to powered hub/keyboard during the switch window
  control_cable: build-machine USB before and after hub phase
  hub: powered USB-C hub with known keyboard
  keyboard: same keyboard family used in P-GREEN result or stock Pixel USB oracle
  operator_physical_steps:
    - move Porcelain from build-machine USB to powered hub/keyboard during the switch window
    - observe display and keyboard LEDs if visible
    - return Porcelain to build-machine USB for restore
    - use Power+Volume Down only if automatic recovery does not regain fastboot/ADB
artifact:
  label: p-mustang-controlled-replication-after-green-max77759-usbsw
  candidate_source: >
    P-GREEN host-only MAX77759 USB data-switch artifact set. This records the
    source-backed variable Porcelain may later replicate; it is not approval to
    run Green or Porcelain.
  upstream_green_label: p-green-max77759-usbsw-rootdiag-001-attended-wait
  upstream_green_init_boot_image_path: /home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/init_boot.img
  upstream_green_init_boot_image_sha256: e49ff8b201c199c0a8c1d3ec95ad343380a083c2b4bd71d95a33bf769badf8d0
  upstream_green_boot_image_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/boot.img
  upstream_green_boot_image_sha256: 2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749
  upstream_green_kernel_base: android15-6.6-2025-10_r22
  upstream_green_kernel_commit: 6eb5b2a8c46b6393ccde67a51f2e2f56277791c6
  upstream_green_patch_diff_sha256: 28ad864004a2fdcf331c7be4927bea6f20e8c4d57e32a1b2ad0828004305ab50
  upstream_green_kernel_release: 6.6.102-android15-8-g6eb5b2a8c46b-dirty-ab14739656-4k
  upstream_green_boot_cmdline_delta: tcpci_maxim.force_usb_comm_capable=1
  source_refs:
    - docs/d6-fleet/runs/20260504T001107Z-p-green-max77759-source-plan.md
    - docs/d6-fleet/runs/20260504T002540Z-p-green-max77759-common-gki-build.md
    - docs/d6-fleet/runs/20260504T003755Z-p-green-max77759-boot-image-packaging.md
    - docs/d6-fleet/runs/20260504T010126Z-p-green-max77759-init-boot-wrapper-build.md
    - docs/d6-fleet/runs/20260503T235049Z-p-green-max77759-usbsw-handoff.md
  payload_paths:
    - /home/ccheever/projects/expose-p-green-main/scripts/run-pixel-10-pro-xl-d1b-prekeyboard-probe.sh
    - /home/ccheever/projects/expose-p-green-main/src/phase0/nothing-builtin-init/payload/expose-pixel-direct-role-vbus-rootdiag-017-attended-wait.rc
  payload_sha256:
    - capture from committed snapshot immediately before any Green or Porcelain run
    - 58ff6dc43bfbb52574151318c7cfce1f02cfb20db099e453de123d7032c4ab70
  rc_files:
    - src/phase0/nothing-builtin-init/payload/expose-pixel-direct-role-vbus-rootdiag-017-attended-wait.rc
  module_lists:
    - /home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/pixel-google-charger-gcpm.modules.load
  module_list_sha256:
    - e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66
  root_tree_manifest: /home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/SHA256SUMS
  required_before_p_mustang_image: >
    A Green phone run must first pass P-GREEN restore, qualification, and
    MAX77759 evidence review. Then the board must name whether Porcelain uses
    this same artifact set or a rebuilt Porcelain-specific derivative.
writes:
  class: other
  paths:
    - active-slot init_boot
    - source-backed Pixel USB variable already tested on P-GREEN
  expected_effect: controlled comparison against Green under Porcelain's known D3/root-hub evidence path
timeout:
  max_runtime_seconds: 900
  recovery_watch: leave phone in bootloader and wait for operator if automatic restore fails
restore:
  image_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img
  image_sha256: 65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7
  slot: active slot captured immediately before run
  command: serial-pinned stock init_boot flash, then reboot to stock Android
  manual_buttons_expected: possible; 014 and 017 needed Power+Volume Down
proof:
  evidence_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/<timestamp>/durable-p-mustang-controlled-replication
  expected_signal: downstream 1-1 or 2-1 descriptors plus HID/input under retained display/root-hub evidence
  secondary_attended_signal: operator reports keyboard LED or visible on-screen input response
  required_review:
    - copy docs/d6-fleet/templates/p-mustang-d6-claimed-run.manifest.template to the retained evidence directory and fill only proven gates
    - scripts/check-p-mustang-replication-gate.sh returns READY_FOR_BOARD_REVIEW for the retained bundle
    - scripts/audit-p-mustang-d6-completion.sh returns PASS_D6_COMPLETE with the run-specific manifest and reviewed P-MUSTANG rootfs bundle before any D6 claim
disproof:
  evidence_path: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/<timestamp>/durable-p-mustang-controlled-replication
  expected_signal: Porcelain reproduces root hubs with no downstream/HID, cannot reach the source-backed helper, diverges from Green in a named way, or cannot be restored automatically
forbidden_post_steps:
  - no raw SPMI/register pokes from P-MUSTANG
  - no metadata or rootfs persistence write in the same run
  - no second Porcelain USB run until stock restore and evidence review are complete
  - no D6 claim from downstream/HID alone; shell loop and persistence remain separate gates
  - no D6 claim if scripts/audit-p-mustang-d6-completion.sh reports FAIL_D6_INCOMPLETE
classification_notes: >
  This capsule is intentionally blocked. It exists only to make the future
  Porcelain reopen criteria explicit after P-GREEN produces a real result.
```

## Current Status

Blocked. The source-backed MAX77759 variable now has exact Green host-only
artifact paths, hashes, source refs, and runner shape recorded above, but
P-GREEN has not yet run the data-switch variable on a phone and the board has
not asked P-MUSTANG to replicate anything. Porcelain remains a stock controlled
evidence unit. The post-run audit path now explicitly includes
`scripts/audit-p-mustang-d6-completion.sh`, so downstream/HID evidence cannot
be promoted to D6 without the shell, persistence, recovery, and reproduction
manifest passing on Porcelain. The required manifest starts from the committed
template `docs/d6-fleet/templates/p-mustang-d6-claimed-run.manifest.template`,
whose current audit against retained 017 evidence intentionally fails with
`FAIL_D6_INCOMPLETE`.

## Operator Actions

No current P-MUSTANG action. If this capsule is ever promoted, it is attended:
the operator must move Porcelain to the powered hub/keyboard during the switch
window and may need Power+Volume Down for recovery.
