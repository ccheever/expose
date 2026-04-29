# LLP 0111: Nothing Phone Phase 0 Script and Artifact Audit

**Type:** Research
**Status:** Active
**Systems:** Boot, Recovery, Build, Device Support, Operations
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-14
**Related:** LLP 0106, LLP 0107, LLP 0109, LLP 0110, LLP 0122, docs/phase0-getting-started.md

## Summary

This document records the first full audit of the current Nothing Phone Phase 0 scripts and the artifact layout they assume.

The main result is:

> The core Phase 0 script set is still directionally usable, but it was carrying several concrete mismatches between the repo's documented Linux build-machine workflow and the real artifacts now present in the project.

The most important mismatches were:

- one real path bug in `build-phase0-kernel.sh`
- one dangerous stale helper that treated persistent `init_boot` flashing too casually
- weaker-than-needed evidence capture on the Nothing stock-state side
- drift between the older Linux build-root assumptions and the newer Windows-side recovery artifact layout

The audit also confirms that the current Nothing artifact universe is now split into two distinct domains:

- **Linux build / bring-up artifacts** under `~/expose-build` on the build machine
- **Windows recovery artifacts** under `roms-etc/NothingPhoneUnbrickFiles/` in the repo workspace

Those are both real and useful, but scripts must not blur them together.

## Scope

Audited scripts:

- `scripts/setup-build-machine.sh`
- `scripts/analyze-nothing-phone-init-boot-stock-components.sh`
- `scripts/analyze-nothing-phone-init-boot-readback.sh`
- `scripts/review-nothing-phone-pink-restore-write-set.sh`
- `scripts/review-nothing-phone-service-manifest-surface.sh`
- `scripts/review-nothing-phone-stock-restore-set.sh`
- `scripts/review-nothing-phone-service-package.sh`
- `scripts/review-nothing-phone-windows-readback-set.sh`
- `scripts/build-phase0-kernel.sh`
- `scripts/build-phase0-initramfs.sh`
- `scripts/build-phase0-stock-kernel-probe-image.sh`
- `scripts/build-phase0-init-boot-probe-image.sh`
- `scripts/preflight-nothing-phone-init-boot-write.sh`
- `scripts/build-nothing-phone-boot-image.sh`
- `scripts/fastboot-boot-phase0.sh`
- `scripts/fastboot-boot-nothing-phone-probe.sh`
- `scripts/fastboot-flash-active-init-boot.sh`
- `scripts/collect-nothing-phone-device-info.sh`
- `scripts/collect-nothing-phone-probe-evidence.sh`
- `scripts/extract-nothing-phone-firmware.sh`
- `scripts/run-nothing-phone-stock-kernel-probe.sh`

Audited docs / artifact assumptions:

- `docs/phase0-getting-started.md`
- the live repo `roms-etc/` layout
- the current Windows recovery staging under `roms-etc/NothingPhoneUnbrickFiles/`

## Artifact reality on 2026-04-14

### Linux build-root assumptions

Most Nothing Phase 0 scripts assume a Linux host layout rooted at:

- `~/expose-build`

with subtrees such as:

- `~/expose-build/kernel/linux`
- `~/expose-build/firmware/nothing-4a-pro`
- `~/expose-build/images`
- `~/expose-build/rootfs`

This is still the correct conceptual home for build-machine artifacts.

### Real Windows recovery artifacts

The currently active Windows recovery assets live in:

- `roms-etc/NothingPhoneUnbrickFiles/`

with important contents:

- `NothingFlashTool.exe`
- `25111Pro_release_user_20260204_221542.ntpi`
- dated `ReadBackFiles-*`
- dated `LogFiles-*`

These are rescue / validation artifacts, not the same thing as the Linux build root.

### Missing local stock-bundle path

The old probe helpers still assume a local stock archive rooted under something like:

- `~/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/`

On the current workstation, that path is not present.

That does **not** make those scripts wrong in principle, but it does mean:

- the scripts are not self-sufficient from repo state alone
- the operator must stage the stock bundle explicitly
- the docs should stop implying that the archived stock bundle is already present everywhere

## Classification

| Script / doc | Classification | Why |
|---|---|---|
| `setup-build-machine.sh` | **Current after patch** | Correct overall role; now installs `ripgrep`, `device-tree-compiler`, and `fakeroot`, which better matches the actual Phase 0 toolchain |
| `analyze-nothing-phone-init-boot-stock-components.sh` | **Current** | Codifies the next safe Nothing step after the reserve-device boot.img discriminator: staged stock-ramdisk analysis plus optional read-only adb comparison |
| `analyze-nothing-phone-init-boot-readback.sh` | **Current** | Produces the offline pink-init_boot comparison bundle: readback vs stock vs historical local probe, including ramdisk hashes, archive deltas, and footer shape |
| `review-nothing-phone-pink-restore-write-set.sh` | **Current** | Produces the offline pink restore-write-set bundle: pink-vs-silver boot-chain comparison, exact overwritten partition identity, first-write recommendation, and current blockers |
| `review-nothing-phone-service-manifest-surface.sh` | **Current** | Produces the offline OEM-manifest surface bundle: readable-manifest presence, rawprogram / patch variant hints, NTPI archive-probe result, and whether the staged service package exposes a reviewable write plan for the current first-write set |
| `review-nothing-phone-stock-restore-set.sh` | **Current** | Produces the host-side restore-set review bundle: staged boot-chain completeness, staged `init_boot` identity, live-device comparison, and exact-vs-adjacent archive inventory |
| `review-nothing-phone-service-package.sh` | **Current** | Produces the local static service-package review bundle: extracted-tool inventory, NTPI header evidence, EXE capability markers, and whether any plaintext exact-build proof exists locally |
| `review-nothing-phone-windows-readback-set.sh` | **Current** | Produces the local Windows-readback staging review bundle: whether the dated `ReadBackFiles-*` / `LogFiles-*` snapshots are staged at all, and whether the silver slot-a readback set is locally reviewable |
| `build-phase0-kernel.sh` | **Current after patch** | Had a real default-path bug; now supports `~/expose-build/kernel/linux` and falls back to the older layout |
| `build-phase0-initramfs.sh` | **Current but missing provenance discipline** | Good observability payload, but BusyBox source is still cloned from an unpinned remote by default |
| `build-phase0-stock-kernel-probe-image.sh` | **Current but local-archive dependent** | Consistent with LLP 0122, but assumes a staged stock archive that may not actually be present |
| `build-phase0-init-boot-probe-image.sh` | **Usable only on Experiment-tier hardware** | Technically aligned with the boot-layout findings, but not appropriate as a routine reserve-device step after LLP 0106 / LLP 0107 |
| `preflight-nothing-phone-init-boot-write.sh` | **Current after patch** | Adds the missing fail-closed write gate: it now requires a reviewable operator manifest naming the target slot, target partition, write action, rescue docs, staged stock fingerprint, and operator assertions before any future persistent `init_boot` write is even considered |
| `build-nothing-phone-boot-image.sh` | **Current but generic** | Still useful as a shared builder, but its defaults are less evidence-first than the current Nothing-specific probe needs |
| `fastboot-boot-phase0.sh` | **Current but missing bundle discipline** | Good primitive, but it only performs the boot; it does not create a structured evidence bundle |
| `fastboot-flash-active-init-boot.sh` | **Dangerous stale helper, now gated** | Previously too casual for current fleet and rescue reality; now requires explicit dangerous confirmation and device checks |
| `collect-nothing-phone-device-info.sh` | **Current after patch** | Now records capture failures explicitly, supports `grep` fallback when `rg` is absent, and asserts the Nothing device identity |
| `extract-nothing-phone-firmware.sh` | **Current but operationally fragile** | Useful hybrid extractor, but mixes adb, loop-mount, and package-install fallback behavior in one script and depends heavily on local host state |
| `docs/phase0-getting-started.md` | **Current after patch** | Kernel output path now matches the actual build-root layout; tool-install note is more consistent with setup |

## Concrete fixes applied during the audit

### 1. Kernel source path bug fixed

Before the audit:

- `build-phase0-kernel.sh` defaulted to `~/expose-build/linux`

But both the setup script and the getting-started doc use:

- `~/expose-build/kernel/linux`

This mismatch was a real bug. It is now fixed with:

- preferred default: `~/expose-build/kernel/linux`
- backward-compatible fallback: `~/expose-build/linux`

### 2. Stock-state capture made more explicit

`collect-nothing-phone-device-info.sh` now:

- asserts the Nothing device identity by default
- records optional-capture failures in `capture-failures.txt`
- falls back from `rg` to `grep` for filtered logcat capture

This moves the script closer to the Pixel evidence-capture quality bar.

### 3. Dangerous `init_boot` flash helper now requires an explicit gate

`fastboot-flash-active-init-boot.sh` now:

- requires `--i-understand-edl-risk`
- defaults to checking `ro.product.device=FroggerPro` over adb
- can optionally check the fastboot product too

This does not make the operation safe. It only makes the danger harder to trigger casually.

### 4. Build-machine tool coverage improved

`setup-build-machine.sh` now installs:

- `ripgrep`
- `device-tree-compiler`
- `fakeroot`

which better matches the scripts and docs actually used during Nothing bring-up.

### 5. Canonical stock-kernel runner scripts are now actually runnable

The first Linux stock-kernel probe attempt exposed a packaging bug:

- `run-nothing-phone-stock-kernel-probe.sh`
- `fastboot-boot-nothing-phone-probe.sh`
- `collect-nothing-phone-probe-evidence.sh`

were all tracked without execute bits.

That meant the new canonical runner existed in-tree but could not actually be launched as documented. Those scripts are now marked executable.

### 6. Transient fastboot handoff no longer counts as a failed return

The first live stock-kernel runner bundle showed a second real bug:

- `fastboot boot` succeeded
- the phone later returned to `adb`
- but the postboot collector failed early because it treated any fastboot visibility during the normal handoff window as a terminal failure

The Nothing boot helper and postboot collector now:

- carry explicit `ANDROID_SERIAL` / `FASTBOOT_SERIAL` targeting through the canonical runner
- reject ambiguous multi-device `adb` usage when no target serial is set
- continue waiting through transient fastboot visibility until `adb` stabilizes or the overall timeout expires

### 7. The canonical stock-kernel runner now leaves a self-identifying breadcrumb

After the handoff fix, the next live run tightened the proof bar further:

- `build-phase0-stock-kernel-probe-image.sh` now appends a unique `expose_probe=<marker>` token to the probe cmdline
- `run-nothing-phone-stock-kernel-probe.sh` records that marker in the bundle summary
- the runner now fails if the marker is not recovered from the postboot evidence
- `collect-nothing-phone-probe-evidence.sh` now waits briefly for `sys.boot_completed=1` before writing the postboot summary

That moved the canonical stock-kernel path from:

- "the cmdline changed somehow"

to:

- "this exact Linux-side stock-kernel probe run left a recoverable breadcrumb and the phone completed boot back into stock Android"

### 8. The stock-kernel runner can now discriminate alternate init paths cleanly

The next reversible question was narrower:

- does a temporary `boot.img` ramdisk actually supply the early-userspace path on `FroggerPro`, or is `init_boot` still the effective generic-ramdisk control point?

To answer that without writing any partition:

- `build-phase0-initramfs.sh` now supports extra absolute init aliases inside the probe ramdisk
- `run-nothing-phone-stock-kernel-probe.sh` now accepts `PROBE_INIT_PATH=...`
- `build-phase0-stock-kernel-probe-image.sh` now prints the effective init path and cmdline into the bundle's `build.log`

The live discriminator run used:

- `LABEL=stock-kernel-expose-init-probe`
- `PROBE_INIT_PATH=/expose-init`
- the canonical Linux-side stock-kernel runner on the reserve silver unit

Result:

- the built temporary image carried `rdinit=/expose-init init=/expose-init ... expose_probe=<marker>`
- the probe ramdisk contained `/expose-init -> /init`
- `fastboot boot` still succeeded and the phone returned cleanly to stock Android
- but the returned Android evidence no longer contained the unique marker and instead showed stock-style `init=/init`

Inference:

- this differential result is consistent with the earlier split-boot finding from LLP 0122
- `boot.img` remains a proven reversible control point for kernel and cmdline breadcrumbs
- the effective generic-ramdisk / early-userspace path still appears to come from `init_boot`, not from the transient `boot.img` ramdisk

### 9. The next safe Nothing `init_boot` step is now an offline stock-component pass

After the `/expose-init` discriminator closed the reserve-device `boot.img` question, the project added:

- `scripts/analyze-nothing-phone-init-boot-stock-components.sh`

That script uses only:

- the staged Nothing stock archive
- optional read-only `adb` against a live phone

The first live run showed:

- the staged `init_boot` ramdisk has only four regular files and one symlink
- the staged `system/etc/ramdisk/build.prop` carries the 15-key `ro.bootimage.*` / `ro.product.bootimage.*` property family
- the live silver unit already exposes that same property-key family in Android
- the live phone does **not** expose the ramdisk `build.prop` file or `snapuserd_ramdisk` as readable steady-state filesystem residue

Practical consequence:

- the safest future experiment-tier `init_boot` breadcrumb is no longer "replace `/init` again"
- it is "mutate an existing bootimage property in `system/etc/ramdisk/build.prop` while leaving stock `/init` untouched"

### 10. The first property-only `init_boot` builder now preserves stock ramdisk fidelity

The next follow-on bug was in the builder implementation itself.

An initial Linux-host attempt to stage that property-only `init_boot` breadcrumb by unpacking and repacking the ramdisk through the filesystem produced `mknod` failures for:

- `dev/null`
- `dev/console`
- `dev/urandom`

That meant the builder could change `build.prop`, but it could not honestly claim to preserve the stock ramdisk shape on an unprivileged host.

The fix was to add:

- `scripts/patch-cpio-newc.py`

and update:

- `scripts/build-phase0-init-boot-probe-image.sh`

so that `PROBE_MODE=ramdisk-build-prop` now:

- inspects the staged stock ramdisk in a preview directory only
- rewrites the targeted `system/etc/ramdisk/build.prop` line in a temporary file
- patches the existing `newc` archive member in place instead of unpacking the full archive to disk
- rebuilds `init_boot.img` with the stock `init_boot` mkbootimg arguments when available
- records an explicit summary marking the result as `offline-build-only`

The first draft of that archive helper still had one real bug:

- it padded rebuilt `newc` headers incorrectly
- Linux-host verification then caught a broken output where `system/etc/ramdisk/build.prop` silently disappeared from the rebuilt ramdisk

That alignment bug was corrected before treating the property-only path as valid.

The resulting offline verification on the Linux build machine showed:

- stock `/init` SHA unchanged
- `ro.bootimage.build.id` changed from `AQ3A.250924.001` to `AQ3A.250924.909`
- stock device nodes still present in the rebuilt ramdisk listing

Practical consequence:

- the project now has a credible offline-prep path for the first experiment-tier Nothing `init_boot` breadcrumb
- this still does **not** make `init_boot` flashing a reserve-device step
- the builder's safe claim is narrower and more honest: preserve stock `/init`, preserve special files, and stop at staged image generation until hardware and rescue prerequisites justify more

### 11. The Nothing property-only builder now preserves AVB footer metadata too

After the archive-level ramdisk fix, one more gap remained:

- the rebuilt property-only `init_boot` image still reported `avb_footer_preserved=no`

That meant the staged image was useful for internal archive validation, but it still was not honest as a flash-shaped `init_boot` artifact.

The builder was then tightened again to:

- require `unpack_bootimg`
- consume the stock `init_boot` mkbootimg argument vector directly
- parse the stock AVB footer from `init_boot.img`
- re-add the stock-style hash footer and `com.android.build.init_boot.*` properties after rebuilding

The Linux-host verification after that change showed:

- `avb_footer_preserved=yes`
- `partition_name=init_boot`
- `partition_size=8388608`
- stock `/init` still unchanged
- the property-only `ro.bootimage.build.id` mutation still present
- stock device nodes still present

Practical consequence:

- the builder now distinguishes correctly between:
  - a merely archive-correct ramdisk mutation
  - a staged `init_boot` image that also preserves the stock AVB footer shape
- this closes the host-side image-construction gap for the first experiment-tier property-only probe
- it does **not** change the operational gate from LLP 0107: the silver reserve unit is still not allowed to take persistent `init_boot` risk

### 12. The write gate is now encoded as a dry-run preflight instead of a memory test

Once the builder was footer-aware, the next real risk was human ambiguity:

- a future operator could look at the now-plausible image and forget that host-side image correctness is still not permission to write it

The fix was to add:

- `scripts/preflight-nothing-phone-init-boot-write.sh`

That script is intentionally dry-run only. It:

- checks that the staged probe image exists and still parses as an `init_boot` image with an AVB footer
- checks that the staged stock archive and staged Nothing service archive exist locally
- checks the connected device identity over adb
- blocks known-good reserve serials explicitly
- compares the staged stock `init_boot` footer fingerprint against the live bootimage fingerprint
- requires explicit operator assertions for the fleet / rescue / restore-review gates that cannot be inferred safely from the host

The first Linux-host run against the connected silver unit produced the desired result:

- `status=blocked`
- the script confirmed the host-side image and rescue assets are present
- then it blocked on:
  - reserve-unit serial `00339362A000940`
  - staged-stock footer fingerprint mismatch (`2603231635` vs live `2601281407`)
  - missing experiment-tier and rescue-repeatability assertions

Practical consequence:

- the repo now encodes the real `init_boot` persistence blocker directly
- "do not flash this on the silver unit" is no longer just a sentence in an LLP; it is a reproducible failing preflight

### 13. The write gate now has a reviewable manifest surface

The next safe tightening was to move the future experiment-tier write plan out of ambient shell variables and into a concrete manifest plus runbook.

Artifacts:

- `scripts/preflight-nothing-phone-init-boot-write.sh`
- `docs/nothing-phone-4a-pro-init-boot-experiment-tier-manifest.example.env`
- `docs/nothing-phone-4a-pro-init-boot-experiment-tier-runbook.md`
- Linux-host reference summary:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-write-preflight/20260415T033319Z/summary.txt`

The preflight now blocks `ready` unless the manifest explicitly names:

- the target device serial and expected live build
- the target slot, target partition, and exact `fastboot flash init_boot_<slot> ...` action
- the exact probe image path
- the rescue runbook and rescue validation record in the repo checkout
- the reviewed staged-stock fingerprint the operator believes they have staged

The first manifest-driven Linux-host run on the connected silver unit set those fields coherently and flipped all operator assertions to `yes`.

Result:

- host-side probe image / stock archive / service archive checks all passed
- write-plan coherence checks all passed
- rescue-document resolution checks all passed
- the run still blocked, correctly, on only two remaining facts:
  - reserve serial `00339362A000940`
  - staged-stock `init_boot` footer mismatch (`2603231635` vs live `2601281407`)

Practical consequence:

- the gate now distinguishes "plan is malformed" from "plan is coherent but still disallowed"
- that makes future experiment-tier `init_boot` approval reviewable and reproducible
- it does not weaken LLP 0107; the silver reserve unit stays blocked even under a fully populated manifest

### 14. The exact-vs-adjacent stock-set question is now its own host artifact

The next safe follow-on step was to separate restore-set review from the write gate itself.

Artifact:

- `scripts/review-nothing-phone-stock-restore-set.sh`

The script inventories:

- the staged `image-boot/` chain
- the staged `init_boot` AVB footer
- the staged ramdisk `build.prop` preview when available
- the live device's current build and bootimage fingerprints
- the Linux host's staged source archives and unpacked archive directories

The first Linux-host run against the connected silver unit produced:

- summary:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/restore-set-review/20260415T040403Z/summary.txt`
- `status=adjacent-staged-set-only`
- staged boot-chain completeness `yes`
- staged `init_boot` footer still on incremental `2603231635`
- no exact staged source archive or unpacked archive directory for live incremental `2601281407`

Practical consequence:

- the project now has a reproducible answer to "what stock restore set is actually staged here?"
- that answer is narrower than before:
  - coherent adjacent set present
  - exact live-build set absent
- this gives future experiment-tier review a concrete prerequisite instead of a remembered caveat

### 15. The service package is now reviewable as a local opaque candidate

The next safe follow-on step was to make the staged Windows service package reviewable from local disk without pretending that local disk inspection can decrypt NTPI.

Artifact:

- `scripts/review-nothing-phone-service-package.sh`

The script verifies:

- the extracted tool bundle is present
- the `.ntpi` starts with the expected `NTPI` header
- `NothingFlashTool.exe` references `LoadBinaryByNtpi`, `25111Pro_DP_*.melf`, `rawprogram*.xml`, `patch*.xml`, and `ReadBack`
- the raw `.ntpi` payload does or does not expose exact-build markers in plaintext

The first local run produced:

- summary:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/service-package-review/20260415T054312Z/summary.txt`
- `status=service-package-candidate-opaque`
- EXE capability markers present
- no plaintext hit for exact silver-unit build incremental `2601281407`

Practical consequence:

- the repo now distinguishes between:
  - "this is plainly a real 25111Pro service-tool bundle"
  - "this bundle is statically proven to contain the exact silver-unit build"
- only the first statement is true today

### 16. The Windows readback gap is now encoded as staged evidence, with one remaining silver artifact missing

The next safe follow-on step was to separate "we once ran a read-only Windows pass" from "the dated snapshot directories are actually staged and reviewable here."

Artifact:

- `scripts/review-nothing-phone-windows-readback-set.sh`

The script searches the reachable workspace for:

- `ReadBackFiles-silver-20260414`
- `LogFiles-silver-20260414`
- `ReadBackFiles-pink-20260413`
- `LogFiles-pink-20260413`

and, when present, checks whether the silver slot-a critical set includes `init_boot_a`.

The first local run produced:

- summary:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-readback-review/20260415T054818Z/summary.txt`
- `status=readback-snapshots-unstaged`
- local `25111Pro` service package present
- no staged dated readback/log snapshot directories found in the reachable workspace

After the operator staged the dated snapshot directories from `WindowsLogFiles.zip`
and the reviewer was corrected to parse Windows `ReadBack_COM3_*` filenames
properly, the rerun produced:

- summary:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-readback-review/20260415T065416Z/summary.txt`
- `status=silver-readback-set-incomplete`
- all four dated snapshot directories present and reviewable under `roms-etc/NothingPhoneUnbrickFiles/`
- `silver_required_partition_present_count=14` out of `15`
- the only missing silver artifact is `init_boot_a`
- the pink staged set includes `init_boot_a`

Practical consequence:

- the repo now distinguishes between:
  - validated Windows behavior described in LLP prose
  - locally staged Windows evidence that can be reviewed file-by-file
- both now exist in the current workspace
- the old LLP claim has been reproduced from staged artifacts, not just memory
- that narrows the next Windows-evidence milestone to one concrete choice:
  - rerun one more read-only capture for the silver unit's `init_boot_a`, or
  - explicitly accept that the staged silver `14/15` set plus the pink `init_boot_a` readback is sufficient for current rescue planning

### 17. The pink `init_boot_a` failure image is now identified exactly, and the wrapper builder bug is explicit

The next safe follow-on step after staging the Windows readbacks was to compare
the pink unit's captured `init_boot_a` against:

- the staged stock `init_boot` image
- the historical local wrapper probe image

Artifact:

- `scripts/analyze-nothing-phone-init-boot-readback.sh`

The first local run produced:

- summary:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-readback-analysis/20260415T080101Z/summary.txt`
- pink and probe both unpack as header-v4 `init_boot` images with empty kernel and ramdisk size `4708685`
- the pink readback ramdisk SHA-256 matches the local wrapper probe ramdisk SHA-256 exactly
- the pink archive listing matches the local wrapper probe archive listing exactly
- the pink full image begins with the local probe image byte-for-byte, then extends to the 8 MiB partition size with the same `AVBf` footer shape as staged stock
- the pink wrapper `/init` matches the local wrapper probe `/init` exactly
- `init.expose-stock` matches staged stock `/init` exactly
- `build.prop`, `snapuserd.rc`, and `snapuserd_ramdisk` still match stock exactly
- `dev/null`, `dev/console`, and `dev/urandom` are missing from the pink/probe archive relative to stock
- the recovered wrapper `/init` contains a literal Linux host boot cmdline string, which exposes a real nested-heredoc expansion bug in `build-phase0-init-boot-probe-image.sh`

Practical consequence:

- the pink failure image is no longer an inferred class of mistake; it is now the exact historical local wrapper probe payload recovered from storage
- that narrows the destructive delta to:
  - wrapper `/init`
  - BusyBox helper payload
  - stock `/init` relocated to `init.expose-stock`
  - missing stock `dev/*` special files
- the repo now also carries the corresponding builder fix:
  - runtime shell substitutions inside the wrapper template are escaped correctly, so future wrapper-mode forensic rebuilds do not silently embed the host's current `/proc/cmdline`

### 18. The pink first-write review is now explicit, and it is still blocked for the right reasons

Once the exact pink `init_boot_a` payload was identified, the next safe follow-on
step was to encode the first-write review directly instead of leaving it split
between the readback analysis, the stock restore-set review, and LLP prose.

Artifact:

- `scripts/review-nothing-phone-pink-restore-write-set.sh`

The first local run produced:

- summary:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-restore-write-set-review/20260415T080814Z/summary.txt`
- `status=known-overwrite-adjacent-stock-only`
- `known_overwritten_partition=init_boot_a`
- the pink `init_boot_a` payload still matches the historical local wrapper probe exactly
- the observed slot-a AVB-chain members outside `init_boot_a` match the healthy silver readbacks exactly for:
  - `boot_a`
  - `vendor_boot_a`
  - `dtbo_a`
  - `vbmeta_a`
  - `vbmeta_system_a`
  - `vbmeta_vendor_a`
- the observed per-device or per-state differences remain:
  - `metadata_1`
  - `metadata_2`
  - `metadata_3`
  - `gpt_main0`
  - `gpt_backup0`
- the evidence-based first-write recommendation is:
  - `boot_a`
  - `init_boot_a`
  - `vendor_boot_a`
  - `dtbo_a`
  - `vbmeta_a`
  - `vbmeta_system_a`
  - `vbmeta_vendor_a`
- the explicit defer/preserve set for the first pass is:
  - `xbl_a`
  - `xbl_config_a`
  - `misc`
  - `metadata_1`
  - `metadata_2`
  - `metadata_3`
  - `gpt_main0`
  - `gpt_backup0`
- the remaining blockers are:
  - no exact-build local stock assets for `2601281407`
  - no readable staged `rawprogram*.xml` / `patch*.xml` manifests

Practical consequence:

- the repo now carries a reviewable first-write scope grounded in the actual readbacks
- the current blocker is no longer "we do not know what to write first"
- it is now specifically:
  - missing exact-build stock assets
  - missing readable OEM manifest surface
- that is progress, because any future write approval can now argue against one concrete artifact instead of against several disconnected LLP claims

### 19. The staged OEM bundle now exposes variant hints, but the manifest surface is still opaque

Once the first-write set itself was explicit, the next safe follow-on step was
to ask a narrower question:

- does the staged `25111Pro` service package expose a **reviewable** OEM
  manifest surface for that write set, or only capability hints?

Artifact:

- `scripts/review-nothing-phone-service-manifest-surface.sh`

The first local run produced:

- summary:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/service-manifest-surface-review/20260415T081851Z/summary.txt`
- `status=service-manifest-surface-opaque`
- `NothingFlashTool.exe` clearly exposes:
  - `LoadBinaryByNtpi`
  - `ReadBack`
  - rawprogram / patch parsing logic
  - rawprogram variants:
    - `rawprogram0.xml`
    - `rawprogram1.xml`
    - `rawprogram2.xml`
    - `rawprogram3.xml`
    - `rawprogram4.xml`
    - `rawprogram5.xml`
    - `rawprogram_unsparse0.xml`
    - `rawprogram_unsparse_all.xml`
    - `rawprogram_unsparse0_no_persist.xml`
    - `rawprogram_unsparse_all_no_persist.xml`
  - patch variants:
    - `patch0.xml`
    - `patch1.xml`
    - `patch2.xml`
    - `patch3.xml`
    - `patch4.xml`
    - `patch5.xml`
    - `patch_all.xml`
  - programmer variants:
    - `25111Pro_DP_Full.melf`
    - `25111Pro_DP_Lite.melf`
    - `25111_DP_Full.melf`
    - `25111_DP_Lite.melf`
- the extracted service-package directory still contains **no** readable
  `rawprogram*.xml` / `patch*.xml` files
- staged `roms-etc/` still contains **no** readable `rawprogram*.xml` /
  `patch*.xml` files anywhere
- `NothingFlashTool.exe` strings do **not** expose slot-specific names for the
  current evidence-based first-write set
- cheap host-side archive probing still cannot enumerate the `.ntpi` payload

Practical consequence:

- the repo no longer treats "missing OEM manifest surface" as a vague blocker
- the local OEM surface is now classified more precisely:
  - capability and variant hints present
  - readable partition write map absent
- the `_no_persist` rawprogram names are useful evidence that the OEM tool
  likely has more than one write-plan variant
- but they are still not enough to approve a write, because the current local
  evidence does not show which partitions each rawprogram / patch variant
  actually touches
- the remaining honest next step is now explicit:
  - dynamic Windows capture of the tool's effective rawprogram / patch choice,
    or
  - deeper static reverse engineering of the `.ntpi` container and loader path

## Findings that remain intentionally unresolved

### 1. BusyBox source provenance is still too soft

`build-phase0-initramfs.sh` still clones BusyBox from a moving remote by default. That is acceptable for a first bring-up script but not ideal for reproducibility.

The better long-term answer is:

- pin the BusyBox revision explicitly
- record the chosen revision in the evidence bundle

### 2. Stock bundle presence is not standardized

Several builders assume the operator has already staged an unpacked Nothing stock bundle in the expected Linux build-root path. That is fine operationally, but it should become:

- explicit in the evidence bundle
- explicit in operator docs

### 3. Early-userspace proof is still absent, but the reserve-device question is narrower now

Even after the marker-bearing canonical stock-kernel run and the later `/expose-init` discriminator, the same limitation remains:

- the bundle proves kernel / cmdline influence
- the `/expose-init` differential strongly suggests that `init_boot` still owns the generic ramdisk path
- it still does **not** prove that the custom BusyBox initramfs actually became the effective early userspace

The remaining gap is therefore no longer "can the runner leave evidence?" It is:

- how to get an honest early-userspace proof on `FroggerPro` without reintroducing unsafe `init_boot` behavior on reserve hardware

## Implications

### For LLP 0110

The audit validates LLP 0110's Week 1 framing:

- script and artifact audit was the right first task
- the main remaining deliverable is now the evidence bundle, not another round of ad hoc script cleanup

### For Nothing bring-up policy

The current scripts support two distinct realities:

1. Linux build-machine bring-up
2. Windows-side recovery and validation

Those should remain connected by documented evidence, not conflated by path assumptions.

## Recommendation

The next work item should be:

- keep `run-nothing-phone-stock-kernel-probe.sh` as the reversible stock-kernel baseline
- treat the footer-aware cmdline breadcrumb path and the stock-kernel breadcrumb path as the two proven reversible evidence paths
- treat the `/expose-init` discriminator as sufficient reserve-device evidence that `boot.img` is not the right place to keep pushing for early-userspace takeover
- use `analyze-nothing-phone-init-boot-stock-components.sh` before any future Nothing `init_boot` work so the planned breadcrumb surface is justified from stock evidence first
- reserve future early-userspace work for an experiment-tier device or for a safer `init_boot`-aware method

That is the shortest honest path from the audit into the next usable engineering milestone.
