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

## Build-Machine Verification

Run after refreshing
`/home/ccheever/projects/expose-p-mustang-main` to current `origin/main`:

```sh
scripts/check-p-mustang-max77759-intake.sh \
  --status-file /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/p-mustang-max77759-intake-status.txt
```

Result:

```text
PASS  artifact:green_boot - 2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749
PASS  artifact:green_module_list - e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66
PASS  artifact:green_wrapper_sha256sums - f84eeb04e750db784663a7522e2e490dd6c0e6662ccd8af94222a5921df5fff2
PASS  artifact:green_patch_diff - 28ad864004a2fdcf331c7be4927bea6f20e8c4d57e32a1b2ad0828004305ab50
PASS  artifact:payload_rc - 58ff6dc43bfbb52574151318c7cfce1f02cfb20db099e453de123d7032c4ab70
PASS  rootfs_bundle_review - result=PASS
GAP   candidate_scan - ready=0 malformed=0
INFO  d6_audit - pass_count=2 gap_count=29 result=FAIL_D6_INCOMPLETE

pass_count=7
gap_count=1
artifact_gaps=0
gate_result=NO_READY_CANDIDATES
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
exit_status=3
```

Status file written:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/p-mustang-max77759-intake-status.txt
```

Key status-file contents:

```text
candidate_dir=scan
rootfs_bundle=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T011633Z-p-mustang-d6-metadata-rootfs-audit
pass_count=7
gap_count=1
info_count=2
artifact_gaps=0
gate_result=NO_READY_CANDIDATES
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
exit_status=3
```

No ADB, fastboot, flash, boot, restore, or phone payload command was run by
this verification.
