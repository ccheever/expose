# LLP 0109: Nothing Phone (4a) Pro Windows Read-Only Validation

**Type:** Research
**Status:** Active
**Systems:** Boot, Recovery, Hardware, Device Support, Operations
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-14
**Related:** LLP 0099, LLP 0106, LLP 0107, docs/nothing-phone-4a-pro-windows-unbrick.md

## Summary

This document records the first successful Windows-side read-only validation of the staged `25111Pro` Nothing service package on a healthy silver Nothing Phone (4a) Pro (`FroggerPro` / `A069P`).

The key result is operational:

> The staged `25111Pro_release_user_20260204_221542.ntpi` plus `NothingFlashTool` path is credible for read-only Qualcomm `9008` inspection on Windows, and the EDL round-trip was reversible on a known-good unit.

The key correction is interpretive:

> Zero-filled `slot b` readbacks in `NothingFlashTool` are not, by themselves, evidence that the pink bricked unit's inactive slot is corrupted, because the healthy silver unit shows the same pattern.

## Scope

This was a read-only validation only.

What was allowed:

- `adb` property capture on the healthy silver unit
- `adb reboot edl`
- Windows `Check Status`
- Windows `ReadBack`
- local comparison of captured artifacts

What was not allowed:

- any `Flash` action
- any partition write
- any change-board or battery-information workflow

## Silver-unit baseline before EDL

Before entering EDL, the silver unit reported:

- model: `A069P`
- device: `FroggerPro`
- stock fingerprint: `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- active slot: `_a`

This places the healthy silver unit on the same stock build family captured earlier for the pink unit in LLP 0099.

## Staged Windows path under test

Tooling staged in:

- `roms-etc/NothingPhoneUnbrickFiles/`

Relevant files:

- `NothingFlashTool.exe`
- `flash.dll`
- `imageChecker.dll`
- `25111Pro_release_user_20260204_221542.ntpi`

Observed tool version in the Windows UI:

- `Nothing For Flash v2.19.0.0`

## Validation sequence

1. Confirm the healthy silver unit was visible over `adb`.
2. Capture `ro.product.model`, `ro.product.device`, `ro.build.fingerprint`, and `ro.boot.slot_suffix`.
3. Reboot the silver unit into EDL with `adb reboot edl`.
4. Confirm Windows enumerated the phone on the Qualcomm `9008` path used by `NothingFlashTool`.
5. Run `Check Status`.
6. Run `ReadBack` only.
7. Confirm the device left EDL after the readback and later returned to normal `adb`.

No write actions were invoked in this sequence.

## Artifacts

Silver validation snapshots were preserved separately from the earlier pink-unit rescue artifacts:

- readbacks: `roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-silver-20260414/`
- logs: `roms-etc/NothingPhoneUnbrickFiles/LogFiles-silver-20260414/`

Earlier pink-unit snapshots remain separately archived:

- readbacks: `roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260413/`
- logs: `roms-etc/NothingPhoneUnbrickFiles/LogFiles-pink-20260413/`

The silver-unit read-only run reused the same rolling flash-log filename inside the live tool directory, so preserving dated copies was required to keep the pink and silver evidence from overwriting each other.

## Observations

### Read-only path acceptance

The silver-unit log shows:

- `NothingFlashTool` recognized the staged package as `Nothing Phone (25111Pro)`
- Qualcomm `9008` communication succeeded
- `ReadBack Partition Successfully` entries were produced for GPT, `misc`, `metadata`, `xbl_*`, `xbl_config_*`, `boot_*`, `vendor_boot_*`, `dtbo_*`, `vbmeta*`, and `init_boot_b`
- the readback session ended with `Task Complete`

After the readback, the device disconnected from the `9008` interface and later reappeared normally over `adb`. That behavior is consistent with a reversible read-only validation on a healthy unit.

### Comparison against the pink-unit rescue artifacts

Cross-comparison between the healthy silver readbacks and the archived pink-unit readbacks shows:

- `boot_a`, `boot_b`, `vendor_boot_a`, `vendor_boot_b`, `dtbo_a`, `dtbo_b`, `vbmeta_a`, `vbmeta_b`, `vbmeta_system_a`, `vbmeta_system_b`, `vbmeta_vendor_a`, `vbmeta_vendor_b`, `xbl_a`, and `xbl_b` are hash-identical across both units
- `misc` is also identical across both units
- `metadata_1`, `metadata_2`, `metadata_3`, `gpt_main0`, and `gpt_backup0` differ between the healthy silver unit and the pink unit

This pattern is what we would expect if the boot-chain service images are shared stock content while GPT and metadata carry some per-device or per-state differences.

### Corrected interpretation of zero-filled slot-b images

The earlier pink-unit reasoning treated the tool's zero-filled `slot b` images as evidence that the inactive slot itself was unusable. The healthy silver validation falsifies that inference.

On the silver unit, the following readbacks from `NothingFlashTool` also appear zero-filled in the captured files:

- `boot_b`
- `init_boot_b`
- `vendor_boot_b`
- `dtbo_b`
- `vbmeta_b`
- `xbl_b`
- `xbl_config_b`

Because the healthy unit exhibits the same pattern, that pattern must now be treated as a tooling or package-view quirk, or at minimum as something that cannot be used alone to diagnose corruption on the pink unit.

## Remaining gap

The silver validation missed one useful artifact:

- `init_boot_a` was not captured in the first read-only pass

That gap does not invalidate the main result, because the Windows path itself was still proven read-only and reversible. It only means the comparison set is not perfectly symmetric yet.

If a future comparison needs complete symmetry, the right follow-up is one more read-only EDL pass on the silver unit for `init_boot_a` only.

## Local Static Service-Package Review

After the read-only validation, the next safe follow-on step was to review the staged service package locally without launching the Windows tool again.

Artifacts:

- review script:
  `./scripts/review-nothing-phone-service-package.sh`
- local static review summary:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/service-package-review/20260415T054312Z/summary.txt`

Method:

- inventory the extracted Windows tool directory under `roms-etc/nothing-4a-pro-unbrick-20260204/...`
- verify the `.ntpi` begins with the expected `NTPI` plaintext header
- search `NothingFlashTool.exe` strings for:
  - `LoadBinaryByNtpi`
  - `25111Pro_DP_Full.melf`
  - `25111Pro_DP_Lite.melf`
  - `rawprogram*.xml`
  - `patch*.xml`
  - `ReadBack`
- search the raw `.ntpi` payload for plaintext occurrences of:
  - `2601281407`
  - `2603231635`
  - `FroggerPro`
  - `A069P`
  - `25111Pro`
  - boot-chain partition names

Observed result:

- `status=service-package-candidate-opaque`
- the extracted tool bundle is structurally complete:
  - `.ntpi`
  - `NothingFlashTool.exe`
  - `flash.dll`
  - `imageChecker.dll`
  - the guide PDF
- the `.ntpi` does expose the `NTPI` header
- the EXE clearly references:
  - `LoadBinaryByNtpi`
  - `25111Pro_DP_Full.melf`
  - `25111Pro_DP_Lite.melf`
  - `rawprogram*.xml`
  - `patch*.xml`
  - `ReadBack`
- the raw `.ntpi` payload does **not** expose the live silver-unit build incremental `2601281407` through simple plaintext search

Interpretation:

- this strengthens the staged-package story in one way:
  - it is plainly a real Nothing service-tool bundle for `25111Pro`
- and weakens overconfidence in another:
  - static local inspection still does **not** prove that the package contains the silver unit's exact `2601281407` build
- the package therefore remains a candidate rescue asset, not an exact-build restore proof

## Local Readback-Snapshot Staging Review

The next safe follow-on step was to review whether the dated Windows readback snapshots themselves are actually staged anywhere reachable from the current workspace.

Artifacts:

- review script:
  `./scripts/review-nothing-phone-windows-readback-set.sh`
- local readback-staging review summary:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-readback-review/20260415T054818Z/summary.txt`

Method:

- search the reachable `roms-etc/` tree for:
  - `ReadBackFiles-silver-20260414`
  - `LogFiles-silver-20260414`
  - `ReadBackFiles-pink-20260413`
  - `LogFiles-pink-20260413`
- operate on extracted directories only, not ZIP archives
- inventory whether the previously referenced extracted `25111Pro` service-package directory is present
- if silver readbacks are present, check whether the slot-a critical set is staged, especially:
  - `boot_a`
  - `init_boot_a`
  - `vendor_boot_a`
  - `dtbo_a`
  - `vbmeta_a`
  - `vbmeta_system_a`
  - `vbmeta_vendor_a`
  - GPT and metadata files

Initial local run:

- `status=readback-snapshots-unstaged`
- the extracted `25111Pro` service package directory is present locally
- the dated silver and pink `ReadBackFiles-*` / `LogFiles-*` directories are not staged anywhere reachable from the current workspace
- because the snapshot directories are absent, the local review cannot independently verify the prior LLP claim that only `init_boot_a` is missing from the silver-unit symmetric set

Follow-up after staging the dated snapshot directories from `WindowsLogFiles.zip` under `roms-etc/NothingPhoneUnbrickFiles/`:

- rerun summary:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-readback-review/20260415T065416Z/summary.txt`
- `status=silver-readback-set-incomplete`
- all four dated snapshot directories are now staged and locally reviewable
- the reviewer now confirms `silver_required_partition_present_count=14` out of `15`
- the only missing silver slot-a artifact is `init_boot_a`
- the pink readback set includes `init_boot_a`

Interpretation:

- the project now distinguishes between:
  - a staged service package
  - staged Windows readback evidence
- both are now locally reviewable
- the prior LLP claim is now independently reproduced from staged artifacts rather than remembered from operator notes
- the exact remaining Windows evidence gap is narrow:
  - a silver-unit `init_boot_a` readback is still missing
- the clean next Windows step is therefore no longer "stage the snapshot set"; it is:
  - capture only the missing `init_boot_a` readback on a read-only pass, or
  - decide that the staged `14/15` silver set plus the pink `init_boot_a` readback is sufficient for current planning

## Implications

### For LLP 0106

LLP 0106 should now treat the staged `25111Pro` Windows path as read-only validated, but it should no longer use zero-filled `slot b` readbacks as evidence that the pink unit's inactive slot is corrupted.

### For fleet operations

The silver unit is now a real known-good reserve, not just an incoming placeholder:

- it survives reversible boot probing
- it survives a read-only Windows EDL round-trip
- it should still remain write-protected from persistent flash experiments until the rescue path has been proven end to end on some other unit

### For the operator guide

The Windows guide should distinguish between:

- a successful read-only validation, which may end with `Task Complete`, a disconnect from `9008`, and the phone later returning to `adb`
- an actual repair write, which remains separately gated

## Open questions

1. Should the silver unit be put through one more read-only EDL pass to capture `init_boot_a`, or is the current evidence set already sufficient for the pink-unit postmortem?
2. Can the live `NothingFlashTool` directory be reworked so each run gets a fresh timestamped log filename automatically rather than relying on manual snapshot copies?
3. Is the zero-filled `slot b` presentation a property of the `.ntpi` package, the tool's readback mapping, or the device's exposed storage view under this service path?
