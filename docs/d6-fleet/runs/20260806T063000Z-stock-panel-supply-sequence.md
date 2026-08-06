# The stock panel power sequence, from the exact-build device tree

**Date:** 2026-08-06
**Source:** `dtbo_a` entry 49 (the selected RM69260 overlay),
SHA-256 `4a88150ded1b102cba85b3eac5a55b4db6332e42fee4ecb0b96146bd4c913632`
— byte-identical between the 2026-04-14 and 2026-08-06 Silver readbacks.

## Why this was worth finding

Forcing the SGM rails open lights the panel, but forcing is a diagnostic, not
the stock sequence. "What does stock do, and when" was the outstanding
engineering question after the 2026-08-04 panel-lighting result.

`msm_drm.ko` does not hardcode panel supplies — it parses
`qcom,panel-supply-entries` with `qcom,supply-name` from the device tree. So
the answer is in the DT, and the exact-build DTBO has it.

## The sequence

Nine `qcom,panel-supply-entry@N` nodes across the panel variants in entry 49.
For the RM69260 family:

| Supply | Min–max | `enable_load` (µA) | pre-on (ms) | post-on (ms) | pre-off | post-off |
|---|---|---:|---:|---:|---:|---:|
| `vddio` | 1.80 V | 220,000 | 0 | 20 | 8 | 4 |
| `dvdd_en` | 1.80 V | 200,000 | 2 | 0 | 5 | 2 |
| `vci` | 3.00–3.544 V | 10,000 | 4 | 1 | 2 | 2 |
| `vdd` | 1.20–1.25 V | 200,000 | — | 0 | — | 2 |
| `avdd` | 4.60–6.00 V | 260,000 | — | — | — | — |

Ordering is by entry index with per-supply pre/post sleeps, so stock brings up
`vddio` first, then `dvdd_en` after 2 ms, then `vci` after a further 4 ms, and
waits 20 ms after `vddio` before proceeding.

## The actionable gap: we request no load

`expose_sgm_force_regulators.ko` currently runs with **`load_uA=0`** and
`set_voltage=0`, and enables all five rails back-to-back with no sequencing.

Stock requests substantial loads: **220,000 µA** on `vddio`, 200,000 on `vdd`
and `dvdd_en`, 260,000 on `avdd`. That matters because
`regulator_set_load()` is what moves a Qualcomm regulator from low-power to
high-power mode. A rail enabled with no load request can sit in LPM and supply
far less current than an AMOLED panel needs.

That the panel lit anyway suggests either the rails defaulted to an adequate
mode, or the panel drew what it needed regardless — but it is a plausible
explanation for any instability, and it is a concrete thing to fix rather than
a guess.

## Suggested next experiment

Extend the force helper to take per-rail load and delay parameters, and drive
the stock profile: enable in DT order, request the stock `enable_load` for
each, and honour the pre-on/post-on sleeps. Compare panel behaviour against
the current force-all-with-no-load run.

This does not require new artifacts — the helper already accepts `load_uA`,
and `set_voltage` exists but is unused.

## Still unresolved

Which SGM rail backs which named supply. The panel node references its
supplies by phandle; resolving those to `SGM_L1M`..`SGM_L7M` would give a
direct name-to-rail map and let the helper drive the stock profile exactly
rather than by inference from the observed enable order.

## Note on `msm_drm.ko`

The exact-build `msm_drm.ko` extracted tonight
(`b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`) is
byte-identical to the `2603231635` module every probe has loaded, so this
device-tree reading applies to the driver already in use.
