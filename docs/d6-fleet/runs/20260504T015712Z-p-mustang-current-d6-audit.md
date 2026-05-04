# 20260504T015712Z P-MUSTANG Current D6 Audit

Lane: `P-MUSTANG`
Attention: unattended
Status: blocked
Classification: completion audit; no phone payload

## Objective

For P-MUSTANG, the D6 objective is one-device proof that Porcelain boots
Expose-controlled code with an Expose-built kernel and Expose-owned PID 1,
shows text on the built-in display, accepts physical USB keyboard input into
an on-screen shell, writes and reads a file on an on-device rootfs, preserves
that file across reboot and physical power cycle, and has documented image,
source, partition, recovery, evidence/control, and non-operator reproduction
steps.

LLP 0134 adds the lane constraint: Porcelain is the controlled Pixel evidence
lane. After the 017 split, no more Porcelain phone payloads are authorized
until P-GREEN produces a reviewed source-backed non-role-ladder candidate and
the board assigns a Porcelain replication.

## Prompt-To-Artifact Checklist

| Requirement | Evidence checked | Current result |
| --- | --- | --- |
| Expose-built kernel active | `scripts/audit-p-mustang-d6-completion.sh`; no current claimed-run manifest | Missing manifest gate |
| Expose-owned PID 1 / no stock init | Same audit; no current claimed-run manifest | Missing manifest gates |
| Host-repeatable boot path | Same audit; no current claimed-run manifest | Missing manifest gate |
| Built-in display text | D3 was historically attended, but no current D6 manifest path | Missing current evidence path |
| USB keyboard shell input | Retained 017 evidence through comparator | Fails: no downstream/HID/input |
| Rootfs write/readback | P-MUSTANG metadata-rootfs bundle reviewed only | Host bundle passes; no phone write/readback |
| Reboot persistence | Audit manifest gate | Missing |
| Physical power-cycle persistence | Audit manifest gate | Missing |
| Exact image/source/partition/recovery doc | Audit manifest gate | Missing claimed D6 recipe |
| Non-operator reproduction | Audit manifest gate | Missing |
| Evidence/control transition during keyboard phase | Audit manifest gate | Missing |
| P-GREEN prerequisite for Porcelain reopen | `scripts/check-p-mustang-lane-status.sh` / watcher | Blocked: Green USB-only |
| Porcelain stock safety | `--check-device` lane status runs | Passes: stock/booted/no fastboot |

## Commands

Current lane status:

```sh
cd /home/ccheever/projects/expose-p-mustang-main
scripts/check-p-mustang-lane-status.sh \
  --status-file /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-status/p-mustang-status-build-machine.txt \
  --check-device
```

Current D6 audit:

```sh
cd /home/ccheever/projects/expose-p-mustang-main
scripts/audit-p-mustang-d6-completion.sh \
  --rootfs-bundle /home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T011633Z-p-mustang-d6-metadata-rootfs-audit \
  > /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-status/p-mustang-d6-current-audit-20260504T015712Z.txt
```

## Audit Output

```text
P-MUSTANG D6 Completion Audit
expected_lane=P-MUSTANG
expected_serial=58160DLCQ001ZL
expected_product=mustang
manifest=none
baseline_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z
baseline_prefix=expose-pixel-d4-017
candidate_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z
candidate_prefix=expose-pixel-d4-017
rootfs_bundle=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T011633Z-p-mustang-d6-metadata-rootfs-audit

GAP   manifest_present - missing claimed-run manifest
GAP   manifest:lane - expected P-MUSTANG, got missing
GAP   manifest:serial - expected 58160DLCQ001ZL, got missing
GAP   manifest:product - expected mustang, got missing
GAP   manifest:expose_kernel_active - expected yes, got missing
GAP   manifest:expose_pid1 - expected yes, got missing
GAP   manifest:no_stock_init - expected yes, got missing
GAP   manifest:host_repeatable_boot - expected yes, got missing
GAP   manifest:built_in_display_text - expected yes, got missing
GAP   manifest:expose_kernel_evidence - expected existing path, got missing
GAP   manifest:expose_pid1_evidence - expected existing path, got missing
GAP   manifest:no_stock_init_evidence - expected existing path, got missing
GAP   manifest:host_repeatable_boot_evidence - expected existing path, got missing
GAP   manifest:display_text_evidence - expected existing path, got missing
PASS  usb_comparator - exit=0
GAP   usb_keyboard_candidate - verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW downstream=no hid=no input=no
GAP   manifest:keyboard_shell_input - requires manifest yes plus PROOF_D4_KEYBOARD_CANDIDATE, got manifest=missing, verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
GAP   manifest:keyboard_shell_input_evidence - expected existing path, got missing
PASS  rootfs_bundle_review - result=PASS
GAP   manifest:rootfs_write_readback - expected yes, got missing
GAP   manifest:reboot_persistence - expected yes, got missing
GAP   manifest:power_cycle_persistence - expected yes, got missing
GAP   manifest:image_source_partition_recovery_doc - expected yes, got missing
GAP   manifest:non_operator_reproduction - expected yes, got missing
GAP   manifest:evidence_control_transition - expected yes, got missing
GAP   manifest:rootfs_write_readback_evidence - expected existing path, got missing
GAP   manifest:reboot_persistence_evidence - expected existing path, got missing
GAP   manifest:power_cycle_persistence_evidence - expected existing path, got missing
GAP   manifest:image_source_partition_recovery_evidence - expected existing path, got missing
GAP   manifest:non_operator_reproduction_evidence - expected existing path, got missing
GAP   manifest:evidence_control_transition_evidence - expected existing path, got missing

usb_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
usb_candidate_downstream=no
usb_candidate_hid=no
usb_candidate_input=no
pass_count=2
gap_count=29
audit_result=FAIL_D6_INCOMPLETE
```

## Result

P-MUSTANG has not achieved D6. The only audit passes are the USB comparator
running successfully and the host-side rootfs bundle review. The retained 017
USB evidence still lacks downstream devices, HID, input, keyboard shell, and
persistence. Porcelain remains stock and parked until Green produces eligible
MAX77759 candidate evidence and the board assigns a controlled replication.
