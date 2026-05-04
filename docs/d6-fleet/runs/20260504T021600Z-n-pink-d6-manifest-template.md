# 20260504T021600Z N-PINK D6 Manifest Template

Lane: `N-PINK`
Attention: unattended static prep
Status: ready; expected audit failure until real evidence exists

## Purpose

Add a claimed-run manifest template for future N-PINK D6 audits. The template
keeps the volatile keyboard-shell run from being overclaimed: even if physical
keyboard input passes, persistence and non-operator reproduction stay `no`
until a later rootfs run proves them on Pink.

## Artifact

```text
docs/d6-fleet/templates/n-pink-d6-claimed-run.manifest.template
```

## Verification

The template is intentionally incomplete. Auditing it must fail:

```sh
scripts/audit-n-pink-d6-completion.sh \
  --manifest docs/d6-fleet/templates/n-pink-d6-claimed-run.manifest.template
```

Expected result:

```text
pass_count=4
gap_count=25
audit_result=FAIL_D6_INCOMPLETE
auditor_rc=3
```

## Use

After the attended volatile keyboard run, copy this template to a run-specific
manifest and set only genuinely proven gates to `yes`. Do not set
`rootfs_write_readback`, `reboot_persistence`, `power_cycle_persistence`, or
`non_operator_reproduction` to `yes` from the volatile run.
