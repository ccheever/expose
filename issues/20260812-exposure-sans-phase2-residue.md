# Exposure Sans: Phase 2 residue after rounds 01–02

**Opened:** 2026-08-12 · **Systems:** Typography, Build Tooling ·
**Context:** LLP 0096 executed through Phase 1 (see
`fonts/exposure-sans/tournament/SUMMARY.md` and
`fonts/exposure-sans/decisions.md`). x_height and overshoot frozen at
upstream values; shipped binaries unchanged.

Remaining work, in priority order:

1. **Rasterizer vertical grid fitting** (the headline finding, but it is
   LLP 0157 rung-2 / compositor territory, not font work): both tournament
   rounds showed sub-pixel x-line grid alignment dominating every proportion
   knob at 12–16px. Until baseline/x-height/cap snap to whole pixels in
   `exposure_sans.rs`, font-side proportion changes re-roll dice. The
   x_height ladder should be re-run after it lands (machinery is ready).
2. **`aperture` knob implementation** (Phase 2, the most promising font-side
   knob): terminal cutbacks on `c e s a g`, then `r f t y`. Judge evidence
   from both rounds repeatedly cited 12px counter/aperture closure as the
   discriminating defect, independent of grid fitting. The knob is stubbed in
   `scripts/fonts/exposure_sans/knobs/aperture.py`; needs the per-glyph
   terminal spec written (design work) then implementation.
3. **`flat_tangent` knob** (Phase 2 second half) — the crispness lever;
   worth testing alongside aperture since both act on round glyphs.
4. **Owner calibration set** (LLP 0160 Stage D item 2): ~12 deliberately easy
   pairs rated once by Charlie. Two runs (Exciting + Exposure Sans) have now
   shipped without it; both flagged it. Collect at the next owner checkpoint.
5. **Panel deviations to revisit if margins get close:** `claude-opus-4-8`
   diversity judge and `claude-haiku-4-5` pre-screen (LLP 0160 panel) unused
   in rounds 01–02.
6. **Productionization path** (master/UFO-level knob application +
   interpolation gate) is deferred and currently moot — no knob change
   ships. Becomes real the first time a knob freezes at a non-upstream value.
7. **Owner checkpoint:** review the no-change freeze and the grid-fitting
   redirect (materials in `fonts/exposure-sans/tournament/owner-checkpoint/`).
   An unexplained veto is valid and final (LLP 0160).
