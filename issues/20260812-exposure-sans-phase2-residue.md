# Exposure Sans: Phase 2 residue after rounds 01–02

**Opened:** 2026-08-12 · **Systems:** Typography, Build Tooling ·
**Context:** LLP 0096 executed through Phase 1 (see
`fonts/exposure-sans/tournament/SUMMARY.md` and
`fonts/exposure-sans/decisions.md`). x_height and overshoot frozen at
upstream values; shipped binaries unchanged.

**Update 2026-09-12:** the owner's new quiet-UI pass integrates the existing
variable face, genuine intermediate weights, optical-size selection, fractional
glyph placement, and device-scale outline rendering. Comparison:
`docs/text-rasterization-samples/quiet-ui/index.html`. No custom outline knob
has shipped. The old conclusion that grid fitting gates every improvement is
not established for the corrected high-density renderer.

Remaining work:

1. Owner/physical-device comparison of the new rendering and optical-size
   policy. The committed host artifact covers both polarities at 1×/2×;
   it does not constitute phone validation or measured reading performance.
2. Controlled ablations of optical size, hierarchy, and positioning before
   claiming a particular axis gives an aesthetic win. Then decide whether
   any vertical hinting is warranted at the actual display density.
3. `aperture` is implemented and tested (round 03), frozen at upstream after
   a tied tradeoff. It is no longer a stub. Re-test after the renderer review.
4. `flat_tangent` and any renewed x-height ladder remain experiments. There
   is no accepted target to reduce x-height to 0.527.
5. Owner calibration remains uncollected. New ballots now permit TIE and
   contain identical-image controls; failed controls exclude a judge's votes.
   The historical rounds were not re-run under those controls.
6. Reconcile the serif pairing drafts before applying their old 0.527 target;
   it was based on a Sans proportion that was rejected. Pairing should be
   inspected at each face's actual optical size.
7. Productionization of custom outline transforms (master/UFO application,
   interpolation gates) remains unnecessary until a non-upstream knob wins.
