# 20260504T024917Z P-GREEN D6 Manifest Template

Lane: `P-GREEN`
Attention: unattended
Status: ready, expected audit failure
Classification: host-only D6 audit preparation; no phone payload

## Purpose

Add a claimed-run manifest template for future P-GREEN D6 audits. The template
defaults every unproven gate to `no` and records Green's lane identity
(`P-GREEN`), serial (`63180DLCQ000AN`), and product (`mustang`).

This keeps the future D6 claim path concrete: a later run must copy the
template to a run-specific manifest and set only the gates proven on Green,
with evidence paths visible to the audit host. P-MUSTANG evidence, the Green
qualification smoke, or a MAX77759 root-hub-only result cannot fill the
keyboard/persistence/reproduction gates.

## Template

Path:

```text
docs/d6-fleet/templates/p-green-d6-claimed-run.manifest.template
```

The template includes the same gates consumed by
`scripts/audit-p-green-d6-completion.sh`:

```text
expose_kernel_active
expose_pid1
no_stock_init
host_repeatable_boot
built_in_display_text
keyboard_shell_input
evidence_control_transition
rootfs_write_readback
reboot_persistence
power_cycle_persistence
image_source_partition_recovery_doc
non_operator_reproduction
```

## Verification

Build-machine audit command:

```sh
cd /home/ccheever/projects/expose-p-green-main
./scripts/audit-p-green-d6-completion.sh \
  --manifest docs/d6-fleet/templates/p-green-d6-claimed-run.manifest.template \
  --rootfs-bundle /home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T012419Z-p-green-d6-metadata-rootfs-audit
```

Audit log:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T012419Z-p-green-d6-metadata-rootfs-audit/d6-audit-with-template-20260504T024917Z.log
```

Result:

```text
audit_rc=3
PASS  manifest_present - docs/d6-fleet/templates/p-green-d6-claimed-run.manifest.template
PASS  manifest:lane - P-GREEN
PASS  manifest:serial - 63180DLCQ000AN
PASS  manifest:product - mustang
PASS  usb_comparator - exit=0
GAP   usb_keyboard_candidate - verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW downstream=no hid=no input=no
PASS  rootfs_bundle_review - result=PASS
pass_count=6
gap_count=25
audit_result=FAIL_D6_INCOMPLETE
```

## Result

Ready. The template is valid for the auditor and the current audit still fails,
as expected. This does not change the lane blocker: Green remains MTP-only
until ADB authorization or bootloader transport appears, and it still lacks
on-phone D6 evidence for kernel/PID1, display, keyboard shell input,
persistence, power-cycle readback, recovery recipe, and non-operator
reproduction.
