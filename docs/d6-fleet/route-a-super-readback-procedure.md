# Route A: reading `super` and `init_boot_a` off N-SILVER

**Status:** ready to execute; blocked only on physical access to the Windows
bench.
**Authority:** Route A authorized by Charlie 2026-08-04
(`issues/20260731-device-sourced-2601281407-acquisition-probe.md`). Gate A-0
signed 2026-08-04T14:37:47Z, `determination: affirmative`.

## Why this matters

`super` is the **only hard blocker** among the six item-12 preconditions.
Without it, `vendor_dlkm` and `system_dlkm` are absent, so `msm_drm.ko` and the
whole display closure cannot be audited. The compiler rejects that state three
independent ways: it cannot hash absent bytes, it cannot accept an `absent`
declaration for a partition that demonstrably exists, and `modules.load` and
`modules.dep` references into those roots will not resolve. **No display
manifest compiles today.** Everything else on the list is unbuilt rather than
blocked.

## What is already settled

**Partition geometry**, parsed 2026-08-04 from the GPT dumps already on disk
at `roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-silver-20260414/`
(`ReadBack_COM3_-0x7085ea1d_PrimaryGPT_gpt_main{0,4}.bin`), 4096-byte sectors:

| Partition | LUN | First LBA | Last LBA | Sectors | Size |
|---|---:|---:|---:|---:|---:|
| `super` | 0 | 8712 | 2368007 | 2359296 | 9216 MiB |
| `init_boot_a` | 4 | 349862 | 351909 | 2048 | 8 MiB |

This is what a `rawprogram` readback entry needs. The earlier "opaque manifest"
framing assumed we needed the vendor's manifest; we needed geometry, and it was
already on disk.

**Target unit:** N-SILVER `00339362A000940`, build `2601281407`, slot `_a`.
Read-only. **N-CLEAR is not touched.**

**Prior proof this path works:** the 2026-04-14 session on this exact unit
produced 36 partition images over the same Firehose route (LLP 0109). It
omitted `init_boot_a` and `super` only because the operator's interactive GUI
selection did not include them — an operator omission, not a tooling limit.

## Open question to resolve at the bench

**Where is `NothingFlashTool.exe`?** As of 2026-08-05 it is *not* on
`NucBox EVO-X2` (the Windows host reachable over SSH as user
`charlie cheever`): no `NothingFlashTool.exe` anywhere on `C:\`, and no
`C:\Users\cchee\projects\expose`. Every run doc references user `cchee` on a
different machine. Identify which physical box that is before moving the phone.

The tool set is `NothingFlashTool.exe`, `flash.dll`, `imageChecker.dll`, and
`25111Pro_release_user_20260204_221542.ntpi`, UI version
`Nothing For Flash v2.19.0.0` (LLP 0109:51-66).

## Procedure

1. **Move N-SILVER to the Windows bench.** It is currently on the Minisforum
   (`100.126.225.7`).
2. **Capture pre-state over adb** — model, device, fingerprint, slot — as LLP
   0109 did. Expect `2601281407` and `_a`.
3. **`adb reboot edl`**, and confirm Windows enumerates the phone on the
   Qualcomm 9008 path.
4. **Run `Check Status`**, then **`ReadBack` only**. No `Flash`, no partition
   write, no change-board/battery workflow.
5. **Select `super` (LUN0) and `init_boot_a` (LUN4)** using the geometry
   above. If the GUI cannot select them, that is the moment to try a
   hand-authored `rawprogram` XML — the geometry is known, so this is
   authoring, not reverse engineering.
6. **Confirm the phone leaves EDL** and returns to normal adb.
7. **Preserve the log directory under a dated name.** The tool reuses a
   rolling log filename, which is how the Pink and Silver evidence nearly
   overwrote each other in April (LLP 0109:95).

## Two unknowns that can only be answered at the bench

- Whether `NothingFlashTool` accepts a hand-authored manifest.
- If not, whether the signed Firehose loader inside the `.ntpi` can drive a
  direct readback. Public `edl` tooling previously failed with Sahara `0x29`
  because its loader was unsigned; the signed one is in the package, so that
  route is not closed.

## Afterwards

`super` is 9 GiB — plan storage and transfer time. Once captured,
`vendor_dlkm` and `system_dlkm` can be extracted and the necessity audit can
compile for the first time.

Note the owner's determination covers **build-identical, device-independent**
bytes only. Unit-specific values — vbmeta device state, slot, GPT layout,
serial pinning — must still come from N-CLEAR itself, and any evidence must
state plainly that the build-identical bytes came from N-SILVER.
