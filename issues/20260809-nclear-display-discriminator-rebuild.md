# N-CLEAR SGM-force display discriminator — rebuild to a machine-decidable standard

**Opened:** 2026-08-09
**Systems:** Display, Stage0, Device Support, Operations
**Related:** LLP 0162 §3 (Q6 discriminator),
`docs/nothing-phone-4a-pro-display-path-decision.md`, LLP 0157 open question 8

## Why

The first attended N-CLEAR run of the old `060c` SGM-force image
(`~/n-clear-sgm-force-060c-repeat/runs/20260809T003048Z`) was **inconclusive**:
zero ACM/kmsg evidence captured, the payload held its pattern for only ~8 s
(`sleep 8`), and the runner's reboot hit a USB "Protocol error" and left the
phone in fastboot (manually recovered, healthy). Neither software proof nor a
trustworthy human negative — unusable either way.

Root causes:

1. **Wrong stage0 for ACM evidence.** The `060c` image is a 2026-04-29
   D3-lineage build for the **macOS HID wrapper**; its markers are HID, and its
   stage0 does not bring up the ACM console. The acm-163 stage0 lineage
   (images 185/187) is the one whose payload events reach ACM — that is how the
   s1b runs captured `sgm_force ... result=all_open requested=5`, DRM commit,
   and per-sample state over ACM.
2. **No held window.** `060c` samples at s0/s8 and exits (~13 s total) — not a
   fair human-observation window.
3. **Runner gaps.** No ACM capture; a slot check that demanded `_a` while the
   Nothing bootloader prints `current-slot: a`; and unhardened recovery that
   could strand the phone and leak lock-holding processes on USB flakiness.

## Rebuild (this issue's deliverables)

- **Runner** `scripts/run-n-clear-sgm-force-060c-attended.sh` — rebuilt:
  slot check normalizes `a`==`_a` (LLP 0113); ACM capture writes acm.log with
  the flock fd closed in the child and a bounded give-up (no spin on
  Permission-denied/Protocol-error); ACM-independent bounded fastboot recovery
  in cleanup (never strands, never leaks the lock); a machine verdict printed
  from acm.log. Lint-clean. The image SHA is a `@PIN_...@` placeholder until
  the base image is ratified and staged (fails closed).
- **Payload** `src/phase0/nothing-builtin-init/payload/expose-nclear-sgm-display-hold-target.rc`
  — new, acm-163 lineage, write-free (no partition/metadata write): forces the
  five SGM rails, commits RM69260 on connector 62 / CRTC 164 / plane 86, then
  **holds ~120 s** sampling emission every 10 s with `display_hold_countdown`
  markers. Parses clean against the stage0 registry.

## Markers the run will produce (so it is decidable even if the owner blinks)

- `EXPOSE payload event=payload_sgm_force_module_result ... result=all_open requested=5`
  (all five rails forced) — the SGM precondition, machine-confirmed.
- `drm-core-state` / `drm-target-smoke` commit acceptance for the RM69260
  target (fb latched, DSI-1 enabled) — the panel commit, machine-confirmed.
- Per-10 s: `log ... display_hold_countdown remaining=N`, plus `num_bl_frames`,
  `panel0-backlight/brightness`, RM `state_info`, and `sde_cesta_0/status`
  samples across the whole 120 s hold — the emission time-series.
- The runner's verdict block: `sgm_force=all_five_rails_open`, the countdown
  span, and the unique emission values seen.

Interpretation: `num_bl_frames` is explicitly **not** the gate (it read 0 while
N-SILVER's panel was lit). A non-zero `backlight/brightness` transition, a live
RM `state_info`, or the owner seeing the held non-black pattern is a positive;
a fully dark 120 s hold with the commit accepted is a decidable negative.

## Open decision (needs coordinator ratification before build/stage)

The rebuild moves the discriminator from the old `060c` HID artifact to a new
**acm-163-derived N-CLEAR display image** carrying the payload above (acm-163
base + `expose_sgm_force_regulators.ko` + `drm-probe` + the RM69260 commit).
This is the only lineage that gives ACM evidence + a held window, and N-CLEAR
runs the same build (`2601281407`) and hardware (RM69260 + SGM38120) as the
Silver images. Because it is a new image construction that cannot be
phone-tested before the attended window, the base-image approach should be
ratified before the build is invested and staged. Once ratified: build
write-free on the acm-163 construction, pin the image SHA into the runner,
stage on the bench, and it is ready for a fresh attended window.

## Status

Runner + payload done and validated as far as possible without a phone.
Image build pending base-image ratification (above).
