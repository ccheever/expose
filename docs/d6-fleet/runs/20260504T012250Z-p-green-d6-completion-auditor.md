# 20260504T012250Z P-GREEN D6 Completion Auditor

Lane: `P-GREEN`
Attention: unattended
Status: ready
Classification: host-side audit tooling; no phone run

## Purpose

Add a P-GREEN-specific entry point for the Pixel D6 completion audit. The audit
prevents a future Green MAX77759, keyboard, or metadata-rootfs result from
being treated as D6 unless every LLP 0120 gate is covered by evidence on Green
serial `63180DLCQ000AN`.

## Scripts

New Green wrapper:

```text
scripts/audit-p-green-d6-completion.sh
```

Shared Pixel audit core update:

```text
scripts/audit-p-mustang-d6-completion.sh
```

The shared audit now accepts `EXPECTED_LANE`, `EXPECTED_SERIAL`, and
`EXPECTED_PRODUCT` from the environment. Its default P-MUSTANG behavior is
unchanged, while the P-GREEN wrapper sets:

```text
EXPECTED_LANE=P-GREEN
EXPECTED_SERIAL=63180DLCQ000AN
EXPECTED_PRODUCT=mustang
```

## Gates

The manifest must prove these on the expected lane and provide existing
evidence paths for each:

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

The audit also compares candidate Pixel USB evidence against the retained
P-MUSTANG 017 baseline and requires the candidate to reach a keyboard-capable
USB proof before `keyboard_shell_input` can pass. A passing host-side rootfs
bundle review is necessary but not sufficient; the manifest still needs
on-device write/readback and persistence evidence.

## Verification

Syntax and usage checks:

```sh
bash -n scripts/audit-p-mustang-d6-completion.sh scripts/audit-p-green-d6-completion.sh
scripts/audit-p-green-d6-completion.sh --help
scripts/audit-p-mustang-d6-completion.sh --help
```

Build-machine functional check against the retained P-MUSTANG 017 baseline as
both baseline and candidate:

```sh
scripts/audit-p-green-d6-completion.sh \
  --baseline-dir /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z \
  --baseline-prefix expose-pixel-d4-017 \
  --candidate-dir /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z \
  --candidate-prefix expose-pixel-d4-017
```

Result:

```text
usb_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
usb_candidate_downstream=no
usb_candidate_hid=no
usb_candidate_input=no
pass_count=1
gap_count=30
audit_result=FAIL_D6_INCOMPLETE
```

The same temp-script test of the default P-MUSTANG path still returned
`expected_lane=P-MUSTANG`, `expected_serial=58160DLCQ001ZL`, and
`audit_result=FAIL_D6_INCOMPLETE` against the same incomplete 017 evidence.

## Result

Ready. P-GREEN has no D6 claim yet. The auditor is expected to fail until
Green has real on-device evidence for display text, keyboard shell input,
rootfs write/readback, reboot and power-cycle persistence, exact image/source
and recovery documentation, and non-operator reproduction.
