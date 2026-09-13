# counter_area_floor: `e` measures 6px² at 17px under fractional glyph positioning

**Opened:** 2026-09-12
**Closed:** 2026-09-13
**Status:** Resolved in Exciting v14
**Area:** Typography / build gates / CPU text renderer
**Refs:** LLP 0164 Part 4, LLP 0006 § Interim CPU text shaping, LLP 0092 § Quiet UI comparison,
`issues/20260812-counter-area-floor-gate-not-enforcing.md`

## What happened

Running the Exciting gate suite for v13 reported:

```
FAIL counter_area_floor: minimum_counter_area=8px²; o:dark=18px²; e:dark=6px²; below floor=e
```

The `e` outline is byte-identical to v12 (checked by `legibility_selftest.py`,
which pins every non-v13 outline against `Exciting-Regular-v12.ttf`). Running
the same gate on the untouched v12 binary today gives the same 6px², while the
committed `gates-full-v12.json` recorded 9px² (and `o` 22px², now 18px²).

Between the v12 gate run (94fab63) and now, the shipping renderer changed:
5c5ff7f moved text to shaped fractional device positions applied to the
outline before scan conversion, replacing integer-positioned glyph masks. At
17px the `e`'s eye is ~1.4px tall; whether it measures 6 or 9 background
pixels above the half-coverage cutoff depends on the sub-pixel phase the
glyph lands on. The gate's 8px² floor was calibrated on the old integer
placement ("e's eye, the tightest healthy counter, measures 9px²").

## Why it matters

This is real behavior, not a measurement bug: in the app, a 17px `e` will land
on arbitrary phases, so its eye will sometimes be 6px². The gate is now telling
the truth about the worst phase. But it is not a v13 regression, and v13's
changes (two-story `a`, marks, footed `1`, `Q`, kerning, tracking) do not
touch the `e`.

## Proposed resolution (owner call)

1. Make the gate phase-aware: render each gated glyph at several sub-pixel
   x offsets (e.g. 0, 0.25, 0.5, 0.75) and report the minimum, so the floor
   is calibrated against the same placement the app uses. Re-derive the floor
   from that.
2. Then decide whether the `e`'s eye needs opening (the bar is owner-tuned at
   0.70 scale, v8/v9/v11) or whether 6px² at the worst phase is acceptable for
   a face whose floor is 17px and whose use sites are mostly larger.

Until then `gates-full-v13.json` (and any re-run of the v12 gates) shows this
FAIL. The a's new bowl is not gated by this check; measured directly it is
12px² at 17px at integer placement.

## Resolution — 2026-09-13

The owner authorized opening e and testing fractional positioning. The gate
now samples all 16 Cartesian quarter-pixel x/y origins at 17px and reports
every measurement plus the minimum. The 8px² threshold is unchanged; light
polarity remains separately reported and advisory. Stale harness binaries
are rejected through an explicit origin-offset capability check.

V14 enlarges e's inner radii while retaining the 0.70-scale bar and flat
lower lip. The four accents and the e halves of æ/œ inherit the change.
The minimum sampled eye is **8px² in both polarities**, versus **6px²**
for the preserved v13 negative control. A denser 64-position probe also
measures a minimum of 8px². The unchanged o minimum is 18px².

Evidence: `fonts/exciting/handoff/gates-full-v14.json`,
`optical-comparison-v14.png`, and `optical-specimen-v14.png`;
`scripts/fonts/exciting/phase_selftest.py` and `optical_selftest.py` cover
the regression. Design rationale: LLP 0164#counter-opening-and-curve-finish.
