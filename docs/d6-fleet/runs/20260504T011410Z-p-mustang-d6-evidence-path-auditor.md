# P-MUSTANG D6 Evidence-Path Auditor

Time: 2026-05-04T01:14:10Z
Lane: P-MUSTANG
Agent: Codex P-MUSTANG
Attention: unattended
Result: ready tooling/no phone run

## Purpose

Strengthen `scripts/audit-p-mustang-d6-completion.sh` so a future D6 manifest
cannot pass by setting boolean fields alone. Each D6 `yes` gate now also needs
a matching evidence path that exists on the audit host:

- `expose_kernel_evidence`
- `expose_pid1_evidence`
- `no_stock_init_evidence`
- `host_repeatable_boot_evidence`
- `display_text_evidence`
- `keyboard_shell_input_evidence`
- `rootfs_write_readback_evidence`
- `reboot_persistence_evidence`
- `power_cycle_persistence_evidence`
- `image_source_partition_recovery_evidence`
- `non_operator_reproduction_evidence`
- `evidence_control_transition_evidence`

This matches the D6 completion rule: manifests, tests, and verifier output are
only useful when they map to concrete evidence for each requirement.

## Verification

Local checks:

```text
bash -n scripts/audit-p-mustang-d6-completion.sh
scripts/audit-p-mustang-d6-completion.sh --help
```

Synthetic keyboard-positive fixture with all manifest booleans and all
evidence paths present, but no P-MUSTANG rootfs bundle:

```text
usb_candidate_verdict=PROOF_D4_KEYBOARD_CANDIDATE
usb_candidate_downstream=yes
usb_candidate_hid=yes
usb_candidate_input=yes
pass_count=30
gap_count=1
audit_result=FAIL_D6_INCOMPLETE
rc=3
```

Build-machine retained 017 audit using the strengthened script over stdin:

```text
candidate_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z
candidate_prefix=expose-pixel-d4-017
rootfs_bundle=none

PASS  usb_comparator - exit=0
GAP   usb_keyboard_candidate - verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW downstream=no hid=no input=no
GAP   rootfs_bundle_review - no P-MUSTANG Pixel rootfs bundle supplied

usb_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
usb_candidate_downstream=no
usb_candidate_hid=no
usb_candidate_input=no
pass_count=1
gap_count=30
audit_result=FAIL_D6_INCOMPLETE
```

## Interpretation

The auditor is now aligned with a strict prompt-to-artifact completion audit.
Future Porcelain D6 claims must supply actual evidence files or directories for
each D6 requirement. Current P-MUSTANG 017 evidence remains incomplete and does
not reopen the lane.

## Summary

```text
lane=P-MUSTANG
classification=ready-tooling
phone_commands=none
script=scripts/audit-p-mustang-d6-completion.sh
change=require existing evidence paths for every manifest yes gate
current_017_audit=FAIL_D6_INCOMPLETE
current_017_gap_count=30
p_mustang_reopened=no
```
