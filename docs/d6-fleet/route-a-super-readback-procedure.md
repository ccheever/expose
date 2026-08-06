# Route A: reading `super` and `init_boot_a` off N-SILVER

**Status:** ready to execute. Not blocked — the tool is identified, reachable,
and its vendor guide documents `super` as a readback checkbox. Needs only the
phone physically at the bench.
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

## The bench machine, and the tool

**Machine:** `DESKTOP-L4B2E3H` at `100.85.26.90`, SSH user `cchee`
(reachable; Windows shell, so use `powershell -NoProfile -c`).

**Tool set**, at
`C:\Users\cchee\projects\expose\roms-etc\NothingPhoneUnbrickFiles\`:

| File | Bytes |
|---|---:|
| `NothingFlashTool.exe` | 28,429,824 |
| `flash.dll` | 1,499,648 |
| `imageChecker.dll` | 496,640 |
| `25111Pro_release_user_20260204_221542.ntpi` | 7,910,777,584 |
| `Nothing Flash Tool guide v1.5.pdf` | 5,795,375 |

## The manifest problem does not exist

This ticket previously recorded route A as blocked on reverse-engineering an
opaque manifest surface. **That was wrong.** The vendor's own guide documents a
`Readback` mode with an explicit partition checkbox list, and **`super` is in
it** — visible in the guide's own screenshot alongside `frp`,
`vbmeta_system_a`, `metadata`, `userdata`, and `PrimaryGPT`. The dialog also
offers `Select All`, `UnSelect All`, `Slot A`, and `Slot B` shortcuts, so
`init_boot_a` is reachable via **Slot A**.

The April 2026 session omitted `super` and `init_boot_a` because the operator
did not tick those boxes. Nothing about the tool prevented it.

## Procedure (from the vendor guide, "Readback specific Partitions")

1. Place `NothingFlashTool.exe` in the images-package folder, or the same
   folder as the `.ntpi`, and run it.
2. **`Partitions` > `Choose Partitions to ReadBack`** (or `Action` >
   `Readback`).
3. **Verify the dialog title reads "Choose Partition to ReadBack".**
4. Tick **`super`**, and use the **`Slot A`** shortcut to include
   **`init_boot_a`**. Confirm with 確定.
5. Verify **`Current Mode: ReadBack`** on the main window.
6. Connect USB, put the phone in EDL, and wait for `Status: Connected`.
7. **`Start`**, wait for `Task Complete`.
8. **`Directory` > `Open Readback Files Directory`** to collect the images.
9. Preserve the log directory under a dated name before the next run — the
   tool reuses a rolling log filename, which nearly destroyed the April
   evidence (LLP 0109:95).

### ⚠ The one real hazard

The guide itself warns, in red: **"Please double-check if it shows the
'Readback' option."** Its changelog shows this hint was added in v1.4
specifically because people got it wrong. `Flash` and `Readback` share the same
partition-selection UI and the same `Start` button — and the mode is shown only
in small text as `Current Mode`.

**Selecting `super` in Flash mode and pressing Start would overwrite it.**
Confirm `Current Mode: ReadBack` before touching `Start`, every time.

## Fallbacks, now unlikely to be needed

If the GUI list somehow omits a partition on this build, the geometry above
supports a hand-authored `rawprogram` entry, and the signed Firehose loader
inside the `.ntpi` remains available. Public `edl` tooling previously failed
with Sahara `0x29` on an unsigned loader; the signed one is in the package.

## Afterwards

`super` is 9 GiB — plan storage and transfer time. Once captured,
`vendor_dlkm` and `system_dlkm` can be extracted and the necessity audit can
compile for the first time.

Note the owner's determination covers **build-identical, device-independent**
bytes only. Unit-specific values — vbmeta device state, slot, GPT layout,
serial pinning — must still come from N-CLEAR itself, and any evidence must
state plainly that the build-identical bytes came from N-SILVER.
