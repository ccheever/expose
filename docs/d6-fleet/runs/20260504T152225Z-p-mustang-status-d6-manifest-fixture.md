# 20260504T152225Z P-MUSTANG Status D6 Manifest Fixture

Lane: `P-MUSTANG`
Attention: unattended / no-device regression fixture
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Objective

Keep the manifest-backed D6 audit status from regressing after
`0170fcf`. The intake checker should continue to run
`scripts/audit-p-mustang-d6-completion.sh` with the checked-in P-MUSTANG
manifest template, so status/watch output does not fall back to the
manifest-less `29`-gap accounting.

## Change

Added `scripts/test-p-mustang-status-d6-manifest.sh`, a synthetic no-device
fixture. It builds minimal Pixel USB split evidence, runs
`scripts/check-p-mustang-max77759-intake.sh` with artifacts and Green checks
skipped, and asserts the status file contains:

```text
d6_manifest=docs/d6-fleet/templates/p-mustang-d6-claimed-run.manifest.template
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_pass_count=5
d6_audit_gap_count=26
d6_audit_exit_status=3
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
```

The `26` gap count is expected for the synthetic fixture because it supplies no
rootfs bundle. The important contract is that the D6 audit is manifest-backed;
without the manifest template this fixture would count the missing manifest
identity fields instead.

## Verification

```text
bash -n scripts/test-p-mustang-status-d6-manifest.sh
./scripts/test-p-mustang-status-d6-manifest.sh
PASS p-mustang-status-d6-manifest
```
