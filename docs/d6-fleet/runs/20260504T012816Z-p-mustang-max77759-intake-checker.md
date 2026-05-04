# 20260504T012816Z P-MUSTANG MAX77759 Intake Checker

Lane: `P-MUSTANG`
Attention: unattended
Status: ready
Classification: host-side gate tooling / no phone run

## Purpose

Add a repeatable read-only checker for the blocked Porcelain MAX77759 intake
path. The script verifies that the upstream P-GREEN host-only MAX77759 artifact
set still exists with the expected hashes, reviews the P-MUSTANG rootfs bundle,
runs the Porcelain replication scanner or a specific candidate gate, and prints
a single blocked/ready result.

The checker does not authorize a phone run. A ready result only means the board
can review a controlled Porcelain replication request.

## Script

```text
scripts/check-p-mustang-max77759-intake.sh
```

Default behavior is host-side only. The optional `--check-device` flag performs
serial-pinned read-only ADB/fastboot stock checks, but it is not part of the
unattended default path.

The optional `--status-file <path>` flag writes a compact key/value summary
for unattended dashboards or run notes. It records the final gate result,
counts, artifact-gap count, the latest P-GREEN qualification-chain result, the
latest P-GREEN lane-status checker output, and exit status without requiring a
human to parse the full console output.

The optional `--green-chain-summary <path>` flag points the checker at a
specific P-GREEN qualification-chain summary. By default it reads the latest
build-machine summary under
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs/latest/summary.txt`.
Use `--skip-green-chain` for synthetic gate fixtures that deliberately isolate
only the candidate comparator.

The optional `--green-status-file <path>` flag points the checker at a
specific P-GREEN lane-status file. By default it reads
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-status/latest.txt`.
Use `--skip-green-status` for synthetic gate fixtures that deliberately avoid
cross-lane status reporting.

## Gates Covered

- Green MAX77759 `init_boot.img` sha256:
  `e49ff8b201c199c0a8c1d3ec95ad343380a083c2b4bd71d95a33bf769badf8d0`
- Green MAX77759 `boot.img` sha256:
  `2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749`
- Green module load list sha256:
  `e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66`
- Green wrapper `SHA256SUMS` sha256:
  `f84eeb04e750db784663a7522e2e490dd6c0e6662ccd8af94222a5921df5fff2`
- Green source patch diff sha256:
  `28ad864004a2fdcf331c7be4927bea6f20e8c4d57e32a1b2ad0828004305ab50`
- Payload RC sha256:
  `58ff6dc43bfbb52574151318c7cfce1f02cfb20db099e453de123d7032c4ab70`
- P-MUSTANG metadata-rootfs bundle review via
  `scripts/review-pixel-d6-metadata-rootfs-bundle.sh`
- Informational P-GREEN qualification-chain status via
  `scripts/run-p-green-postrestore-qualification-chain.sh`
- Informational P-GREEN lane status via
  `scripts/check-p-green-lane-status.sh`
- Replication candidate scan via
  `scripts/scan-p-mustang-replication-candidates.sh`
- Informational D6 completion audit via
  `scripts/audit-p-mustang-d6-completion.sh`

## Expected Current Result

Until P-GREEN produces reviewed phone-run evidence, the checker should pass the
host artifact/rootfs checks and then block on the scanner:

```text
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
```

That is the correct current P-MUSTANG state.

The current status file also records the upstream blocker:

```text
green_chain_result=DRY_RUN_BLOCKED_USB_ONLY
green_recapture_result=DRY_RUN_USB_ONLY
green_recapture_adb_state=absent
green_recapture_fastboot_present=no
green_recapture_usb_present=yes
green_status_lane=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_status_max77759_result=BLOCKED_GATES_INCOMPLETE
```

## Build-Machine Verification

Run from the refreshed build-machine checkout:

```sh
cd /home/ccheever/projects/expose-p-mustang-main
git fetch origin main
git reset --hard origin/main
bash -n scripts/check-p-mustang-max77759-intake.sh
scripts/check-p-mustang-max77759-intake.sh
```

Result:

```text
PASS  artifact:green_init_boot - e49ff8b201c199c0a8c1d3ec95ad343380a083c2b4bd71d95a33bf769badf8d0
PASS  artifact:green_boot - 2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749
PASS  artifact:green_module_list - e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66
PASS  artifact:green_wrapper_sha256sums - f84eeb04e750db784663a7522e2e490dd6c0e6662ccd8af94222a5921df5fff2
PASS  artifact:green_patch_diff - 28ad864004a2fdcf331c7be4927bea6f20e8c4d57e32a1b2ad0828004305ab50
PASS  artifact:payload_rc - 58ff6dc43bfbb52574151318c7cfce1f02cfb20db099e453de123d7032c4ab70
PASS  rootfs_bundle_review - result=PASS
GAP   candidate_scan - ready=0 malformed=0
INFO  d6_audit - pass_count=2 gap_count=29 result=FAIL_D6_INCOMPLETE
INFO  device_stock - skipped

pass_count=7
gap_count=1
artifact_gaps=0
gate_result=NO_READY_CANDIDATES
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
checker_rc=3
```

No ADB, fastboot, flash, boot, restore, or phone payload command was run by
this verification.

## Synthetic Ready-Path Verification

A temporary build-machine fixture was also used to verify that the checker
returns ready when a candidate differs from the 017 split by adding downstream
USB plus HID/input evidence. The fixture was deleted after the run.

Result:

```text
INFO  artifacts - skipped
PASS  rootfs_bundle_review - result=PASS
PASS  candidate_gate - READY_FOR_BOARD_REVIEW: candidate has downstream USB plus HID/input; display, shell, persistence, recovery, and reproduction still require separate proof
INFO  d6_audit - skipped
INFO  device_stock - skipped

pass_count=2
gap_count=0
artifact_gaps=0
gate_result=READY_FOR_BOARD_REVIEW
intake_result=READY_FOR_BOARD_REVIEW_NOT_PHONE_APPROVAL
synthetic_rc=0
```

This proves the checker distinguishes a board-review candidate from the current
blocked scan result. It still labels the ready path as not phone approval.
