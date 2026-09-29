# counter_area_floor: misleading threshold reporting, and an uncalibrated floor

**Opened:** 2026-08-12
**Area:** Typography / build gates
**Refs:** LLP 0164 Part 4, LLP 0160 § Hard gates, LLP 0165 Part 5

> **Corrected 2026-08-12, before any work started.** This ticket originally
> claimed the gate reports PASS without enforcing its threshold. **That was
> wrong** — the enforcement is wired correctly. The misdiagnosis came from
> reading the gate's own JSON output, which is the actual defect. The corrected
> findings are below; the original claim is preserved in git history.

## What is actually true

`counter_area_gate()` in `scripts/fonts/exciting/gates.py:405-410` enforces
correctly:

```python
failed = [g for g in glyphs
          if measurements[g]["dark"]["largest_enclosed_counter_pixels"] < COUNTER_MINIMUM_PIXELS]
status = "PASS" if not failed else "FAIL"
```

`COUNTER_MINIMUM_PIXELS = 6`, measured at `COUNTER_SIZE_PX = 17.0`. Exciting's
`full-v1` build measures `o/dark = 17` and `e/dark = 6`, so it passes. The
`status` field is correctly derived. No enforcement bug exists.

## Defect 1 — the `threshold` field means something else entirely

`_background_components()` (`gates.py:349-355`) returns:

```json
{"largest_enclosed_counter_pixels": 6, "threshold": ">=200", ...}
```

`threshold` here is `COUNTER_DARK_THRESHOLD = 200` — the **luminance cutoff**
(0–255) that decides which pixels count as background-like during the flood
fill. It is not an area floor and has no relationship to the area measurement
printed beside it.

Read as a record, it says `largest=6, threshold=>=200`, which any reader parses
as a gate violated by a factor of thirty. **This misled a careful reader into
filing a false critical-bug report against the gate that guards Exciting's
central design risk.** A reporting defect that causes a reader to disbelieve a
working safety check is worth fixing on its own terms.

**Fix:** rename to `background_luminance_cutoff`, and give every numeric field
an explicit unit in its name (`..._px2` for areas, `..._px` for lengths).
Nothing in the same dict should be called `threshold` unless it is the floor
the gate actually enforces.

## Defect 2 — the floor is uncalibrated, and `e` sits exactly on it

`e/dark` measures **6** against a floor of **6**. It passes by zero margin: one
pixel of additional ink at 17px flips the build to FAIL.

That may be correct, or the floor may be arbitrary. Nothing records how `6` was
chosen, and a floor that a real shipping glyph exactly touches is either
fortunate or meaningless. This matters because Exciting froze
`stroke_width = 0.17` with a recorded fallback to `0.155` conditional on 17px
counters failing this gate (`fonts/exciting/decisions.md`) — a condition
currently one pixel away from firing, on a floor with no recorded basis.

**Fix:** calibrate on evidence. Measure a face known to read acceptably at 17px
and one deliberately clogged (the degraded tournament candidate is already
built and is a natural specimen), and set the floor where they separate.
Record the basis in a comment and in `decisions.md`.

## Defect 3 — no self-test proves the gate can fail

There is no test feeding `counter_area_gate` a known-clogged input and
asserting FAIL. Every gate that guards a design risk should demonstrate it can
fire; otherwise a future refactor can silently neuter it and every build will
look clean.

**Fix:** add to `scripts/fonts/exciting/selftest.py` a case that renders a
deliberately clogged glyph and asserts `status == "FAIL"` and that the glyph
appears in `failed_gates`.

## Defect 4 — audit the sibling gates for the same reporting confusion

`counter_area_floor` is not necessarily alone in emitting a field whose name
implies a comparison it does not participate in. Audit every gate's record for
fields named `threshold`, `limit`, `minimum`, or `maximum` that are not the
value the gate compares against, and for numeric fields without units.

## Blast radius

`scripts/fonts/exciting/gates.py`, `scripts/fonts/exciting/selftest.py`.
LLP 0165 Part 5 plans to promote the face-agnostic gate machinery to
`scripts/fonts/lib/` for Exposure Serif, whose critical gate (thin-stroke
survival at 14px) is the same shape: a measured value against a floor at a
render size. Fix the reporting and calibration conventions before that
promotion so the serif inherits clear records rather than this one's ambiguity.

## Verification — 2026-08-12, independently run

Implementation by Codex `gpt-5.6-sol` xhigh. Verified by re-running the gates
myself rather than accepting the report.

| Defect | State | Evidence |
|---|---|---|
| 1 — misleading `threshold` | **Fixed** | Field is now `background_luminance_cutoff`; areas carry `_px2`, lengths `font-units`. Confirmed in a fresh run |
| 4 — sibling audit | **Fixed** | Units now explicit in `contour_integrity` (`x_range_font_units`, `sanity_bounds_font_units`) and `stem_consistency` (`font-units`) |
| 3 — self-test can fail | **Fixed, behaviourally verified** | I ran the gate directly against the degraded candidate: `FAIL counter_area_floor: minimum_counter_area=6px²; o:dark=4px² light-advisory=0px²; below floor=o`. Frozen build: `PASS ... o:dark=17px² e:dark=6px²`. The gate demonstrably fires |
| 2 — calibration | **Weakly closed** | See below |

### Defect 2 is documented, not solved

`COUNTER_MINIMUM_PIXELS` remains **6**, now with an evidence comment: Inter Black
(readable anchor) retains 7px² in its enclosed `o`; the degraded candidate
retains 4px²; midpoint 5.5 → integer floor 6.

**That is a 3px² separation between two specimens, one of which is a different
typeface serving as a proxy for "acceptable".** It is a real improvement over an
undocumented constant, but it is not a well-calibrated floor, and it should not
be described as one. `e` still measures exactly 6 against a floor of exactly 6 —
zero margin, confirmed in my own run.

Leaving this ticket **open** on defect 2 alone. Better calibration needs more
specimens across a range of weights, not a midpoint between two.

> **Update 2026-08-12 (Exciting round-5 session):** the text blend space
> changed from linear-light to sRGB (perceptual) in
> `product/backend-headless` — see `fonts/exciting/decisions.md`. This
> rescaled every luminance-based measurement: the flood-fill cutoffs moved
> from 200/55 (calibrated on the old blend) to 128/127 (the half-coverage
> boundary under the new one), and the same fixtures now measure healthy
> `o` = 12px², clogged `o` = 6px², `e` = 9px². `COUNTER_MINIMUM_PIXELS`
> moved 6 → 8, sitting between the specimens with margin on both sides —
> `e` now passes with 1px² of headroom instead of zero. Methodologically
> this is still a two-specimen midpoint; defect 2 stays open, but the
> zero-margin condition this ticket flagged is resolved.

## Newly found, filed separately

- **`issues/20260812-exciting-0155-fallback-does-not-build.md`** — the fallback
  `stroke_width = 0.155` recorded in `fonts/exciting/decisions.md` fails to build
  a full alphabet (`expand.ExpansionError` on glyph `c`). The gate-relevant
  `o`/`e` subset builds. Reported honestly by the Codex session as out of scope.

## Also observed, not yet filed

**`fontbakery` is handled inconsistently.** On the frozen build it reported
`SKIP` ("fontbakery crashed"); on the degraded build the same crash counted
toward `HARD GATES FAILED (counter_area_floor, fontbakery)`. A crashing gate
should resolve the same way in both runs. This is the same class of problem as
this ticket's original subject — a status that does not mean what it appears to
mean — and it is worth a look when the gate set is promoted to
`scripts/fonts/lib/` per LLP 0165 Part 1.

## Explicitly not a defect

- Enforcement wiring (`status`, `failed_gates`) — correct.
- The `light` polarity being measured but not enforced — deliberate, and the
  summary line labels it `light-advisory`.

## 2026-09-29 note (Exciting v16)

Defect 1 was fixed in the v14/v15 gate rewrite (`*_luminance_cutoff`,
`*_area_px2` fields). For Defect 2, v16 settles what the floor measures rather
than re-deriving its number: the 17px floor is 17 logical pixels, and the
gate (still rendering 17 device pixels, the 1x worst case) now admits with
the product's vertical fitting on (`gates.py --counter-fit vertical`) and
reports the unfitted minima as an advisory. The 8px² e/o floor itself is
unchanged and remains calibrated only against the round-01 fixtures. See
[LLP 0164 § v16](../llp/0164-exciting-build-runbook.plan.md#v16-spacing-punctuation-colour-and-coverage).
