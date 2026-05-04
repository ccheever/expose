# 20260504T023032Z P-LAVENDER D6 Manifest Template

Lane: `P-LAVENDER`
Attention: unattended
Status: ready, expected audit failure
Classification: host-only D6 audit preparation; no phone payload

## Purpose

Add a claimed-run manifest template for future P-LAVENDER D6 audits. The
template defaults every unproven gate to `no` and records Lavender's lane
identity (`P-LAVENDER`), serial (`5B281JEA315841`), and product (`stallion`).

This keeps the future D6 claim path concrete: a later run must copy the
template to a run-specific manifest and set only the gates proven on Lavender,
with evidence paths visible to the audit host.

## Template

Path:

```text
docs/d6-fleet/templates/p-lavender-d6-claimed-run.manifest.template
```

The template includes the same gates consumed by
`scripts/audit-p-lavender-d6-completion.sh`:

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
cd /tmp/expose-p-lavender-watch
EXPECTED_LANE=P-LAVENDER \
EXPECTED_SERIAL=5B281JEA315841 \
EXPECTED_PRODUCT=stallion \
scripts/audit-p-lavender-d6-completion.sh \
  --manifest docs/d6-fleet/templates/p-lavender-d6-claimed-run.manifest.template \
  --rootfs-bundle /home/ccheever/expose-build/firmware/pixel-10a/d6-rootfs-bundles/20260504T021228Z-p-lavender-d6-metadata-rootfs-audit
```

Audit log:

```text
/home/ccheever/expose-build/firmware/pixel-10a/d6-rootfs-bundles/20260504T021228Z-p-lavender-d6-metadata-rootfs-audit/d6-audit-with-template.log
```

Result:

```text
PASS  manifest_present - docs/d6-fleet/templates/p-lavender-d6-claimed-run.manifest.template
PASS  manifest:lane - P-LAVENDER
PASS  manifest:serial - 5B281JEA315841
PASS  manifest:product - stallion
PASS  usb_comparator - exit=0
GAP   usb_keyboard_candidate - verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW downstream=no hid=no input=no
PASS  rootfs_bundle_review - result=PASS
pass_count=6
gap_count=25
audit_result=FAIL_D6_INCOMPLETE
```

## Result

Ready. P-LAVENDER now has a lane-specific D6 claimed-run manifest template and
the current audit still fails, as expected. Lavender remains blocked on
post-restore ADB/fastboot recapture before qualification smoke, and it has no
on-phone D6 evidence for kernel/PID1, display, keyboard shell input, persistence,
power-cycle readback, recovery recipe, or non-operator reproduction.
