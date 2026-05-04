# 20260504T013522Z N-PINK D6 Completion Auditor

Lane: `N-PINK`
Attention: unattended
Status: ready, current evidence fails as expected
Classification: host-side audit tooling; no phone run

## Purpose

Add N-PINK-specific D6 audit tooling so a future Pink display, keyboard, or
metadata-rootfs result is not treated as D6 unless every LLP 0120 gate has
explicit evidence on Pink serial `003163628001520`.

## Scripts

New Pink auditor:

```text
scripts/audit-n-pink-d6-completion.sh
```

New Nothing rootfs bundle reviewer:

```text
scripts/review-nothing-d6-metadata-rootfs-bundle.sh
```

The auditor requires a claimed-run manifest with Pink identity and yes/no gates
for every D6 requirement. Each yes gate must also provide an evidence path
visible to the audit host. A passing host-side rootfs bundle review is necessary
but not sufficient: the manifest still needs on-device rootfs write/readback,
reboot persistence, power-cycle persistence, image/source/recovery
documentation, and non-operator reproduction.

## Gates

The claimed-run manifest must prove these on `N-PINK`:

```text
expose_kernel_active=yes
expose_pid1=yes
no_stock_init=yes
host_repeatable_boot=yes
built_in_display_text=yes
keyboard_shell_input=yes
rootfs_write_readback=yes
reboot_persistence=yes
power_cycle_persistence=yes
image_source_partition_recovery_doc=yes
non_operator_reproduction=yes
evidence_control_transition=yes
```

## Verification

Syntax and usage checks:

```sh
bash -n scripts/review-nothing-d6-metadata-rootfs-bundle.sh scripts/audit-n-pink-d6-completion.sh
scripts/audit-n-pink-d6-completion.sh --help
scripts/review-nothing-d6-metadata-rootfs-bundle.sh --help
```

Current local no-manifest audit result:

```text
pass_count=0
gap_count=29
audit_result=FAIL_D6_INCOMPLETE
auditor_rc=3
```

Builder 2 review of the current Pink metadata-rootfs bundle:

```sh
/tmp/n-pink-audit-tools/review-nothing-d6-metadata-rootfs-bundle.sh \
  /home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T012450Z-n-pink-d6-metadata-rootfs-001
```

Result:

```text
pass_count=37
gap_count=0
result=PASS
review_rc=0
```

Builder 2 audit with only that rootfs bundle supplied:

```sh
/tmp/n-pink-audit-tools/audit-n-pink-d6-completion.sh \
  --rootfs-bundle /home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T012450Z-n-pink-d6-metadata-rootfs-001
```

Result:

```text
PASS  rootfs_bundle_review - result=PASS
pass_count=1
gap_count=28
audit_result=FAIL_D6_INCOMPLETE
auditor_rc=3
```

A synthetic all-yes manifest was also run on Builder 2 to verify the auditor's
pass path wiring. That synthetic manifest reused one build manifest as every
evidence path, so it is not D6 evidence and must not be cited as a real claim.
It returned:

```text
pass_count=29
gap_count=0
audit_result=PASS_D6_COMPLETE
synthetic_rc=0
```

## Result

Ready. N-PINK has no D6 claim yet. The current artifact set still fails the
auditor because Pink lacks physical USB keyboard shell input, on-device rootfs
write/readback, reboot and power-cycle persistence, exact run evidence for
Expose PID 1/no-stock-init in the final route, and non-operator reproduction.
