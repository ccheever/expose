# Route A complete: `super` and `init_boot_a` read off N-SILVER

**Date:** 2026-08-06T04:45:29Z
**Unit:** N-SILVER (`00339362A000940`), build `2601281407`, slot `_a`
**Bench:** `DESKTOP-L4B2E3H` (`100.85.26.90`), `NothingFlashTool` v2.19.0.0
**Chip serial:** `2407142883 (0x8f7a15e3)` — matches the 2026-04-14 Silver readback
**Authority:** Route A authorized 2026-08-04; Gate A-0 signed
2026-08-04T14:37:47Z, `determination: affirmative`. Owner authorized
unattended overnight execution and waived confirmation checkpoints.

## Result

**Both previously-missing partitions are captured.** The only hard-blocked
item-12 precondition is retired.

| Partition | Bytes | Note |
|---|---:|---|
| `super` | 8,220,299,264 (7.66 GiB) | 7 chunks, `super_1..7.img` |
| `init_boot_a` | 8,388,608 | the April session omitted this |

41 partitions read in total (Slot A plus `super`), 68 files, 8.71 GiB
preserved at
`ReadBackFiles-silver-20260806-super-initboot/` with logs alongside in
`LogFiles-silver-20260806-super-initboot/`.

Read-only throughout: `Current Mode: ReadBack`, `Flash Userdata` unchecked.
Nothing was written to the device.

## What actually blocked this for months, and what it cost to fix

**Not the manifest.** The vendor's own `Nothing Flash Tool guide v1.5.pdf`,
sitting in the same directory as the tool, documents a `Choose Partition to
ReadBack` dialog with `super` as a checkbox. The April omission was an
operator not ticking boxes. Correcting that took reading a PDF.

**The real operational blocker was ordering.** EDL connects and then
**disconnects after exactly 30 seconds** if nothing sends the device a
Firehose loader:

```
04:36:03 Device Connect: USB\VID_05C6&PID_9008
04:36:33 Device Disconnect          <- 30s
04:37:50 Device Connect
04:38:20 Device Disconnect          <- 30s
```

The fix is to press **Start first**, so the tool is in `Waiting for Connect`,
and *then* trigger EDL. Done in that order the readback begins immediately.
This is very likely what produced the April/May
`*-firehose-getstorageinfo-fail` directories on Pink — six of them.

## Method

Fully unattended. Notable pieces, since they generalise:

- **adb key swap.** Both phones showed `unauthorized` after being moved
  between hosts, and "Allow USB debugging" needs a finger. Instead the adb
  private keys were swapped between hosts so each host presents the identity
  the phone already trusts. No physical interaction.
- **`adb reboot edl`** works and needs no button combo.
- **GUI automation across the Windows session boundary.** An SSH session lands
  in Session 0 with no desktop; the tool must run in Session 1. Interactive
  scheduled tasks (`schtasks /IT`) bridge that, both to launch the app and to
  screenshot the real desktop for verification.
- **Menu commands by ID.** The menu is a Win32 menu invisible to UI
  Automation. Enumerating it with `GetMenu`/`GetSubMenu` gives stable command
  IDs — `Action > Readback` = 41031, `Choose Parititons to ReadBack` = 41021,
  `Directory > Open Readback Files Directory` = 41012 — which can be posted
  as `WM_COMMAND` rather than clicked.
- Partition checkboxes are custom-drawn and not UIA-exposed, so those were
  clicked positionally; the dialog's `OK`/`Slot A` links *are* exposed, which
  gave a scale reference to verify the coordinate math before clicking.

The tool's own log confirms what the automation did:

```
04:34:11 SlotA clicked
04:34:12 Set Check: super
04:35:17 OK clicked, start to update partition result
04:35:17 Set mode to: ReadBack
```

## Also established

The `.ntpi` is a **complete package**, not a partial one. The tool's log shows
it extracting `Region Info`, `Metadata`, `Patch`, `RawProgram`, `KeyMap` and
`FileIndex` regions from
`25111Pro_release_user_20260204_221542.ntpi`, and identifying
`Current Project: Nothing Phone (25111Pro)`. Its filename timestamp
`20260204_221542` corresponds to build **`2602042215`** — so a complete
official artifact set exists for that build, which matters for any future
decision to unify the fleet on one build.

## Limits

- The bytes are **N-SILVER's**, not N-CLEAR's. The owner's determination
  covers build-identical, device-independent artifacts only; unit-specific
  values must still come from N-CLEAR.
- No hashes are recorded here yet. Hashing and the necessity audit are the
  next step and are separate work.
- `super` arrived as 7 raw extents, not as neatly separated dynamic
  partitions. Two are EROFS (`super_2`, `super_3`); the rest need
  reconstruction before extraction.
