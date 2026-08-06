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

Two separable pieces now:

1. **The DSI rails are stock-managed already.** `vddio`, `dvdd_en` and `vci`
   are requested by the panel driver from PMIC LDOs and a GPIO regulator, so
   stage0 does not need to force them and the load figures above describe what
   the driver already does.
2. **The SGM emission rails are the ones nobody enables.** Finding what stock
   uses to turn them on is the real remaining question. Candidates to inspect:
   the display HAL (`libsdmdal`/`libsdedrm`, now available at the exact build
   inside `vendor`), an AMOLED-specific driver such as `qti_amoled_ecm.ko`, or
   a board-level init path.

The force helper's `load_uA` parameter remains worth exercising, since it is
currently 0 and `regulator_set_load()` is what moves a Qualcomm rail out of
low-power mode — but it is a robustness question, not the mechanism.

## Resolved, and it corrects the assumption above

The overlay's `__fixups__` and `__symbols__` resolve the supply targets, and
**none of the DSI panel supplies come from the SGM38120.**

```
L8B   -> qcom,dsi-display-primary:vddio-supply     (PMIC LDO)
L19B  -> qcom,dsi-display-primary:vci-supply       (PMIC LDO)
dvdd_en -> a qti-regulator-fixed GPIO regulator, enable-active-high,
           regulator-boot-on
```

The device-specific profile `dsi_panel_pwr_supply_amoled_froggerpro` has
exactly three entries, in this order:

| # | Supply | Voltage | enable_load | disable_load | pre-on | post-on | pre-off | post-off |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 0 | `vddio` | 1.80–1.98 V | 200,000 | 80 | 0 | 0 | 8 | 4 |
| 1 | `dvdd_en` | 1.80 V | 200,000 | 0 | 2 | 0 | 5 | 2 |
| 2 | `vci` | 3.00 V | 10,000 | 0 | 4 | 0 | 2 | 0 |

So the DSI panel driver manages only the **logic and interface** rails, and it
sources them from PMIC LDOs and a GPIO regulator.

### Why this matters, and why it fits the observations

An AMOLED additionally needs **emission** rails — the ELVDD/ELVSS-class
supplies that make pixels emit — and those are **not** in
`qcom,panel-supply-entries`. They come from the SGM38120 bias IC, which no
part of the DSI path enables.

That is a coherent account of the whole failure: stage0 brought up the DSI
interface correctly, so the controller programmed, the engines reported ON,
commits were accepted, and the timing generator ran at 120 Hz — while the
emission rails were never touched by anything in that path, so no light. It
also explains why forcing SGM directly lights the panel even though SGM
appears nowhere in the panel's supply list.

The open question is therefore **not** "which SGM rail is `vddio`" — none of
them is. It is: what in the stock stack enables the SGM rails, and when? That
is a display-HAL or board-level question, and the answer is not in
`qcom,panel-supply-entries`.

## Note on `msm_drm.ko`

The exact-build `msm_drm.ko` extracted tonight
(`b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`) is
byte-identical to the `2603231635` module every probe has loaded, so this
device-tree reading applies to the driver already in use.

## Lead: two candidate owners of the emission rails

`vendor_dlkm` contains two AMOLED-specific drivers worth following:

- **`qcom-amoled-regulator.ko`** — a PMIC AB/IBB driver
  (`amoled_ab_ibb_regulator_get_mode`, `qcom,amoled-regulator`). AB and IBB
  are the positive and negative AMOLED bias rails, i.e. the emission supplies
  by another name.
- **`qti_amoled_ecm.ko`** — AMOLED ECM with an explicit
  `Failed to re-enable ECM for display UNBLANK` path, so it participates in
  display blank/unblank.

Note the earlier bind diagnostic (`…sgm38120-binddiag…`) recorded a forced
bind of `qcom-amoled` returning `EINVAL`, which suggests it was tried and did
not attach in the stage0 environment.

So the emission path may be owned by the external SGM38120 bias IC, by the
PMIC AB/IBB regulators, or by both in different roles. Forcing SGM lights the
panel, which is evidence for SGM being sufficient — it is not yet evidence for
SGM being what stock uses.
