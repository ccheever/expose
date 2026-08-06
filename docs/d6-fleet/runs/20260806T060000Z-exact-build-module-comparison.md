# The wrong-build module substitution did not affect the display path

**Date:** 2026-08-06
**Source:** N-SILVER `super` readback (2026-08-06), build `2601281407`
**Compared against:** `FroggerPro_B4.1-260323-1635` vendor modules — build
`2603231635` — the set every RM69260 probe image has loaded.

## Why this comparison exists

Every stage0 display probe, including the runs that lit the panel and put
Exact on it, was built with vendor modules from `2603231635` while the phone
runs `2601281407`. That mismatch is the wrong-build substitution item 12's
necessity audit exists to eliminate, and it has been a standing asterisk on
every display result in this workstream.

Until tonight the exact-build modules did not exist outside the device. Now
they do.

## Result

Of the 58 modules present in both sets:

| | count |
|---|---:|
| byte-identical | **56** |
| different | **2** |

The two that differ are `hapticdrv.ko` and `nothing_restart_handler.ko`.
Neither is in the display path.

**Every display module is byte-identical across the two builds:**

| Module | Result |
|---|---|
| `msm_drm.ko` | identical — `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556` |
| `drm_display_helper.ko` | identical |
| `panel_event_notifier.ko` | identical |
| `msm_ext_display.ko` | identical |
| `nt_display_notifier.ko` | identical |

## What this means

The wrong-build concern was **real in principle and null in fact for the
display path**. `msm_drm.ko` did not change between `2601281407` and
`2603231635`, so every display experiment — the ~150 accepted-commit runs, the
120 Hz vblank measurement, the SGM rail discovery, the panel lighting, and both
Exact runs — was loading the correct display driver bytes all along.

This retroactively strengthens the display corpus rather than undermining it.
It also means the display findings do not need re-running against exact-build
modules; they already were, byte-for-byte.

It does **not** dissolve item 12. The necessity audit still requires the exact
roots, and now has them. What changes is the risk assessment: the substitution
that looked like a threat to the display conclusions was not one.

## Scope and limits

- The `2603231635` side is a **partial** extraction (177 modules from a
  `_peek_vendor` tree), not a complete `vendor_dlkm`. The exact-build side is
  the complete partition (316 modules). Only the 58-module overlap is
  comparable; 258 exact-build modules had no counterpart to compare against
  and 119 wrong-build entries are not in `vendor_dlkm`.
- This compares `vendor_dlkm` only. `system_dlkm` (96 modules) has no
  wrong-build counterpart in the retained archive, so no comparison was
  possible there.
- Identical bytes mean identical modules. They do not certify either build's
  modules as audited, licensed, or admissible — that is the audit's job, and
  it remains unrun.

## Artifacts

Both roots are extracted and hashed. The module bytes are proprietary firmware
and live under gitignored `roms-etc/silver-2601281407-dlkm/`; only manifests
are committed.

| Root | Modules | Container SHA-256 |
|---|---:|---|
| `vendor_dlkm` | 316 | `32e65a628507630a97558e952d5920bd2c174dea3c24ccb8874aa971dc01cdb4` |
| `system_dlkm` | 96 | see the system_dlkm manifest |
