# LLP 0106: Nothing Phone (4a) Pro EDL Unbrick Plan

**Type:** Plan
**Status:** Superseded
**Systems:** Boot, Recovery, Hardware, Device Support
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-12
**Revised:** 2026-04-27
**Related:** LLP 0058, LLP 0066, LLP 0068, LLP 0103, LLP 0104, LLP 0105, LLP 0107, LLP 0109, LLP 0113, LLP 0122, docs/phase0-getting-started.md, docs/nothing-phone-4a-pro-windows-unbrick.md

## Summary

**2026-04-27 outcome:** the pink unit was recovered from Qualcomm `9008` to stock Android with authorized `adb` using the staged Windows `NothingFlashTool` / `25111Pro` service package. This plan is now historical incident context. Current operational recovery guidance lives in LLP 0113.

This plan defines how to recover the Nothing Phone (4a) Pro (`FroggerPro`) from the current likely brick state: **Qualcomm EDL / QDL `9008` after a bad `init_boot` flash**.

The main point is operational:

> **This is no longer a fastboot bring-up problem. It is an exact-match rescue-assets problem.**

Based on LLP 0122, the current best model is:

- a wrapper-style replacement of the stock generic ramdisk was flashed to `init_boot`
- the phone stopped reaching Android and ordinary fastboot
- the device was later observed by the host as Qualcomm `05c6:9008`
- a generic Sahara reset did not exit EDL
- the closest public Nothing firehose loader was rejected with Sahara error `0x29`

Working hypothesis:

- Sahara `0x29` here most likely indicates a **signed-programmer / root-of-trust mismatch against the device's fused key family**, not a generic transport or protocol glitch

That means the next productive move is **not** more boot-image experimentation. The next productive move is to obtain and validate the **exact model-matched signed EDL / firehose recovery path** for this `FroggerPro` device, then use it to restore the minimum stock boot chain needed to reach fastboot or Android again.

If later evidence shows the device is still capable of bootloader fastboot, use the simpler fastboot restore path instead. Until that is proven, treat this as an EDL recovery job.

## Goal

Primary objective:

- restore the phone to a recoverable stock-like state, ideally all the way back to fastboot and then Android

Secondary objective:

- preserve user data only if doing so does not materially reduce the odds of recovery

Practical caveat:

- on a post-bad-flash `9008` brick, ordinary access to encrypted userdata is likely already lost because the boot chain needed to reach the TEE-mediated key path is broken

If these conflict, **recoverability wins**. A bootable, documented restore path is more valuable than preserving a bricked but opaque state.

## Timebox and stop-loss

This plan should not silently consume the schedule forever.

Default timebox:

- give Phases 1 and 2 **three focused workdays** to produce either:
  - an accepted programmer path, or
  - a concrete OEM/service artifact in hand, such as the actual programmer, a service package, or an active vendor case with an explicit near-term delivery commitment

If that does not happen, mark the device:

- `Blocked on rescue assets`

and stop treating the unbrick effort as day-to-day critical-path work. Continue only the bounded non-primary parallel work allowed by LLP 0105, without promoting that track to schedule-driving status unless LLP 0105's own gates are later cleared.

One bounded extension is acceptable only if the OEM/service channel has already produced a concrete artifact or an explicit delivery commitment with a date. Otherwise the track stays parked.

This is a parking rule, not a declaration that the phone is unrecoverable forever. It exists to stop the rescue effort from quietly eating the whole hardware program.

## Current starting point

The repo already knows the following:

1. The device is `FroggerPro` / model `A069P` on a Qualcomm `SM7750` platform.
2. The boot chain uses separate `boot`, `init_boot`, `vendor_boot`, and `dtbo` partitions per LLP 0122 and LLP 0066.
3. A temporary `boot.img` probe can alter kernel / cmdline behavior without replacing the generic ramdisk that actually runs early userspace.
4. The dangerous persistent step was flashing a modified `init_boot`, not temporarily booting a custom `boot.img`.
5. After the failed `init_boot` experiment, recovery fell through ordinary Android and fastboot paths and landed in host-visible Qualcomm `9008` EDL / QDL mode.
6. The currently available public loader set did not contain an acceptable programmer for this exact phone; the attempted near-match failed during Sahara upload with `0x29`.
7. The last known stock build fingerprint captured in LLP 0122 is `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`, and that should be the first exact-build target for any coherent stock restore set.

Update on 2026-04-14:

- a direct search of local archives, build-machine archives, the public `spike0en/nothing_archive` release list, and the `nothing-archive` Internet Archive metadata did **not** find a public `FroggerPro_B4.1-260128-1407` package
- the only currently confirmed public `FroggerPro` full OTA remains `FroggerPro_B4.1-260323-1635`
- therefore the "exact-build target" remains the right requirement, but it is still unmet in the currently known public archive set

This is enough to say the plan should focus on **EDL asset discovery, validation, and controlled restore**, not on more kernel probing.

## Guardrails

### 1. No random-loader roulette

Do not keep trying near-match programmers from other Nothing or Qualcomm devices hoping one will work. Sahara rejection is evidence that the device expects a different signed programmer. Repeated blind attempts add noise and risk without materially improving the odds.

### 2. Preserve every identifier already known

Keep the following pinned in the recovery notes and local archive:

- codename: `FroggerPro`
- retail model: `A069P`
- last known stock build fingerprint: `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- bootloader version observed before the brick
- HWID `002d80e101cf0000`
- PK hash prefix `3118d4be87c9eea4`
- the exact Sahara error seen with the rejected programmer

These are now recovery inputs, not incidental trivia.

### 3. Prefer read-only proof and snapshots before writes

Before flashing anything through EDL, prove that the chosen programmer can:

- complete the Sahara handshake
- enter Firehose mode or the equivalent programmer state
- read identifying information, GPT / partition metadata, and boot-control metadata if exposed
- dump the current GPT and the critical boot-chain partitions that may be touched during repair

Do not make the first successful handshake also be the first destructive write.

### 4. Respect AVB and rollback constraints

Per LLP 0068, modern Android boot-chain artifacts are not safely mix-and-match.

For this device, the practical restore unit is the coherent signed AVB chain for one slot, not an isolated partition write. That means treating the relevant `boot`, `init_boot`, `vendor_boot`, `dtbo`, and `vbmeta*` artifacts as one coupled restore set.

For that AVB chain:

- prefer one coherent stock set from the exact last known good build
- if exact-build matching is impossible, use only a same-device stock set whose same/newer compatibility and rollback behavior are actually understood
- do not improvise a partial older/newer mixture just because the filenames look close enough

If AVB / rollback-index compatibility is uncertain, the safer plan is usually a full coherent stock restore rather than a bespoke subset. If the device has advanced to fused rollback counters newer than the candidate bundle supports, software recovery may still fail even with the correct signed programmer.

### 5. Define "exact match" before searching for it

For this plan, "exact match" has two levels:

- **Exact enough to test a programmer:** explicitly tied to `FroggerPro` / `A069P` by package filename, manifest, service documentation, or direct vendor correspondence for this device, and any visible signer / HWID metadata is consistent with `002d80e101cf0000` and `3118d4be87c9eea4` rather than merely "not obviously different."
- **Exact enough to write stock images:** all of the above, plus one coherent stock boot-chain image set from the last known device build, or an explicitly justified same-device same/newer set whose AVB / rollback behavior is understood.

Anything weaker than the first bar is still search material. It is not yet a recovery candidate.

### 6. Audit partition writes before allowing them

Before any write, review the rescue manifest and classify partitions into:

- boot-chain partitions needed for recovery
- ordinary stock OS partitions
- device-unique or provisioned partitions

Treat partitions such as `persist`, `modemst1`, `modemst2`, `fsg`, `frp`, calibration stores, and similar device-state partitions as dangerous by default. Do not overwrite them unless the vendor workflow requires it and a backup or other recovery rationale exists.

### 7. Discover slot and boot-control state before targeted repair

The pre-brick `fastboot getvar all` capture is a valuable hint, but it is not a substitute for reading the current state. Before choosing a surgical restore target, determine which slot metadata, retry state, and boot-control records are currently present on-device and whether `misc` / related metadata is itself part of the failure.

### 8. Minimize the first repair

The brick was caused by a boot-chain experiment, so the first repair should target the boot chain first. Do not jump straight to a full-device rewrite unless the minimal recovery attempt fails, AVB / rollback compatibility is unclear, or the rescue tooling requires a full stock flash procedure.

### 9. Stop using persistent `init_boot` flashing until the rescue path is proven

Per LLP 0122, `fastboot flash init_boot_*` is now a gated operation. It should not be part of routine experimentation again until the exact EDL rescue package has been obtained and tested end to end.

### 10. Require human verification before any repair write

Before Phase 4 or Phase 5 writes, a human operator should verify:

- the chosen programmer and its provenance
- the intended AVB-chain restore set
- the rollback / anti-rollback story
- the target slot and boot-control update plan
- any device-unique partitions the workflow touches

This is a high-stakes rescue plan. Plausible-but-wrong prose is not good enough.

## Phase 0: Confirm and freeze the evidence

Before changing tools or hunting packages, make the current state maximally legible.

Required outputs:

- one short incident note capturing the exact failure sequence
- saved host logs from the failed EDL attempts
- the exact stock images and archives already on disk, with paths recorded
- a single recovery note listing known identifiers, last known active slot, and last known good stock state
- a mapping from local stock bundles to exact build identifiers so later restore choices are explicit rather than implicit

Questions to settle here:

1. Is the phone currently and repeatably visible as Qualcomm `05c6:9008`, or are there intermittent transitions to another state?
2. LLP 0122 records pre-brick active slot `a`; do we also have the full `fastboot getvar all` capture preserved, and can later boot-control reads confirm whether the device still points there?
3. Which stock image bundle is already archived locally, and does it exactly match the last known device build or only approximately? In particular, how does the archived `FroggerPro_B4.1-260323-1635` bundle relate to the last known captured build?
4. Which coherent stock boot-chain set is the leading recovery candidate, and why?

**Done when:** the project has a clean, non-hand-wavy record of the current brick state, the last known slot/build state, and the exact artifacts already available.

### New local candidate asset (2026-04-13)

A new local archive now exists at:

- `roms-etc/Nothing Phone (4a) Pro (A069P) (FroggerPro) 25111Pro [Nothing OS4.1 Android 16] Unbrick Firmware & FRP Reset File [20260204_221542]_Filewale.com.rar`
- SHA-256: `9d6488d580533b612314887440c0a60d787b14a995f6e222e31137723ce1d6d3`

What is already knowable from archive metadata alone:

- the filename explicitly names `Nothing Phone (4a) Pro`, retail model `A069P`, and codename `FroggerPro`
- the archive structure is service-tool-shaped rather than OTA-shaped: it contains `NothingFlashTool.exe`, `flash.dll`, `imageChecker.dll`, `Nothing Flash Tool guide v1.5.pdf`, and one large `.ntpi` payload named `25111Pro_release_user_20260204_221542.ntpi`
- the `.ntpi` payload is about `7.9 GB`, which is consistent with a full bundled service image rather than a narrow boot-only patch

Archive password (shared by Filewale.com with the download):

- `Filewale.com_Phone4aProA16@`

Extracted locally on 2026-04-13 to:

- `roms-etc/nothing-4a-pro-unbrick-20260204/Nothing Phone (4a) Pro (A069P) (FroggerPro) 25111Pro [Nothing OS4.1 Android 16] Unbrick Firmware & FRP Reset File [20260204_221542]_Filewale-2.com/Nothing Phone(4a) Pro_25111Pro_release_user_ntpi_20260204_221542/`

Payload contents (confirmed after extraction):

- `25111Pro_release_user_20260204_221542.ntpi` (7,910,777,584 B) — the full service image
- `NothingFlashTool.exe` (28,429,824 B) — Windows service tool
- `flash.dll`, `imageChecker.dll` — tool DLLs
- `Nothing Flash Tool guide v1.5.pdf` (5,795,375 B) — operator guide

Guide/tool findings now confirmed locally:

- `NothingFlashTool` is explicitly described as a low-level service flasher comparable to `QFIL` / `SP_Flash_Tool`, not a normal consumer updater
- the tool supports at least these modes:
  - `Flash`
  - `ReadBack Logs`
  - `ReadBack` specific partitions
  - `Check Status`
  - `Update Battery Information`
  - `Change Board`
- the binary strings confirm Qualcomm `Sahara` / `Firehose` flows plus explicit `NTProjectVerify` / `DeviceVerify` checks, which is consistent with the earlier hypothesis that the device requires a signer-matched programmer path
- the guide says the tool should be run from the same directory as the `NTPI` image and its companion DLLs, and warns that the full path should be plain English / ASCII only
- the guide's host prerequisites are Windows plus the relevant drivers; it explicitly calls out Qualcomm-related driver installation through Windows driver updates

Operational implication from the guide:

- the first supported actions should be `Check Status` and then `ReadBack` specific partitions
- `Update Battery Information` and `Change Board` are not part of this recovery job and should be treated as out of scope unless a later vendor instruction requires them
- if the tool reaches any flashing UI, leave `userdata` unchecked on the first pass unless and until there is an explicit reason to wipe it
- if the tool allows flashing specific partitions, that strengthens the existing Phase 4 preference for a coherent boot-chain restore before any full-device rewrite

Immediate operator prerequisites now known:

- use a Windows machine or Windows VM with reliable direct USB passthrough; `NothingFlashTool.exe` is native Windows software
- keep the tool, DLLs, and `.ntpi` together in one ASCII-only directory
- confirm the phone is enumerating in Qualcomm `9008` / EDL and that the Windows host has the needed Qualcomm driver before treating tool launch failures as package failures

Suggested first read-only pass with this package:

1. Open `NothingFlashTool.exe` from the extracted package directory on the Windows host.
2. Let the tool auto-detect the project from the folder / `NTPI`, or select the matching project if prompted.
3. Put the phone into EDL / flash mode and verify the tool shows `Connected`.
4. Run `Action > Check Status` first and save the generated `*DeveiceStatus.txt`.
5. Run `Action > ReadBack` / `Partitions > Choose Partitions to ReadBack` next and capture the critical boot-chain / metadata set if the tool exposes it:
   - `boot_a`, `boot_b`
   - `init_boot_a`, `init_boot_b`
   - `vendor_boot_a`, `vendor_boot_b`
   - `dtbo_a`, `dtbo_b`
   - `vbmeta*`
   - `misc`, `metadata`
   - any GPT / partition-table export the tool supports
6. Do not allow writes yet. Review the resulting status and readback artifacts first.

### NTPI container format (from static analysis of `NothingFlashTool.exe`, 2026-04-13)

Static analysis of the EXE strings and class names tells us the following about the `.ntpi` payload format itself, even before running the tool:

- the file begins with a 48-byte plaintext header starting with the 4-byte ASCII magic `NTPI`, followed by uint64 fields including a `1`/`3`/`1`/`0x10030` pattern that looks like version, count/type, and an offset to the next region
- everything after byte `0x30` is high-entropy (~7.99/8.0 bits per byte across 64KB windows sampled across the entire 7.4 GB payload) with no repeating zero blocks, no block-aligned sub-headers, and no plaintext strings; this is consistent with **AES- or stream-cipher-encrypted content**, not raw or merely compressed data
- the EXE uses a statically linked OpenSSL build with AES-NI / vector AES, SHA-256, RSA, and ChaCha20 routines, plus internal class names `SparseReader` and `SparseReaderNtpi`, and dedicated functions `LoadBinaryByNtpi`, `ReadNextChunk`, and `ReadNextChunkHeader`; the format is therefore a custom Nothing wrapper around an Android-sparse-style chunked layout, decrypted on the fly through `SparseReaderNtpi`
- the EXE's PDB string `D:\4_DT\NothingDownloadTool\NothingDownloadTool\NothingDownloadTool\Release\NothingFlashTool.pdb` confirms the original internal name was `NothingDownloadTool` and that this is a full release build with debug references stripped from the binary itself
- `flash.dll` is the Sahara/Firehose / DA transport layer (it contains MTK `DA magic invalid`, `images_sha256`, and `MUX worker` strings) and `imageChecker.dll` only computes per-image SHA-256 against an `<images_sha256>` manifest. **Neither DLL is the NTPI decryptor.** All NTPI parsing and decryption logic lives in `NothingFlashTool.exe` itself

The internal NTPI directory layout (referenced by name from the EXE) includes at least:

- `MetaData.xml` — top-level metadata describing the package
- `project_info.xml`, `tool_info.xml`, `flash_info.xml` — project / tool / flash configuration
- `download_agent/flash.xml` — DA flow config (also used for the MTK-based Nothing Phone 1/2 paths the tool supports)
- `*_DA_BR.bin` — MTK download agents for those other phones
- `25111Pro_DP_Full.melf` and `25111Pro_DP_Lite.melf` — **the Qualcomm Sahara download programmers for this exact device, signed (`.melf` = signed/wrapped ELF)**
- `rawprogram0.xml` … `rawprogram5.xml`, `rawprogram_unsparse*.xml`, plus `_no_persist` variants — Qualcomm partition layout files
- `patch0.xml` … `patch5.xml`, `patch_all.xml` — Qualcomm patch lists
- the actual partition image data, parsed through `SparseReaderNtpi`

The tool supports these device codenames as projects: Nothing Phone (1), (2), (2a), (2a) Plus, (3), (3a) Lite, (3a) Series, (25111), and **(25111Pro)**. `25111Pro` is the project name for `FroggerPro` / `A069P`, so the package directly names this device.

This is the strongest provenance signal so far that this archive is exact-enough-to-test for the bricked phone.

### Implications for an offline / Linux-side path

- a pure Linux extraction of the `.ntpi` is not achievable today without reverse-engineering the NTPI decryptor inside `NothingFlashTool.exe`; the entropy and class layout make clear that a one-line `unar` / `7z` / `unzip` will not work and there is no obvious zip-like central directory in the file
- the realistic ways to obtain the decrypted `25111Pro_DP_*.melf` programmer for use with `bkerler/edl` are, in increasing effort:
  1. **Run the tool on Windows once with USB capture** (USBPcap + Wireshark) and recover the Sahara `hello`-stage upload — the bytes the tool sends to the device IS the decrypted, signer-matched programmer, and it can be saved straight off the wire, then replayed from Linux with `edl` or `qdl`
  2. **Run the tool on Windows under API hooking / process memory dumping** (e.g. ProcDump or a Frida-style hook on the file/IO path) to capture decrypted region buffers as they are produced by `SparseReaderNtpi`
  3. **Static reverse engineering of `NothingFlashTool.exe`** in Ghidra or IDA, focused on `LoadBinaryByNtpi` → `SparseReaderNtpi::ReadNextChunkHeader` → the AES key derivation, to write a standalone Python NTPI extractor; substantial work, but tractable since the EXE is only ~28 MB and uses standard OpenSSL primitives
  4. **Ask the community channel** for already-extracted `25111Pro_DP_Full.melf` / `25111Pro_DP_Lite.melf` shares
- option 1 is the cheapest and lowest-risk, and it produces exactly the artifact this LLP says is needed. It is also the closest in spirit to "discover and validate the exact signed programmer this device family accepts" without requiring trust in any random reverse-engineered output. **Plan to run option 1 the first time the Windows tool is exercised against the brick or against a healthy fleet unit.**

Current limitations:

- this package is **not yet exact enough to write** by this LLP's definition; the encrypted `.ntpi` payload still needs to be unwrapped (live or by RE) so the actual rawprogram / patch manifests, the included `.melf` programmer, and the exact partition images can be audited against the `002d80e101cf0000` / `3118d4be87c9eea4` signer family
- `NothingFlashTool.exe` is a Windows-native tool, so dry-running it requires a Windows or Wine host — the Linux build machine alone is not sufficient for the tool-capability channel
- it is, however, the strongest local Phase 1 candidate so far and appears **exact enough to test next** now that the payload structure is understood and a USB-capture extraction path is identified

Practical implication:

- treat this archive as a high-priority Phase 1 candidate for the `Nothing service tooling channel`
- do not flash anything from it until the `.ntpi` internals are unwrapped (preferably via the option-1 USB capture above), the `NothingFlashTool` dry-run plan is in place, and the write set is audited per Phases 2 and 3

## Phase 1: Run the rescue-asset search in parallel

This is the critical path, but it should not be handled as one serial search.

Run these workstreams in parallel on day one. The first channel to return a candidate that satisfies the Phase 1 acceptance criteria wins.

Parallel workstreams:

1. **Nothing vendor / service channel.** Ask Nothing support or service contacts directly for the `FroggerPro` / `A069P` service-flash package or the exact signed programmer accepted by this HWID / PK family.
2. **Nothing service tooling channel.** Look for an official or leaked `NothingFlashTool`-style package or equivalent service bundle explicitly naming this device.
3. **Community rescue channel.** Ask in the public Nothing / Qualcomm rescue communities where EDL recovery is actually discussed, such as XDA-style forums, Telegram groups, Discord servers, or similar device-modding channels.
4. **Local archive matching channel.** Inspect the stock bundles already on disk, especially the archived `FroggerPro_B4.1-260323-1635` bundle, to map what exact build / boot-chain assets are already available and whether any service metadata shipped with them.
5. **Tool capability dry-run channel.** Prepare non-destructive dry-run flows for `bkerler/edl`, `qdl`, Qualcomm Windows tooling (`QFIL` / `QPST`), and any Nothing service tool so the winning asset can be tested immediately instead of losing another day to setup.

Tooling is secondary to assets, but not irrelevant. The current repo evidence already tells us that `bkerler/edl` plus a near-match public loader was **not** enough. The next attempts should therefore change the asset first, not just the wrapper tool.

Needed assets, in priority order:

1. An exact `FroggerPro` signed EDL programmer / firehose loader accepted by this device.
2. The corresponding Nothing service-flash package or equivalent rawprogram / patch manifest that knows how to lay down stock partitions correctly.
3. A coherent stock AVB-chain image set for a candidate restore slot, ideally matching the last known good build, or a same-device same/newer set whose rollback compatibility is understood well enough to be safe.

Important distinction:

- a normal OTA / factory image is useful for stock partition contents
- an EDL rescue package is useful for talking to a device that no longer exposes ordinary fastboot

Those are related but not interchangeable.

Acceptance criteria for Phase 1:

- the package is explicitly for `FroggerPro` / `A069P`, not just "some Nothing phone"
- there is at least one direct identifier tie between the package and this specific device class, such as a manifest entry, filename, service document, or vendor response naming `FroggerPro` / `A069P`
- the programmer's signing and hardware targeting are consistent with the observed HWID / PK hash family, with no conflicting signer or board evidence
- the package is exact enough to test by the definition above, not merely similar in brand or SoC family
- the package provenance is understood well enough that using it is a rational engineering decision rather than a guess

Phase 1 outcomes:

- **Advance:** one programmer candidate is credible enough to test in Phase 2
- **Escalate vendor-only:** strong evidence says the right asset exists but is OEM-internal-only or unobtainable from public channels, so the search pivots to vendor/service escalation instead of looping public guesses
- **Park:** the timebox expired without a credible candidate or concrete OEM artifact

**Done when:** the project has one programmer candidate that is credible enough to test in Phase 2, or has explicitly parked/escalated the track instead of continuing an unbounded search.

## Parallel prep track: Do useful work while the asset search runs

While Phase 1 is running, do the work that does not depend on the winning programmer yet:

- prepare stable host-side capture of current `9008` enumeration and failed-handshake logs for comparison
- script the read-only Phase 2 probe sequence for each candidate tool family
- script dump-before-write capture for GPT, boot-chain partitions, and boot-control metadata
- inventory local stock bundles and map them to build fingerprints, rollback-relevant version markers, and AVB-chain contents
- pre-build an operator-readable partition allowlist / denylist template so the write audit is not invented under pressure

This prep track is not optional busywork. It is how the project avoids treating Phase 1 as dead time.

## Phase 2: Prove programmer compatibility without flashing

Once a candidate rescue package exists, the next goal is to prove it is the right one before writing partitions.

Minimum proof sequence:

1. Establish a stable EDL connection.
2. Load the candidate programmer.
3. Confirm the device accepts it and transitions past the current Sahara failure point.
4. Read back concrete metadata proving the programmer is actually operating on this device correctly:
   - Firehose `getdeviceinfo` or equivalent returns the captured HWID `002d80e101cf0000` or a consistent device-identifying record
   - GPT is readable
   - the visible partition inventory shows the expected boot/storage topology from LLP 0122, including separate boot / `init_boot` / `vendor_boot` / `dtbo`-style artifacts for at least one slot plus a `super`-style system container, even if the service tool renames or abstracts the labels differently from fastboot
   - slot / boot-control metadata is readable if the programmer exposes it
5. Read the rescue manifest, or an equivalent operator-readable write plan if the OEM tool does not expose rawprogram files directly, and classify the intended write set before allowing any writes.
6. Save all resulting logs and metadata.

Desired read-only outputs:

- GPT / partition map
- storage information
- any readable device identifiers
- current slot / boot-control metadata
- any readable rollback-relevant metadata
- confirmation of LUN / partition naming or equivalent storage topology expected by the rescue tooling
- an audited partition allowlist and denylist for later writes

Possible outcomes:

- **Advance:** the programmer is accepted and read-only inspection works
- **Reject:** the programmer still fails during Sahara / upload / initialization
- **Partial:** the programmer loads but cannot read storage sanely, which is still not good enough to write

Rules:

- if the result is `Reject`, go back to Phase 1 and keep searching
- if the result is `Partial`, do not flash anyway out of impatience

**Done when:** there is a validated programmer path that can inspect the device read-only and the intended write set is understood.

If repeated credible Phase 1 candidates still cannot clear Sahara, treat that as evidence that normal software recovery may be blocked on unavailable OEM assets rather than on operator skill.

### Read-only validation status (2026-04-14)

The staged Windows service path has now cleared the "validated programmer path can inspect the device read-only" bar on a healthy silver `FroggerPro` unit without performing any writes.

Observed on the silver unit:

- `NothingFlashTool` identified the package as `Nothing Phone (25111Pro)` and connected over Qualcomm `9008` on `COM3`
- `Check Status` and `ReadBack` completed successfully using the staged `25111Pro_release_user_20260204_221542.ntpi` package
- the readback set included GPT, `misc`, `metadata`, `xbl_*`, `xbl_config_*`, `boot_*`, `vendor_boot_*`, `dtbo_*`, `vbmeta*`, and `init_boot_b`
- after `Task Complete`, the phone disconnected from EDL and later reappeared normally over `adb`, so the read-only round-trip was reversible on a known-good unit

Important correction to the earlier pink-unit reasoning:

- the same `NothingFlashTool` readback view exposes zero-filled `slot b` images for the healthy silver unit's `boot_b`, `init_boot_b`, `vendor_boot_b`, `dtbo_b`, `vbmeta_b`, `xbl_b`, and `xbl_config_b`
- that means zero-filled `*_b` readbacks from this tool are not, by themselves, evidence that the bricked pink unit's inactive slot is corrupted

Remaining gap from the silver validation:

- `init_boot_a` was not captured in the first silver-unit read-only pass and can be collected later with one small read-only rerun if a fully symmetric comparison set is needed

See [LLP 0109](./0109-nothing-phone-4a-pro-windows-read-only-validation.research.md) for the artifact paths and the full interpretation.

## Phase 3: Capture pre-write snapshots and approve the flash plan

Once the programmer works read-only, use that moment to preserve evidence and reduce the blast radius of the first repair.

Required captures before any repair write:

- current GPT and partition-table metadata
- dumps of the boot-chain partitions likely to be touched, where readable, such as `boot_*`, `init_boot_*`, `vendor_boot_*`, `dtbo_*`, `vbmeta*`, and boot-control metadata such as `misc` / `metadata`
- the exact rescue manifest, or equivalent operator-readable write plan, and any rawprogram / patch files used by the service package
- backups of any device-unique partitions that the vendor workflow insists on touching

Required approvals before any repair write:

1. The target slot or slots are known from on-device evidence, not just from memory.
2. The restore unit is one coherent signed AVB chain for the chosen slot, not an isolated `init_boot` write.
3. The replacement AVB chain forms one coherent stock set.
4. The rollback / anti-rollback story for that set is understood well enough to justify the write.
5. The manifest does not overwrite device-unique partitions casually, or there is an explicit backup-and-restore rationale if it must.
6. If the device is truly A/B-capable for this path, the repair strategy prefers restoring the inactive slot first and preserving the currently implicated slot as evidence unless the tooling or current boot metadata makes that impossible.
7. The boot-control plan explicitly states how the repaired slot will be selected for next boot, including any `set_active` or equivalent boot-control metadata update.

If these approvals cannot be satisfied for a surgical repair, escalate to the more coherent vendor-supported full restore path instead of bluffing through a partial flash.

**Done when:** the project has pre-write snapshots, an audited manifest, and an approved write plan.

## Phase 4: Perform the smallest plausible stock boot-chain restore

Only after Phases 2 and 3 succeed should the plan attempt writes.

Because the known destructive change was in `init_boot`, the first restore should be as surgical as the available tooling allows while still restoring a coherent AVB chain rather than a single partition.

Preferred first-write target:

- restore one coherent signed AVB chain to the inactive slot first when the device's A/B metadata and rescue tooling support that pattern:
  - `boot`
  - `init_boot`
  - `vendor_boot`
  - `dtbo`
  - relevant `vbmeta*`
  - any coupled boot-control metadata needed to boot that slot next

Fallback:

- if inactive-slot repair is not actually available or trustworthy through the rescue tooling, restore the minimal coherent AVB chain that the vendor-supported path can safely apply

Why this order:

- it directly addresses the known corruption site
- it uses the device's A/B layout the way it was meant to be used for recovery
- it maximizes the chance of regaining fastboot or Android without immediately turning the job into a full device reprovision
- it keeps the evidence tied to the actual failure mode

Important caution:

If the rescue tooling is packaged as a full-service flash workflow and does not safely support narrow partition writes, use the vendor-supported flow rather than improvising a half-understood custom subset. "Minimal" means minimal **within the constraints of the tool that actually works**. It does not mean "mix unrelated images and hope AVB accepts them."

Important implementation detail:

- writing the repaired chain is not enough by itself; the plan must also switch the device to boot the repaired slot on the next attempt using the appropriate boot-control metadata path

Success criteria, in order:

1. The phone exits pure `9008`-only behavior.
2. The repaired slot is marked for next boot by `set_active` or the tool's equivalent boot-control update.
3. Bootloader fastboot becomes reachable again.
4. Stock Android boots, or at least ordinary recovery / fastbootd becomes available.

**Done when:** the phone is back in a non-EDL recovery surface, ideally bootloader fastboot or stock Android.

## Phase 5: Escalate to full stock restore only if needed

If the boot-chain repair is insufficient, escalate deliberately.

Escalation triggers:

- the validated programmer can write, but surgical boot-chain restoration does not restore bootloader / Android
- partition metadata indicates broader corruption than the modified `init_boot`
- AVB / rollback / anti-rollback compatibility for a narrow repair remains uncertain or unfavorable
- inactive-slot repair is not actually supported cleanly by the rescue tooling
- the vendor rescue package is only trustworthy when used as a complete stock flash set

Escalated goal:

- return the device to a fully stock serviceable state, accepting that this may wipe user data

Even here, the manifest review from Phase 3 still applies: preserve or skip device-unique partitions when the tooling allows, and know explicitly when the vendor flow does not offer that choice.

At this stage, the right question is no longer "how little can we touch?" It is "what is the most reliable documented path back to a known-good phone?"

**Done when:** the device is back on an ordinary stock recovery path, even if userdata had to be sacrificed.

## Phase 6: Post-recovery hardening

Once the phone is unbricked, the repo should treat the incident as a supportability lesson, not a one-off embarrassment.

Required follow-up:

1. Re-capture stock state and archive the exact restore package that worked.
2. Write down the tested EDL recovery recipe in a normal operator-facing guide.
3. Record the actual incident and unbrick outcome in a dedicated `Issue`-type LLP, then link to it from LLP 0122 rather than continuing to overload the research document.
4. Archive the pre-write snapshots and manifest audit alongside the successful recovery logs.
5. Move persistent flash scripts behind an explicit safety mechanism:
   - place them under a clearly named `dangerous` or `expert` path
   - require a typed confirmation or `--i-understand-edl-risk` style flag
   - require the operator to pass a tested rescue-manifest path or equivalent proof that the recovery package exists locally
6. Do not resume persistent early-userspace experiments until the recovery path has been exercised successfully a second time, either through a controlled re-test on equivalent hardware or through another real recovery event.

This is directly aligned with LLP 0103's argument that a phone is not real until it can fail safely and recover predictably.

## Success ladder

The project should distinguish these outcomes clearly:

1. **Visible in EDL.** Better than a dead board, but not a recovery success.
2. **Accepted programmer.** Meaningful progress, still not a recovery success.
3. **Read-only EDL inspection works.** Confidence that the right rescue path exists.
4. **A coherent AVB chain is written and the intended slot is marked active.** First controlled repair milestone.
5. **Fastboot / recovery returns.** First real unbrick milestone.
6. **Stock Android boots.** Operational recovery.
7. **Recovery is exercised a second time on equivalent hardware or a controlled re-test.** Supportability-grade repeatability.

The plan is not complete at step 5. LLP 0103-style supportability needs step 7.

## Immediate checklist

If working this problem right now, the next burst of effort should be:

1. Freeze all current identifiers, logs, and last-known-good artifact paths in one note.
2. Open the asset-search channels in parallel: vendor, service-tool, community, local-archive matching, and tool dry-run setup.
3. Confirm whether the archived stock bundle exactly matches the bricked device's last known build and whether its rollback generation is usable.
4. Test programmer acceptance in read-only mode first.
5. Read GPT, slot state, rollback-relevant metadata, and the rescue manifest or equivalent write plan before allowing writes.
6. Capture pre-write snapshots of the current AVB chain, boot-control metadata, and any device-unique partitions the workflow wants to touch.
7. If the images and manifest are coherent, prefer restoring the inactive slot's AVB chain first and explicitly set that slot active for next boot.
8. Escalate to a full stock service flash only if the surgical repair does not revive fastboot or Android, or if AVB / rollback / anti-rollback compatibility makes the narrow repair untrustworthy.
9. After recovery, document the exact rescue path and do not call it supportable until it has been exercised a second time.

This ordering matters. The current bottleneck is not cleverness. It is asset correctness.

## Out-of-scope hard-rescue branch

If no accepted programmer path can be obtained for this PK-hash family, the remaining branches are no longer ordinary software recovery:

- OEM service escalation or RMA
- board-level ISP / JTAG / chip-off style recovery
- writing off the device as unrecoverable with currently available assets

Those branches may be real, but they are outside the scope of this LLP. Reaching them should end the normal EDL unbrick attempt rather than keeping Phase 1 open indefinitely.

## Deliverables

If this plan succeeds, the repo should end up with:

- this LLP
- a short operator-facing unbrick guide (Windows host: [docs/nothing-phone-4a-pro-windows-unbrick.md](../docs/nothing-phone-4a-pro-windows-unbrick.md))
- a recorded manifest of the exact rescue package and stock bundle used
- a pre-write snapshot bundle and reviewed partition allowlist / denylist
- archived logs from the successful programmer handshake and restore
- a dedicated `Issue`-type LLP describing the incident and real recovery outcome
- a concrete safety gate around persistent `init_boot` flashing

## Open Questions

1. Can we confirm from the current host, right now, that the device is still exposing Qualcomm `05c6:9008` and nothing else?
2. Which exact Nothing service package or firehose bundle matches `FroggerPro` / `A069P` for HWID `002d80e101cf0000`?
3. Does the local archive contain the exact stock build for the bricked phone, or only the known `FroggerPro_B4.1-260323-1635` bundle and nearby builds?
4. Can we read enough slot / `misc` / boot-control state through the accepted programmer to know which slot actually needs repair?
5. Can we confirm that the candidate AVB chain's rollback generation is compatible with the device's current accepted/fused rollback state?
6. Is an inactive-slot AVB-chain restore supported cleanly by the rescue tooling, or is the trustworthy path a full stock service flash?
7. Which partitions in the vendor manifest are device-unique enough that they should be preserved or explicitly skipped?
8. If OEM-signed rescue assets never materialize from public channels, is the right next move vendor escalation, board-level recovery, or writing off this unit and continuing with LLP 0105's bounded parallel path?
9. Once the phone is back, what policy change should make future `init_boot` experiments safe: a tested EDL package on disk, a different probe design, or both?
