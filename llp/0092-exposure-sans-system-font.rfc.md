# LLP 0092: Exposure Sans System Font

**Type:** RFC
**Status:** Draft
**Systems:** Typography, System UI, Compositor
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-04-10
**Related:** LLP 0006, LLP 0058, LLP 0093, LLP 0094

## Summary

Expose's primary system sans-serif font will be **Exposure Sans**, a derivative of [Inter](https://rsms.me/inter/) customized for Expose's UI. Inter is licensed under the SIL Open Font License 1.1, which permits modification and redistribution under a new name.

The goal is not to clone San Francisco, but to take Inter — already one of the best open-source UI typefaces — and close the gaps that make SF feel more polished as a system font. The key areas of improvement are: grid-aligned metrics, refined tabular figures, opened-up letterforms at small sizes, and eventually optical sizing.

This RFC supersedes LLP 0006's provisional choice of shipping upstream Inter as the long-term system UI font. Upstream Inter remains the conservative fallback if the customization plan slips.

## Motivation

A system font is one of the most visible design decisions in an OS. Every screen, every notification, every settings label uses it. Android uses Roboto; iOS/macOS use San Francisco. Both are custom-designed for their respective platforms.

The qualities that make San Francisco feel better than generic alternatives in a system UI context:

1. **Optical sizing.** SF has separate Display and Text cuts with different letterforms optimized for each size range. Large text is tighter and more elegant; small text has wider apertures and more open counters for legibility.
2. **Metric alignment.** SF's x-height, cap height, ascender/descender ratios, and spacing are tuned to Apple's layout grid and icon system. It feels "native" because the grid was co-designed with the font.
3. **Tabular figures.** SF's monospaced number variants are exceptionally well-tuned for status bars, clocks, timers, and data tables.
4. **Weight distribution.** SF offers finely-graded weights with smooth visual ramps between them, supporting clear typographic hierarchy without relying solely on size changes.
5. **Humanist warmth.** SF has slightly more humanist proportions than Roboto or Inter, avoiding the "clinical" or "generic" feeling.

Inter already handles many of these reasonably well — it has tabular figures, good language coverage, contextual alternates, and strong OpenType features. But it was designed to work everywhere, which means it doesn't feel native anywhere. By customizing it for Expose's specific UI grid and design language, we can close most of the gap.

Starting from Inter rather than designing from scratch is pragmatic: type design from zero is a multi-year, specialist undertaking. Inter gives us a professional foundation with 9 weights, italic variants, and broad Unicode coverage on day one.

## Design

### Phased approach

Work on Exposure Sans is divided into phases, ordered by impact-to-effort ratio.

#### Phase 1: Metric alignment and grid tuning

Adjust Inter's vertical metrics (ascender, descender, x-height, cap height, line-gap) so that text aligns cleanly to Expose's spacing grid. This is the single highest-leverage change: a font that snaps to the grid looks intentional; one that doesn't looks borrowed.

Deliverables:
- Defined vertical metric targets derived from the compositor's layout grid
- Adjusted ascender/descender/line-gap values
- Validated alignment at standard UI text sizes (12, 14, 16, 20, 24, 32 pt)

#### Phase 2: Tabular figure and number refinement

Tune tabular (monospaced-width) figures for Expose's status bar, clock, notification badges, and data-dense UI. Adjust sidebearings so numbers align cleanly in columns and don't shift layout when values change (e.g. a clock ticking from 9:59 to 10:00).

Deliverables:
- Refined tabular figure metrics for 0-9
- Tested in status bar, clock, timer, and table contexts
- Colon and decimal point spacing adjusted for clock/timer use

#### Phase 3: Small-size legibility

Open up apertures and counters on key glyphs (c, e, s, a, g) at text sizes (roughly 9-13 pt) to improve legibility. This can be done either as OpenType size-conditional alternates or as a separate Exposure Sans Text cut.

Deliverables:
- Identified glyphs with legibility issues at small sizes
- Modified letterforms with wider apertures
- A/B tested against unmodified Inter at target sizes

#### Phase 4: Warmth and personality

Subtle curve adjustments to move the overall feel from Inter's geometric neutrality toward slightly more humanist proportions. This is taste-sensitive work that should be done in close collaboration with Nico and reviewed carefully — it's easy to make things worse.

Deliverables:
- Identified specific glyphs/curves to adjust
- Design review with Nico
- Side-by-side comparisons at multiple sizes and weights

#### Phase 5: Optical sizing (Display vs Text cuts)

Create a true Display optical size for large text (headlines, titles, hero UI) with tighter spacing, sharper joins, and more refined details. This is the most ambitious phase — essentially designing a second font — and may be deferred past v1.

Deliverables:
- Exposure Sans Display cut for sizes above ~20 pt
- Tighter default tracking for Display
- OpenType `opsz` axis if we want continuous optical sizing

### Tooling

Font modification will use the Python font toolchain:
- **fontTools** for reading/writing font files and programmatic metric adjustments
- **fontmake** for building from source
- **glyphsLib** if working with Glyphs-format sources

Inter's source files are available in UFO and Glyphs formats, both of which integrate well with this toolchain.

### Naming

The font must use a different name from Inter per the SIL OFL requirement. **Exposure Sans** works as a name that:
- Connects to the Expose brand
- Clearly signals it's the sans-serif system font
- Leaves room for **Exposure Serif**, **Exposure Mono**, etc. if we later customize serif and monospace system fonts

### Relationship to other system fonts

- **Serif:** Exposure Serif is the target system serif (LLP 0094). Until it is ready, Source Serif Pro or Lora are the preferred placeholders; the older Literata-based stack from LLP 0006 remains the conservative fallback. Exposure Sans's metrics should be checked first against Exposure Serif's target proportions and then against the placeholder serif we actually ship.
- **Monospace:** Exposure Mono is the target system monospace (LLP 0093). JetBrains Mono remains the interim and fallback monospace until Exposure Mono is ready.

## Risks and open questions

1. **Taste risk in Phase 4.** Adjusting curves for "warmth" is subjective and easy to regress. Mitigated by keeping changes small and requiring design review.
2. **Maintenance burden.** If Inter ships significant improvements upstream, we need a strategy for incorporating them. Keeping our modifications well-isolated (metric overrides, alternate glyphs) rather than forking the entire source makes this easier.
3. **Phase 5 scope.** True optical sizing is essentially a second font. It may not be worth the effort for v1 — Phase 1-3 may be sufficient to feel polished at launch.
4. **Font rendering differences.** FreeType (Linux/Android) renders differently than CoreText (Apple). Exposure Sans needs to look good under FreeType with our chosen hinting strategy, not just in macOS design tools.
5. **Variable font vs static instances.** Inter ships as a variable font. We should decide whether Exposure Sans ships as variable (smaller total size, infinite weight/size interpolation) or static instances (simpler rendering, more predictable behavior). Variable is probably the right call but needs testing.

## Decision

Adopt **Exposure Sans** — a derivative of Inter, customized for Expose — as the target system sans-serif font. This supersedes LLP 0006's provisional choice of shipping upstream Inter as the default UI font. Begin with Phase 1-2 (metrics and tabular figures) and evaluate further phases based on results and available design bandwidth. If later phases slip, ship upstream Inter or a minimally modified Exposure Sans build as the fallback launch path.
