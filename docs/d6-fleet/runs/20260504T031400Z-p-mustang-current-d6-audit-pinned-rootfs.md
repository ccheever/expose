# 20260504T031400Z P-MUSTANG Current D6 Audit With Pinned Rootfs

Lane: `P-MUSTANG`
Attention: unattended
Status: blocked, D6 incomplete
Classification: read-only completion audit; no phone payload

## Purpose

Run the P-MUSTANG D6 completion auditor against the retained 017 evidence and
the new source/doc-pinned P-MUSTANG rootfs bundle. This is a current
prompt-to-artifact check of whether Porcelain has reached D6.

No `adb`, `fastboot`, flash, boot, reboot, or phone-side write was run.

## Command

```sh
EXPECTED_ROOTFS_SOURCE_REF=601d934caedf0c7d55796c519715fc37c4cd5dc5 \
EXPECTED_ROOTFS_DOC_PATH=docs/pixel-rootfs-target-decision.md \
scripts/audit-p-mustang-d6-completion.sh \
  --baseline-dir /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z \
  --baseline-prefix expose-pixel-d4-017 \
  --candidate-dir /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z \
  --candidate-prefix expose-pixel-d4-017 \
  --rootfs-bundle /home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T030851Z-p-mustang-d6-metadata-rootfs-pinned
```

Log:

```text
/tmp/p-mustang-current-d6-audit-20260504T031400Z.txt
```

## Result

```text
usb_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
usb_candidate_downstream=no
usb_candidate_hid=no
usb_candidate_input=no
pass_count=2
gap_count=29
audit_result=FAIL_D6_INCOMPLETE
audit_rc=3
```

Relevant pass/gap lines:

```text
PASS  usb_comparator - exit=0
PASS  rootfs_bundle_review - result=PASS
GAP   manifest_present - missing claimed-run manifest
GAP   usb_keyboard_candidate - verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW downstream=no hid=no input=no
GAP   manifest:keyboard_shell_input - requires manifest yes plus PROOF_D4_KEYBOARD_CANDIDATE, got manifest=missing, verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
GAP   manifest:rootfs_write_readback - expected yes, got missing
GAP   manifest:reboot_persistence - expected yes, got missing
GAP   manifest:power_cycle_persistence - expected yes, got missing
GAP   manifest:image_source_partition_recovery_doc - expected yes, got missing
GAP   manifest:non_operator_reproduction - expected yes, got missing
GAP   manifest:evidence_control_transition - expected yes, got missing
```

## Conclusion

P-MUSTANG has not achieved D6. The host-side rootfs bundle is now reviewed with
source/doc pins, but Porcelain still lacks keyboard shell input, rootfs
write/readback, persistence, recovery manifest evidence, evidence-control
transition, and non-operator reproduction.
