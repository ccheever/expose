# 20260504T013524Z P-MUSTANG Intake Status File

Lane: `P-MUSTANG`
Attention: unattended
Status: ready
Classification: host-side gate tooling / no phone run

## Purpose

Make the P-MUSTANG MAX77759 intake checker easier to consume unattended by
adding a machine-readable status-file output. This is useful while Porcelain is
parked: future agents can poll one file to see whether the Green-to-Porcelain
reopen gate is still blocked, ready for board review, or broken due to missing
artifacts.

## Change

`scripts/check-p-mustang-max77759-intake.sh` now accepts:

```text
--status-file FILE
```

The file contains key/value fields including:

```text
created_utc
repo_root
evidence_root
baseline_dir
baseline_prefix
candidate_dir
candidate_prefix
rootfs_bundle
pass_count
gap_count
info_count
artifact_gaps
gate_result
intake_result
exit_status
```

The checker remains read-only. The status file is a host artifact only and does
not approve a phone run.

## Expected Current Result

The current status should remain:

```text
gate_result=NO_READY_CANDIDATES
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
exit_status=3
```

That means the Green artifacts and Porcelain rootfs bundle are still reviewable,
but no reviewed Green phone-run evidence exists to reopen P-MUSTANG.
